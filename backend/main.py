"""
QuensultingAI Dental Clinic — AI Receptionist Voice Agent API

FastAPI application that handles:
- RetellAI webhook events (call_ended, call_analyzed)
- Appointment booking with Google Sheets integration
- Email confirmation dispatch
"""

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routers import retell_webhook, health
from backend.config import get_settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="QuensultingAI Dental Clinic — Voice Agent API",
    description="Backend API for the AI Receptionist Voice Agent. Handles RetellAI webhooks, appointment booking, Google Sheets integration, and email confirmations.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(health.router)
app.include_router(retell_webhook.router)


@app.on_event("startup")
async def startup_event():
    settings = get_settings()
    logger.info(f"🦷 {settings.clinic_name} Voice Agent API started")
    logger.info(f"📍 Docs available at http://{settings.host}:{settings.port}/docs")


if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run("backend.main:app", host=settings.host, port=settings.port, reload=True)
