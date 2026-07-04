"""RetellAI webhook router — receives events from RetellAI and triggers automations."""

from fastapi import APIRouter, Request, HTTPException
import logging

from backend.models import RetellWebhookPayload, AppointmentBooking, CallerInfo, WebhookResponse
from backend.services.webhook_handler import webhook_handler

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhook", tags=["Webhooks"])


@router.post("/retell", response_model=WebhookResponse)
async def retell_webhook(request: Request):
    """
    Receive webhook events from RetellAI.

    This endpoint is called by RetellAI when:
    - A call ends (call_ended)
    - A call is analyzed (call_analyzed)
    - Custom events are triggered from the conversational flow
    """
    try:
        body = await request.json()
        logger.info(f"Received RetellAI webhook: {body.get('event', 'unknown')}")

        payload = RetellWebhookPayload(**body)
        result = webhook_handler.process_retell_event(payload)

        return WebhookResponse(
            success=result.get("success", True),
            message=result.get("message", "Processed"),
            data=result,
        )

    except Exception as e:
        logger.error(f"Webhook processing error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/book-appointment", response_model=WebhookResponse)
async def book_appointment_direct(request: Request):
    """
    Direct appointment booking endpoint.

    Can be called from RetellAI custom functions or used for testing.
    Saves to Google Sheets and sends a confirmation email.
    """
    try:
        body = await request.json()
        logger.info(f"Received book-appointment request: {body}")
        
        # Handle Retell's wrapped payload structure (if "args" is present)
        booking_data = body.get("args") if "args" in body else body
        
        # Instantiate and validate the Pydantic model
        booking = AppointmentBooking(**booking_data)
        
        result = webhook_handler.process_direct_booking(booking)
        return WebhookResponse(
            success=True,
            message="Appointment booked successfully",
            data=result,
            # Make sure we return the data to satisfy the webhook expectations
        )
    except Exception as e:
        logger.error(f"Direct booking error: {e}")
        raise HTTPException(status_code=422, detail=str(e))


@router.post("/save-caller", response_model=WebhookResponse)
async def save_caller_info(
    name: str, phone: str, email: str = None, reason: str = "General Inquiry"
):
    """Save caller information without booking (e.g., FAQ-only callers)."""
    from backend.services.google_sheets import sheets_service

    result = sheets_service.save_caller_info(name, phone, email, reason)
    return WebhookResponse(success=result["success"], message=result["message"])
