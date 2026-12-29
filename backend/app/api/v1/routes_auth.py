"""Endpunkte für Nutzerprofil, Mobilnummer-Pflege und kostenlose Telegram-Verifizierung."""

from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from app.core.config import AppSettings, get_settings
from app.core.security import Principal, require_authenticated
from app.dependencies import get_repository
from app.domain.models import (
    TelegramVerificationInitResponse,
    UserProfileRecord,
    UserProfileUpdateRequest,
)
from app.repositories.base import DataRepository
from app.services.telegram_verify import (
    confirm_telegram_in_sandbox,
    initiate_telegram_verification,
    process_telegram_bot_update,
)

router = APIRouter(prefix="/auth", tags=["auth-profile"])


async def _load_required_profile(
    principal: Principal,
    repo: DataRepository,
) -> UserProfileRecord:
    """Lädt das persistente Profil eines authentifizierten Nutzers."""
    if not principal.uid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Nicht authentifiziert.",
        )
    profile = await repo.get_user_profile(principal.uid)
    if profile is None:
        profile = await repo.upsert_user_profile(
            UserProfileRecord(
                uid=principal.uid,
                email=principal.email,
                display_name=principal.display_name,
                role=principal.role,
                tier=principal.tier,
            )
        )
    return profile


@router.get("/me", response_model=UserProfileRecord)
async def get_my_profile(
    principal: Principal = Depends(require_authenticated),
    repo: DataRepository = Depends(get_repository),
) -> UserProfileRecord:
    """Liefert das vollständige Konto-, Verifizierungs- und Abo-Profil des eingeloggten Nutzers."""
    return await _load_required_profile(principal, repo)


@router.put("/me", response_model=UserProfileRecord)
async def update_my_profile(
    payload: UserProfileUpdateRequest,
    principal: Principal = Depends(require_authenticated),
    repo: DataRepository = Depends(get_repository),
) -> UserProfileRecord:
    """Speichert Name, bevorzugte Sprache und Mobilfunknummer (setzt bei Rufnummernwechsel Verifizierung zurück)."""
    profile = await _load_required_profile(principal, repo)
    updates = payload.model_dump(exclude_none=True)

    if "phone_number" in updates and updates["phone_number"] != profile.phone_number:
        if profile.role != "global_admin":
            updates["phone_verified"] = False
            updates["telegram_chat_id"] = None

    return await repo.upsert_user_profile(profile.model_copy(update=updates))


@router.post("/telegram/init", response_model=TelegramVerificationInitResponse)
async def start_telegram_phone_verification(
    principal: Principal = Depends(require_authenticated),
    settings: AppSettings = Depends(get_settings),
    repo: DataRepository = Depends(get_repository),
) -> TelegramVerificationInitResponse:
    """Generiert den kostenlosen Telegram-Verifizierungs-Deep-Link für die hinterlegte Mobilnummer."""
    profile = await _load_required_profile(principal, repo)
    return await initiate_telegram_verification(profile, settings, repo)


@router.post("/telegram/sandbox-confirm", response_model=UserProfileRecord)
async def confirm_telegram_phone_sandbox(
    principal: Principal = Depends(require_authenticated),
    settings: AppSettings = Depends(get_settings),
    repo: DataRepository = Depends(get_repository),
) -> UserProfileRecord:
    """Bestätigt die Mobilnummer im Sandbox-Modus (solange noch kein Live-Telegram-Bot-Token aktiv ist)."""
    profile = await _load_required_profile(principal, repo)
    return await confirm_telegram_in_sandbox(profile, settings, repo)


@router.post("/telegram/webhook")
async def telegram_bot_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: Optional[str] = Header(default=None),
    settings: AppSettings = Depends(get_settings),
    repo: DataRepository = Depends(get_repository),
) -> dict[str, object]:
    """Webhook-Empfänger für den Telegram-Bot (`/start <token>`)."""
    expected_secret = settings.telegram_webhook_secret.strip()
    if expected_secret and x_telegram_bot_api_secret_token != expected_secret:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Ungültiges Telegram-Webhook-Secret.",
        )

    payload = await request.json()
    matched = False
    if isinstance(payload, dict):
        matched = await process_telegram_bot_update(payload, settings, repo)
    return {"ok": True, "verified": matched}
