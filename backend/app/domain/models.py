"""Domänenmodelle und API-DTOs mit strikter Trennung zwischen Gast-Vorschau und Vollzugriff."""

from datetime import datetime, timezone
import re
import uuid
from typing import Literal, Optional, Union
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.constants import BUNDESLAENDER
from app.core.security import UserRole, UserTier

AttachmentCategory = Literal["bekanntmachung", "gutachten", "expose", "fotos", "sonstiges"]
ForeclosureStatus = Literal["scheduled", "cancelled", "rescheduled"]


def utc_now_iso() -> str:
    """Erzeugt einen aktuellen ISO-8601-Zeitstempel in UTC."""
    return datetime.now(timezone.utc).isoformat()


class ZvgAttachment(BaseModel):
    """Echter Dokumentanhang aus dem ZVG-Portal mit verifizierter file_id."""

    model_config = ConfigDict(extra="ignore")

    file_id: str = Field(..., pattern=r"^\d+$", description="Numerische Datei-ID im ZVG-Portal")
    label: str = Field(..., min_length=1, max_length=200)
    category: AttachmentCategory = "sonstiges"
    size_hint: Optional[str] = None


class ForeclosureParsedDetails(BaseModel):
    """Verifizierte Zusatzangaben aus der ZVG-Detailseite (keine erfundenen Zufallswerte)."""

    model_config = ConfigDict(extra="ignore")

    grundbuch: Optional[str] = None
    flaeche_text: Optional[str] = None
    versteigerungsort: Optional[str] = None
    beschreibung_lang: Optional[str] = None
    termin_hinweis: Optional[str] = None


class AiGutachtenSummary(BaseModel):
    """Gecachtes Ergebnis der Gemini-KI-Gutachtenanalyse (Tarif Investor+ / Phase 3)."""

    model_config = ConfigDict(extra="ignore")

    wohn_nutzflaeche_qm: Optional[float] = None
    grundstuecksflaeche_qm: Optional[float] = None
    baujahr: Optional[int] = None
    zustand_kurz: Optional[str] = None
    risiken_abteilung_ii: list[str] = Field(default_factory=list)
    zusammenfassung: str
    disclaimer: str = (
        "Automatisierte KI-Auswertung amtlicher Dokumente. "
        "Kein Ersatz für die Prüfung des Original-Gutachtens und keine Rechts- oder Anlageberatung."
    )
    analyzed_at: str = Field(default_factory=utc_now_iso)


class ForeclosureRecord(BaseModel):
    """Vollständiger Zwangsversteigerungstermin (für DB & zahlende Subscriber / Trial)."""

    model_config = ConfigDict(extra="ignore")

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    zvg_id: str = Field(..., pattern=r"^\d+$")
    land_abk: str
    bundesland: str
    bundesland_code: str
    aktenzeichen: str
    gericht: str
    status: ForeclosureStatus = "scheduled"
    termin_datum: str = ""
    termin_zeit: Optional[str] = None
    termin_iso: Optional[str] = None
    adresse: Optional[str] = None
    plz: Optional[str] = None
    ort: Optional[str] = None
    objekt_typ: str = "Sonstiges"
    objekt_typ_id: str = "18"
    klassifizierung: str = "Sonstiges"
    verkehrswert: Optional[str] = None
    verkehrswert_cents: Optional[int] = None
    beschreibung: Optional[str] = None
    portal_updated_at: Optional[str] = None
    attachments: list[ZvgAttachment] = Field(default_factory=list)
    details: ForeclosureParsedDetails = Field(default_factory=ForeclosureParsedDetails)
    ai_analysis: Optional[AiGutachtenSummary] = None
    search_tokens: list[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)

    @field_validator("land_abk", "bundesland_code")
    @classmethod
    def validate_state_code(cls, value: str) -> str:
        """Stellt sicher, dass nur gültige Bundesland-Kürzel gespeichert werden."""
        code = value.strip().lower()
        if code not in BUNDESLAENDER:
            raise ValueError(f"Ungültiger Bundesland-Code: {value}")
        return code


