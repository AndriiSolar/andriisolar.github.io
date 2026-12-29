"""Umfassende Unit-, Sicherheits- und API-Integrationstests für das ZVG Portal SaaS Backend."""

import os
import pytest
from fastapi.testclient import TestClient

# Test-Umgebung erzwingen, bevor Anwendungsmodule geladen werden
os.environ["APP_ENV"] = "test"
os.environ["REPOSITORY_BACKEND"] = "memory"
os.environ["FIREBASE_AUTH_ENABLED"] = "false"

from app.core.config import get_settings  # noqa: E402
from app.core.constants import DEFAULT_CLASSIFICATION_RULES  # noqa: E402
from app.dependencies import create_sample_seed_records, set_repository_override  # noqa: E402
from app.domain.models import ClassificationRule  # noqa: E402
from app.main import create_app  # noqa: E402
from app.repositories.memory_repo import InMemoryRepository  # noqa: E402
from app.services.zvg_proxy import validate_zvg_identifiers  # noqa: E402
from app.services.zvg_scraper import (  # noqa: E402
    clean_amtsgericht,
    enrich_record_from_detail_html,
    parse_german_termin,
    parse_search_results_html,
    parse_verkehrswert_cents,
)
from fastapi import HTTPException  # noqa: E402

REALISTIC_ZVG_SEARCH_HTML = """
<html><body><table>
<tr>
  <td><strong><a href="index.php?button=showZvg&zvg_id=4832&land_abk=hb">
    <nobr>0026 K 0030/2024&nbsp;(Detailansicht)</nobr></a></strong></td>
  <td><nobr>(letzte Aktualisierung 19-11-2026 10:53)</nobr></td>
</tr>
<tr><td>Amtsgericht</td><td><strong> in Bremen</strong></td></tr>
<tr><td>Objekt/Lage</td><td><strong>Mehrfamilienhaus, 240 m²:</strong> Aßmannshauser Str. 39, 28199 Bremen, Neustadt</td></tr>
<tr><td>Verkehrswert in &euro;</td><td><strong><span>746.000,--</span></strong></td></tr>
<tr><td>Termin</td><td>Mittwoch, 13. Januar 2027, 09:30 Uhr</td></tr>
<tr><td></td><td>
  <a href="?button=showAnhang&land_abk=hb&file_id=8372&zvg_id=4832 ">Amtliche Bekanntmachung</a>
  <span>(PDF, 142 KB)</span>
</td></tr>
<tr><td colspan="2"><hr/></td></tr>
<tr>
  <td><strong><a href="index.php?button=showZvg&zvg_id=4999&land_abk=hb">
    0011 K 0099/2025 (Detailansicht)</a></strong></td>
  <td>(letzte Aktualisierung 20-12-2026 08:15)</td>
</tr>
<tr><td>Amtsgericht</td><td>Bremerhaven in Bremen</td></tr>
<tr><td>Objekt/Lage</td><td>Eigentumswohnung (2 Zimmer): Hafenstr. 10, 27576 Bremerhaven</td></tr>
<tr><td>Verkehrswert in &euro;</td><td>125.450,50 &euro;</td></tr>
<tr><td>Termin</td><td>Freitag, 05. Februar 2027, 10:00 Uhr - Der Termin wurde aufgehoben.</td></tr>
</table></body></html>
"""


@pytest.fixture()
async def seeded_client() -> TestClient:
    """Stellt einen isolierten FastAPI-TestClient mit frischem In-Memory-Repository bereit."""
    get_settings.cache_clear()
    repo = InMemoryRepository()
    await repo.upsert_foreclosures_batch(create_sample_seed_records())
    set_repository_override(repo)
    app = create_app()
    with TestClient(app) as client:
        yield client
    set_repository_override(None)


def test_parse_verkehrswert_cents_prevents_100x_bug() -> None:
    """Stellt sicher, dass deutsche Euro-Formate inkl. ',--' und Cent-Stellen exakt geparst werden."""
    assert parse_verkehrswert_cents("746.000,--") == (74600000, "746.000 €")
    assert parse_verkehrswert_cents("250.000,00 €") == (25000000, "250.000 €")
    assert parse_verkehrswert_cents("250.000,50 €") == (25000050, "250.000,50 €")
    assert parse_verkehrswert_cents("1.250.000 EUR") == (125000000, "1.250.000 €")
    assert parse_verkehrswert_cents("nicht festgesetzt") == (None, None)


def test_clean_amtsgericht_all_states() -> None:
    """Stellt sicher, dass führende 'in ...'-Fragmente für alle Bundesländer sauber bereinigt werden."""
    assert clean_amtsgericht(" in Bremen", "hb") == "Amtsgericht Bremen"
    assert clean_amtsgericht("Frankfurt am Main in Hessen", "he") == "Amtsgericht Frankfurt am Main"
    assert clean_amtsgericht("Amtsgericht München in Bayern", "by") == "Amtsgericht München"


