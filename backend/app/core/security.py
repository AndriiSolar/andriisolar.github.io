"""Authentifizierungs-, Rollen- und Monetarisierungs-Tier-Prüfung (RBAC) mit Firestore-Profil-Sync."""

import logging
from typing import Optional
from fastapi import Depends, Header, HTTPException, status
from pydantic import BaseModel

from app.core.config import AppSettings, get_settings
from app.dependencies import get_repository
from app.domain.models import UserProfileRecord, UserRole, UserTier
from app.repositories.base import DataRepository

logger = logging.getLogger(__name__)

SUBSCRIBER_TIERS: set[UserTier] = {"trial_pro", "pro", "investor_plus"}


class Principal(BaseModel):
    """Repräsentiert den aktuell anfragenden Nutzer inklusive Rolle und Abo-Stufe."""

    uid: Optional[str] = None
    email: Optional[str] = None
    display_name: Optional[str] = None
    role: UserRole = "user"
    tier: UserTier = "guest"
    authenticated: bool = False
    phone_verified: bool = False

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


def _decode_firebase_id_token(token: str, settings: AppSettings) -> dict[str, object]:
    """Verifiziert ein Firebase-JWT kryptographisch über `firebase_admin`."""
    try:
        import firebase_admin
        from firebase_admin import auth as firebase_auth

        if not firebase_admin._apps:
            firebase_admin.initialize_app(options={"projectId": settings.gcp_project_id})

        decoded = firebase_auth.verify_id_token(token, check_revoked=False)
        return dict(decoded)
    except Exception as exc:
        logger.warning("Firebase-Token-Verifikation fehlgeschlagen: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Ungültiges oder abgelaufenes Authentifizierungstoken.",
        ) from exc


async def sync_or_create_profile_for_claims(
    uid: str,
    email: Optional[str],
    display_name: Optional[str],
    claim_role: Optional[str],
    claim_tier: Optional[str],
    settings: AppSettings,
    repo: DataRepository,
) -> UserProfileRecord:
    """Lädt oder initialisiert das Nutzerprofil und wendet die Global-Admin-Whitelist an."""
    norm_email = email.strip().lower() if email else None
    is_whitelisted_admin = bool(norm_email and norm_email in settings.global_admin_emails)

    existing = await repo.get_user_profile(uid)
    if existing is None:
        role: UserRole = (
            "global_admin"
            if (is_whitelisted_admin or claim_role == "global_admin")
            else "user"
        )
        tier: UserTier = "investor_plus" if role == "global_admin" else "guest"
        if claim_tier in {"trial_pro", "pro", "investor_plus"} and role != "global_admin":
            tier = claim_tier  # type: ignore[assignment]

        created = UserProfileRecord(
            uid=uid,
            email=norm_email,
            display_name=display_name,
            role=role,
            tier=tier,
            phone_verified=role == "global_admin",
        )
        return await repo.upsert_user_profile(created)

    # Falls E-Mail nachträglich auf Global-Admin-Whitelist gesetzt wurde, Profil hochstufen
    updates: dict[str, object] = {}
    if norm_email and existing.email != norm_email:
        updates["email"] = norm_email
    if display_name and not existing.display_name:
        updates["display_name"] = display_name
    if is_whitelisted_admin and existing.role != "global_admin":
        updates["role"] = "global_admin"
        updates["tier"] = "investor_plus"
        updates["phone_verified"] = True

    if updates:
        return await repo.upsert_user_profile(existing.model_copy(update=updates))
    return existing


async def get_current_principal(
    authorization: Optional[str] = Header(default=None),
    x_demo_tier: Optional[str] = Header(default=None),
    x_demo_role: Optional[str] = Header(default=None),
    x_demo_uid: Optional[str] = Header(default=None),
    x_demo_email: Optional[str] = Header(default=None),
    settings: AppSettings = Depends(get_settings),
    repo: DataRepository = Depends(get_repository),
) -> Principal:
    """
    Ermittelt den aktuellen Nutzerkontext inkl. Firestore-Profil.

    - In Produktion wird ausschließlich ein verifiziertes Firebase Bearer-Token akzeptiert.
    - `andsolarfclub@gmail.com` erhält automatisch `global_admin` und `investor_plus`.
    """
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
        if settings.firebase_auth_enabled or settings.app_env == "production":
            decoded = _decode_firebase_id_token(token, settings)
            uid = str(decoded.get("uid", ""))
            email = str(decoded.get("email", "")).lower() or None
            name = str(decoded.get("name", "")) or None
            claim_role = str(decoded.get("role", "")) or None
            claim_tier = str(decoded.get("tier", "")) or None

            profile = await sync_or_create_profile_for_claims(
                uid=uid,
                email=email,
                display_name=name,
                claim_role=claim_role,
                claim_tier=claim_tier,
                settings=settings,
                repo=repo,
            )
            return Principal(
                uid=profile.uid,
                email=profile.email,
                display_name=profile.display_name,
                role=profile.role,
                tier="investor_plus" if profile.role == "global_admin" else profile.tier,
                authenticated=True,
                phone_verified=profile.phone_verified,
            )

    # Lokaler Entwicklungs- und Test-Modus für deterministische API-Tests ohne Live-Firebase-JWT
    if settings.app_env in ("development", "test") and not settings.firebase_auth_enabled:
        if x_demo_tier or x_demo_role or x_demo_uid or x_demo_email:
            uid = x_demo_uid or ("demo-admin" if x_demo_role == "global_admin" else "demo-subscriber")
            email = (x_demo_email or "demo@andsolar.dev").strip().lower()
            profile = await repo.get_user_profile(uid)
            if profile is None:
                allowed_tiers: set[str] = {"guest", "trial_pro", "pro", "investor_plus"}
                init_tier: UserTier = (
                    x_demo_tier  # type: ignore[assignment]
                    if x_demo_tier in allowed_tiers
                    else "guest"
                )
                init_role: UserRole = (
                    "global_admin"
                    if (x_demo_role == "global_admin" or email in settings.global_admin_emails)
                    else "user"
                )
                if init_role == "global_admin":
                    init_tier = "investor_plus"
                profile = await repo.upsert_user_profile(
                    UserProfileRecord(
                        uid=uid,
                        email=email,
                        role=init_role,
                        tier=init_tier,
                        phone_verified=init_tier != "guest" or init_role == "global_admin",
                    )
                )
            elif x_demo_tier in {"guest", "trial_pro", "pro", "investor_plus"}:
                profile = await repo.upsert_user_profile(
                    profile.model_copy(update={"tier": x_demo_tier})
                )

            return Principal(
                uid=profile.uid,
                email=profile.email,
                display_name=profile.display_name,
                role=profile.role,
                tier="investor_plus" if profile.role == "global_admin" else profile.tier,
                authenticated=True,
                phone_verified=profile.phone_verified,
            )

    return Principal(tier="guest", role="user", authenticated=False)


async def require_authenticated(
    principal: Principal = Depends(get_current_principal),
) -> Principal:
    """Erzwingt einen angemeldeten Benutzeraccount (Firebase Login)."""
    if not principal.authenticated or not principal.uid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bitte melden Sie sich zuerst mit E-Mail oder Google an.",
        )
    return principal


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
    """Erzwingt globale Administrationsrechte."""
    if not principal.is_global_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Zugriff verweigert. Nur für Global-Administratoren zulässig.",
        )
    return principal
