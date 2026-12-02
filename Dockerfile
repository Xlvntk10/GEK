# ЛР 6: образ бэкенда (FastAPI + Uvicorn) для docker-compose.
# Облачная сборка Render по-прежнему использует deploy/Dockerfile.api.
FROM python:3.13-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    ACADEMY_AUTH_MODE=local \
    ACADEMY_SERVE_FRONTEND=0 \
    ACADEMY_DATABASE_URL=sqlite:////data/database.db \
    ACADEMY_LAB_DATABASE_URL=sqlite:////data/lab.db

# Кэширование слоёв: сначала только зависимости. При изменении кода pip install не повторяется.
COPY requirements-cloud.txt ./
RUN pip install -r requirements-cloud.txt

# Затем исходный код бэкенда, миграции и скрипты подготовки БД.
COPY alembic.ini seed.py ./
COPY app/ ./app/
COPY migrations/ ./migrations/
COPY scripts/ ./scripts/

# Непривилегированный пользователь; /data — том Docker для SQLite-файлов.
RUN useradd --uid 10001 --create-home academy && mkdir -p /data && chown academy /data
USER academy
VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=5s --start-period=40s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4)"

# Миграция (если база новая), демо-данные словаря, затем сервер.
CMD ["sh", "-c", "python -m scripts.docker_start && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
