# ЛР 6: образ бэкенда АРМ секретаря ГЭК (FastAPI + Uvicorn) для docker-compose.
FROM python:3.13-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    GEK_SERVE_FRONTEND=0 \
    GEK_DATABASE_URL=sqlite:////data/gek.db

# Кэширование слоёв: сначала только зависимости. При изменении кода pip install не повторяется.
COPY requirements-backend.txt ./
RUN pip install -r requirements-backend.txt

# Затем исходный код бэкенда, миграции и скрипты подготовки БД.
COPY alembic.ini seed.py ./
COPY app/ ./app/
COPY migrations/ ./migrations/
COPY scripts/ ./scripts/

# Непривилегированный пользователь; /data — том Docker для SQLite-файлов.
RUN useradd --uid 10001 --create-home gek && mkdir -p /data && chown gek /data
USER gek
VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=5s --start-period=40s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4)"

# Миграции Alembic, состав ГЭК и группа ИС-24 А4 (если их нет), затем сервер.
CMD ["sh", "-c", "python -m scripts.docker_start && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