class ForeclosurePublicTeaser(BaseModel):
    """
    Maskierte Vorschau für unregistrierte Gäste (Stufe 1: Gast).

    Enthält bewusst KEINE exakte Straße/Hausnummer, KEIN vollständiges Aktenzeichen,
    KEIN Amtsgericht, KEINE Uhrzeit und KEINE Dokumenten-file_ids.
    """

    id: str
    bundesland: str
    bundesland_code: str
    ort: Optional[str] = None
    plz_region: Optional[str] = None
    aktenzeichen_masked: str
    termin_month: str
    status: ForeclosureStatus
    objekt_typ: str
    objekt_typ_id: str
    klassifizierung: str
    verkehrswert: Optional[str] = None
    verkehrswert_cents: Optional[int] = None
    attachment_count: int = 0
    has_gutachten: bool = False
    is_masked: Literal[True] = True


def mask_foreclosure_for_guest(record: ForeclosureRecord) -> ForeclosurePublicTeaser:
    """Konvertiert einen Voll-Datensatz in einen datensparsamen öffentlichen Gast-Teaser."""
    year_match = re.search(r"/(\d{2,4})$", record.aktenzeichen.strip())
    year_suffix = f"/{year_match.group(1)}" if year_match else ""
    aktenzeichen_masked = f"*** K ****{year_suffix}"

    plz_region: Optional[str] = None
    if record.plz and len(record.plz) >= 2:
        plz_region = f"{record.plz[:2]}***"

    termin_month = ""
    if record.termin_datum and len(record.termin_datum.split(".")) == 3:
        parts = record.termin_datum.split(".")
        termin_month = f"{parts[1]}.{parts[2]}"
    elif record.termin_iso and len(record.termin_iso) >= 7:
        termin_month = f"{record.termin_iso[5:7]}.{record.termin_iso[:4]}"

    has_gutachten = any(a.category in ("gutachten", "expose") for a in record.attachments)

    return ForeclosurePublicTeaser(
        id=record.id,
        bundesland=record.bundesland,
        bundesland_code=record.bundesland_code,
        ort=record.ort,
        plz_region=plz_region,
        aktenzeichen_masked=aktenzeichen_masked,
        termin_month=termin_month,
        status=record.status,
        objekt_typ=record.objekt_typ,
        objekt_typ_id=record.objekt_typ_id,
        klassifizierung=record.klassifizierung,
        verkehrswert=record.verkehrswert,
        verkehrswert_cents=record.verkehrswert_cents,
        attachment_count=len(record.attachments),
        has_gutachten=has_gutachten,
    )


class ForeclosureFilterParams(BaseModel):
    """Validierte Filter- und Paginierungsparameter für Terminabfragen."""

    bundesland: Optional[str] = None
    objekt_typ: Optional[str] = None
    klassifizierung: Optional[str] = None
    status: Optional[ForeclosureStatus] = None
    date_from: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    date_to: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    price_min_eur: Optional[int] = Field(default=None, ge=0)
    price_max_eur: Optional[int] = Field(default=None, ge=0)
    search: Optional[str] = Field(default=None, max_length=80)
    sort_by: Literal["termin_asc", "termin_desc", "price_asc", "price_desc"] = "termin_asc"
    page: int = Field(default=1, ge=1, le=500)
    page_size: int = Field(default=25, ge=1, le=100)


class PaginatedForeclosuresResponse(BaseModel):
    """Paginierte Antwortstruktur für Gast-Teaser oder Subscriber-Volldaten."""

    items: list[Union[ForeclosureRecord, ForeclosurePublicTeaser]]
    total: int
    page: int
    page_size: int
    total_pages: int
    viewer_tier: UserTier
    viewer_role: UserRole


