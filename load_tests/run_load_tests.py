"""Запуск четырёх сценариев нагрузки ЛР 8 с замером CPU и RAM сервера.

    python -m load_tests.run_load_tests --label after
    python -m load_tests.run_load_tests --label smoke --quick   # 10 секунд на сценарий

Для каждого сценария поднимается новый изолированный сервер (load_tests/server.py),
Locust работает в headless-режиме, а отдельный поток раз в секунду снимает
загрузку процессора и память процесса uvicorn через psutil. Результаты:
load_tests/results/<label>/<scenario>_stats.csv, metrics.json, system.csv.
"""
import argparse
import csv
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import threading
import time

import httpx
import psutil

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = [  # (имя, пользователи, длительность, скорость появления пользователей/с)
    ("u005", 5, "1m", 5),
    ("u020", 20, "2m", 10),
    ("u050", 50, "3m", 10),
    ("u100", 100, "3m", 20),
    # Этап 2: требование преподавателя — стабильная работа до 150 одновременных пользователей.
    ("u125", 125, "3m", 25),
    ("u150", 150, "3m", 25),
]


def wait_ready(url, timeout=60):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if httpx.get(url + "/api/words", timeout=2).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.5)
    raise RuntimeError("Сервер не запустился")


class Sampler(threading.Thread):
    """Раз в секунду: CPU% процесса сервера (100% = одно ядро), RSS в МБ и общий CPU системы."""

    def __init__(self, pid, host=None):
        super().__init__(daemon=True)
        self.process = psutil.Process(pid)
        self.host = host
        self.client = httpx.Client(timeout=2) if host else None
        self.rows = []
        self.stop = threading.Event()

    def tree(self):
        # python.exe из venv в Windows — лаунчер: реальный uvicorn работает в дочернем процессе.
        if not hasattr(self, "_tree"):
            self._tree = [self.process] + self.process.children(recursive=True)
            for item in self._tree:
                item.cpu_percent(None)
        return self._tree

    def run(self):
        time.sleep(0.5)
        self.tree()
        psutil.cpu_percent(None)
        start = time.time()
        while not self.stop.wait(1):
            try:
                tree = self.tree()
                row = {"t": round(time.time() - start, 1),
                       "cpu_process": round(sum(p.cpu_percent(None) for p in tree), 1),
                       "cpu_system": psutil.cpu_percent(None),
                       "rss_mb": round(sum(p.memory_info().rss for p in tree) / 2 ** 20, 1),
                       "db_checked_out": "", "db_poll_ms": ""}
                if self.client:
                    began = time.perf_counter()
                    try:  # занятые соединения обоих пулов SQLite и время ответа служебного запроса
                        pools = self.client.get(self.host + "/api/_loadtest/pool").json()
                        row["db_checked_out"] = sum(p["checked_out"] for p in pools.values())
                        row["db_poll_ms"] = round((time.perf_counter() - began) * 1000, 1)
                    except (httpx.HTTPError, ValueError):
                        row["db_poll_ms"] = -1  # сервер не ответил за 2 с
                self.rows.append(row)
            except psutil.Error:
                return


