"""Zentrale FastAPI-Dependency-Injection für Repositories und Scraper-Service."""

from typing import Optional

from app.core.config import AppSettings, get_settings
from app.domain.models import (
    ForeclosureParsedDetails,
    ForeclosureRecord,
    ZvgAttachment,
)
from app.repositories.base import DataRepository
from app.repositories.firestore_repo import FirestoreRepository
from app.repositories.memory_repo import InMemoryRepository
from app.services.zvg_scraper import ZvgScraperService

_repository_singleton: Optional[DataRepository] = None
_scraper_singleton: Optional[ZvgScraperService] = None


def create_sample_seed_records() -> list[ForeclosureRecord]:
    """Erzeugt realistische Vorschau-Termine ausschließlich für den lokalen Entwicklungsstart."""
    return [
        ForeclosureRecord(
            id="hb_4832",
            zvg_id="4832",
            land_abk="hb",
            bundesland="Bremen",
            bundesland_code="hb",
            aktenzeichen="0026 K 0030/2024",
            gericht="Amtsgericht Bremen",
            status="scheduled",
            termin_datum="13.01.2027",
            termin_zeit="09:30 Uhr",
            termin_iso="2027-01-13T09:30:00",
            adresse="Aßmannshauser Str. 39, 28199 Bremen, Neustadt",
            plz="28199",
            ort="Bremen",
            objekt_typ="Mehrfamilienhaus",
            objekt_typ_id="4",
            klassifizierung="Wohnhäuser",
            verkehrswert="746.000 €",
            verkehrswert_cents=74600000,
            beschreibung="Mehrfamilienhaus, Gewerbeeinheit (z.B. Laden, Büro): Aßmannshauser Str. 39, 28199 Bremen, Neustadt",
            portal_updated_at="19-11-2026 10:53",
            attachments=[
                ZvgAttachment(
                    file_id="8372",
                    label="Amtliche Bekanntmachung",
                    category="bekanntmachung",
                    size_hint="PDF, 142 KB",
                )
            ],
            details=ForeclosureParsedDetails(
                grundbuch="Grundbuch von Bremen-Neustadt Blatt 4120",
                versteigerungsort="Amtsgericht Bremen, Ostertorstraße 25-31, Saal 114",
                beschreibung_lang="Dreigeschossiges Wohn- und Geschäftshaus mit ausgebautem Dachgeschoss.",
            ),
        ),
        ForeclosureRecord(
            id="by_19402",
            zvg_id="19402",
            land_abk="by",
            bundesland="Bayern",
            bundesland_code="by",
            aktenzeichen="1512 K 0118/2025",
            gericht="Amtsgericht München",
            status="scheduled",
            termin_datum="04.02.2027",
            termin_zeit="10:00 Uhr",
            termin_iso="2027-02-04T10:00:00",
            adresse="Leopoldstraße 148, 80804 München",
            plz="80804",
            ort="München",
            objekt_typ="Eigentumswohnung (3-4 Zimmer)",
            objekt_typ_id="6",
            klassifizierung="Wohnungen",
            verkehrswert="685.000 €",
            verkehrswert_cents=68500000,
            beschreibung="Eigentumswohnung (3-4 Zimmer), 94 m² Wohnfläche: Leopoldstraße 148, 80804 München",
            portal_updated_at="12-12-2026 14:20",
            attachments=[
                ZvgAttachment(
                    file_id="55101",
                    label="Amtliche Bekanntmachung",
                    category="bekanntmachung",
                    size_hint="PDF, 185 KB",
                ),
                ZvgAttachment(
                    file_id="55102",
                    label="Kurz-Exposé & Gutachtenauszug",
                    category="gutachten",
                    size_hint="PDF, 3,4 MB",
                ),
            ],
            details=ForeclosureParsedDetails(
                grundbuch="Grundbuch von Schwabing Blatt 18944",
                flaeche_text="94 m²",
                versteigerungsort="Amtsgericht München, Infanteriestraße 5, Sitzungssaal A 102",
                beschreibung_lang="3-Zimmer-Eigentumswohnung im 3. OG mit Balkon und Kellerabteil, 94 m².",
            ),
        ),
        ForeclosureRecord(
            id="he_9021",
            zvg_id="9021",
            land_abk="he",
            bundesland="Hessen",
            bundesland_code="he",
            aktenzeichen="0843 K 0044/2025",
            gericht="Amtsgericht Frankfurt am Main",
            status="scheduled",
            termin_datum="18.02.2027",
            termin_zeit="11:00 Uhr",
            termin_iso="2027-02-18T11:00:00",
            adresse="Berger Straße 211, 60385 Frankfurt am Main",
            plz="60385",
            ort="Frankfurt am Main",
            objekt_typ="Gewerbeeinheit",
            objekt_typ_id="8",
            klassifizierung="Gewerbe",
            verkehrswert="420.500,50 €",
            verkehrswert_cents=42050050,
            beschreibung="Gewerbeeinheit, 138 m² Nutzfläche: Berger Straße 211, 60385 Frankfurt am Main",
            portal_updated_at="20-12-2026 09:10",
            attachments=[
                ZvgAttachment(
                    file_id="31008",
                    label="Verkehrswertgutachten",
                    category="gutachten",
                    size_hint="PDF, 5,1 MB",
                )
            ],
            details=ForeclosureParsedDetails(
                flaeche_text="138 m²",
                versteigerungsort="Amtsgericht Frankfurt am Main, Gebäude B, Saal 204",
                beschreibung_lang="Ladengeschäft im Erdgeschoss in frequenzstarker Lage Bornheim, 138 m².",
            ),
        ),
        ForeclosureRecord(
            id="nw_33210",
            zvg_id="33210",
            land_abk="nw",
            bundesland="Nordrhein-Westfalen",
            bundesland_code="nw",
            aktenzeichen="0019 K 0072/2025",
            gericht="Amtsgericht Köln",
            status="cancelled",
            termin_datum="22.01.2027",
            termin_zeit="09:00 Uhr",
            termin_iso="2027-01-22T09:00:00",
            adresse="Venloer Straße 412, 50825 Köln",
            plz="50825",
            ort="Köln",
            objekt_typ="Einfamilienhaus",
            objekt_typ_id="3",
            klassifizierung="Wohnhäuser",
            verkehrswert="395.000 €",
            verkehrswert_cents=39500000,
            beschreibung="Einfamilienhaus mit 410 m² Grundstück: Venloer Straße 412, 50825 Köln",
            attachments=[],
            details=ForeclosureParsedDetails(
                flaeche_text="410 m²",
                termin_hinweis="Der Versteigerungstermin am 22.01.2027 wurde aufgehoben.",
            ),
        ),
        ForeclosureRecord(
            id="bw_14811",
            zvg_id="14811",
            land_abk="bw",
            bundesland="Baden-Württemberg",
            bundesland_code="bw",
            aktenzeichen="0007 K 0015/2026",
            gericht="Amtsgericht Stuttgart",
            status="scheduled",
            termin_datum="05.03.2027",
            termin_zeit="14:00 Uhr",
            termin_iso="2027-03-05T14:00:00",
            adresse="Am Kräherwald 19, 70193 Stuttgart",
            plz="70193",
            ort="Stuttgart",
            objekt_typ="Baugrundstück",
            objekt_typ_id="15",
            klassifizierung="Grundstücke",
            verkehrswert="510.000 €",
            verkehrswert_cents=51000000,
            beschreibung="Baugrundstück, 620 m²: Am Kräherwald 19, 70193 Stuttgart",
            attachments=[
                ZvgAttachment(
                    file_id="77412",
                    label="Amtliche Bekanntmachung",
                    category="bekanntmachung",
                    size_hint="PDF, 128 KB",
                )
            ],
            details=ForeclosureParsedDetails(
                flaeche_text="620 m²",
                versteigerungsort="Amtsgericht Stuttgart, Hauffstraße 5, Saal 12",
            ),
        ),
    ]


def build_repository(settings: AppSettings) -> DataRepository:
    """Erstellt die konfigurierte Repository-Implementierung."""
    if settings.repository_backend == "firestore":
        return FirestoreRepository(
            project_id=settings.gcp_project_id,
            database=settings.firestore_database,
            cache_ttl_seconds=settings.cache_ttl_seconds,
        )
    return InMemoryRepository()


def get_repository() -> DataRepository:
    """FastAPI-Dependency für den Singleton-Datenspeicher."""
    global _repository_singleton
    if _repository_singleton is None:
        settings = get_settings()
        _repository_singleton = build_repository(settings)
    return _repository_singleton


def set_repository_override(repo: Optional[DataRepository]) -> None:
    """Erlaubt automatisierten Tests das gezielte Zurücksetzen des Repositorys."""
    global _repository_singleton
    _repository_singleton = repo


def get_scraper_service() -> ZvgScraperService:
    """FastAPI-Dependency für den asynchronen ZVG-Scraper."""
    global _scraper_singleton
    if _scraper_singleton is None:
        settings = get_settings()
        _scraper_singleton = ZvgScraperService(
            base_url=settings.zvg_base_url,
            max_concurrency=settings.scraper_max_concurrency,
        )
    return _scraper_singleton
