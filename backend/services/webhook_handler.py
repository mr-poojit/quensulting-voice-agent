"""Webhook processing logic — orchestrates Sheets + Email after RetellAI events."""

import logging
from backend.models import AppointmentBooking, CallerInfo, RetellWebhookPayload
from backend.services.google_sheets import sheets_service
from backend.services.email_service import email_service

logger = logging.getLogger(__name__)


class WebhookHandler:
    """Processes incoming RetellAI webhook events and triggers automations."""

    def __init__(self):
        self.processed_bookings = set()

    def _validate_booking_date(self, preferred_date_str: str) -> dict:
        """
        Validate the preferred date against clinic rules:
        1. Must be a valid date in YYYY-MM-DD format.
        2. Must not be in the past.
        3. Must not be more than 30 days in advance.
        
        Returns a dict with 'valid' (bool) and 'message' (str).
        """
        from datetime import datetime, timezone, timedelta
        
        try:
            booking_date = datetime.strptime(preferred_date_str, "%Y-%m-%d").date()
        except ValueError:
            return {
                "valid": False,
                "message": f"Invalid date format '{preferred_date_str}'. Please use YYYY-MM-DD format."
            }
            
        # Get current date in IST (UTC+5:30)
        ist_tz = timezone(timedelta(hours=5, minutes=30))
        today = datetime.now(ist_tz).date()
        
        if booking_date < today:
            return {
                "valid": False,
                "message": f"The requested date ({preferred_date_str}) is in the past. Today's date is {today.strftime('%Y-%m-%d')}. Please select a current or future date."
            }
            
        max_date = today + timedelta(days=30)
        if booking_date > max_date:
            return {
                "valid": False,
                "message": f"The requested date ({preferred_date_str}) is too far in advance. Today's date is {today.strftime('%Y-%m-%d')}. We can only schedule appointments up to 30 days in advance (until {max_date.strftime('%Y-%m-%d')}). Please select an earlier date."
            }
            
        return {"valid": True, "message": "Date is valid"}

    def _validate_email(self, email: str) -> dict:
        """
        Validate that the email is present, is not a placeholder, and contains an '@'.
        """
        if not email or email.strip().upper() in ("N/A", "NA", "NONE", "NULL") or "@" not in email:
            return {
                "valid": False,
                "message": "A valid email address is required to complete this booking. Please share your email address."
            }
        return {"valid": True, "message": "Email is valid"}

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

            # 1. Validate date
            validation = self._validate_booking_date(booking.preferred_date)
            if not validation["valid"]:
                logger.warning(f"Booking validation failed for ended call: {validation['message']}")
                return {
                    "success": False,
                    "message": f"Validation failed: {validation['message']}"
                }

            # 1b. Validate email
            email_val = self._validate_email(booking.caller.email)
            if not email_val["valid"]:
                logger.warning(f"Booking email validation failed for ended call: {email_val['message']}")
                return {
                    "success": False,
                    "message": f"Validation failed: {email_val['message']}"
                }

            # 2. Check for duplicate booking
            booking_key = (booking.caller.phone, booking.preferred_date, booking.preferred_time)
            if booking_key in self.processed_bookings:
                logger.info(f"Booking {booking_key} already processed. Skipping to avoid duplication.")
                return {
                    "success": True,
                    "message": "Booking already processed (skipped duplicate)",
                }
            
            self.processed_bookings.add(booking_key)

            # 3. Save to Google Sheets
            sheets_result = sheets_service.save_appointment(booking)
            logger.info(f"Sheets result: {sheets_result}")

            # 4. Send confirmation email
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
        # 1. Validate date
        validation = self._validate_booking_date(booking.preferred_date)
        if not validation["valid"]:
            logger.warning(f"Booking validation failed: {validation['message']}")
            return {
                "success": False,
                "message": validation["message"]
            }

        # 1b. Validate email
        email_val = self._validate_email(booking.caller.email)
        if not email_val["valid"]:
            logger.warning(f"Booking email validation failed: {email_val['message']}")
            return {
                "success": False,
                "message": email_val["message"]
            }

        # 2. Check for duplicate booking
        booking_key = (booking.caller.phone, booking.preferred_date, booking.preferred_time)
        if booking_key in self.processed_bookings:
            logger.info(f"Booking {booking_key} already processed. Skipping to avoid duplication.")
            return {
                "success": True,
                "message": "Booking already processed (skipped duplicate)",
            }
        
        self.processed_bookings.add(booking_key)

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
