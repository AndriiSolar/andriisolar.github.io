"""Abstrakte Repository-Schnittstelle sowie gemeinsame Token-, Filter- und Sortierlogik."""

from abc import ABC, abstractmethod
import math
import re
from typing import Optional

from app.domain.models import (
    AppNotification,
    ClassificationRule,
    FavoriteItem,
    ForeclosureFilterParams,
    ForeclosureRecord,
    StatisticsResponse,
    SystemSettings,
    UserProfileRecord,
)

TOKEN_SPLIT_RE = re.compile(r"[^\wÄÖÜäöüß]+", re.UNICODE)


def build_search_tokens(*fields: Optional[str]) -> list[str]:
    """Zerlegt relevante Textfelder in normalisierte Such-Tokens."""
    tokens: set[str] = set()
    for field in fields:
        if not field:
            continue
        cleaned = field.replace("\xa0", " ").lower()
        for part in TOKEN_SPLIT_RE.split(cleaned):
            part = part.strip()
            if len(part) >= 2:
                tokens.add(part)
    return sorted(tokens)


def matches_filter(record: ForeclosureRecord, params: ForeclosureFilterParams) -> bool:
    """Prüft deterministisch, ob ein Termin alle gesetzten Filterkriterien erfüllt."""
    if params.bundesland and record.bundesland_code != params.bundesland.strip().lower():
        return False
    if params.objekt_typ and record.objekt_typ_id != params.objekt_typ.strip():
        return False
    if params.klassifizierung and record.klassifizierung != params.klassifizierung.strip():
        return False
    if params.status and record.status != params.status:
        return False

    record_date = record.termin_iso[:10] if record.termin_iso and len(record.termin_iso) >= 10 else None
    if params.date_from:
        if not record_date or record_date < params.date_from:
            return False
    if params.date_to:
        if not record_date or record_date > params.date_to:
            return False

    if params.price_min_eur is not None or params.price_max_eur is not None:
        if record.verkehrswert_cents is None:
            return False
        if params.price_min_eur is not None and record.verkehrswert_cents < params.price_min_eur * 100:
            return False
        if params.price_max_eur is not None and record.verkehrswert_cents > params.price_max_eur * 100:
            return False

    if params.search:
        needle_terms = [
            term.strip().lower()
            for term in params.search.replace("\xa0", " ").split()
            if term.strip()
        ]
        if needle_terms:
            haystack = " ".join(
                filter(
                    None,
                    [
                        record.aktenzeichen,
                        record.gericht,
                        record.ort,
                        record.plz,
                        record.adresse,
                        record.beschreibung,
                        record.objekt_typ,
                    ],
                )
            ).lower()
            if not all(term in haystack for term in needle_terms):
                return False

    return True


def sort_and_paginate(
    records: list[ForeclosureRecord],
    params: ForeclosureFilterParams,
) -> tuple[list[ForeclosureRecord], int, int]:
    """Filtert, sortiert chronologisch bzw. nach Verkehrswert und paginiert die Ergebnisliste."""
    filtered = [r for r in records if matches_filter(r, params)]

    if params.sort_by == "termin_asc":
        filtered.sort(key=lambda r: (r.termin_iso is None, r.termin_iso or "9999-99-99", r.id))
    elif params.sort_by == "termin_desc":
        filtered.sort(
            key=lambda r: (r.termin_iso or "0000-00-00", r.id),
            reverse=True,
        )
    elif params.sort_by == "price_asc":
        filtered.sort(
            key=lambda r: (
                r.verkehrswert_cents is None,
                r.verkehrswert_cents if r.verkehrswert_cents is not None else 0,
            )
        )
    elif params.sort_by == "price_desc":
        filtered.sort(
            key=lambda r: r.verkehrswert_cents if r.verkehrswert_cents is not None else -1,
            reverse=True,
        )

    total = len(filtered)
    total_pages = max(1, math.ceil(total / params.page_size)) if total > 0 else 1
    start = (params.page - 1) * params.page_size
    end = start + params.page_size
    return filtered[start:end], total, total_pages


