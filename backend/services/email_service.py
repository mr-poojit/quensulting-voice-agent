"""Email confirmation service — sends booking confirmation via SMTP."""

import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from backend.config import get_settings
from backend.models import AppointmentBooking

logger = logging.getLogger(__name__)


class EmailService:
    """Sends confirmation emails after successful appointment bookings."""

    def _build_confirmation_html(self, booking: AppointmentBooking) -> str:
        """Build an HTML email body for the appointment confirmation."""
        settings = get_settings()
        return f"""
        <html>
        <body style="font-family: 'Segoe UI', Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; color: #333;">
            <div style="background: linear-gradient(135deg, #0066cc, #0099ff); padding: 30px; border-radius: 12px 12px 0 0; text-align: center;">
                <h1 style="color: white; margin: 0; font-size: 24px;">🦷 Appointment Confirmed</h1>
                <p style="color: #e0e0e0; margin-top: 8px;">{settings.clinic_name}</p>
            </div>

            <div style="background: #f9f9f9; padding: 30px; border: 1px solid #e0e0e0; border-top: none;">
                <p>Dear <strong>{booking.caller.name}</strong>,</p>
                <p>Your appointment has been successfully booked. Here are the details:</p>

                <table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
                    <tr style="border-bottom: 1px solid #e0e0e0;">
                        <td style="padding: 10px; font-weight: bold; color: #555;">Service</td>
                        <td style="padding: 10px;">{booking.service}</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e0e0e0;">
                        <td style="padding: 10px; font-weight: bold; color: #555;">Date</td>
                        <td style="padding: 10px;">{booking.preferred_date}</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e0e0e0;">
                        <td style="padding: 10px; font-weight: bold; color: #555;">Time</td>
                        <td style="padding: 10px;">{booking.preferred_time}</td>
                    </tr>
                    <tr>
                        <td style="padding: 10px; font-weight: bold; color: #555;">Location</td>
                        <td style="padding: 10px;">{settings.clinic_address}</td>
                    </tr>
                </table>

                <div style="background: #fff3cd; border: 1px solid #ffc107; border-radius: 8px; padding: 15px; margin: 20px 0;">
                    <strong>📋 Important:</strong>
                    <ul style="margin: 8px 0; padding-left: 20px;">
                        <li>Please arrive 10 minutes before your appointment</li>
                        <li>Bring any previous dental records if available</li>
                        <li>To reschedule or cancel, call us at {settings.clinic_phone}</li>
                    </ul>
                </div>

                <p style="color: #777; font-size: 13px; margin-top: 30px;">
                    This is an automated confirmation from {settings.clinic_name}.<br>
                    📍 {settings.clinic_address}<br>
                    📞 {settings.clinic_phone}
                </p>
            </div>

            <div style="background: #333; color: #aaa; padding: 15px; border-radius: 0 0 12px 12px; text-align: center; font-size: 12px;">
                © 2026 {settings.clinic_name}. All rights reserved.
            </div>
        </body>
        </html>
        """

    def send_confirmation(self, booking: AppointmentBooking) -> dict:
        """Send an appointment confirmation email to the caller."""
        settings = get_settings()

        email = booking.caller.email
        if not email or email.strip().upper() in ("N/A", "NA", "NONE", "NULL") or "@" not in email:
            logger.warning(f"No valid email provided for {booking.caller.name} ('{email}'), skipping email.")
            return {"success": False, "message": f"Invalid or missing email address: {email}"}

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = f"Appointment Confirmed — {settings.clinic_name}"
            msg["From"] = f"{settings.clinic_name} <{settings.smtp_email}>"
            msg["To"] = email

            # 1. Build and attach the plain-text fallback (crucial for spam filters)
            text_body = (
                f"Appointment Confirmed\n\n"
                f"Dear {booking.caller.name},\n\n"
                f"Your appointment at {settings.clinic_name} has been successfully booked.\n\n"
                f"Appointment Details:\n"
                f"----------------------------------------\n"
                f"Service: {booking.service}\n"
                f"Date: {booking.preferred_date}\n"
                f"Time: {booking.preferred_time}\n"
                f"Location: {settings.clinic_address}\n"
                f"----------------------------------------\n\n"
                f"Important Guidelines:\n"
                f"- Please arrive 10 minutes prior to your scheduled time.\n"
                f"- Please bring any previous dental reports/X-rays if available.\n"
                f"- If you need to reschedule or cancel, contact us at {settings.clinic_phone}.\n\n"
                f"Thank you for choosing us,\n"
                f"{settings.clinic_name}\n"
                f"Phone: {settings.clinic_phone}\n"
                f"Address: {settings.clinic_address}\n"
            )
            msg.attach(MIMEText(text_body, "plain"))

            # 2. Build and attach the HTML version
            html_body = self._build_confirmation_html(booking)
            msg.attach(MIMEText(html_body, "html"))

            with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
                server.starttls()
                server.login(settings.smtp_email, settings.smtp_password)
                server.send_message(msg)

            logger.info(f"Confirmation email sent to {email}")
            return {"success": True, "message": f"Email sent to {email}"}

        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return {"success": False, "message": str(e)}


# Singleton instance
email_service = EmailService()
