"""
Lyra — Multi-Agent AI Fleet Backend
FastAPI application entry point
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import init_db
from app.routers import discussion, databases, agents, sessions


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    await init_db()
    yield
    # cleanup if needed


app = FastAPI(
    title="Lyra — AI Agent Fleet",
    description=(
        "Multi-agent discussion system with persistent knowledge databases. "
        "Supports OpenAI, Claude, and Gemini agents with a Supervisor Brain "
        "that routes queries to the right knowledge bases and writes back insights."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(discussion.router)
app.include_router(databases.router)
app.include_router(agents.router)
app.include_router(sessions.router)


@app.get("/", tags=["Health"])
async def root():
    return {
        "service": "Lyra AI Fleet",
        "status": "running",
        "docs": "/docs",
        "version": "1.0.0",
    }


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}
