"""Webhook processing logic — orchestrates Sheets + Email after RetellAI events."""

import logging
from backend.models import AppointmentBooking, CallerInfo, RetellWebhookPayload
from backend.services.google_sheets import sheets_service
from backend.services.email_service import email_service

logger = logging.getLogger(__name__)


class WebhookHandler:
    """Processes incoming RetellAI webhook events and triggers automations."""

    def process_retell_event(self, payload: RetellWebhookPayload) -> dict:
        """Route RetellAI events to the appropriate handler."""
        event = payload.event
        logger.info(f"Processing RetellAI event: {event}")

        handlers = {
            "call_ended": self._handle_call_ended,
            "call_analyzed": self._handle_call_analyzed,
        }

        handler = handlers.get(event)
        if handler:
            return handler(payload)

        logger.info(f"Unhandled event type: {event}")
        return {"success": True, "message": f"Event '{event}' acknowledged"}

    def _handle_call_ended(self, payload: RetellWebhookPayload) -> dict:
        """Handle call_ended event — process any custom data from the flow."""
        custom = payload.custom_data or {}

        # If the flow collected appointment data, process the booking
        if custom.get("action") == "book_appointment":
            return self._process_booking(custom)

        # If only caller info was collected (FAQ call), save it
        if custom.get("caller_name"):
            sheets_service.save_caller_info(
                name=custom["caller_name"],
                phone=custom.get("caller_phone", "Unknown"),
                email=custom.get("caller_email"),
                reason=custom.get("inquiry_reason", "General Inquiry"),
            )
            return {"success": True, "message": "Caller info saved (no booking)"}

        return {"success": True, "message": "Call ended — no actionable data"}

    def _handle_call_analyzed(self, payload: RetellWebhookPayload) -> dict:
        """Handle call_analyzed event — log analysis for monitoring."""
        analysis = payload.call_analysis or {}
        logger.info(f"Call analysis for {payload.call_id}: {analysis}")
        return {"success": True, "message": "Call analysis logged"}

    def _process_booking(self, data: dict) -> dict:
        """Create a booking from extracted custom_data and trigger integrations."""
        try:
            booking = AppointmentBooking(
                caller=CallerInfo(
                    name=data["caller_name"],
                    phone=data["caller_phone"],
                    email=data.get("caller_email"),
                ),
                service=data["service"],
                preferred_date=data["preferred_date"],
                preferred_time=data["preferred_time"],
                notes=data.get("notes"),
            )

            # 1. Save to Google Sheets
            sheets_result = sheets_service.save_appointment(booking)
            logger.info(f"Sheets result: {sheets_result}")

            # 2. Send confirmation email
            email_result = email_service.send_confirmation(booking)
            logger.info(f"Email result: {email_result}")

            return {
                "success": True,
                "message": "Booking processed successfully",
                "sheets": sheets_result,
                "email": email_result,
            }

        except Exception as e:
            logger.error(f"Failed to process booking: {e}")
            return {"success": False, "message": f"Booking processing failed: {e}"}

    def process_direct_booking(self, booking: AppointmentBooking) -> dict:
        """Direct booking endpoint — for testing or manual bookings."""
        sheets_result = sheets_service.save_appointment(booking)
        email_result = email_service.send_confirmation(booking)
        return {
            "success": True,
            "message": "Direct booking processed",
            "sheets": sheets_result,
            "email": email_result,
        }


# Singleton instance
webhook_handler = WebhookHandler()
