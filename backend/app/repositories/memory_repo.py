"""Deterministischer In-Memory-Repository-Adapter für lokale Entwicklung und automatisierte Tests."""

from typing import Optional

from app.core.constants import DEFAULT_CLASSIFICATION_RULES
from app.domain.models import (
    AppNotification,
    ClassificationRule,
    FavoriteItem,
    ForeclosureFilterParams,
    ForeclosureRecord,
    StatisticsResponse,
    SystemSettings,
    utc_now_iso,
)
from app.repositories.base import DataRepository, build_search_tokens, sort_and_paginate


class InMemoryRepository(DataRepository):
    """Schneller Arbeitsspeicher-Adapter mit identischer Semantik zum Firestore-Repository."""

    def __init__(self) -> None:
        self._foreclosures: dict[str, ForeclosureRecord] = {}
        self._natural_index: dict[str, str] = {}
        self._rules: dict[str, ClassificationRule] = {
            str(item["id"]): ClassificationRule.model_validate(item)
            for item in DEFAULT_CLASSIFICATION_RULES
        }
        self._settings: SystemSettings = SystemSettings()
        self._notifications: dict[str, AppNotification] = {}
        self._favorites: dict[str, FavoriteItem] = {}
        self._last_scrape_at: Optional[str] = None

    async def list_foreclosures(
        self, params: ForeclosureFilterParams
    ) -> tuple[list[ForeclosureRecord], int, int]:
        """Filtert, sortiert und paginiert alle im Speicher befindlichen Termine."""
        return sort_and_paginate(list(self._foreclosures.values()), params)

    async def get_foreclosure_by_id(self, foreclosure_id: str) -> Optional[ForeclosureRecord]:
        """Gibt einen einzelnen Termin anhand seiner UUID zurück."""
        return self._foreclosures.get(foreclosure_id)

    async def upsert_foreclosures_batch(
        self, incoming: list[ForeclosureRecord]
    ) -> tuple[int, int]:
        """Führt einen idempotenten Batch-Upsert über `(land_abk, zvg_id)` aus."""
        new_count = 0
        updated_count = 0
        now_iso = utc_now_iso()

        for item in incoming:
            natural_key = f"{item.land_abk}:{item.zvg_id}"
            tokens = build_search_tokens(
                item.aktenzeichen,
                item.gericht,
                item.ort,
                item.plz,
                item.adresse,
                item.beschreibung,
                item.objekt_typ,
            )
            existing_id = self._natural_index.get(natural_key)

            if existing_id and existing_id in self._foreclosures:
                existing = self._foreclosures[existing_id]
                changed = (
                    existing.termin_datum != item.termin_datum
                    or existing.termin_zeit != item.termin_zeit
                    or existing.status != item.status
                    or existing.verkehrswert_cents != item.verkehrswert_cents
                    or len(existing.attachments) != len(item.attachments)
                    or existing.portal_updated_at != item.portal_updated_at
                )
                updated_record = item.model_copy(
                    update={
                        "id": existing.id,
                        "created_at": existing.created_at,
                        "updated_at": now_iso if changed else existing.updated_at,
                        "ai_analysis": item.ai_analysis or existing.ai_analysis,
                        "search_tokens": tokens,
                    }
                )
                self._foreclosures[existing.id] = updated_record
                if changed:
                    updated_count += 1
            else:
                fresh = item.model_copy(
                    update={
                        "created_at": now_iso,
                        "updated_at": now_iso,
                        "search_tokens": tokens,
                    }
                )
                self._foreclosures[fresh.id] = fresh
                self._natural_index[natural_key] = fresh.id
                new_count += 1

        self._last_scrape_at = now_iso
        return new_count, updated_count

    async def clear_all_foreclosures(self) -> int:
        """Entfernt alle Termine aus dem Speicher."""
        count = len(self._foreclosures)
        self._foreclosures.clear()
        self._natural_index.clear()
        return count

    async def get_statistics(self) -> StatisticsResponse:
        """Aggregiert Kennzahlen nach Status, Kategorie und Bundesland."""
        by_class: dict[str, int] = {}
        by_state: dict[str, int] = {}
        scheduled = 0
        cancelled = 0

        for record in self._foreclosures.values():
            if record.status == "cancelled":
                cancelled += 1
            else:
                scheduled += 1
            by_class[record.klassifizierung] = by_class.get(record.klassifizierung, 0) + 1
            by_state[record.bundesland] = by_state.get(record.bundesland, 0) + 1

        return StatisticsResponse(
            total=len(self._foreclosures),
            scheduled_count=scheduled,
            cancelled_count=cancelled,
            by_classification=by_class,
            by_state=by_state,
            last_scrape_at=self._last_scrape_at,
        )

    async def list_classification_rules(self) -> list[ClassificationRule]:
        """Liefert alle Klassifizierungsregeln."""
        if not self._rules:
            self._rules = {
                str(item["id"]): ClassificationRule.model_validate(item)
                for item in DEFAULT_CLASSIFICATION_RULES
            }
        return list(self._rules.values())

    async def save_classification_rule(self, rule: ClassificationRule) -> ClassificationRule:
        """Speichert oder überschreibt eine Klassifizierungsregel."""
        self._rules[rule.id] = rule
        return rule

    async def delete_classification_rule(self, rule_id: str) -> bool:
        """Löscht eine Klassifizierungsregel."""
        return self._rules.pop(rule_id, None) is not None

    async def get_settings(self) -> SystemSettings:
        """Gibt die aktuellen Systemeinstellungen zurück."""
        return self._settings

    async def update_settings(self, settings: SystemSettings) -> SystemSettings:
        """Aktualisiert die Systemeinstellungen."""
        self._settings = settings.model_copy(update={"updated_at": utc_now_iso()})
        return self._settings

    async def list_notifications(self, limit: int = 50) -> list[AppNotification]:
        """Sortiert Benachrichtigungen absteigend nach Erstellungszeit."""
        items = sorted(
            self._notifications.values(),
            key=lambda n: n.created_at,
            reverse=True,
        )
        return items[:limit]

    async def add_notification(self, notification: AppNotification) -> AppNotification:
        """Speichert eine neue Benachrichtigung."""
        self._notifications[notification.id] = notification
        return notification

    async def mark_notification_read(self, notification_id: str) -> bool:
        """Markiert eine Benachrichtigung als gelesen."""
        item = self._notifications.get(notification_id)
        if not item:
            return False
        self._notifications[notification_id] = item.model_copy(update={"read": True})
        return True

    async def mark_all_notifications_read(self) -> int:
        """Markiert alle ungelesenen Benachrichtigungen als gelesen."""
        updated = 0
        for key, item in list(self._notifications.items()):
            if not item.read:
                self._notifications[key] = item.model_copy(update={"read": True})
                updated += 1
        return updated

    async def clear_notifications(self) -> int:
        """Löscht alle Benachrichtigungen."""
        count = len(self._notifications)
        self._notifications.clear()
        return count

    async def list_favorites(self, user_uid: str) -> list[FavoriteItem]:
        """Gibt die Favoriten eines Nutzers zurück."""
        items = [f for f in self._favorites.values() if f.user_uid == user_uid]
        items.sort(key=lambda f: f.created_at, reverse=True)
        return items

    async def add_favorite(self, favorite: FavoriteItem) -> FavoriteItem:
        """Fügt einen Favoriten idempotent für `(user_uid, foreclosure_id)` hinzu."""
        composite_key = f"{favorite.user_uid}:{favorite.foreclosure_id}"
        if composite_key in self._favorites:
            return self._favorites[composite_key]
        stored = favorite.model_copy(update={"id": composite_key})
        self._favorites[composite_key] = stored
        return stored

    async def remove_favorite(self, user_uid: str, foreclosure_id: str) -> bool:
        """Entfernt einen Favoriten."""
        composite_key = f"{user_uid}:{foreclosure_id}"
        return self._favorites.pop(composite_key, None) is not None
