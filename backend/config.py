"""Configuration module — loads environment variables via pydantic-settings."""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # RetellAI
    retell_api_key: str = ""

    # Google Sheets
    google_sheets_credentials_file: str = "credentials/service_account.json"
    google_sheet_id: str = ""

    # SMTP
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_email: str = ""
    smtp_password: str = ""

    # Server
    host: str = "0.0.0.0"
    port: int = 8000

    # Clinic Info
    clinic_name: str = "QuensultingAI Dental Clinic"
    clinic_address: str = "MG Road, Pune, Maharashtra 411001"
    clinic_phone: str = "+91-20-12345678"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache()
def get_settings() -> Settings:
    return Settings()
