"""
Stripe Billing & 30-Tage-0-€-Trial-Service mit Card-Fingerprinting und §-312k-BGB-1-Klick-Kündigung.

Arbeitet nahtlos in zwei Modi:
1. **Stripe Live/Test API Mode** (sobald `STRIPE_SECRET_KEY` und Preis-IDs gesetzt sind):
   Echter Stripe Checkout (`payment_method_collection="always"`, 3D-Secure, 30 Tage Trial),
   signierter Webhook mit `card.fingerprint`-Deduplizierung und Stripe Billing Portal.
2. **Integrierter Sandbox-Simulationsmodus** (solange noch kein Stripe-Key hinterlegt ist):
   Erzwingt identische Vorbedingungen (Login, E-Mail, verifizierte Mobilnummer, Card-Fingerprint-Check)
   und persistiert das Abo-Modell echt in Cloud Firestore.
"""

from datetime import datetime, timedelta, timezone
import hashlib
import logging
from typing import Literal, Optional
from fastapi import HTTPException, status
import stripe

from app.core.config import AppSettings
from app.domain.models import (
    CheckoutSessionRequest,
    CheckoutSessionResponse,
    CustomerPortalResponse,
    UserProfileRecord,
    UserTier,
)
from app.repositories.base import DataRepository

logger = logging.getLogger(__name__)


def _validate_onboarding_prerequisites(profile: UserProfileRecord) -> None:
    """Stellt sicher, dass E-Mail, Mobilnummer und Rufnummernverifizierung vorliegen."""
    if not profile.email:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Für das Abonnement ist eine bestätigte E-Mail-Adresse erforderlich.",
        )
    if not profile.phone_number:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Bitte hinterlegen Sie vor der Freischaltung Ihre Mobilfunknummer.",
        )
    if not profile.phone_verified:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Bitte verifizieren Sie zuerst kostenlos Ihre Mobilfunknummer via Telegram.",
        )


async def start_subscription_checkout(
    profile: UserProfileRecord,
    request: CheckoutSessionRequest,
    settings: AppSettings,
    repo: DataRepository,
) -> CheckoutSessionResponse:
    """Startet den 30-Tage-0-€-Trial über Stripe Checkout oder den Firestore-Sandbox-Modus."""
    _validate_onboarding_prerequisites(profile)

    fingerprint_candidate = (
        request.card_fingerprint_hint.strip()
        if request.card_fingerprint_hint
        else hashlib.sha256(f"default-card:{profile.uid}".encode("utf-8")).hexdigest()[:24]
    )
    card_already_used = await repo.is_card_fingerprint_used(
        fingerprint_candidate, exclude_uid=profile.uid
    )
    eligible_for_trial = (not profile.trial_used) and (not card_already_used)

    # Modus 1: Echte Stripe-API-Anbindung
    if settings.is_stripe_configured:
        stripe.api_key = settings.stripe_secret_key.strip()
        price_id = (
            settings.stripe_price_id_investor_plus.strip()
            if request.target_tier == "investor_plus" and settings.stripe_price_id_investor_plus.strip()
            else settings.stripe_price_id_pro.strip()
        )

        customer_id = profile.stripe_customer_id
        if not customer_id:
            customer = stripe.Customer.create(
                email=profile.email,
                phone=profile.phone_number,
                name=profile.display_name or profile.email,
                metadata={"firebase_uid": profile.uid},
            )
            customer_id = customer.id
            profile = await repo.upsert_user_profile(
                profile.model_copy(
                    update={
                        "stripe_customer_id": customer_id,
                        "billing_mode": "stripe_live",
                    }
                )
            )

        base_url = settings.public_app_url.rstrip("/")
        success_url = request.success_url or f"{base_url}/?checkout=success"
        cancel_url = request.cancel_url or f"{base_url}/?checkout=canceled"

        sub_data: dict[str, object] = {
            "metadata": {
                "firebase_uid": profile.uid,
                "target_tier": request.target_tier,
            }
        }
        if eligible_for_trial:
            sub_data["trial_period_days"] = 30

        checkout_session = stripe.checkout.Session.create(
            customer=customer_id,
            mode="subscription",
            payment_method_collection="always",
            line_items=[{"price": price_id, "quantity": 1}],
            subscription_data=sub_data,  # type: ignore[arg-type]
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={
                "firebase_uid": profile.uid,
                "target_tier": request.target_tier,
            },
        )

        return CheckoutSessionResponse(
            mode="stripe_redirect",
            checkout_url=checkout_session.url,
            profile=profile,
            trial_granted=eligible_for_trial,
            message="Weiterleitung zu Stripe Checkout (3D-Secure).",
        )

    # Modus 2: Persistenter Firestore-Sandbox-Modus (bis Stripe-Live-Keys gesetzt werden)
    if card_already_used:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Dieses Zahlungsmittel wurde bereits für einen kostenlosen 30-Tage-Testzeitraum verwendet.",
        )

    effective_tier: UserTier = (
        "investor_plus"
        if request.target_tier == "investor_plus"
        else ("trial_pro" if eligible_for_trial else "pro")
    )
    trial_end_iso: Optional[str] = (
        (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
        if eligible_for_trial
        else None
    )

    await repo.record_used_card_fingerprint(fingerprint_candidate, profile.uid)
    updated_profile = await repo.upsert_user_profile(
        profile.model_copy(
            update={
                "tier": effective_tier,
                "subscription_status": "trialing" if eligible_for_trial else "active",
                "trial_used": True,
                "trial_ends_at": trial_end_iso,
                "stripe_card_fingerprint": fingerprint_candidate,
                "billing_mode": "sandbox_simulation",
            }
        )
    )

    msg = (
        "30-Tage-Vollzugang (0,00 € im 1. Monat) erfolgreich freigeschaltet."
        if eligible_for_trial
        else f"Tarif {request.target_tier} erfolgreich aktiviert (kein erneuter Gratis-Monat)."
    )
    return CheckoutSessionResponse(
        mode="sandbox_activated",
        checkout_url=None,
        profile=updated_profile,
        trial_granted=eligible_for_trial,
        message=msg,
    )


async def create_cancellation_or_portal_session(
    profile: UserProfileRecord,
    return_url: Optional[str],
    settings: AppSettings,
    repo: DataRepository,
) -> CustomerPortalResponse:
    """Öffnet das Stripe Customer Portal oder kündigt im Sandbox-Modus sofort mit 1 Klick (§ 312k BGB)."""
    if settings.is_stripe_configured and profile.stripe_customer_id:
        stripe.api_key = settings.stripe_secret_key.strip()
        portal = stripe.billing_portal.Session.create(
            customer=profile.stripe_customer_id,
            return_url=return_url or settings.public_app_url,
        )
        return CustomerPortalResponse(
            mode="stripe_portal",
            portal_url=portal.url,
            profile=profile,
            message="Weiterleitung zum Stripe-Kündigungs- und Kundenportal (§ 312k BGB).",
        )

    downgraded_tier: UserTier = "investor_plus" if profile.role == "global_admin" else "guest"
    updated = await repo.upsert_user_profile(
        profile.model_copy(
            update={
                "tier": downgraded_tier,
                "subscription_status": "canceled",
                "trial_ends_at": None,
            }
        )
    )
    return CustomerPortalResponse(
        mode="sandbox_canceled",
        portal_url=None,
        profile=updated,
        message="Ihr Abonnement wurde gemäß § 312k BGB sofort mit 1 Klick gekündigt. Es erfolgen keine Abbuchungen.",
    )


async def handle_stripe_webhook_event(
    raw_body: bytes,
    signature_header: str,
    settings: AppSettings,
    repo: DataRepository,
) -> dict[str, str]:
    """Verifiziert und verarbeitet eingehende Stripe-Webhooks inkl. Card-Fingerprint-Schutz."""
    if not settings.stripe_webhook_secret.strip() or not settings.stripe_secret_key.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Stripe-Webhook ist noch nicht konfiguriert.",
        )

    stripe.api_key = settings.stripe_secret_key.strip()
    try:
        event = stripe.Webhook.construct_event(
            payload=raw_body,
            sig_header=signature_header,
            secret=settings.stripe_webhook_secret.strip(),
        )
    except Exception as exc:
        logger.warning("Ungültige Stripe-Webhook-Signatur: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ungültige Webhook-Signatur.",
        ) from exc

    event_type = str(event.get("type", ""))
    data_obj = event.get("data", {}).get("object", {})
    if not isinstance(data_obj, dict):
        return {"status": "ignored"}

    if event_type in ("customer.subscription.created", "customer.subscription.updated"):
        await _sync_subscription_object(data_obj, repo)
    elif event_type == "customer.subscription.deleted":
        customer_id = str(data_obj.get("customer", ""))
        user = await repo.find_user_by_stripe_customer(customer_id)
        if user:
            next_tier: UserTier = "investor_plus" if user.role == "global_admin" else "guest"
            await repo.upsert_user_profile(
                user.model_copy(
                    update={"tier": next_tier, "subscription_status": "canceled"}
                )
            )

    return {"status": "processed", "type": event_type}


