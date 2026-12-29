"""Zentrale Anwendungskonfiguration über Umgebungsvariablen."""

from functools import lru_cache
from typing import Literal
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    """Typsichere Laufzeitkonfiguration für lokale Entwicklung und Google Cloud Run."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "ZVG Portal SaaS API"
    app_version: str = "2.1.0"
    app_env: Literal["development", "test", "production"] = Field(
        default="development", alias="APP_ENV"
    )
    repository_backend: Literal["memory", "firestore"] = Field(
        default="memory", alias="REPOSITORY_BACKEND"
    )

    # Google Cloud Parameter
    gcp_project_id: str = Field(default="zvg-portal-saas", alias="GCP_PROJECT_ID")
    firestore_database: str = Field(default="(default)", alias="FIRESTORE_DATABASE")
    gcp_location: str = Field(default="europe-west3", alias="GCP_LOCATION")
    gcs_favorites_bucket: str = Field(
        default="zvg-portal-saas-favorites", alias="GCS_FAVORITES_BUCKET"
    )
    cloud_scheduler_job_name: str = Field(
        default="zvg-daily-scrape", alias="CLOUD_SCHEDULER_JOB_NAME"
    )
    default_cron_schedule: str = Field(
        default="0 6 * * *", alias="DEFAULT_CRON_SCHEDULE"
    )

    # Netzwerk & Performance
    public_app_url: str = Field(default="https://andsolar.dev", alias="PUBLIC_APP_URL")
    cors_origins_raw: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173,https://andsolar.dev,https://zvg-portal-saas.web.app,https://zvg-portal-saas.firebaseapp.com",
        alias="CORS_ORIGINS",
    )
    cache_ttl_seconds: int = Field(default=300, ge=5, le=3600, alias="CACHE_TTL_SECONDS")
    scraper_max_concurrency: int = Field(
        default=4, ge=1, le=8, alias="SCRAPER_MAX_CONCURRENCY"
    )
    zvg_base_url: str = Field(
        default="https://www.zvg-portal.de", alias="ZVG_BASE_URL"
    )

    # Authentifizierung & Rollen
    firebase_auth_enabled: bool = Field(
        default=False, alias="FIREBASE_AUTH_ENABLED"
    )
    global_admin_emails_raw: str = Field(
        default="andsolarfclub@gmail.com", alias="GLOBAL_ADMIN_EMAILS"
    )

    # Stripe Billing (Sandbox oder Live - in Produktion aus GCP Secret Manager)
    stripe_secret_key: str = Field(default="", alias="STRIPE_SECRET_KEY")
    stripe_webhook_secret: str = Field(default="", alias="STRIPE_WEBHOOK_SECRET")
    stripe_price_id_pro: str = Field(default="", alias="STRIPE_PRICE_ID_PRO")
    stripe_price_id_investor_plus: str = Field(
        default="", alias="STRIPE_PRICE_ID_INVESTOR_PLUS"
    )

    # Benachrichtigungen & Telegram-Verifizierung
    resend_api_key: str = Field(default="", alias="RESEND_API_KEY")
    sender_email: str = Field(default="noreply@andsolar.dev", alias="SENDER_EMAIL")
    telegram_bot_token: str = Field(default="", alias="TELEGRAM_BOT_TOKEN")
    telegram_bot_username: str = Field(default="zvg_portal_bot", alias="TELEGRAM_BOT_USERNAME")
    telegram_webhook_secret: str = Field(default="", alias="TELEGRAM_WEBHOOK_SECRET")
    gemini_model: str = Field(default="gemini-2.5-flash", alias="GEMINI_MODEL")

    @property
    def cors_origins(self) -> list[str]:
        """Liefert eine bereinigte Liste zulässiger CORS-Origins ohne unsicheren Wildcard-Mix."""
        origins = [item.strip().rstrip("/") for item in self.cors_origins_raw.split(",") if item.strip()]
        return [o for o in origins if o != "*"]

    @property
    def global_admin_emails(self) -> set[str]:
        """Liefert die konfigurierten Global-Admin-E-Mail-Adressen in Kleinschreibung."""
        return {
            item.strip().lower()
            for item in self.global_admin_emails_raw.split(",")
            if item.strip()
        }

    @property
    def is_stripe_configured(self) -> bool:
        """Prüft, ob echte Stripe-API-Schlüssel und Preis-IDs hinterlegt sind."""
        return bool(self.stripe_secret_key.strip() and self.stripe_price_id_pro.strip())


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
    """Gibt die gecachte Konfigurationsinstanz zurück."""
    return AppSettings()
