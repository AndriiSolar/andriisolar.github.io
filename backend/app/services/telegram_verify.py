"""Kostenlose Mobilnummer- & Alert-Verknüpfung über Telegram-Bot (`/start <token>`)."""

import logging
import secrets
from typing import Optional
from fastapi import HTTPException, status
import httpx

from app.core.config import AppSettings
from app.domain.models import TelegramVerificationInitResponse, UserProfileRecord
from app.repositories.base import DataRepository

logger = logging.getLogger(__name__)


async def initiate_telegram_verification(
    profile: UserProfileRecord,
    settings: AppSettings,
    repo: DataRepository,
) -> TelegramVerificationInitResponse:
    """Erzeugt ein Einmal-Verifizierungs-Token und speichert es am Nutzerprofil."""
    if not profile.phone_number:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Bitte hinterlegen Sie zuerst Ihre Mobilfunknummer im Profil.",
        )

    token = secrets.token_urlsafe(16)
    await repo.upsert_user_profile(
        profile.model_copy(update={"telegram_verify_token": token})
    )

    bot_user = settings.telegram_bot_username.lstrip("@").strip() or "zvg_portal_bot"
    deep_link = f"https://t.me/{bot_user}?start={token}"
    sandbox_available = not bool(settings.telegram_bot_token.strip())

    return TelegramVerificationInitResponse(
        token=token,
        bot_username=bot_user,
        deep_link_url=deep_link,
        sandbox_available=sandbox_available,
    )


async def process_telegram_bot_update(
    update_payload: dict[str, object],
    settings: AppSettings,
    repo: DataRepository,
) -> bool:
    """
    Verarbeitet eingehende Telegram-Webhook-Updates (`/start <token>`).
    Setzt `phone_verified = True`, speichert `telegram_chat_id` und sendet eine Bestätigung.
    """
    message = update_payload.get("message")
    if not isinstance(message, dict):
        return False

    text = str(message.get("text", "")).strip()
    chat = message.get("chat")
    if not text.startswith("/start ") or not isinstance(chat, dict):
        return False

    token = text.split(" ", 1)[1].strip()
    chat_id = str(chat.get("id", "")).strip()
    if not token or not chat_id:
        return False

    profile = await repo.find_user_by_telegram_token(token)
    if profile is None:
        return False

    await repo.upsert_user_profile(
        profile.model_copy(
            update={
                "phone_verified": True,
                "telegram_chat_id": chat_id,
                "telegram_verify_token": None,
            }
        )
    )

    if settings.telegram_bot_token.strip():
        await _send_telegram_confirmation(settings.telegram_bot_token.strip(), chat_id)

    return True


async def _send_telegram_confirmation(bot_token: str, chat_id: str) -> None:
    """Sendet eine kurze Bestätigungsnachricht über die Telegram Bot API."""
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(
                url,
                json={
                    "chat_id": chat_id,
                    "text": "✅ ZVG Portal (andsolar.dev): Ihre Mobilnummer & Ihr Alert-Kanal sind erfolgreich verifiziert!",
                },
            )
    except Exception as exc:
        logger.warning("Telegram-Bestätigung konnte nicht gesendet werden: %s", exc)


async def confirm_telegram_in_sandbox(
    profile: UserProfileRecord,
    settings: AppSettings,
    repo: DataRepository,
    simulated_chat_id: Optional[str] = None,
) -> UserProfileRecord:
    """Erlaubt die Verifikationsbestätigung im Sandbox-Modus, solange noch kein Live-Bot-Token gesetzt ist."""
    if settings.telegram_bot_token.strip():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Live-Telegram-Bot ist aktiv. Bitte nutzen Sie den offiziellen Telegram-Link.",
        )
    if not profile.phone_number:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Bitte speichern Sie zuerst Ihre Mobilfunknummer.",
        )

    return await repo.upsert_user_profile(
        profile.model_copy(
            update={
                "phone_verified": True,
                "telegram_chat_id": simulated_chat_id or f"sandbox-{profile.uid[:8]}",
                "telegram_verify_token": None,
            }
        )
    )
