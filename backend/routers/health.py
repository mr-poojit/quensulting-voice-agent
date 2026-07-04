"""Health check router — server status and readiness checks."""

from fastapi import APIRouter

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check():
    """Basic health check endpoint."""
    return {
        "status": "healthy",
        "service": "QuensultingAI Dental Clinic Voice Agent",
        "version": "1.0.0",
    }


@router.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "QuensultingAI Dental Clinic — AI Receptionist API",
        "docs": "/docs",
        "health": "/health",
        "webhook": "/webhook/retell",
    }
