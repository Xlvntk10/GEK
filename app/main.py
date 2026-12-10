"""АРМ секретаря ГЭК — REST API (FastAPI).

create_app(engine) собирает приложение: тесты передают собственный движок с временной
базой, рабочий запуск использует gek.db (или GEK_DATABASE_URL).
"""
import os

from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from app.database.db import engine as default_engine
from app.routers.admin import router as admin_router
from app.routers.auth import router as auth_router
from app.routers.commission import router as commission_router
from app.routers.defenses import router as defenses_router
from app.routers.groups import router as groups_router
from app.routers.overview import router as overview_router

DEFAULT_ORIGINS = ("http://127.0.0.1:8017", "http://localhost:8017", "http://127.0.0.1:5173",
                   "http://localhost:5173", "http://127.0.0.1:8501", "http://localhost:8501")


def allowed_origins() -> tuple[str, ...]:
    """Сайты, которым разрешены изменяющие запросы. Задаются через GEK_ALLOWED_ORIGINS (через запятую)."""
    extra = os.environ.get("GEK_ALLOWED_ORIGINS", "")
    return DEFAULT_ORIGINS + tuple(origin.strip() for origin in extra.split(",") if origin.strip())


def create_app(database_engine=None):
    application = FastAPI(
        title="АРМ секретаря ГЭК", version="3.0.0",
        description="Автоматизированное рабочее место секретаря государственной экзаменационной комиссии: "
                    "группы, очередь защит, оценки членов комиссии, итог, протоколы и статистика.")
    application.state.engine = database_engine if database_engine is not None else default_engine
    origins = allowed_origins()

    for router in (auth_router, overview_router, groups_router, defenses_router, commission_router, admin_router):
        application.include_router(router)

    @application.exception_handler(RequestValidationError)
    async def malformed_json_is_400(request: Request, exc: RequestValidationError):
        # ЛР 8: синтаксически неверный JSON — ошибка клиента 400 Bad Request,
        # а корректный JSON с неверными значениями остаётся 422 (валидация Pydantic).
        if any(error.get("type") == "json_invalid" for error in exc.errors()):
            return JSONResponse({"detail": "Некорректный JSON в теле запроса"}, status_code=400)
        return await request_validation_exception_handler(request, exc)

    @application.middleware("http")
    async def security_headers(request: Request, call_next):
        # Защита от CSRF: изменяющий запрос из браузера с чужого сайта отклоняется (403).
        # Мобильное приложение и Streamlit не передают Origin и проходят по Bearer-токену.
        origin = request.headers.get("origin")
        if (request.url.path.startswith("/api/") and request.method not in {"GET", "HEAD", "OPTIONS"}
                and origin and origin not in origins):
            response = JSONResponse({"detail": "Недопустимый источник запроса"}, status_code=403)
        else:
            try:
                response = await call_next(request)
            except OperationalError:
                response = JSONResponse({"detail": "База данных временно недоступна. Повторите попытку."},
                                        status_code=503)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @application.get("/api/health", tags=["health"])
    def health():
        return {"status": "ok", "service": "gek"}

    if os.environ.get("GEK_SERVE_FRONTEND") == "1":
        from app.web import mount_frontend
        mount_frontend(application)
    else:
        @application.get("/", include_in_schema=False)
        def home():
            return {"message": "АРМ секретаря ГЭК", "docs": "/docs"}

    application.add_middleware(CORSMiddleware, allow_origins=list(origins), allow_credentials=False,
                               allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
                               allow_headers=["Content-Type", "Authorization"], expose_headers=["X-Total-Count"])
    return application


app = create_app()
