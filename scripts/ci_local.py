"""Локальный прогон тех же шагов, что и .github/workflows/ci.yml (ЛР 8).

    python -m scripts.ci_local                    # все шаги
    python -m scripts.ci_local --skip-mobile      # без Flutter
    python -m scripts.ci_local --inject-failure   # проверка неуспешного сценария CI

Каждый шаг пишет журнал в test-results/ci-local/<шаг>.txt; итог — summary.json.
Первый упавший шаг завершает конвейер с кодом 1, как это делает GitHub Actions.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "test-results/ci-local"
PY = sys.executable
NPM = shutil.which("npm") or "npm"


def steps(args):
    yield "ruff", [PY, "-m", "ruff", "check", "."], ROOT
    yield "bandit", [PY, "-m", "bandit", "-r", "app", "-ll", "-q"], ROOT
    if args.inject_failure:
        broken = Path(tempfile.mkdtemp()) / "test_ci_must_fail.py"
        broken.write_text("def test_deliberately_broken():\n    assert 2 + 2 == 5, 'CI должен упасть'\n",
                          encoding="utf-8")
        yield "pytest-injected-failure", [PY, "-m", "pytest", str(broken), "-p", "no:cacheprovider"], ROOT
    yield "pytest", [PY, "-m", "pytest", "--junitxml=test-results/backend-junit.xml", "-rs"], ROOT
    yield "pytest-lab8", [PY, "-m", "pytest", "tests/lab8", "--junitxml=test-results/lab8-junit.xml"], ROOT
    if not args.skip_frontend:
        yield "frontend-test", [NPM, "test"], ROOT / "frontend"
        yield "frontend-build", [NPM, "run", "build"], ROOT / "frontend"
    if not args.skip_mobile:
        script = str(ROOT / "scripts/mobile.ps1")
        for action in ("analyze", "test"):
            yield f"mobile-{action}", ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script,
                                       "-Action", action], ROOT


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-mobile", action="store_true")
    parser.add_argument("--skip-frontend", action="store_true")
    parser.add_argument("--inject-failure", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "ACADEMY_AUTH_MODE": "local"}
    summary = []
    for name, command, cwd in steps(args):
        started = time.time()
        result = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True,
                                encoding="utf-8", errors="replace")
        seconds = round(time.time() - started, 1)
        log = f"$ {' '.join(command)}\n(cwd {cwd})\nexit code {result.returncode}\n\n{result.stdout}\n{result.stderr}"
        (OUT / f"{name}.txt").write_text(log, encoding="utf-8")
        status = "PASS" if result.returncode == 0 else "FAIL"
        summary.append({"step": name, "status": status, "exit_code": result.returncode, "seconds": seconds})
        print(f"[{status}] {name} ({seconds} s)", flush=True)
        if result.returncode != 0:
            break
    ok = all(s["status"] == "PASS" for s in summary)
    (OUT / ("summary-failure.json" if args.inject_failure else "summary.json")).write_text(
        json.dumps({"finished": time.strftime("%Y-%m-%d %H:%M:%S"), "result": "SUCCESS" if ok else "FAILURE",
                    "steps": summary}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("CI:", "SUCCESS" if ok else "FAILURE")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