def read_aggregated(path):
    with open(path, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    total = next(row for row in rows if row["Name"] == "Aggregated")
    return rows, total


def run_scenario(name, users, duration, rate, out, port, quick):
    folder = ROOT / ".test-artifacts/load-test" / name
    server_log = open(out / f"{name}_server.log", "w", encoding="utf-8")
    server = subprocess.Popen([sys.executable, "-m", "load_tests.server", "--port", str(port), "--folder", str(folder)],
                              cwd=ROOT, stdout=server_log, stderr=subprocess.STDOUT)
    host = f"http://127.0.0.1:{port}"
    try:
        wait_ready(host)
        sampler = Sampler(server.pid, host)
        sampler.start()
        run_time = "10s" if quick else duration
        subprocess.run([sys.executable, "-m", "locust", "-f", str(ROOT / "load_tests/locustfile.py"), "--headless",
                        "-u", str(users), "-r", str(rate), "-t", run_time, "--host", host, "--only-summary",
                        "--csv", str(out / name), "--loglevel", "WARNING", "--exit-code-on-error", "0"],
                       cwd=ROOT, check=True)
        sampler.stop.set()
        sampler.join()
    finally:
        server.terminate()
        server.wait(timeout=30)
        server_log.close()
    rows, total = read_aggregated(out / f"{name}_stats.csv")
    samples = sampler.rows
    with open(out / f"{name}_system.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["t", "cpu_process", "cpu_system", "rss_mb", "db_checked_out", "db_poll_ms"])
        writer.writeheader()
        writer.writerows(samples)
    log_text = (out / f"{name}_server.log").read_text(encoding="utf-8", errors="replace")
    pool_samples = [s["db_checked_out"] for s in samples if s["db_checked_out"] != ""]
    poll = [s["db_poll_ms"] for s in samples if s["db_poll_ms"] not in ("", -1)]
    requests = int(total["Request Count"])
    failures = int(total["Failure Count"])
    return {
        "scenario": name, "users": users, "duration": run_time,
        "requests": requests, "failures": failures,
        "error_rate_pct": round(100 * failures / requests, 2) if requests else 0.0,
        "rps": round(float(total["Requests/s"]), 2),
        "avg_ms": round(float(total["Average Response Time"]), 1),
        "median_ms": float(total["Median Response Time"] or 0),
        "p95_ms": float(total["95%"] or 0), "p99_ms": float(total["99%"] or 0),
        "max_ms": round(float(total["Max Response Time"]), 1),
        "cpu_avg_pct": round(sum(s["cpu_process"] for s in samples) / max(len(samples), 1), 1),
        "cpu_max_pct": max((s["cpu_process"] for s in samples), default=0),
        "cpu_system_avg_pct": round(sum(s["cpu_system"] for s in samples) / max(len(samples), 1), 1),
        "ram_avg_mb": round(sum(s["rss_mb"] for s in samples) / max(len(samples), 1), 1),
        "ram_max_mb": max((s["rss_mb"] for s in samples), default=0),
        "db": {"pool_limit": 2 * (20 + 30),  # два пула (database.db и lab.db) по 20 + 30 соединений
               "checked_out_avg": round(sum(pool_samples) / len(pool_samples), 1) if pool_samples else None,
               "checked_out_max": max(pool_samples, default=None),
               "pool_timeouts": log_text.count("QueuePool limit"),
               "database_locked": log_text.count("database is locked"),
               "server_errors_in_log": log_text.count("Traceback"),
               "poll_failures": sum(1 for s in samples if s["db_poll_ms"] == -1),
               "poll_avg_ms": round(sum(poll) / len(poll), 1) if poll else None},
        "endpoints": [{"name": r["Name"], "method": r["Type"], "requests": int(r["Request Count"]),
                       "failures": int(r["Failure Count"]), "avg_ms": round(float(r["Average Response Time"]), 1),
                       "p95_ms": float(r["95%"] or 0)} for r in rows if r["Name"] != "Aggregated"],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", default="run")
    parser.add_argument("--port", type=int, default=8090)
    parser.add_argument("--quick", action="store_true", help="10 секунд на сценарий (проверка скрипта)")
    parser.add_argument("--only", nargs="*", help="запустить только указанные сценарии, например u100")
    args = parser.parse_args()
    out = ROOT / "load_tests/results" / args.label
    out.mkdir(parents=True, exist_ok=True)
    results = []
    for name, users, duration, rate in SCENARIOS:
        if args.only and name not in args.only:
            continue
        print(f"== {name}: {users} пользователей, {duration}", flush=True)
        results.append(run_scenario(name, users, duration, rate, out, args.port, args.quick))
        print(json.dumps({k: v for k, v in results[-1].items() if k != "endpoints"}, ensure_ascii=False), flush=True)
    environment = {"python": platform.python_version(), "os": platform.platform(), "cpu": platform.processor(),
                   "logical_cpus": psutil.cpu_count(), "ram_gb": round(psutil.virtual_memory().total / 2 ** 30, 1),
                   "started": time.strftime("%Y-%m-%d %H:%M:%S"), "server": "uvicorn, 1 процесс, SQLite",
                   "git_commit": subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True,
                                                capture_output=True).stdout.strip()}
    (out / "metrics.json").write_text(json.dumps({"label": args.label, "environment": environment,
                                                  "results": results}, ensure_ascii=False, indent=2),
                                      encoding="utf-8")
    print("Сохранено:", out)


if __name__ == "__main__":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    main()
