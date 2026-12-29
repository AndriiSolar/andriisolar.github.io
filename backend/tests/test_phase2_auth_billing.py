"""Automatisierte Phase-2-Tests: Global Admin Whitelist, Telegram-Verifizierung, Stripe-Trial & § 312k BGB."""

import os
import pytest
from fastapi.testclient import TestClient

os.environ["APP_ENV"] = "test"
os.environ["REPOSITORY_BACKEND"] = "memory"
os.environ["FIREBASE_AUTH_ENABLED"] = "false"
os.environ["GLOBAL_ADMIN_EMAILS"] = "andsolarfclub@gmail.com"

from app.core.config import get_settings  # noqa: E402
from app.dependencies import create_sample_seed_records, set_repository_override  # noqa: E402
from app.main import create_app  # noqa: E402
from app.repositories.memory_repo import InMemoryRepository  # noqa: E402


@pytest.fixture()
async def phase2_client() -> TestClient:
    """Isolierter TestClient für Phase-2-Flows."""
    get_settings.cache_clear()
    repo = InMemoryRepository()
    await repo.upsert_foreclosures_batch(create_sample_seed_records())
    set_repository_override(repo)
    app = create_app()
    with TestClient(app) as client:
        yield client
    set_repository_override(None)


def test_global_admin_email_automatically_promoted(phase2_client: TestClient) -> None:
    """Prüft, dass andsolarfclub@gmail.com automatisch global_admin und investor_plus erhält."""
    headers = {
        "X-Demo-Uid": "uid-andrii",
        "X-Demo-Email": "andsolarfclub@gmail.com",
    }
    me = phase2_client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    profile = me.json()
    assert profile["role"] == "global_admin"
    assert profile["tier"] == "investor_plus"

    users_resp = phase2_client.get("/api/v1/admin/users", headers=headers)
    assert users_resp.status_code == 200
    assert len(users_resp.json()) == 1


def test_onboarding_telegram_webhook_card_fingerprint_and_one_click_cancel(
    phase2_client: TestClient,
) -> None:
    """
    Testet den gesamten Monetarisierungs-Lebenszyklus:
    1. Ohne Telefon/Telegram kein Trial möglich (422)
    2. Telegram `/start <token>` Webhook verifiziert Rufnummer kostenlos
    3. 30-Tage-0-€-Trial schaltet Vollzugriff frei
    4. Zweit-Account mit identischem Card-Fingerprint wird mit HTTP 409 blockiert
    5. 1-Klick-Kündigung (§ 312k BGB) setzt Account sofort auf Gast zurück
    """
    user1_headers = {"X-Demo-Uid": "user-1", "X-Demo-Email": "investor1@example.com"}

    # 1. Ohne Rufnummer wird Checkout abgewiesen
    early_checkout = phase2_client.post(
        "/api/v1/billing/checkout",
        json={"target_tier": "pro", "card_fingerprint_hint": "fp_shared_card_99"},
        headers=user1_headers,
    )
    assert early_checkout.status_code == 422

    # 2. Rufnummer hinterlegen & Telegram-Token abrufen
    upd = phase2_client.put(
        "/api/v1/auth/me",
        json={"phone_number": "+49 170 9876543"},
        headers=user1_headers,
    )
    assert upd.status_code == 200
    assert upd.json()["phone_verified"] is False

    tg_init = phase2_client.post("/api/v1/auth/telegram/init", headers=user1_headers)
    assert tg_init.status_code == 200
    token = tg_init.json()["token"]

    # Telegram-Bot sendet `/start <token>` an den Webhook
    tg_hook = phase2_client.post(
        "/api/v1/auth/telegram/webhook",
        json={"message": {"text": f"/start {token}", "chat": {"id": 77889900}}},
    )
    assert tg_hook.status_code == 200
    assert tg_hook.json()["verified"] is True

    # 3. Jetzt 30-Tage-0-€-Trial aktivieren
    checkout_ok = phase2_client.post(
        "/api/v1/billing/checkout",
        json={"target_tier": "pro", "card_fingerprint_hint": "fp_shared_card_99"},
        headers=user1_headers,
    )
    assert checkout_ok.status_code == 200
    checkout_body = checkout_ok.json()
    assert checkout_body["trial_granted"] is True
    assert checkout_body["profile"]["tier"] == "trial_pro"
    assert checkout_body["profile"]["subscription_status"] == "trialing"

    # Vollzugriff auf geschützten Termin funktioniert jetzt
    detail = phase2_client.get("/api/v1/foreclosures/hb_4832", headers=user1_headers)
    assert detail.status_code == 200
    assert detail.json()["aktenzeichen"] == "0026 K 0030/2024"

    # 4. Zweit-Account versucht dieselbe Karte für einen weiteren Gratis-Monat zu missbrauchen
    user2_headers = {"X-Demo-Uid": "user-2", "X-Demo-Email": "abuse2@example.com"}
    phase2_client.put(
        "/api/v1/auth/me",
        json={"phone_number": "+49 171 1112233"},
        headers=user2_headers,
    )
    phase2_client.post("/api/v1/auth/telegram/sandbox-confirm", headers=user2_headers)

    dup_checkout = phase2_client.post(
        "/api/v1/billing/checkout",
        json={"target_tier": "pro", "card_fingerprint_hint": "fp_shared_card_99"},
        headers=user2_headers,
    )
    assert dup_checkout.status_code == 409

    # 5. § 312k BGB 1-Klick-Kündigung durch User 1
    cancel_resp = phase2_client.post("/api/v1/billing/portal", headers=user1_headers)
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["profile"]["tier"] == "guest"
    assert cancel_resp.json()["profile"]["subscription_status"] == "canceled"

    # Nach Kündigung wieder kein Vollzugriff mehr
    assert phase2_client.get("/api/v1/foreclosures/hb_4832", headers=user1_headers).status_code == 403
