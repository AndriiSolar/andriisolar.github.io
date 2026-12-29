"""Leichtgewichtiger In-Memory-TTL-Cache zur Reduktion von Firestore-Lesezugriffen."""

import time
from typing import Generic, Optional, TypeVar

T = TypeVar("T")


class TTLCache(Generic[T]):
    """Speichert Werte im Arbeitsspeicher mit fester Gültigkeitsdauer (TTL) und expliziter Invalidierung."""

    def __init__(self, ttl_seconds: int = 300) -> None:
        self._ttl_seconds = ttl_seconds
        self._store: dict[str, tuple[float, T]] = {}
        self._generation: int = 0

    @property
    def generation(self) -> int:
        """Aktuelle Cache-Generation (erhöht sich bei jeder Invalidierung)."""
        return self._generation

    def get(self, key: str) -> Optional[T]:
        """Liest einen gültigen Wert aus dem Cache oder gibt None zurück, falls abgelaufen."""
        entry = self._store.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        if time.monotonic() >= expires_at:
            self._store.pop(key, None)
            return None
        return value

    def set(self, key: str, value: T) -> None:
        """Schreibt einen Wert mit neuer Ablaufzeit in den Cache."""
        self._store[key] = (time.monotonic() + self._ttl_seconds, value)

    def invalidate_all(self) -> None:
        """Leert den gesamten Cache nach Schreiboperationen oder Scraper-Läufen."""
        self._store.clear()
        self._generation += 1
