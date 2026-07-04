"""Google Sheets integration — saves appointment and caller data."""

import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
import logging

from backend.config import get_settings
from backend.models import AppointmentBooking

logger = logging.getLogger(__name__)

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


class GoogleSheetsService:
    """Manages reading/writing appointment data to Google Sheets."""

    def __init__(self):
        self._client = None
        self._sheet = None

    def _get_client(self):
        """Lazily initialize the Google Sheets client."""
        if self._client is None:
            settings = get_settings()
            creds = Credentials.from_service_account_file(
                settings.google_sheets_credentials_file, scopes=SCOPES
            )
            self._client = gspread.authorize(creds)
        return self._client

    def _get_sheet(self):
        """Get the target worksheet (first sheet in the spreadsheet)."""
        if self._sheet is None:
            settings = get_settings()
            client = self._get_client()
            spreadsheet = client.open_by_key(settings.google_sheet_id)
            self._sheet = spreadsheet.sheet1
        return self._sheet

    def save_appointment(self, booking: AppointmentBooking) -> dict:
        """
        Append a new appointment row to Google Sheets.

        Columns: Timestamp | Name | Phone | Email | Service | Date | Time | Status | Notes
        """
        try:
            sheet = self._get_sheet()
            row = [
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                booking.caller.name,
                booking.caller.phone,
                booking.caller.email or "N/A",
                booking.service,
                booking.preferred_date,
                booking.preferred_time,
                booking.status,
                booking.notes or "",
            ]
            sheet.append_row(row, value_input_option="USER_ENTERED")
            logger.info(f"Appointment saved for {booking.caller.name}")
            return {"success": True, "message": "Appointment saved to Google Sheets"}

        except FileNotFoundError:
            logger.error("Google service account credentials file not found.")
            return {"success": False, "message": "Credentials file not found"}
        except Exception as e:
            logger.error(f"Failed to save to Google Sheets: {e}")
            return {"success": False, "message": str(e)}

    def save_caller_info(self, name: str, phone: str, email: str = None, reason: str = "General Inquiry") -> dict:
        """Save caller information even if no appointment is booked (e.g., FAQ-only callers)."""
        try:
            sheet = self._get_sheet()
            row = [
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                name,
                phone,
                email or "N/A",
                reason,
                "",  # No date
                "",  # No time
                "Inquiry Only",
                "",
            ]
            sheet.append_row(row, value_input_option="USER_ENTERED")
            logger.info(f"Caller info saved for {name}")
            return {"success": True, "message": "Caller info saved"}
        except Exception as e:
            logger.error(f"Failed to save caller info: {e}")
            return {"success": False, "message": str(e)}


# Singleton instance
sheets_service = GoogleSheetsService()
