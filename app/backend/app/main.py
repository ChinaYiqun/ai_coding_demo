"""FastAPI app entrypoint."""
from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .routes import deployments, handoffs, ideas, jobs, refined, settings as settings_route, assistant

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

app = FastAPI(title="AI Coding Navigator API", version="0.1.0")

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "version": "0.1.0", "llm_enabled": bool(settings.openai_api_key)}


app.include_router(ideas.router)
app.include_router(jobs.router)
app.include_router(refined.router)
app.include_router(handoffs.router)
app.include_router(deployments.router)
app.include_router(settings_route.router)
app.include_router(assistant.router)
