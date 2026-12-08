"""Строит графики и таблицы по результатам Locust (ЛР 8).

    python -m load_tests.make_report before after

Читает load_tests/results/<label>/metrics.json и *_system.csv, сохраняет PNG в
load_tests/results/charts/ и печатает Markdown-таблицы для LOAD_TEST_REPORT.md.
Значения берутся только из файлов реального прогона.
"""
import csv
import json
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "load_tests/results"
CHARTS = RESULTS / "charts"
COLORS = {"before": "#9aa4b2", "after": "#2f6fdf", "stage2-before": "#9aa4b2", "stage2-after": "#2f6fdf"}


def load(label):
    return json.loads((RESULTS / label / "metrics.json").read_text(encoding="utf-8"))


def bars(labels, metric, title, ylabel, filename):
    data = {label: load(label)["results"] for label in labels}
    scenarios = [r["users"] for r in data[labels[0]]]
    width = 0.8 / len(labels)
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=140)
    for i, label in enumerate(labels):
        values = [r[metric] if metric in r else (r.get("db") or {}).get(metric) or 0 for r in data[label]]
        xs = [x + (i - (len(labels) - 1) / 2) * width for x in range(len(scenarios))]
        rects = ax.bar(xs, values, width, label=label, color=COLORS.get(label, None))
        ax.bar_label(rects, fmt="%g", fontsize=8, padding=2)
    ax.set_xticks(range(len(scenarios)), [f"{u} VU" for u in scenarios])
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    if len(labels) > 1:
        ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(CHARTS / filename)
    plt.close(fig)


def timeline(label):
    fig, (cpu, ram) = plt.subplots(2, 1, figsize=(8, 5.5), dpi=140, sharex=False)
    for result in load(label)["results"]:
        with open(RESULTS / label / f"{result['scenario']}_system.csv", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        t = [float(r["t"]) for r in rows]
        cpu.plot(t, [float(r["cpu_process"]) for r in rows], label=f"{result['users']} VU", linewidth=1.2)
        ram.plot(t, [float(r["rss_mb"]) for r in rows], label=f"{result['users']} VU", linewidth=1.2)
    cpu.set_title(f"CPU сервера во времени ({label}); 100% = одно ядро")
    cpu.set_ylabel("CPU, %")
    ram.set_title("RAM сервера (RSS) во времени")
    ram.set_ylabel("МБ")
    ram.set_xlabel("секунды от начала сценария")
    for ax in (cpu, ram):
        ax.grid(alpha=0.25)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(CHARTS / f"timeline_{label}.png")
    plt.close(fig)


def table(label):
    lines = [f"**{label}**", "",
             "| Сценарий | Длительность | Запросов | RPS | Avg, мс | Median, мс | p95, мс | p99, мс | Max, мс | "
             "Ошибок | Error rate | CPU avg / max, % | RAM avg / max, МБ |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in load(label)["results"]:
        lines.append(f"| {r['users']} VU | {r['duration']} | {r['requests']} | {r['rps']} | {r['avg_ms']} | "
                     f"{r['median_ms']:g} | {r['p95_ms']:g} | {r['p99_ms']:g} | {r['max_ms']} | {r['failures']} | "
                     f"{r['error_rate_pct']}% | {r['cpu_avg_pct']} / {r['cpu_max_pct']} | "
                     f"{r['ram_avg_mb']} / {r['ram_max_mb']} |")
    return "\n".join(lines)


def endpoints(label, scenario="u100"):
    result = next(r for r in load(label)["results"] if r["scenario"] == scenario)
    lines = [f"**{label}, {result['users']} VU — по операциям**", "",
             "| Операция | Запросов | Ошибок | Avg, мс | p95, мс |", "|---|---|---|---|---|"]
    lines += [f"| {e['name']} | {e['requests']} | {e['failures']} | {e['avg_ms']} | {e['p95_ms']:g} |"
              for e in result["endpoints"]]
    return "\n".join(lines)


def db_table(label):
    lines = [f"**{label} — стабильность соединений с БД**", "",
             "| Сценарий | Занято соединений avg / max (лимит) | Таймауты пула | database is locked | Ошибок в журнале | "
             "Служебный запрос avg, мс | Не ответил за 2 с |", "|---|---|---|---|---|---|---|"]
    for r in load(label)["results"]:
        db = r.get("db") or {}
        lines.append(f"| {r['users']} VU | {db.get('checked_out_avg')} / {db.get('checked_out_max')} ({db.get('pool_limit')}) | "
                     f"{db.get('pool_timeouts')} | {db.get('database_locked')} | {db.get('server_errors_in_log')} | "
                     f"{db.get('poll_avg_ms')} | {db.get('poll_failures')} |")
    return "\n".join(lines)


def db_bars(labels, key, title, ylabel, filename):
    bars(labels, key, title, ylabel, filename)  # значение берётся из блока db в metrics.json


def main(labels):
    global CHARTS
    if all(label.startswith("stage2") for label in labels):  # этап 2 (50–150 VU) — отдельная папка
        CHARTS = RESULTS / "charts" / "stage2"
    CHARTS.mkdir(parents=True, exist_ok=True)
    if any("db" in r for r in load(labels[0])["results"]):
        db_bars(labels, "pool_timeouts", "Таймауты пула соединений с БД", "шт.", "db_pool_timeouts.png")
        db_bars(labels, "checked_out_max", "Пик занятых соединений с БД", "соединений", "db_checked_out_max.png")
    bars(labels, "avg_ms", "Среднее время ответа", "мс", "response_time_avg.png")
    bars(labels, "p95_ms", "95-й перцентиль времени ответа", "мс", "response_time_p95.png")
    bars(labels, "rps", "Пропускная способность (Throughput)", "запросов/с", "throughput.png")
    bars(labels, "error_rate_pct", "Доля ошибок (Error rate)", "%", "error_rate.png")
    bars(labels, "cpu_avg_pct", "Средняя загрузка CPU процессом сервера", "% (100 = 1 ядро)", "cpu.png")
    bars(labels, "ram_max_mb", "Пиковая память процесса сервера", "МБ", "ram.png")
    for label in labels:
        timeline(label)
        print(table(label), "\n")
        stage2 = label.startswith("stage2")
        print(endpoints(label, "u150" if stage2 else "u100"), "\n")
        if stage2:
            print(db_table(label), "\n")
    print("Графики:", CHARTS)


if __name__ == "__main__":
    main(sys.argv[1:] or ["after"])
