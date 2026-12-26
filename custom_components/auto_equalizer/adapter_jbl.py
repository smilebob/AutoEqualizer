"""Dynamic entity discovery and serialized write adapter for SH1FT-W/jbl-bar."""

from __future__ import annotations

import asyncio
import logging
import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from .const import (
    EQ_BANDS,
    EQ_STEP_DB,
    EXCLUDED_ENTITY_KEYS,
    SOUND_MODE_MUSIC,
    WRITE_SPACING_S,
    DecisionReason,
)
from .profiles import AcousticProfile

_LOGGER = logging.getLogger(__name__)
_UNAVAILABLE_STATES = frozenset({"unknown", "unavailable"})


@dataclass(frozen=True, slots=True)
class JblCapabilities:
    """Resolved entity_ids for a single SH1FT-W/jbl-bar device."""

    device_id: str
    eq_bands: Mapping[int, str]
    smart_mode: str | None = None
    sound_mode: str | None = None
    power: str | None = None
    source: str | None = None
    play_medium: str | None = None
    audio_format: str | None = None
    media_player: str | None = None

    @property
    def missing_eq_bands(self) -> bool:
        """Return True if no EQ bands were discovered."""
        return len(self.eq_bands) == 0

    @property
    def is_valid(self) -> bool:
        """Return True if at least one EQ band is present (smart_mode is optional)."""
        return not self.missing_eq_bands

    @property
    def watched_entity_ids(self) -> tuple[str, ...]:
        """Return all JBL entity_ids the coordinator should observe."""
        ids: list[str] = [self.eq_bands[hz] for hz in EQ_BANDS if hz in self.eq_bands]
        for entity_id in (
            self.smart_mode,
            self.sound_mode,
            self.power,
            self.source,
            self.play_medium,
            self.audio_format,
        ):
            if entity_id is not None:
                ids.append(entity_id)
        return tuple(ids)


@dataclass(frozen=True, slots=True)
class ProfileDiff:
    """Minimal delta between current soundbar state and target profile."""

    smart_mode: bool | None
    eq_updates: tuple[tuple[int, str, float], ...]
    sound_mode_option: str | None = None

    @property
    def is_empty(self) -> bool:
        """Return True if no service call is needed."""
        return (
            self.smart_mode is None
            and self.sound_mode_option is None
            and not self.eq_updates
        )

    @property
    def count(self) -> int:
        """Total number of service calls required."""
        mode_count = (
            1
            if (self.sound_mode_option is not None or self.smart_mode is not None)
            else 0
        )
        return mode_count + len(self.eq_updates)


@dataclass(frozen=True, slots=True)
class ApplyResult:
    """Result of applying a target profile to the soundbar."""

    writes_attempted: int
    succeeded: bool
    diff_count: int
    reason: DecisionReason
    error: str | None = None


def _is_excluded_entry(entry: er.RegistryEntry) -> bool:
    """Return True if a registry entry matches any excluded JBL entity key."""
    object_id = entry.entity_id.split(".", 1)[1].casefold()
    unique_id = entry.unique_id.casefold()
    translation_key = (entry.translation_key or "").casefold()

    for excluded in EXCLUDED_ENTITY_KEYS:
        if translation_key == excluded:
            return True
        if unique_id.endswith(f"_{excluded}") or unique_id == excluded:
            return True
        if object_id.endswith(f"_{excluded}") or object_id == excluded:
            return True
    return False


