"""
CarbonIQ – FastAPI Application Factory
======================================
Assembles the application from modular route packages.

RUN COMMANDS:
  Development:    uvicorn backend.app:app --reload --port 8000
  Production:     uvicorn backend.app:app --host 0.0.0.0 --port 8000 --workers 2

Do NOT run backend/main.py directly — it is the legacy monolith preserved for
compatibility.  This file is the new production entry point.
"""
from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.config import get_settings
from backend.data import load_cached_datasets
from backend.routes import (
    anomalies,
    carbon,
    energy,
    overview,
    reports,
    sas,
    system,
    twin,
)
from backend.routes.system import set_refresh_time

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("carboniq")


# ---------------------------------------------------------------------------
# Lifespan (startup / shutdown)
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load heavy datasets once at startup; clean up on shutdown."""
    logger.info("CarbonIQ backend starting — loading datasets…")
    load_cached_datasets()
    set_refresh_time()
    logger.info("Datasets ready.  Serving at /api")
    yield
    logger.info("CarbonIQ backend shutting down.")


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
def create_app() -> FastAPI:
    settings = get_settings()

    application = FastAPI(
        title="CarbonIQ Backend API",
        description=(
            "REST API serving GPU telemetry, ML energy predictions, anomaly detection, "
            "and carbon intelligence from SAS-generated CSV exports. "
            "Data source: exported CSV files — not live SAS inference."
        ),
        version="4.0.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )

    # --- CORS ---
    # In production, restrict to the configured frontend origins.
    # Never use wildcard ("*") with real user data or when credentials are needed.
    cors_origins = settings.cors_origins
    if settings.env == "development":
        # Allow the Vite dev server on common ports during local development.
        cors_origins = list(set(cors_origins + [
            "http://localhost:3000", "http://localhost:5173", "http://localhost:4173",
            "http://127.0.0.1:5173", "http://127.0.0.1:3000",
        ]))

    application.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=False,
        allow_methods=["GET"],
        allow_headers=["*"],
    )

    # --- Routers ---
    application.include_router(overview.router)
    application.include_router(energy.router)
    application.include_router(anomalies.router)
    application.include_router(carbon.router)
    application.include_router(twin.router)
    application.include_router(reports.router)
    application.include_router(sas.router)
    application.include_router(system.router)

    # --- Top-level Executive Summary endpoint (consumed by ExecutiveSummaryReport.tsx) ---
    @application.get("/api/summary", tags=["overview"])
    def executive_summary():
        return overview.build_executive_summary()

    # --- Health convenience alias (preserves backward compatibility) ---
    @application.get("/api/health", tags=["health"])
    def health():
        from backend.data import df_workloads, df_details
        return {
            "status": "HEALTHY",
            "version": "4.0.0",
            "note": "Data source: exported SAS CSV files — not live SAS inference.",
            "datasets_loaded": {
                "workloads": len(df_workloads) if df_workloads is not None else 0,
                "device_instances": len(df_details) if df_details is not None else 0,
            },
        }

    # --- Centralized error handling ---
    @application.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        logger.error("Unhandled exception on %s: %s", request.url.path, exc, exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"error": "Internal server error", "detail": str(exc)},
        )

    return application


app = create_app()

# ---------------------------------------------------------------------------
# CLI entry point – only runs when this file is called directly
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app:app", host="0.0.0.0", port=8000, reload=True)
