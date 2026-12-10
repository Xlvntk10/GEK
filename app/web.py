"""Раздача собранного сайта (frontend/dist) тем же сервером, что и API (один адрес)."""
from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import FileResponse

DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"


def mount_frontend(application, directory=DIST):
    directory = directory.resolve()
    if not (directory / "index.html").is_file():
        raise RuntimeError("Сначала соберите сайт: cd frontend; npm run build")

    @application.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "API route not found")
        candidate = (directory / path).resolve()
        if not candidate.is_relative_to(directory):
            raise HTTPException(404)
        if not candidate.is_file():
            candidate = directory / "index.html"  # маршруты SPA (#queue, #stats…) отдаёт index.html
        # Файлы Vite из assets/ содержат хеш в имени и кэшируются надолго; index.html — всегда свежий.
        cache = "public, max-age=31536000, immutable" if path.startswith("assets/") else "no-cache"
        return FileResponse(candidate, headers={"Cache-Control": cache})
