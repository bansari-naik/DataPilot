"""FastAPI application entrypoint for DataPilot.

Registers routers, CORS middleware, and lifecycle handlers.
"""

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import datasets, export, meta, pipeline
from app.config import settings, setup_logging
from app.db.session import init_db

# ── Logging ──
setup_logging()
logger = logging.getLogger(__name__)
started_at = time.monotonic()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle: startup / shutdown."""
    init_db()
    logger.info("DataPilot backend started in %s mode", settings.deploy_mode)
    yield
    logger.info("DataPilot backend shutting down.")


# ── App ──
app = FastAPI(
    title="DataPilot API",
    description="Autonomous Data Science Agent — automated profiling, preprocessing, and AI-powered explanations",
    version="0.1.0",
    lifespan=lifespan,
)

# ── CORS (allow frontend dev server) ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in settings.cors_origins.split(",")
        if origin.strip() and (origin.strip() != "*" or settings.deploy_mode == "local")
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ──
app.include_router(datasets.router)
app.include_router(pipeline.router)
app.include_router(export.router)
app.include_router(meta.router)


# ── Health check ──
@app.get("/api/health", response_model=meta.HealthResponse)
def health_check():
    return {"status": "ok", "version": app.version, "uptime_s": time.monotonic() - started_at}