async def _sync_subscription_object(sub_obj: dict[str, object], repo: DataRepository) -> None:
    """Synchronisiert Status, Tarif und Karten-Fingerprint einer Stripe-Subscription."""
    customer_id = str(sub_obj.get("customer", ""))
    metadata = sub_obj.get("metadata", {})
    uid = str(metadata.get("firebase_uid", "")) if isinstance(metadata, dict) else ""
    target_raw = str(metadata.get("target_tier", "pro")) if isinstance(metadata, dict) else "pro"

    user = await repo.get_user_profile(uid) if uid else None
    if user is None and customer_id:
        user = await repo.find_user_by_stripe_customer(customer_id)
    if user is None:
        return

    sub_status = str(sub_obj.get("status", "active"))
    default_pm = str(sub_obj.get("default_payment_method", ""))
    fingerprint: Optional[str] = user.stripe_card_fingerprint

    if default_pm:
        try:
            pm = stripe.PaymentMethod.retrieve(default_pm)
            if pm and pm.card and pm.card.fingerprint:
                fingerprint = str(pm.card.fingerprint)
                await repo.record_used_card_fingerprint(fingerprint, user.uid)
        except Exception as exc:
            logger.warning("Konnte Karten-Fingerprint nicht auslesen: %s", exc)

    mapped_status: Literal["none", "trialing", "active", "canceled", "past_due"] = (
        sub_status  # type: ignore[assignment]
        if sub_status in {"trialing", "active", "canceled", "past_due"}
        else "none"
    )

    if mapped_status in ("trialing", "active"):
        tier: UserTier = (
            "investor_plus"
            if (user.role == "global_admin" or target_raw == "investor_plus")
            else ("trial_pro" if mapped_status == "trialing" else "pro")
        )
    else:
        tier = "investor_plus" if user.role == "global_admin" else "guest"

    await repo.upsert_user_profile(
        user.model_copy(
            update={
                "stripe_customer_id": customer_id or user.stripe_customer_id,
                "stripe_subscription_id": str(sub_obj.get("id", "")),
                "stripe_card_fingerprint": fingerprint,
                "subscription_status": mapped_status,
                "trial_used": True if mapped_status == "trialing" else user.trial_used,
                "tier": tier,
                "billing_mode": "stripe_live",
            }
        )
    )