class ClassificationRule(BaseModel):
    """Regel zur automatischen Zuordnung von ZVG-Objekttypen zu einer Kategorie."""

    model_config = ConfigDict(extra="ignore")

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(..., min_length=2, max_length=60)
    objekt_typ_ids: list[str] = Field(..., min_length=1)
    active: bool = True


class ClassificationRuleUpsert(BaseModel):
    """Eingabe-DTO zum Erstellen oder Bearbeiten einer Klassifizierungsregel."""

    name: str = Field(..., min_length=2, max_length=60)
    objekt_typ_ids: list[str] = Field(..., min_length=1)
    active: bool = True


class SystemSettings(BaseModel):
    """Globale Systemeinstellungen (nur durch Global-Admin änderbar)."""

    model_config = ConfigDict(extra="ignore")

    id: str = "settings"
    selected_bundeslaender: list[str] = Field(
        default_factory=lambda: list(BUNDESLAENDER.keys())
    )
    cron_schedule: str = Field(default="0 6 * * *", max_length=64)
    email_notifications_enabled: bool = False
    notification_email: Optional[EmailStr] = None
    updated_at: str = Field(default_factory=utc_now_iso)

    @field_validator("selected_bundeslaender")
    @classmethod
    def validate_selected_states(cls, values: list[str]) -> list[str]:
        """Prüft, dass mindestens ein gültiges Bundesland ausgewählt ist."""
        cleaned = [v.strip().lower() for v in values if v.strip().lower() in BUNDESLAENDER]
        if not cleaned:
            raise ValueError("Mindestens ein gültiges Bundesland muss ausgewählt sein.")
        return list(dict.fromkeys(cleaned))


class SystemSettingsUpdate(BaseModel):
    """Teil-Update für globale Systemeinstellungen inkl. Cron-Intervall."""

    selected_bundeslaender: Optional[list[str]] = None
    cron_schedule: Optional[str] = Field(default=None, min_length=9, max_length=64)
    email_notifications_enabled: Optional[bool] = None
    notification_email: Optional[EmailStr] = None


class AppNotification(BaseModel):
    """In-App-Systembenachrichtigung über Scraper-Läufe und Änderungen."""

    model_config = ConfigDict(extra="ignore")

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    message: str
    type: Literal["info", "success", "warning", "error"] = "info"
    read: bool = False
    created_at: str = Field(default_factory=utc_now_iso)


class FavoriteItem(BaseModel):
    """Gespeicherter Favorit eines Subscribers inklusive optionalem GCS-PDF-Archiv-Flag."""

    model_config = ConfigDict(extra="ignore")

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_uid: str
    foreclosure_id: str
    archive_pdfs: bool = True
    archived_gcs_paths: list[str] = Field(default_factory=list)
    note: Optional[str] = Field(default=None, max_length=500)
    created_at: str = Field(default_factory=utc_now_iso)


class FavoriteCreateRequest(BaseModel):
    """Anfrage zum Speichern eines Termins in den persönlichen Favoriten."""

    foreclosure_id: str
    archive_pdfs: bool = True
    note: Optional[str] = Field(default=None, max_length=500)


class StatisticsResponse(BaseModel):
    """Aggregierte Dashboard-Kennzahlen (öffentlich sichtbar als Lead-Magnet)."""

    total: int
    scheduled_count: int
    cancelled_count: int
    by_classification: dict[str, int]
    by_state: dict[str, int]
    last_scrape_at: Optional[str] = None


class FetchStatusResponse(BaseModel):
    """Ergebnisbericht eines manuellen oder geplanten Scraper-Laufs."""

    status: Literal["success", "partial", "error"]
    message: str
    new_count: int = 0
    updated_count: int = 0
    total_processed: int = 0


class SubscriptionPlanInfo(BaseModel):
    """Strukturierte Tarifbeschreibung für das 3-stufige Monetarisierungsmodell."""

    tier_id: UserTier
    title_de: str
    title_uk: str
    monthly_price_eur: float
    trial_days: int
    requires_card: bool
    highlights_de: list[str]
    highlights_uk: list[str]
