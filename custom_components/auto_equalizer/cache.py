"""Persistent FIFO classification cache backed by Home Assistant Store."""

from __future__ import annotations

import json
import logging
from collections import OrderedDict
from datetime import UTC, datetime
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store

from .const import (
    CACHE_MAX_ENTRIES,
    CACHE_SAVE_DELAY_S,
    CACHE_STORAGE_KEY_PREFIX,
    CACHE_TAXONOMY_VERSION,
    STORAGE_VERSION,
    ProfileId,
    SemanticProfileId,
)

_LOGGER = logging.getLogger(__name__)
_VALID_CACHE_PROFILES = frozenset(profile.value for profile in ProfileId) - {
    ProfileId.CINEMA.value,
    ProfileId.NIGHT_MUSIC.value,
}


class ClassificationCache:
    """Versioned, bounded FIFO cache isolated per ConfigEntry."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        *,
        max_entries: int = CACHE_MAX_ENTRIES,
        save_delay_s: float = CACHE_SAVE_DELAY_S,
    ) -> None:
        """Initialize the cache store for a given entry_id."""
        self._store: Store[dict[str, Any]] = Store(
            hass,
            STORAGE_VERSION,
            f"{CACHE_STORAGE_KEY_PREFIX}_{entry_id}",
            atomic_writes=True,
        )
        self._max_entries = max_entries
        self._save_delay_s = save_delay_s
        self._entries: OrderedDict[str, dict[str, str]] = OrderedDict()
        self._dirty = False

    def __len__(self) -> int:
        """Return number of cached entries."""
        return len(self._entries)

    async def async_load(self) -> None:
        """Load persisted cache entries, resetting cleanly on corruption."""
        try:
            data = await self._store.async_load()
        except (
            json.JSONDecodeError,
            HomeAssistantError,
            OSError,
            ValueError,
            TypeError,
        ) as err:
            _LOGGER.warning("Resetting corrupted AutoEqualizer cache: %s", err)
            self._entries = OrderedDict()
            self._dirty = False
            return

        if data is None:
            self._entries = OrderedDict()
            self._dirty = False
            return

        if not isinstance(data, dict) or not isinstance(data.get("entries"), dict):
            _LOGGER.warning("Resetting AutoEqualizer cache with invalid schema")
            self._entries = OrderedDict()
            self._dirty = False
            return

        if data.get("taxonomy_version") != CACHE_TAXONOMY_VERSION:
            _LOGGER.info(
                "Resetting AutoEqualizer classification cache for taxonomy v%s",
                CACHE_TAXONOMY_VERSION,
            )
            self._entries = OrderedDict()
            self._dirty = True
            self._store.async_delay_save(self._serialize, self._save_delay_s)
            return

        loaded: OrderedDict[str, dict[str, str]] = OrderedDict()
        for key, value in data["entries"].items():
            if not isinstance(key, str) or not isinstance(value, dict):
                continue
            profile_id = value.get("profile_id")
            created_at = value.get("created_at")
            if (
                isinstance(profile_id, str)
                and profile_id in _VALID_CACHE_PROFILES
                and isinstance(created_at, str)
            ):
                loaded[key] = {"profile_id": profile_id, "created_at": created_at}

        while len(loaded) > self._max_entries:
            loaded.popitem(last=False)

        self._entries = loaded
        self._dirty = False

    def get(self, key: str | None) -> ProfileId | None:
        """Return cached ProfileId without triggering any disk write."""
        if not key:
            return None
        entry = self._entries.get(key)
        if entry is None:
            return None
        return ProfileId(entry["profile_id"])

    def set(self, key: str | None, profile_id: SemanticProfileId) -> None:
        """Store a validated profile classification and schedule delayed save."""
        if not key or profile_id == SemanticProfileId.UNKNOWN:
            return
        if profile_id.value not in _VALID_CACHE_PROFILES:
            return

        self._entries[key] = {
            "profile_id": profile_id.value,
            "created_at": datetime.now(UTC).isoformat(),
        }
        self._entries.move_to_end(key)
        while len(self._entries) > self._max_entries:
            self._entries.popitem(last=False)

        self._dirty = True
        self._store.async_delay_save(self._serialize, self._save_delay_s)

    def invalidate(self, key: str | None) -> bool:
        """Remove an entry from the cache and schedule a delayed save."""
        if not key or key not in self._entries:
            return False
        del self._entries[key]
        self._dirty = True
        self._store.async_delay_save(self._serialize, self._save_delay_s)
        return True

    async def async_flush(self) -> None:
        """Persist pending changes immediately if dirty."""
        if not self._dirty:
            return
        await self._store.async_save(self._serialize())
        self._dirty = False

    async def async_remove(self) -> None:
        """Remove persisted storage file when config entry is deleted."""
        await self._store.async_remove()

    def _serialize(self) -> dict[str, Any]:
        """Return a JSON-serializable snapshot of cache entries."""
        self._dirty = False
        return {
            "taxonomy_version": CACHE_TAXONOMY_VERSION,
            "entries": {k: dict(v) for k, v in self._entries.items()},
        }
