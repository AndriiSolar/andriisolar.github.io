"""Authentifizierungs-, Rollen- und Monetarisierungs-Tier-Prüfung (RBAC)."""

import logging
from typing import Literal, Optional
from fastapi import Depends, Header, HTTPException, status
from pydantic import BaseModel

from app.core.config import AppSettings, get_settings

logger = logging.getLogger(__name__)

UserTier = Literal["guest", "trial_pro", "pro", "investor_plus"]
UserRole = Literal["user", "global_admin"]

SUBSCRIBER_TIERS: set[UserTier] = {"trial_pro", "pro", "investor_plus"}


class Principal(BaseModel):
    """Repräsentiert den aktuell anfragenden Nutzer inklusive Rolle und Abo-Stufe."""

    uid: Optional[str] = None
    email: Optional[str] = None
    role: UserRole = "user"
    tier: UserTier = "guest"
    authenticated: bool = False

    @property
    def has_subscriber_access(self) -> bool:
        """Prüft, ob Vollzugriff auf unzensierte Termine, PDFs und Favoriten besteht."""
        return self.role == "global_admin" or self.tier in SUBSCRIBER_TIERS

    @property
    def has_investor_plus_access(self) -> bool:
        """Prüft, ob Zugriff auf Investor+-Features (Gemini-KI-Analyse, Preishistorie) besteht."""
        return self.role == "global_admin" or self.tier == "investor_plus"

    @property
    def is_global_admin(self) -> bool:
        """Prüft, ob der Nutzer globale Administrationsrechte besitzt."""
        return self.role == "global_admin"


def _verify_firebase_bearer_token(token: str, settings: AppSettings) -> Principal:
    """Verifiziert ein Firebase-ID-Token und liest Custom Claims (tier, role) aus."""
    try:
        import firebase_admin
        from firebase_admin import auth as firebase_auth

        if not firebase_admin._apps:
            firebase_admin.initialize_app(options={"projectId": settings.gcp_project_id})

        decoded = firebase_auth.verify_id_token(token, check_revoked=False)
        uid = str(decoded.get("uid", ""))
        email = str(decoded.get("email", "")).lower() or None

        raw_role = str(decoded.get("role", "user"))
        role: UserRole = "global_admin" if (
            raw_role == "global_admin" or (email and email in settings.global_admin_emails)
        ) else "user"

        raw_tier = str(decoded.get("tier", "guest"))
        tier: UserTier = (
            raw_tier  # type: ignore[assignment]
            if raw_tier in {"guest", "trial_pro", "pro", "investor_plus"}
            else "guest"
        )
        if role == "global_admin":
            tier = "investor_plus"

        return Principal(
            uid=uid,
            email=email,
            role=role,
            tier=tier,
            authenticated=True,
        )
    except Exception as exc:
        logger.warning("Firebase-Token-Verifikation fehlgeschlagen: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Ungültiges oder abgelaufenes Authentifizierungstoken.",
        ) from exc


async def get_current_principal(
    authorization: Optional[str] = Header(default=None),
    x_demo_tier: Optional[str] = Header(default=None),
    x_demo_role: Optional[str] = Header(default=None),
    x_demo_uid: Optional[str] = Header(default=None),
    settings: AppSettings = Depends(get_settings),
) -> Principal:
    """
    Ermittelt den aktuellen Nutzerkontext.

    - In Produktion wird ausschließlich ein verifiziertes Firebase Bearer-Token akzeptiert.
    - Ohne Token wird der Anfragende sicher als unregistrierter Gast (`guest`) eingestuft.
    - Nur in `development` / `test` (bei deaktiviertem Firebase-Zwang) erlauben `X-Demo-*`-Header
      das gezielte Testen der 3 Abo-Tiers und der Admin-Oberfläche.
    """
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
        if settings.firebase_auth_enabled or settings.app_env == "production":
            return _verify_firebase_bearer_token(token, settings)

    # Lokaler Entwicklungs- und Test-Modus für Vorschau-Simulation der Tiers
    if settings.app_env in ("development", "test") and not settings.firebase_auth_enabled:
        if x_demo_tier or x_demo_role:
            allowed_tiers: set[str] = {"guest", "trial_pro", "pro", "investor_plus"}
            tier_val: UserTier = (
                x_demo_tier  # type: ignore[assignment]
                if x_demo_tier in allowed_tiers
                else "guest"
            )
            role_val: UserRole = "global_admin" if x_demo_role == "global_admin" else "user"
            is_auth = tier_val != "guest" or role_val == "global_admin"
            return Principal(
                uid=x_demo_uid or ("demo-admin" if role_val == "global_admin" else "demo-subscriber"),
                email="demo@zvg-portal-saas.local" if is_auth else None,
                role=role_val,
                tier="investor_plus" if role_val == "global_admin" else tier_val,
                authenticated=is_auth,
            )

    return Principal(tier="guest", role="user", authenticated=False)


async def require_subscriber(
    principal: Principal = Depends(get_current_principal),
) -> Principal:
    """Erzwingt mindestens ein aktives Trial-, Pro- oder Investor+-Abonnement."""
    if not principal.has_subscriber_access:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Für vollständige Termindetails, PDF-Dokumente und Favoriten ist ein aktives Abonnement (1. Monat 0 € Trial) erforderlich.",
        )
    return principal


async def require_investor_plus(
    principal: Principal = Depends(get_current_principal),
) -> Principal:
    """Erzwingt das Investor+-Upgrade oder Global-Admin-Rechte."""
    if not principal.has_investor_plus_access:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Diese Funktion (KI-Gutachtenanalyse & Preishistorie) erfordert den Tarif Investor+.",
        )
    return principal


async def require_global_admin(
    principal: Principal = Depends(get_current_principal),
) -> Principal:
    """Erzwingt globale Administrationsrechte (Schutz vor unbefugtem Scraping, Regel- oder Löschzugriff)."""
    if not principal.is_global_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Zugriff verweigert. Nur für Global-Administratoren zulässig.",
        )
    return principal
