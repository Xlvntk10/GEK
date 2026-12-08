"""Рисует архитектурную диаграмму Academy AI (ЛР 8) в docs/diagrams/architecture.png.

    python -m scripts.draw_architecture
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/diagrams/architecture.png"

BOXES = {  # ключ: (x, y, ширина, высота, заголовок, подпись, цвет)
    "flutter": (0.3, 6.2, 3.0, 1.5, "Flutter-приложение", "Android APK · экраны → controllers\n→ repositories → ApiClient", "#dbeafe"),
    "react": (3.6, 6.2, 3.0, 1.5, "React PWA (Vite)", "веб-клиент, офлайн-кеш\nIndexedDB, service worker", "#dbeafe"),
    "streamlit": (6.9, 6.2, 2.8, 1.5, "Streamlit UI", "ЛР 5: таблица и формы\n«Мой словарь»", "#dbeafe"),
    "api": (1.6, 3.4, 6.8, 1.9, "Backend: FastAPI (uvicorn)", "роутеры /api/words, /api/mobile/auth, /api/lessons, /api/ielts …\n"
            "Pydantic-валидация · обработчик 400/422 · middleware Origin/CSRF → 403\nзаголовки no-store, nosniff", "#dcfce7"),
    "auth": (8.7, 3.4, 2.9, 1.9, "Модуль авторизации", "scrypt + соль, Bearer-токен\n(в БД только SHA-256)\nлимит 5 попыток → 429", "#fef3c7"),
    "orm": (1.6, 1.5, 6.8, 1.2, "Data access: SQLModel / SQLAlchemy", "сессия на запрос · commit/rollback · Alembic-миграции", "#ede9fe"),
    "maindb": (1.6, 0.0, 3.2, 1.1, "database.db (SQLite)", "уроки, попытки, IELTS, планы", "#fce7f3"),
    "labdb": (5.2, 0.0, 3.2, 1.1, "lab.db (SQLite)", "AppUser, AuthToken, StudyWord", "#fce7f3"),
    "ci": (8.7, 0.0, 2.9, 2.7, "CI/CD", "GitHub Actions:\nruff · bandit · pytest\nvitest · flutter test\nAPK · docker build\n+ Locust (нагрузка)", "#f1f5f9"),
}
ARROWS = [("flutter", "api", "HTTP JSON\nBearer"), ("react", "api", "HTTP JSON\ncookie"), ("streamlit", "api", "HTTP"),
          ("api", "auth", ""), ("api", "orm", ""), ("orm", "maindb", ""), ("orm", "labdb", ""), ("auth", "orm", "")]


def center(key, side):
    x, y, w, h = BOXES[key][:4]
    return {"top": (x + w / 2, y + h), "bottom": (x + w / 2, y), "left": (x, y + h / 2), "right": (x + w, y + h / 2)}[side]


def main():
    fig, ax = plt.subplots(figsize=(12, 8.6), dpi=150)
    ax.set_xlim(0, 12)
    ax.set_ylim(-0.3, 8.3)
    ax.axis("off")
    for x, y, w, h, title, text, color in BOXES.values():
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                    facecolor=color, edgecolor="#475569", linewidth=1.1))
        ax.text(x + w / 2, y + h - 0.28, title, ha="center", va="center", fontsize=10.5, weight="bold")
        ax.text(x + w / 2, y + (h - 0.45) / 2, text, ha="center", va="center", fontsize=8.2, color="#1e293b")
    for src, dst, label in ARROWS:
        if BOXES[dst][1] < BOXES[src][1]:
            start, end = center(src, "bottom"), center(dst, "top")
        else:
            start, end = center(src, "right"), center(dst, "left")
        if dst == "api":
            end = (min(max(start[0], 1.9), 8.1), end[1])
        if src == "orm":
            start = (end[0], start[1])
        if src == "auth" and dst == "orm":
            start, end = (BOXES["auth"][0] + 0.1, BOXES["auth"][1]), center("orm", "right")
        ax.add_patch(FancyArrowPatch(start, end, arrowstyle="<|-|>", mutation_scale=11, color="#334155", linewidth=1.1))
        if label:
            ax.text((start[0] + end[0]) / 2 + 0.08, (start[1] + end[1]) / 2, label, fontsize=7.5, color="#334155")
    ax.text(6, 8.1, "Academy AI — архитектура информационной системы", ha="center", fontsize=13, weight="bold")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, bbox_inches="tight")
    print(OUT)


if __name__ == "__main__":
    main()
