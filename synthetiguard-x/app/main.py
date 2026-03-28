from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging


def _initialize_runtime(settings: Settings) -> None:
    settings.model_dir_obj.mkdir(parents=True, exist_ok=True)
    settings.uploads_dir_obj.mkdir(parents=True, exist_ok=True)
    settings.reports_dir_obj.mkdir(parents=True, exist_ok=True)
    settings.faiss_index_path_obj.parent.mkdir(parents=True, exist_ok=True)


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    _initialize_runtime(settings)
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(api_router, prefix="/api/v1")
    return app


app = create_app()
