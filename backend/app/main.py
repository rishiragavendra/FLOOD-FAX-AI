"""FastAPI application factory."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.api.router import api_router
from app.clients.http import close_client
from app.core.config import get_settings
from app.core.errors import FloodFaxError
from app.core.logging import configure_logging
from app.core.schemas import ProblemDetail
from app.store.repository import close_store, get_store
from app.web import mount_frontend

logger = logging.getLogger(__name__)

DESCRIPTION = """
Property flood and environmental risk analysis.

Every score returned by this API is derived from named public datasets and ships
with the evidence that produced it. Where a dataset is unavailable for a
location, the affected signal is reported as unavailable and excluded from the
weighted score rather than estimated.
"""


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    logger.info(
        "Starting %s v%s (%s) — satellite=%s ai=%s",
        settings.app_name,
        __version__,
        settings.environment,
        settings.earth_engine_enabled,
        settings.openai_enabled,
    )
    get_store()
    try:
        yield
    finally:
        await close_client()
        await close_store()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description=DESCRIPTION,
        lifespan=lifespan,
        docs_url="/docs",
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.exception_handler(FloodFaxError)
    async def handle_domain_error(_: Request, exc: FloodFaxError) -> JSONResponse:
        problem = ProblemDetail(
            title=exc.title,
            detail=exc.detail,
            status=exc.status,
            hint=exc.hint,
            context=exc.context or None,
        )
        return JSONResponse(status_code=exc.status, content=problem.model_dump())

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        problem = ProblemDetail(
            title="That request could not be read",
            detail="One or more fields were missing or malformed.",
            status=422,
            hint="Check the request body against /docs.",
            context={"errors": exc.errors()[:5]},
        )
        return JSONResponse(status_code=422, content=problem.model_dump())

    @app.exception_handler(Exception)
    async def handle_unexpected(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error")
        problem = ProblemDetail(
            title="Something went wrong on our side",
            detail="The analysis could not be completed. The failure has been logged.",
            status=500,
            hint="Retry in a moment. If it persists, the upstream data providers may be down.",
        )
        return JSONResponse(status_code=500, content=problem.model_dump())

    app.include_router(api_router, prefix=settings.api_prefix)

    # Serve the built web app from the same origin when it's present. This must
    # come last: its catch-all route resolves everything the API router didn't.
    served = mount_frontend(app, settings.frontend_dir)
    if not served:
        # API-only fallback (no export built) — keep a useful root response.
        @app.get("/", include_in_schema=False)
        async def root() -> dict:
            return {"service": settings.app_name, "version": __version__, "docs": "/docs"}

    return app


app = create_app()
