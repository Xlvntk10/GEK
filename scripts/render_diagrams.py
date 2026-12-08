"""Рендерит docs/diagrams/mermaid/*.mmd в PNG и SVG через mermaid-cli (npx).

mermaid-cli не добавляется в зависимости проекта: npx скачивает его в свой кеш.
Для отрисовки используется уже установленный Chrome или Edge (без загрузки Chromium).

    python -m scripts.render_diagrams
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/diagrams/mermaid"
BROWSERS = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            "/usr/bin/chromium", "/usr/bin/google-chrome"]
CLI = "@mermaid-js/mermaid-cli@11"


def main():
    browser = next((b for b in BROWSERS if Path(b).exists()), None)
    npx = shutil.which("npx") or shutil.which("npx.cmd")
    if not npx:
        raise SystemExit("Нужен Node.js (npx)")
    env = {**os.environ, "PUPPETEER_SKIP_DOWNLOAD": "1"}
    with tempfile.TemporaryDirectory() as tmp:
        config = Path(tmp) / "puppeteer.json"
        config.write_text(json.dumps({"executablePath": browser, "args": ["--no-sandbox"]} if browser else {}))
        theme = Path(tmp) / "mermaid.json"
        theme.write_text(json.dumps({"theme": "neutral", "themeVariables": {"fontFamily": "Segoe UI, Arial, sans-serif"}}))
        for source in sorted(SOURCE.glob("*.mmd")):
            for kind, extra in (("png", ["-s", "2", "-b", "white"]), ("svg", ["-b", "white"])):
                target = ROOT / "docs/diagrams" / kind / f"{source.stem}.{kind}"
                target.parent.mkdir(parents=True, exist_ok=True)
                subprocess.run([npx, "-y", CLI, "-i", str(source), "-o", str(target), "-p", str(config),
                                "-c", str(theme), *extra], check=True, env=env)
                print("OK", target.relative_to(ROOT))


if __name__ == "__main__":
    main()
