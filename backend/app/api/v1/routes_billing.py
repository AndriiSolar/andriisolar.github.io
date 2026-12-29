"""Endpunkte für Stripe-Billing, 30-Tage-0-€-Trial-Checkout, Webhook und §-312k-BGB-Kündigungsportal."""

from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from app.api.v1.routes_auth import _load_required_profile
from app.core.config import AppSettings, get_settings
from app.core.security import Principal, require_authenticated
from app.dependencies import get_repository
from app.domain.models import (
    CheckoutSessionRequest,
    CheckoutSessionResponse,
    CustomerPortalResponse,
)
from app.repositories.base import DataRepository
from app.services.stripe_billing import (
    create_cancellation_or_portal_session,
    handle_stripe_webhook_event,
    start_subscription_checkout,
)

router = APIRouter(prefix="/billing", tags=["billing"])


@router.post("/checkout", response_model=CheckoutSessionResponse)
async def create_checkout(
    payload: CheckoutSessionRequest,
    principal: Principal = Depends(require_authenticated),
    settings: AppSettings = Depends(get_settings),
    repo: DataRepository = Depends(get_repository),
) -> CheckoutSessionResponse:
    """Startet den 30-Tage-0-€-Trial (Stripe Checkout mit 3D-Secure oder Sandbox-Freischaltung)."""
    profile = await _load_required_profile(principal, repo)
    return await start_subscription_checkout(profile, payload, settings, repo)


@router.post("/portal", response_model=CustomerPortalResponse)
async def open_portal_or_cancel(
    return_url: Optional[str] = None,
    principal: Principal = Depends(require_authenticated),
    settings: AppSettings = Depends(get_settings),
    repo: DataRepository = Depends(get_repository),
) -> CustomerPortalResponse:
    """Öffnet das Stripe-Kundenportal bzw. führt die sofortige §-312k-BGB-1-Klick-Kündigung aus."""
    profile = await _load_required_profile(principal, repo)
    return await create_cancellation_or_portal_session(profile, return_url, settings, repo)


@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    stripe_signature: Optional[str] = Header(default=None, alias="Stripe-Signature"),
    settings: AppSettings = Depends(get_settings),
    repo: DataRepository = Depends(get_repository),
) -> dict[str, str]:
    """Kryptographisch signierter Stripe-Webhook für Abo-Lebenszyklus & Card-Fingerprinting."""
    if not stripe_signature:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Stripe-Signature Header fehlt.",
        )
    raw_body = await request.body()
    return await handle_stripe_webhook_event(raw_body, stripe_signature, settings, repo)
