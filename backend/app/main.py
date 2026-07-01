"""FastAPI application entrypoint for DataPilot.

Registers routers, CORS middleware, and lifecycle handlers.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import datasets, export, pipeline
from app.config import settings, setup_logging
from app.db.session import init_db

# ── Logging ──
setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle: startup / shutdown."""
    init_db()
    logger.info("DataPilot backend started (settings: %s)", settings.model_dump())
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
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ──
app.include_router(datasets.router)
app.include_router(pipeline.router)
app.include_router(export.router)


# ── Health check ──
@app.get("/api/health")
def health_check():
    return {"status": "ok", "version": "0.1.0"}
