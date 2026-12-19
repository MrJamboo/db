"""Конфигурация FastAPI-приложения, CORS и раздача статических файлов SPA."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import STATIC_DIR
from app.web.api import router as api_router


def create_app() -> FastAPI:
    """Создаёт и настраивает экземпляр FastAPI со всеми API-маршрутами и SPA-статикой."""
    app = FastAPI(
        title="Аналитика молочного скотоводства",
        description="REST API и веб-интерфейс анализа данных молочного скотоводства",
        version="1.0.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)

    assets_dir = STATIC_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    static_root = STATIC_DIR.resolve()

    @app.get("/health", include_in_schema=False)
    def healthcheck() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str) -> FileResponse:
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")

        if not static_root.is_dir():
            raise HTTPException(status_code=404, detail="Frontend build not found")

        if full_path:
            candidate = (static_root / full_path).resolve()
            if not candidate.is_relative_to(static_root):
                raise HTTPException(status_code=404, detail="Not Found")
            if candidate.is_file():
                return FileResponse(candidate)

        index_file = static_root / "index.html"
        if index_file.is_file():
            return FileResponse(index_file)

        raise HTTPException(status_code=404, detail="Frontend build not found")

    return app
