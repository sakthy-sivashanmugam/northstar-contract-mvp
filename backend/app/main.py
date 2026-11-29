"""FastAPI application.

Run locally (from backend/):  uvicorn app.main:app --reload
"""

import logging
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import api_router
from app.core.config import Settings, get_settings
from app.jobs.scheduler import create_alert_scheduler

logger = logging.getLogger("northstar.api")

MIN_JWT_SECRET_LENGTH = 32


def _lifespan(settings: Settings) -> Callable[[FastAPI], AbstractAsyncContextManager[None]]:
    """Start the expiry alert scheduler with the API and stop it on shutdown (if enabled)."""

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        scheduler = None
        if settings.alert_scheduler_enabled:
            scheduler = create_alert_scheduler(settings.alert_job_interval_minutes)
            scheduler.start()
            logger.info("Expiry alert scheduler started: every %d min", settings.alert_job_interval_minutes)
        try:
            yield
        finally:
            if scheduler is not None:
                # Waits for a run in progress, so its current contract commits or rolls back cleanly.
                scheduler.shutdown(wait=True)

    return lifespan


def create_app() -> FastAPI:
    settings = get_settings()
    secret = settings.jwt_secret_key
    if secret is None or len(secret.get_secret_value()) < MIN_JWT_SECRET_LENGTH:
        raise RuntimeError(f"JWT_SECRET_KEY must be set to at least {MIN_JWT_SECRET_LENGTH} characters")

    app = FastAPI(title="Northstar Supplier Contract API", version="0.1.0", lifespan=_lifespan(settings))

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.exception_handler(Exception)
    async def unhandled_exception(request: Request, exc: Exception) -> JSONResponse:
        # Log full details server-side; never return internals to the client.
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    app.include_router(api_router, prefix="/api/v1")
    return app


app = create_app()
