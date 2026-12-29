"""Google Cloud Firestore Repository-Adapter mit In-Memory-TTL-Cache (0 € Fixkosten / Scale-to-Zero)."""

from typing import Optional
from google.cloud import firestore  # type: ignore[attr-defined]

from app.core.cache import TTLCache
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

FIRESTORE_BATCH_LIMIT = 450


class FirestoreRepository(DataRepository):
    """
    Produktions-Adapter für Google Cloud Firestore (Native Mode in `europe-west3`).

    Nutzt deterministische Dokument-IDs (`{land_abk}_{zvg_id}`) für konfliktfreie Upserts
    sowie einen serverseitigen TTL-Cache, damit tausende Nutzerfilter-Abfragen das tägliche
    Firestore-Freikontingent (50.000 Reads/Tag) kaum belasten.
    """

    def __init__(
        self,
        project_id: str,
        database: str = "(default)",
        cache_ttl_seconds: int = 300,
    ) -> None:
        self._client = firestore.AsyncClient(project=project_id, database=database)
        self._cache: TTLCache[list[ForeclosureRecord]] = TTLCache(ttl_seconds=cache_ttl_seconds)
        self._meta_cache: TTLCache[Optional[str]] = TTLCache(ttl_seconds=cache_ttl_seconds)

    async def _load_all_cached(self) -> list[ForeclosureRecord]:
        """Lädt den aktiven Terminbestand aus dem RAM-Cache oder einmalig aus Firestore."""
        cached = self._cache.get("all_foreclosures")
        if cached is not None:
            return cached

        records: list[ForeclosureRecord] = []
        async for doc in self._client.collection("foreclosures").stream():
            data = doc.to_dict()
            if data:
                records.append(ForeclosureRecord.model_validate(data))

        self._cache.set("all_foreclosures", records)
        return records

    async def list_foreclosures(
        self, params: ForeclosureFilterParams
    ) -> tuple[list[ForeclosureRecord], int, int]:
        """Filtert, sortiert und paginiert Termine über den schnellen RAM-Index."""
        records = await self._load_all_cached()
        return sort_and_paginate(records, params)

    async def get_foreclosure_by_id(self, foreclosure_id: str) -> Optional[ForeclosureRecord]:
        """Liest einen einzelnen Termin bevorzugt aus dem Cache oder direkt aus Firestore."""
        cached = self._cache.get("all_foreclosures")
        if cached is not None:
            for item in cached:
                if item.id == foreclosure_id:
                    return item

        doc = await self._client.collection("foreclosures").document(foreclosure_id).get()
        if not doc.exists:
            return None
        data = doc.to_dict()
        return ForeclosureRecord.model_validate(data) if data else None

    async def upsert_foreclosures_batch(
        self, incoming: list[ForeclosureRecord]
    ) -> tuple[int, int]:
        """Schreibt Termine gebündelt via Firestore `AsyncWriteBatch` (maximal 450 pro Batch)."""
        if not incoming:
            return 0, 0

        existing_records = await self._load_all_cached()
        existing_map = {f"{r.land_abk}_{r.zvg_id}": r for r in existing_records}

        new_count = 0
        updated_count = 0
        now_iso = utc_now_iso()
        operations: list[tuple[str, dict[str, object]]] = []

        for item in incoming:
            doc_id = f"{item.land_abk}_{item.zvg_id}"
            tokens = build_search_tokens(
                item.aktenzeichen,
                item.gericht,
                item.ort,
                item.plz,
                item.adresse,
                item.beschreibung,
                item.objekt_typ,
            )
            existing = existing_map.get(doc_id)

            if existing is not None:
                changed = (
                    existing.termin_datum != item.termin_datum
                    or existing.termin_zeit != item.termin_zeit
                    or existing.status != item.status
                    or existing.verkehrswert_cents != item.verkehrswert_cents
                    or len(existing.attachments) != len(item.attachments)
                    or existing.portal_updated_at != item.portal_updated_at
                )
                if not changed:
                    continue
                merged = item.model_copy(
                    update={
                        "id": doc_id,
                        "created_at": existing.created_at,
                        "updated_at": now_iso,
                        "ai_analysis": item.ai_analysis or existing.ai_analysis,
                        "search_tokens": tokens,
                    }
                )
                operations.append((doc_id, merged.model_dump()))
                updated_count += 1
            else:
                fresh = item.model_copy(
                    update={
                        "id": doc_id,
                        "created_at": now_iso,
                        "updated_at": now_iso,
                        "search_tokens": tokens,
                    }
                )
                operations.append((doc_id, fresh.model_dump()))
                new_count += 1

        for idx in range(0, len(operations), FIRESTORE_BATCH_LIMIT):
            batch = self._client.batch()
            for doc_id, payload in operations[idx : idx + FIRESTORE_BATCH_LIMIT]:
                ref = self._client.collection("foreclosures").document(doc_id)
                batch.set(ref, payload)
            await batch.commit()

        await self._client.collection("system_meta").document("scrape_state").set(
            {"last_scrape_at": now_iso}, merge=True
        )
        self._cache.invalidate_all()
        self._meta_cache.invalidate_all()
        return new_count, updated_count

    async def clear_all_foreclosures(self) -> int:
        """Löscht alle Termin-Dokumente in sicheren Batches."""
        docs = [doc async for doc in self._client.collection("foreclosures").stream()]
        for idx in range(0, len(docs), FIRESTORE_BATCH_LIMIT):
            batch = self._client.batch()
            for doc in docs[idx : idx + FIRESTORE_BATCH_LIMIT]:
                batch.delete(doc.reference)
            await batch.commit()
        self._cache.invalidate_all()
        return len(docs)

    async def get_statistics(self) -> StatisticsResponse:
        """Berechnet Dashboard-Statistiken direkt über den gecachten Bestand (0 Extra-Reads)."""
        records = await self._load_all_cached()
        by_class: dict[str, int] = {}
        by_state: dict[str, int] = {}
        scheduled = 0
        cancelled = 0

        for record in records:
            if record.status == "cancelled":
                cancelled += 1
            else:
                scheduled += 1
            by_class[record.klassifizierung] = by_class.get(record.klassifizierung, 0) + 1
            by_state[record.bundesland] = by_state.get(record.bundesland, 0) + 1

        last_scrape = self._meta_cache.get("last_scrape_at")
        if last_scrape is None:
            meta_doc = await self._client.collection("system_meta").document("scrape_state").get()
            if meta_doc.exists and meta_doc.to_dict():
                last_scrape = str(meta_doc.to_dict().get("last_scrape_at", "")) or None
            self._meta_cache.set("last_scrape_at", last_scrape)

        return StatisticsResponse(
            total=len(records),
            scheduled_count=scheduled,
            cancelled_count=cancelled,
            by_classification=by_class,
            by_state=by_state,
            last_scrape_at=last_scrape,
        )

    async def list_classification_rules(self) -> list[ClassificationRule]:
        """Lädt Klassifizierungsregeln aus Firestore oder legt Standardregeln an."""
        rules: list[ClassificationRule] = []
        async for doc in self._client.collection("classification_rules").stream():
            data = doc.to_dict()
            if data:
                rules.append(ClassificationRule.model_validate(data))

        if not rules:
            batch = self._client.batch()
            for item in DEFAULT_CLASSIFICATION_RULES:
                rule = ClassificationRule.model_validate(item)
                ref = self._client.collection("classification_rules").document(rule.id)
                batch.set(ref, rule.model_dump())
                rules.append(rule)
            await batch.commit()

        rules.sort(key=lambda r: r.id)
        return rules

    async def save_classification_rule(self, rule: ClassificationRule) -> ClassificationRule:
        """Speichert eine Klassifizierungsregel in Firestore."""
        await self._client.collection("classification_rules").document(rule.id).set(
            rule.model_dump()
        )
        return rule

    async def delete_classification_rule(self, rule_id: str) -> bool:
        """Löscht eine Klassifizierungsregel in Firestore."""
        ref = self._client.collection("classification_rules").document(rule_id)
        snap = await ref.get()
        if not snap.exists:
            return False
        await ref.delete()
        return True

    async def get_settings(self) -> SystemSettings:
        """Lädt die Systemeinstellungen aus Firestore."""
        ref = self._client.collection("settings").document("global")
        snap = await ref.get()
        if not snap.exists or not snap.to_dict():
            defaults = SystemSettings()
            await ref.set(defaults.model_dump())
            return defaults
        return SystemSettings.model_validate(snap.to_dict())

    async def update_settings(self, settings: SystemSettings) -> SystemSettings:
        """Speichert die Systemeinstellungen in Firestore."""
        updated = settings.model_copy(update={"updated_at": utc_now_iso()})
        await self._client.collection("settings").document("global").set(updated.model_dump())
        return updated

    async def list_notifications(self, limit: int = 50) -> list[AppNotification]:
        """Lädt die letzten Systembenachrichtigungen."""
        query = (
            self._client.collection("notifications")
            .order_by("created_at", direction=firestore.Query.DESCENDING)
            .limit(limit)
        )
        items: list[AppNotification] = []
        async for doc in query.stream():
            data = doc.to_dict()
            if data:
                items.append(AppNotification.model_validate(data))
        return items

    async def add_notification(self, notification: AppNotification) -> AppNotification:
        """Speichert eine neue Systembenachrichtigung."""
        await self._client.collection("notifications").document(notification.id).set(
            notification.model_dump()
        )
        return notification

    async def mark_notification_read(self, notification_id: str) -> bool:
        """Markiert eine Benachrichtigung als gelesen."""
        ref = self._client.collection("notifications").document(notification_id)
        snap = await ref.get()
        if not snap.exists:
            return False
        await ref.update({"read": True})
        return True

    async def mark_all_notifications_read(self) -> int:
        """Markiert alle ungelesenen Benachrichtigungen als gelesen."""
        query = self._client.collection("notifications").where("read", "==", False)
        docs = [doc async for doc in query.stream()]
        for idx in range(0, len(docs), FIRESTORE_BATCH_LIMIT):
            batch = self._client.batch()
            for doc in docs[idx : idx + FIRESTORE_BATCH_LIMIT]:
                batch.update(doc.reference, {"read": True})
            await batch.commit()
        return len(docs)

    async def clear_notifications(self) -> int:
        """Löscht alle Benachrichtigungen."""
        docs = [doc async for doc in self._client.collection("notifications").stream()]
        for idx in range(0, len(docs), FIRESTORE_BATCH_LIMIT):
            batch = self._client.batch()
            for doc in docs[idx : idx + FIRESTORE_BATCH_LIMIT]:
                batch.delete(doc.reference)
            await batch.commit()
        return len(docs)

    async def list_favorites(self, user_uid: str) -> list[FavoriteItem]:
        """Lädt alle Favoriten eines Nutzers."""
        query = self._client.collection("favorites").where("user_uid", "==", user_uid)
        items: list[FavoriteItem] = []
        async for doc in query.stream():
            data = doc.to_dict()
            if data:
                items.append(FavoriteItem.model_validate(data))
        items.sort(key=lambda f: f.created_at, reverse=True)
        return items

    async def add_favorite(self, favorite: FavoriteItem) -> FavoriteItem:
        """Speichert einen Favoriten deterministisch unter `{user_uid}_{foreclosure_id}`."""
        doc_id = f"{favorite.user_uid}_{favorite.foreclosure_id}"
        stored = favorite.model_copy(update={"id": doc_id})
        await self._client.collection("favorites").document(doc_id).set(stored.model_dump())
        return stored

    async def remove_favorite(self, user_uid: str, foreclosure_id: str) -> bool:
        """Entfernt einen Favoriten."""
        doc_id = f"{user_uid}_{foreclosure_id}"
        ref = self._client.collection("favorites").document(doc_id)
        snap = await ref.get()
        if not snap.exists:
            return False
        await ref.delete()
        return True
