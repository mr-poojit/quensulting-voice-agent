"""Pydantic models for appointment data, caller info, and webhook payloads."""

from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime
from enum import Enum


class DentalService(str, Enum):
    DENTAL_CLEANING = "Dental Cleaning"
    ROOT_CANAL = "Root Canal Treatment"
    TEETH_WHITENING = "Teeth Whitening"
    BRACES_CONSULTATION = "Braces Consultation"
    TOOTH_EXTRACTION = "Tooth Extraction"
    GENERAL_CONSULTATION = "General Dental Consultation"


class CallerInfo(BaseModel):
    """Caller details collected during the conversation."""
    name: str = Field(..., description="Full name of the caller")
    phone: str = Field(..., description="Phone number of the caller")
    email: Optional[str] = Field(None, description="Email address (optional)")


class AppointmentBooking(BaseModel):
    """Complete appointment booking data."""
    caller: CallerInfo
    service: str = Field(..., description="Dental service requested")
    preferred_date: str = Field(..., description="Preferred date (YYYY-MM-DD)")
    preferred_time: str = Field(..., description="Preferred time slot (HH:MM)")
    notes: Optional[str] = Field(None, description="Additional notes from caller")
    status: str = Field(default="Confirmed")
    created_at: datetime = Field(default_factory=datetime.now)


class RetellWebhookPayload(BaseModel):
    """Payload received from RetellAI webhook."""
    event: str = Field(..., description="Event type from RetellAI")
    call_id: Optional[str] = None
    agent_id: Optional[str] = None
    call_status: Optional[str] = None
    transcript: Optional[str] = None
    call_analysis: Optional[dict] = None
    custom_data: Optional[dict] = None


class WebhookResponse(BaseModel):
    """Standard API response."""
    success: bool
    message: str
    data: Optional[dict] = None