class DataRepository(ABC):
    """Abstrakte Datenzugriffsschicht für Termine, Nutzerprofile, Favoriten und Einstellungen."""

    @abstractmethod
    async def list_foreclosures(
        self, params: ForeclosureFilterParams
    ) -> tuple[list[ForeclosureRecord], int, int]:
        """Liefert gefilterte, sortierte und paginierte Termine zurück."""

    @abstractmethod
    async def get_foreclosure_by_id(self, foreclosure_id: str) -> Optional[ForeclosureRecord]:
        """Sucht einen einzelnen Termin anhand seiner ID."""

    @abstractmethod
    async def upsert_foreclosures_batch(
        self, incoming: list[ForeclosureRecord]
    ) -> tuple[int, int]:
        """Führt einen Batch-Upsert anhand `(land_abk, zvg_id)` durch."""

    @abstractmethod
    async def clear_all_foreclosures(self) -> int:
        """Löscht alle Termine (nur Global-Admin)."""

    @abstractmethod
    async def get_statistics(self) -> StatisticsResponse:
        """Berechnet aggregierte Statistiken."""

    @abstractmethod
    async def list_classification_rules(self) -> list[ClassificationRule]:
        """Liefert alle Klassifizierungsregeln."""

    @abstractmethod
    async def save_classification_rule(self, rule: ClassificationRule) -> ClassificationRule:
        """Erstellt oder aktualisiert eine Klassifizierungsregel."""

    @abstractmethod
    async def delete_classification_rule(self, rule_id: str) -> bool:
        """Löscht eine Klassifizierungsregel."""

    @abstractmethod
    async def get_settings(self) -> SystemSettings:
        """Liest die globalen Systemeinstellungen."""

    @abstractmethod
    async def update_settings(self, settings: SystemSettings) -> SystemSettings:
        """Speichert aktualisierte globale Systemeinstellungen."""

    @abstractmethod
    async def list_notifications(self, limit: int = 50) -> list[AppNotification]:
        """Liest die neuesten Systembenachrichtigungen."""

    @abstractmethod
    async def add_notification(self, notification: AppNotification) -> AppNotification:
        """Fügt eine Systembenachrichtigung hinzu."""

    @abstractmethod
    async def mark_notification_read(self, notification_id: str) -> bool:
        """Markiert eine Benachrichtigung als gelesen."""

    @abstractmethod
    async def mark_all_notifications_read(self) -> int:
        """Markiert alle Benachrichtigungen als gelesen."""

    @abstractmethod
    async def clear_notifications(self) -> int:
        """Löscht alle Benachrichtigungen."""

    @abstractmethod
    async def list_favorites(self, user_uid: str) -> list[FavoriteItem]:
        """Liefert alle gespeicherten Favoriten eines Nutzers."""

    @abstractmethod
    async def add_favorite(self, favorite: FavoriteItem) -> FavoriteItem:
        """Speichert einen Favoriten für einen Nutzer."""

    @abstractmethod
    async def remove_favorite(self, user_uid: str, foreclosure_id: str) -> bool:
        """Entfernt einen Termin aus den Favoriten eines Nutzers."""

    @abstractmethod
    async def get_user_profile(self, uid: str) -> Optional[UserProfileRecord]:
        """Liest das Nutzerprofil anhand der Firebase UID."""

    @abstractmethod
    async def upsert_user_profile(self, profile: UserProfileRecord) -> UserProfileRecord:
        """Speichert oder aktualisiert ein Nutzerprofil."""

    @abstractmethod
    async def find_user_by_telegram_token(self, token: str) -> Optional[UserProfileRecord]:
        """Sucht ein Nutzerprofil anhand eines ausstehenden Telegram-Verifizierungs-Tokens."""

    @abstractmethod
    async def find_user_by_stripe_customer(self, customer_id: str) -> Optional[UserProfileRecord]:
        """Sucht ein Nutzerprofil anhand der Stripe Customer ID."""

    @abstractmethod
    async def is_card_fingerprint_used(
        self, fingerprint: str, exclude_uid: Optional[str] = None
    ) -> bool:
        """Prüft, ob dieser Karten-Fingerprint bereits für einen kostenlosen Trial genutzt wurde."""

    @abstractmethod
    async def record_used_card_fingerprint(self, fingerprint: str, uid: str) -> None:
        """Hinterlegt einen Karten-Fingerprint dauerhaft gegen Mehrfach-Trials."""

    @abstractmethod
    async def list_users(self, limit: int = 100) -> list[UserProfileRecord]:
        """Liefert registrierte Nutzerprofile für das Global-Admin-Dashboard."""