def discover_jbl_capabilities(hass: HomeAssistant, device_id: str) -> JblCapabilities:
    """Discover SH1FT-W/jbl-bar entities dynamically via entity_registry."""
    registry = er.async_get(hass)
    entries = er.async_entries_for_device(
        registry,
        device_id,
        include_disabled_entities=False,
    )

    eq_bands: dict[int, str] = {}
    smart_mode: str | None = None
    sound_mode: str | None = None
    power: str | None = None
    source: str | None = None
    play_medium: str | None = None
    audio_format: str | None = None
    media_player: str | None = None

    for entry in entries:
        if _is_excluded_entry(entry):
            continue
        domain = entry.domain
        uid = entry.unique_id.casefold()
        tkey = (entry.translation_key or "").casefold()

        if domain == "number" and tkey == "eq_band":
            for hz in EQ_BANDS:
                if uid.endswith(f"_eq_{hz}"):
                    eq_bands[hz] = entry.entity_id
                    break
        elif domain == "switch" and (
            uid.endswith("_smart_mode") or tkey == "smart_mode"
        ):
            smart_mode = entry.entity_id
        elif domain == "select" and (
            uid.endswith("_sound_mode") or tkey == "sound_mode"
        ):
            sound_mode = entry.entity_id
        elif domain == "switch" and (uid.endswith("_power") or tkey == "power"):
            power = entry.entity_id
        elif domain == "sensor" and (uid.endswith("_source") or tkey == "source"):
            source = entry.entity_id
        elif domain == "sensor" and (
            uid.endswith("_play_medium") or tkey == "play_medium"
        ):
            play_medium = entry.entity_id
        elif domain == "sensor" and (
            uid.endswith("_audio_format") or tkey == "audio_format"
        ):
            audio_format = entry.entity_id
        elif domain == "media_player" and media_player is None:
            media_player = entry.entity_id

    return JblCapabilities(
        device_id=device_id,
        eq_bands=MappingProxyType(eq_bands),
        smart_mode=smart_mode,
        sound_mode=sound_mode,
        power=power,
        source=source,
        play_medium=play_medium,
        audio_format=audio_format,
        media_player=media_player,
    )


def _read_state_str(hass: HomeAssistant, entity_id: str | None) -> str | None:
    if entity_id is None:
        return None
    state = hass.states.get(entity_id)
    if state is None:
        return None
    val = state.state.strip().casefold()
    if not val or val in _UNAVAILABLE_STATES:
        return None
    return val


def _read_raw_str(hass: HomeAssistant, entity_id: str | None) -> str | None:
    if entity_id is None:
        return None
    state = hass.states.get(entity_id)
    if state is None:
        return None
    val = state.state.strip()
    if not val or val.casefold() in _UNAVAILABLE_STATES:
        return None
    return val