def test_parse_german_termin_iso_and_cancellation() -> None:
    """Prüft chronologisches ISO-Datum und Erkennung aufgehobener Termine."""
    datum, zeit, iso_val, status = parse_german_termin("Mittwoch, 13. Januar 2027, 9:30 Uhr")
    assert datum == "13.01.2027"
    assert zeit == "09:30 Uhr"
    assert iso_val == "2027-01-13T09:30:00"
    assert status == "scheduled"

    _, _, _, cancelled_status = parse_german_termin("13.01.2027 - Termin wurde aufgehoben")
    assert cancelled_status == "cancelled"


def test_parse_search_results_and_detail_enrichment() -> None:
    """Prüft das vollständige HTML-Scraping inkl. echter file_id-Anhänge und Detail-Anreicherung."""
    rules = [ClassificationRule.model_validate(r) for r in DEFAULT_CLASSIFICATION_RULES]
    records = parse_search_results_html(REALISTIC_ZVG_SEARCH_HTML, "hb", rules)
    assert len(records) == 2

    first = records[0]
    assert first.zvg_id == "4832"
    assert first.aktenzeichen == "0026 K 0030/2024"
    assert first.gericht == "Amtsgericht Bremen"
    assert first.verkehrswert_cents == 74600000
    assert first.klassifizierung == "Wohnhäuser"
    assert first.plz == "28199"
    assert first.ort == "Bremen"
    assert len(first.attachments) == 1
    assert first.attachments[0].file_id == "8372"
    assert first.attachments[0].category == "bekanntmachung"

    second = records[1]
    assert second.status == "cancelled"
    assert second.verkehrswert_cents == 12545050
    assert second.objekt_typ_id == "5"
    assert second.klassifizierung == "Wohnungen"

    detail_html = """
    <table>
      <tr><td>Grundbuch</td><td>Grundbuch von Bremen Blatt 999</td></tr>
      <tr><td>Ort der Versteigerung</td><td>Saal 114, Ostertorstr.</td></tr>
      <tr><td>Gutachten</td><td><a href="?button=showAnhang&land_abk=hb&file_id=9001&zvg_id=4832">Verkehrswertgutachten</a></td></tr>
    </table>
    """
    enriched = enrich_record_from_detail_html(first, detail_html)
    assert enriched.details.grundbuch == "Grundbuch von Bremen Blatt 999"
    assert enriched.details.versteigerungsort == "Saal 114, Ostertorstr."
    assert len(enriched.attachments) == 2


def test_xss_and_injection_rejected_by_proxy_validator() -> None:
    """Prüft, dass XSS- oder Path-Traversal-Payloads im PDF-Proxy strikt mit HTTP 422 abgewiesen werden."""
    assert validate_zvg_identifiers("hb", "4832", "8372") == ("hb", "4832", "8372")

    with pytest.raises(HTTPException) as exc_xss:
        validate_zvg_identifiers("hb", '4832";alert(1);//', "8372")
    assert exc_xss.value.status_code == 422

    with pytest.raises(HTTPException) as exc_land:
        validate_zvg_identifiers("evil", "4832", "8372")
    assert exc_land.value.status_code == 422

    with pytest.raises(HTTPException) as exc_file:
        validate_zvg_identifiers("hb", "4832", "../etc/passwd")
    assert exc_file.value.status_code == 422


def test_guest_receives_masked_teasers_and_cannot_access_protected_routes(
    seeded_client: TestClient,
) -> None:
    """Verifiziert das 3-Stufen-Sicherheitsmodell für unregistrierte Gäste."""
    resp = seeded_client.get("/api/v1/foreclosures")
    assert resp.status_code == 200
    body = resp.json()
    assert body["viewer_tier"] == "guest"
    assert body["total"] == 5

    first_item = body["items"][0]
    assert first_item["is_masked"] is True
    assert first_item["aktenzeichen_masked"].startswith("*** K ****")
    assert "adresse" not in first_item
    assert "gericht" not in first_item
    assert "attachments" not in first_item

    # Chronologische Sortierung: 13.01.2027 (01.2027) kommt vor 05.03.2027 (03.2027)
    assert body["items"][0]["termin_month"] == "01.2027"
    assert body["items"][-1]["termin_month"] == "03.2027"

    # Geschützte Subscriber- & Admin-Endpunkte müssen für Gäste gesperrt sein
    assert seeded_client.get("/api/v1/foreclosures/hb_4832").status_code == 403
    assert seeded_client.get("/api/v1/foreclosures/hb_4832/ics").status_code == 403
    assert seeded_client.get("/api/v1/foreclosures/hb_4832/documents/8372").status_code == 403
    assert seeded_client.post("/api/v1/favorites", json={"foreclosure_id": "hb_4832"}).status_code == 403
    assert seeded_client.delete("/api/v1/admin/foreclosures").status_code == 403
    assert seeded_client.post("/api/v1/admin/fetch").status_code == 403


