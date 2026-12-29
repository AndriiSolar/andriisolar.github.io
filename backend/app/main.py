"""FastAPI-Hauptanwendung mit Security-Headern, striktem CORS und Lifespan-Initialisierung."""

from contextlib import asynccontextmanager
import logging
from typing import AsyncIterator
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import (
    routes_admin,
    routes_auth,
    routes_billing,
    routes_foreclosures,
    routes_public,
)
from app.core.config import get_settings
from app.dependencies import create_sample_seed_records, get_repository

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Initialisiert im lokalen Entwicklungsmodus bei leerem Speicher realistische Vorschau-Termine."""
    settings = get_settings()
    if settings.app_env == "development" and settings.repository_backend == "memory":
        repo = get_repository()
        stats = await repo.get_statistics()
        if stats.total == 0:
            await repo.upsert_foreclosures_batch(create_sample_seed_records())
            logger.info("Lokale Entwicklungsumgebung mit 5 Vorschau-Terminen initialisiert.")
    yield


def create_app() -> FastAPI:
    """Erstellt und konfiguriert die FastAPI-Instanz."""
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/api/docs" if settings.app_env != "production" else None,
        redoc_url=None,
        lifespan=lifespan,
    )

    # Sichere CORS-Konfiguration ohne Wildcard-Credentials-Fehlkonfiguration
    allowed_origins = settings.cors_origins
    if allowed_origins:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=allowed_origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type", "X-Demo-Tier", "X-Demo-Role", "X-Demo-Uid"],
        )

    @application.middleware("http")
    async def add_security_headers(request: Request, call_next) -> Response:  # type: ignore[no-untyped-def]
        """Setzt defensive HTTP-Security-Header auf allen API-Antworten."""
        response: Response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    application.include_router(routes_public.router, prefix="/api/v1")
    application.include_router(routes_auth.router, prefix="/api/v1")
    application.include_router(routes_billing.router, prefix="/api/v1")
    application.include_router(routes_foreclosures.router, prefix="/api/v1")
    application.include_router(routes_admin.router, prefix="/api/v1")

    @application.get("/")
    async def root_status() -> dict[str, str]:
        """Root-Healthcheck für Load-Balancer und lokale Diagnose."""
        return {
            "status": "healthy",
            "service": settings.app_name,
            "version": settings.app_version,
        }

    return application


app = create_app()