class JblSoundbarAdapter:
    """Serialized, lock-protected writer for SH1FT-W/jbl-bar entities."""

    def __init__(
        self,
        hass: HomeAssistant,
        capabilities: JblCapabilities,
        *,
        write_spacing_s: float = WRITE_SPACING_S,
    ) -> None:
        """Initialize adapter with dedicated write lock."""
        self._hass = hass
        self._caps = capabilities
        self._write_spacing_s = write_spacing_s
        self._lock = asyncio.Lock()

    @property
    def capabilities(self) -> JblCapabilities:
        """Return resolved JBL entity capabilities."""
        return self._caps

    def read_power_state(self) -> str | None:
        """Return 'on', 'off', or None if unavailable; 'on' if entity absent."""
        if self._caps.power is None:
            return "on"
        return _read_state_str(self._hass, self._caps.power)

    def read_source(self) -> str | None:
        """Return current source sensor raw string or None if unavailable."""
        return _read_raw_str(self._hass, self._caps.source)

    def read_play_medium(self) -> str | None:
        """Return current play_medium sensor raw string or None if unavailable."""
        return _read_raw_str(self._hass, self._caps.play_medium)

    def read_effective_source(self) -> str | None:
        """Prefer enabled play_medium sensor (captures network streams) over source."""
        play_medium = self.read_play_medium()
        if play_medium is not None:
            return play_medium
        return self.read_source()

    def read_audio_format(self) -> str | None:
        """Return current audio_format sensor raw string or None."""
        return _read_raw_str(self._hass, self._caps.audio_format)

    def read_smart_mode(self) -> bool | None:
        """Return smart_mode bool or None if unknown/unavailable."""
        val = _read_state_str(self._hass, self._caps.smart_mode)
        if val == "on":
            return True
        if val == "off":
            return False
        return None

    def read_sound_mode(self) -> tuple[str | None, tuple[str, ...]]:
        """Return (current_option_lower, raw_options) for sound_mode."""
        if self._caps.sound_mode is None:
            return None, ()
        state = self._hass.states.get(self._caps.sound_mode)
        if state is None:
            return None, ()
        raw_opts = state.attributes.get("options")
        options = (
            tuple(str(opt) for opt in raw_opts)
            if isinstance(raw_opts, (list, tuple))
            else ()
        )
        val = state.state.strip().casefold()
        current = None if (not val or val in _UNAVAILABLE_STATES) else val
        return current, options

    def read_eq_band(self, hz: int) -> float | None:
        """Return current EQ band gain in dB or None if unknown/unavailable."""
        entity_id = self._caps.eq_bands.get(hz)
        val = _read_state_str(self._hass, entity_id)
        if val is None:
            return None
        try:
            parsed = float(val)
        except ValueError:
            return None
        return parsed if math.isfinite(parsed) else None

    def matches_profile(self, profile: AcousticProfile) -> bool:
        """Return True if current soundbar state matches profile within step."""
        diff = self.compute_diff(profile)
        return diff is not None and diff.is_empty

    def _compute_mode_diff(
        self, target: AcousticProfile
    ) -> tuple[bool | None, str | None] | None:
        """Compute (smart_mode_update, sound_mode_option) or None if unavailable."""
        if self._caps.sound_mode is not None and target.smart_mode is False:
            current_opt, raw_options = self.read_sound_mode()
            if current_opt is None:
                return None
            music_opt = next(
                (
                    opt
                    for opt in raw_options
                    if opt.strip().casefold() == SOUND_MODE_MUSIC
                ),
                None,
            )
            if music_opt is not None:
                if current_opt != SOUND_MODE_MUSIC:
                    return None, music_opt
                if self._caps.smart_mode is not None:
                    current_smart = self.read_smart_mode()
                    if current_smart is None:
                        return None
                    if current_smart:
                        return None, music_opt
                return None, None

        if self._caps.smart_mode is None:
            return None, None
        current_smart = self.read_smart_mode()
        if current_smart is None:
            return None
        smart_update = target.smart_mode if current_smart != target.smart_mode else None
        return smart_update, None

    def compute_diff(self, target: AcousticProfile) -> ProfileDiff | None:
        """Compute minimal diff against current HA state, or None if unavailable."""
        mode_diff = self._compute_mode_diff(target)
        if mode_diff is None:
            return None
        smart_update, sound_mode_option = mode_diff

        eq_updates: list[tuple[int, str, float]] = []
        readable_bands = 0
        for hz in EQ_BANDS:
            entity_id = self._caps.eq_bands.get(hz)
            if entity_id is None:
                continue
            current_db = self.read_eq_band(hz)
            if current_db is None:
                continue
            readable_bands += 1
            target_db = target.bands_db[hz]
            if abs(target_db - current_db) >= EQ_STEP_DB:
                eq_updates.append((hz, entity_id, target_db))

        if readable_bands == 0:
            return None

        return ProfileDiff(
            smart_mode=smart_update,
            eq_updates=tuple(eq_updates),
            sound_mode_option=sound_mode_option,
        )

    async def async_apply_profile(
        self,
        target: AcousticProfile,
        *,
        dry_run: bool,
        is_cancelled: Callable[[], bool] | None = None,
        from_cache: bool = False,
        on_write: Callable[[], None] | None = None,
    ) -> ApplyResult:
        """Apply profile differential serially under an asyncio.Lock."""
        async with self._lock:
            power = self.read_power_state()
            if power == "off":
                return ApplyResult(0, False, 0, DecisionReason.SOUNDBAR_OFF)
            if power is None:
                return ApplyResult(0, False, 0, DecisionReason.SOUNDBAR_UNAVAILABLE)

            diff = self.compute_diff(target)
            if diff is None:
                return ApplyResult(0, False, 0, DecisionReason.SOUNDBAR_UNAVAILABLE)
            if diff.is_empty:
                reason = (
                    DecisionReason.CACHE_HIT_NOOP
                    if from_cache
                    else DecisionReason.NO_DIFF_NOOP
                )
                return ApplyResult(0, True, 0, reason)

            if dry_run:
                _LOGGER.info(
                    "Dry-run: would apply %s (%s updates: sound_mode=%s, "
                    "smart_mode=%s, eq=%s)",
                    target.profile_id.value,
                    diff.count,
                    diff.sound_mode_option,
                    diff.smart_mode,
                    [(hz, val) for hz, _, val in diff.eq_updates],
                )
                return ApplyResult(
                    0, True, diff.count, DecisionReason.DRY_RUN_WOULD_APPLY
                )

            return await self._execute_diff(diff, is_cancelled, on_write)

    async def _execute_diff(
        self,
        diff: ProfileDiff,
        is_cancelled: Callable[[], bool] | None,
        on_write: Callable[[], None] | None,
    ) -> ApplyResult:
        """Execute mode and EQ updates in firmware-safe order.

        Music (smart_mode=False / sound_mode='music'): switch mode first, then
        write ascending EQ bands. Cinema (smart_mode=True): zero EQ bands first,
        then enable smart_mode last.
        """
        mode_op: tuple[str, str, dict[str, object]] | None = None
        if diff.sound_mode_option is not None and self._caps.sound_mode is not None:
            mode_op = (
                "select",
                "select_option",
                {
                    "entity_id": self._caps.sound_mode,
                    "option": diff.sound_mode_option,
                },
            )
        elif diff.smart_mode is not None and self._caps.smart_mode is not None:
            service = "turn_on" if diff.smart_mode else "turn_off"
            mode_op = ("switch", service, {"entity_id": self._caps.smart_mode})

        eq_ops: list[tuple[str, str, dict[str, object]]] = [
            ("number", "set_value", {"entity_id": entity_id, "value": value})
            for _hz, entity_id, value in diff.eq_updates
        ]

        operations: list[tuple[str, str, dict[str, object]]] = []
        if diff.smart_mode is True:
            operations.extend(eq_ops)
            if mode_op is not None:
                operations.append(mode_op)
        else:
            if mode_op is not None:
                operations.append(mode_op)
            operations.extend(eq_ops)

        writes_attempted = 0
        for idx, (domain, service, data) in enumerate(operations):
            if is_cancelled is not None and is_cancelled():
                return ApplyResult(
                    writes_attempted,
                    False,
                    diff.count,
                    DecisionReason.DEBOUNCED,
                )
            if idx > 0 and self._write_spacing_s > 0:
                await asyncio.sleep(self._write_spacing_s)
                if is_cancelled is not None and is_cancelled():
                    return ApplyResult(
                        writes_attempted,
                        False,
                        diff.count,
                        DecisionReason.DEBOUNCED,
                    )
            if on_write is not None:
                on_write()
            writes_attempted += 1
            try:
                await self._hass.services.async_call(
                    domain,
                    service,
                    data,
                    blocking=True,
                )
            except (HomeAssistantError, TimeoutError, OSError, RuntimeError) as err:
                _LOGGER.warning(
                    "JBL write failed on %s.%s %s: %s", domain, service, data, err
                )
                return ApplyResult(
                    writes_attempted,
                    False,
                    diff.count,
                    DecisionReason.WRITE_ERROR_UNCONVERGED,
                    error=str(err),
                )

        return ApplyResult(writes_attempted, True, diff.count, DecisionReason.APPLIED)