def test_subscriber_full_access_filters_favorites_and_ics(seeded_client: TestClient) -> None:
    """Verifiziert Vollzugriff, exakte Preis-/Datumsfilter, Favoriten und ICS-Export für Pro-Subscriber."""
    pro_headers = {"X-Demo-Tier": "pro", "X-Demo-Uid": "user-42"}

    # Preisfilter 400.000 € bis 700.000 € (trifft 420.500,50 €, 510.000 €, 685.000 € -> exakt 3 Treffer)
    resp = seeded_client.get(
        "/api/v1/foreclosures",
        params={"price_min": 400000, "price_max": 700000},
        headers=pro_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["viewer_tier"] == "pro"
    assert data["total"] == 3
    assert "adresse" in data["items"][0]
    assert "attachments" in data["items"][0]

    # Datumsbereichsfilter Februar 2027 (München 04.02.2027 & Frankfurt 18.02.2027 -> 2 Treffer)
    feb_resp = seeded_client.get(
        "/api/v1/foreclosures",
        params={"date_from": "2027-02-01", "date_to": "2027-02-28"},
        headers=pro_headers,
    )
    assert feb_resp.status_code == 200
    assert feb_resp.json()["total"] == 2

    # ReDoS-sicherer Suchfilter mit Regex-Sonderzeichen
    search_resp = seeded_client.get(
        "/api/v1/foreclosures",
        params={"search": "((a+)+)$"},
        headers=pro_headers,
    )
    assert search_resp.status_code == 200
    assert search_resp.json()["total"] == 0

    # Favoriten-Speicherung inkl. GCS-Archiv-Pfadplanung
    fav_resp = seeded_client.post(
        "/api/v1/favorites",
        json={"foreclosure_id": "hb_4832", "archive_pdfs": True, "note": "Top Renditeobjekt"},
        headers=pro_headers,
    )
    assert fav_resp.status_code == 201
    fav_body = fav_resp.json()
    assert fav_body["archived_gcs_paths"] == ["zvg/hb/4832/8372.pdf"]

    list_fav = seeded_client.get("/api/v1/favorites", headers=pro_headers)
    assert len(list_fav.json()) == 1

    # ICS-Kalenderexport
    ics_resp = seeded_client.get("/api/v1/foreclosures/hb_4832/ics", headers=pro_headers)
    assert ics_resp.status_code == 200
    assert "BEGIN:VCALENDAR" in ics_resp.text
    assert "0026 K 0030/2024" in ics_resp.text

    # Pro-Subscriber darf trotzdem KEINE Global-Admin-Aktionen ausführen
    assert seeded_client.delete("/api/v1/admin/foreclosures", headers=pro_headers).status_code == 403


def test_global_admin_settings_cron_validation_and_rules(seeded_client: TestClient) -> None:
    """Verifiziert Admin-Steuerung für Cron-Zeitplan und Klassifizierungsregeln."""
    admin_headers = {"X-Demo-Role": "global_admin"}

    # Ungültiger Cron-Ausdruck muss mit 422 abgelehnt werden
    bad_cron = seeded_client.put(
        "/api/v1/admin/settings",
        json={"cron_schedule": "invalid cron"},
        headers=admin_headers,
    )
    assert bad_cron.status_code == 422

    # Gültiges Cron-Update & Bundesländer-Einschränkung
    good_cron = seeded_client.put(
        "/api/v1/admin/settings",
        json={"cron_schedule": "0 6,18 * * *", "selected_bundeslaender": ["hb", "by"]},
        headers=admin_headers,
    )
    assert good_cron.status_code == 200
    assert good_cron.json()["cron_schedule"] == "0 6,18 * * *"
    assert good_cron.json()["selected_bundeslaender"] == ["hb", "by"]

    # Neue Klassifizierungsregel anlegen
    rule_resp = seeded_client.post(
        "/api/v1/admin/classification-rules",
        json={"name": "Spezial-Objekte", "objekt_typ_ids": ["12"], "active": True},
        headers=admin_headers,
    )
    assert rule_resp.status_code == 201
    created_id = rule_resp.json()["id"]

    del_resp = seeded_client.delete(
        f"/api/v1/admin/classification-rules/{created_id}",
        headers=admin_headers,
    )
    assert del_resp.status_code == 200
