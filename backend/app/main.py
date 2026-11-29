"""FastAPI application.

Run locally (from backend/):  uvicorn app.main:app --reload
"""

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import api_router
from app.core.config import get_settings

logger = logging.getLogger("northstar.api")

MIN_JWT_SECRET_LENGTH = 32


def create_app() -> FastAPI:
    settings = get_settings()
    secret = settings.jwt_secret_key
    if secret is None or len(secret.get_secret_value()) < MIN_JWT_SECRET_LENGTH:
        raise RuntimeError(f"JWT_SECRET_KEY must be set to at least {MIN_JWT_SECRET_LENGTH} characters")

    app = FastAPI(title="Northstar Supplier Contract API", version="0.1.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH"],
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
