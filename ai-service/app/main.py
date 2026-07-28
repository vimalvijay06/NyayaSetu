"""
NyayaSetu AI Service
====================
FastAPI application entry point.

Run with:
    uvicorn app.main:app --reload --port 8000
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    member1,
    intake,
    reasoning,
    risk,
    research,
    priority,
    drafting,
    legal_aid,
    tracking,
    communication,
)
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Start / stop Member 3 SLA scheduler around the app lifecycle."""
    from app.agents.member3.scheduler.jobs import start_scheduler, shutdown_scheduler

    try:
        start_scheduler()
    except Exception:
        pass
    yield
    try:
        shutdown_scheduler()
    except Exception:
        pass


# ------------------------------------------------------------
# Application
# ------------------------------------------------------------
app = FastAPI(
    title="NyayaSetu AI Service",
    description=(
        "Multi-Agent AI Access-to-Justice platform — AI Service. "
        "Provides legal information, workflow assistance, legal-aid coordination "
        "and decision support. Does not replace qualified lawyers or courts."
    ),
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ------------------------------------------------------------
# CORS — Allow the React frontend and Spring Boot backend
# ------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",   # React Vite dev server
        "http://localhost:8080",   # Spring Boot backend
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ------------------------------------------------------------
# Routes
# ------------------------------------------------------------
app.include_router(member1.router,       prefix="/api", tags=["Member 1 Orchestration"])
app.include_router(intake.router,        prefix="/api", tags=["Agent 1 — Intake"])
app.include_router(reasoning.router,     prefix="/api", tags=["Agent 2 — Reasoning"])
app.include_router(risk.router,          prefix="/api", tags=["Agent 3 — Risk"])
app.include_router(research.router,      prefix="/api", tags=["Agent 4 — Research"])
app.include_router(priority.router,      prefix="/api", tags=["Agent 5 — Priority"])
app.include_router(drafting.router,      prefix="/api", tags=["Agent 6 — Drafting"])
app.include_router(legal_aid.router,     prefix="/api", tags=["Agent 7 — Legal Aid"])
app.include_router(tracking.router,      prefix="/api", tags=["Agent 8 — Tracking"])
app.include_router(communication.router, prefix="/api", tags=["Agent 9 — Communication"])


# ------------------------------------------------------------
# Health Check
# ------------------------------------------------------------
@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    """
    Service health check.

    Returns:
        JSON with service status and name.
    """
    return {
        "status": "ok",
        "service": settings.SERVICE_NAME,
    }


# ------------------------------------------------------------
# Root
# ------------------------------------------------------------
@app.get("/", tags=["Root"])
async def root() -> dict:
    """Root endpoint — redirects to /docs for API exploration."""
    return {
        "message": "NyayaSetu AI Service is running.",
        "docs": "/docs",
        "health": "/health",
    }
