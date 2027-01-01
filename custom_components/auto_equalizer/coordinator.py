"""Four-mode FSM coordinator orchestrating AutoEqualizer decisions and writes."""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Callable, Coroutine, Mapping
from dataclasses import dataclass, field
from typing import Any

from homeassistant.core import Event, EventStateChangedData, HomeAssistant
from homeassistant.helpers.dispatcher import async_dispatcher_send

from .adapter_jbl import ApplyResult, JblSoundbarAdapter
from .cache import ClassificationCache
from .classifier import AiTaskClassifier
from .const import (
    CINEMA_RETRY_DELAY_S,
    DEBOUNCE_COALESCE_S,
    DEFAULT_DEBOUNCE_MISS_S,
    ECHO_SETTLE_S,
    MANUAL_PROFILE_AUTO,
    POST_WAKE_GRACE_S,
    SESSION_IDLE_TIMEOUT_S,
    SHARED_VIDEO_PAUSE_GRACE_S,
    SIGNAL_STATE_UPDATED,
    ActiveProfile,
    DecisionReason,
    DurableMode,
    HardwareProfile,
    ProfileId,
)
from .profiles import AcousticProfile, apply_profile_overrides, get_profiles
from .trigger import (
    NormalizedTrack,
    PlayerSnapshot,
    extract_snapshot,
    is_audio_content_type,
    is_music_eligible,
    is_video_source,
    normalize_source,
    normalize_track,
)

_LOGGER = logging.getLogger(__name__)
_UNAVAILABLE_STATES = frozenset({"unknown", "unavailable"})
_TERMINAL_PLAYER_STATES = frozenset({"idle", "off", "standby", "unavailable"})


@dataclass(frozen=True, slots=True)
class CoordinatorConfig:
    """Immutable snapshot of ConfigEntry options for a coordinator instance."""

    source_media_players: tuple[str, ...]
    video_sources: tuple[str, ...]
    allow_music_on_video_sources: frozenset[str]
    debounce_miss_s: float = float(DEFAULT_DEBOUNCE_MISS_S)
    restore_cinema: bool = True
    hardware_profile: HardwareProfile = HardwareProfile.SUBWOOFER
    profile_overrides: Mapping[str, Mapping[str, float]] = field(default_factory=dict)


class AutoEqualizerCoordinator:
    """Orchestrates the 4-mode FSM, cancellable decision task, and JBL writes."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        config: CoordinatorConfig,
        adapter: JblSoundbarAdapter,
        cache: ClassificationCache,
        classifier: AiTaskClassifier,
        *,
        monotonic_fn: Callable[[], float] = time.monotonic,
        coalesce_s: float = DEBOUNCE_COALESCE_S,
        echo_settle_s: float = ECHO_SETTLE_S,
        post_wake_grace_s: float = POST_WAKE_GRACE_S,
        shared_video_pause_grace_s: float = SHARED_VIDEO_PAUSE_GRACE_S,
        session_idle_timeout_s: float = float(SESSION_IDLE_TIMEOUT_S),
        cinema_retry_delay_s: float = CINEMA_RETRY_DELAY_S,
    ) -> None:
        """Initialize coordinator in passive IDLE mode."""
        self.hass = hass
        self.entry_id = entry_id
        self.config = config
        self.adapter = adapter
        self.cache = cache
        self.classifier = classifier
        self._profiles = apply_profile_overrides(
            get_profiles(config.hardware_profile),
            config.profile_overrides,
        )

        self._monotonic = monotonic_fn
        self._coalesce_s = coalesce_s
        self._echo_settle_s = echo_settle_s
        self._post_wake_grace_s = post_wake_grace_s
        self._shared_video_pause_grace_s = shared_video_pause_grace_s
        self._session_idle_timeout_s = session_idle_timeout_s
        self._cinema_retry_delay_s = cinema_retry_delay_s
        self._signal = f"{SIGNAL_STATE_UPDATED}_{entry_id}"

        self._enabled = True
        self._dry_run = True
        self._shutting_down = False
        self._mode = DurableMode.IDLE
        self._active_profile = ActiveProfile.NONE
        self._manual_profile: ProfileId | None = None
        self._pending_manual_gen: int | None = None
        self._expected_profile: AcousticProfile | None = None
        self._last_reason = DecisionReason.NO_DIFF_NOOP
        self._last_source = "none"
        self._last_latency_ms = 0
        self._cache_hits = 0
        self._last_error: str | None = None

        self._last_snapshots: dict[str, PlayerSnapshot] = {}
        self._last_track_key: str | None = None
        self._last_power: str | None = None
        self._last_effective_source: str | None = None

        self._generation_id = 0
        self._settle_until = 0.0
        self._post_wake_grace_until = 0.0
        self._decision_task: asyncio.Task[None] | None = None
        self._bg_tasks: set[asyncio.Task[None]] = set()
        self._idle_handle: asyncio.TimerHandle | None = None
        self._pause_grace_handle: asyncio.TimerHandle | None = None
        self._wake_reconcile_handle: asyncio.TimerHandle | None = None

    @property
    def signal_name(self) -> str:
        """Dispatcher signal emitted whenever exposed entity state changes."""
        return self._signal

    @property
    def enabled(self) -> bool:
        """Whether AutoEqualizer is enabled."""
        return self._enabled

    @property
    def dry_run(self) -> bool:
        """Whether AutoEqualizer simulates decisions without writing to JBL."""
        return self._dry_run

    @property
    def mode(self) -> DurableMode:
        """Current durable FSM mode."""
        return self._mode

    @property
    def active_profile(self) -> ActiveProfile:
        """Current active acoustic profile state."""
        return self._active_profile

    @property
    def manual_profile_option(self) -> str:
        """Option exposed by select.autoequalizer_profile."""
        if (
            self._mode == DurableMode.MANUAL_OVERRIDE
            and self._manual_profile is not None
        ):
            return self._manual_profile.value
        return MANUAL_PROFILE_AUTO

    @property
    def last_decision_reason(self) -> DecisionReason:
        """Most recent decision reason."""
        return self._last_reason

    @property
    def last_source(self) -> str:
        """Origin of last classification ('cache', 'ai_task', 'system', 'none')."""
        return self._last_source

    @property
    def last_latency_ms(self) -> int:
        """Latency of the most recent classification in milliseconds."""
        return self._last_latency_ms

    @property
    def cache_hits(self) -> int:
        """Cumulative cache hits since startup."""
        return self._cache_hits

    @property
    def last_error(self) -> str | None:
        """Last error string, cleared on the next successful operation."""
        return self._last_error

    @property
    def diagnostic_attributes(self) -> dict[str, Any]:
        """Volatile unrecorded attributes for sensor.auto_equalizer_mode."""
        return {
            "last_decision_reason": self._last_reason.value,
            "last_source": self._last_source,
            "last_latency_ms": self._last_latency_ms,
            "cache_hits": self._cache_hits,
            "last_error": self._last_error,
        }

    def initialize_snapshots(self) -> None:
        """Seed snapshots from current hass.states without emitting any write."""
        for entity_id in self.config.source_media_players:
            state = self.hass.states.get(entity_id)
            self._last_snapshots[entity_id] = extract_snapshot(entity_id, state)
        self._last_power = self.adapter.read_power_state()
        self._last_effective_source = normalize_source(
            self.adapter.read_effective_source()
        )

    def _has_manual_profile_lock(self) -> bool:
        """Return True when a manual profile selection is active or in flight."""
        return (
            self._mode == DurableMode.MANUAL_OVERRIDE
            and self._manual_profile is not None
        ) or (
            self._pending_manual_gen is not None
            and self._pending_manual_gen == self._generation_id
        )

    def set_enabled(self, enabled: bool) -> None:
        """Enable or disable AutoEqualizer, cancelling work when disabled."""
        if self._enabled == enabled:
            return
        self._enabled = enabled
        if not enabled:
            self._cancel_all_timers()
            self._cancel_all_tasks()
            self._bump_generation()
            self._pending_manual_gen = None
            self._expected_profile = None
            self._manual_profile = None
            self._mode = DurableMode.IDLE
            self._last_reason = DecisionReason.DISABLED_NOOP
            self._notify()
            return

        if self._last_reason == DecisionReason.DISABLED_NOOP:
            self._last_reason = DecisionReason.NO_DIFF_NOOP
        self._notify()
        if not self._shutting_down:
            eligible = self._active_eligible_music()
            if eligible is not None:
                self._schedule_music_decision(eligible, immediate=True)

    def set_dry_run(self, dry_run: bool) -> None:
        """Toggle dry-run mode; enabling it disarms expected_profile."""
        if self._dry_run == dry_run:
            return
        self._dry_run = dry_run
        if dry_run:
            self._cancel_handle("_wake_reconcile_handle")
            self._bump_generation()
            self._expected_profile = None
        self._notify()

    async def async_handle_media_player_event(
        self,
        event: Event[EventStateChangedData],
    ) -> None:
        """Handle state changes from configured media_player entities."""
        if self._shutting_down:
            return
        entity_id = event.data["entity_id"]
        if entity_id not in self.config.source_media_players:
            return
        new_snap = extract_snapshot(entity_id, event.data["new_state"])
        old_snap = self._last_snapshots.get(entity_id)
        if old_snap == new_snap:
            return
        self._last_snapshots[entity_id] = new_snap

        if not self._enabled:
            return

        await self._evaluate_media_change(entity_id, old_snap, new_snap)

    async def _evaluate_media_change(
        self,
        entity_id: str,
        old_snap: PlayerSnapshot | None,
        new_snap: PlayerSnapshot,
    ) -> None:
        eligible = self._active_eligible_music()
        if eligible is not None:
            if not (
                self._has_manual_profile_lock()
                and self.adapter.read_power_state() == "off"
            ):
                self._cancel_handle("_idle_handle")
            self._cancel_handle("_pause_grace_handle")
            if (
                self._mode != DurableMode.MANUAL_OVERRIDE
                and not self._has_manual_profile_lock()
            ):
                self._schedule_music_decision(eligible, immediate=False)
            return

        if self._is_video_active():
            if self._has_manual_profile_lock():
                return
            is_shared = entity_id in self.config.allow_music_on_video_sources
            if is_shared and self._pause_grace_handle is not None:
                if new_snap.state in _TERMINAL_PLAYER_STATES or not (
                    is_audio_content_type(
                        new_snap.content_type,
                        is_tv=(new_snap.device_class == "tv"),
                    )
                ):
                    await self._enter_movie_passive(verify_video=True)
                return
            if (
                old_snap is not None
                and old_snap.state == "playing"
                and new_snap.state == "paused"
                and is_shared
                and self._mode
                in (DurableMode.MUSIC_ACTIVE, DurableMode.MANUAL_OVERRIDE)
            ):
                self._schedule_shared_video_pause_grace()
                return
            if self._pause_grace_handle is not None:
                return
            await self._enter_movie_passive(verify_video=True)
            return

        if (
            self._mode in (DurableMode.MUSIC_ACTIVE, DurableMode.MANUAL_OVERRIDE)
            and not self._has_manual_profile_lock()
        ):
            self._schedule_session_idle_timeout()

    async def async_handle_jbl_event(
        self,
        event: Event[EventStateChangedData],
    ) -> None:
        """Handle state changes from watched SH1FT-W/jbl-bar entities."""
        if not self._enabled or self._shutting_down:
            return
        entity_id = event.data["entity_id"]
        old_state = event.data["old_state"]
        new_state = event.data["new_state"]
        old_val = old_state.state if old_state else None
        new_val = new_state.state if new_state else None
        caps = self.adapter.capabilities

        if entity_id == caps.power:
            await self._handle_power_change(old_val, new_val)
            return

        if entity_id in (caps.source, caps.play_medium, caps.audio_format):
            await self._handle_source_or_format_change(
                entity_id=entity_id,
                is_source_change=(entity_id in (caps.source, caps.play_medium)),
                old_val=old_val,
                new_val=new_val,
            )
            return

        if (
            entity_id == caps.smart_mode
            or entity_id == caps.sound_mode
            or entity_id in caps.eq_bands.values()
        ):
            await self._handle_audio_param_change(old_val, new_val)

    async def _handle_power_change(
        self,
        old_val: str | None,
        new_val: str | None,
    ) -> None:
        old_norm = (old_val or "").strip().casefold()
        new_norm = (new_val or "").strip().casefold()
        prev_power = self._last_power
        current_power = self.adapter.read_power_state()
        if current_power is not None:
            self._last_power = current_power

        if new_norm == "off":
            self._cancel_handle("_wake_reconcile_handle")
            self._bump_generation()
            if self._mode == DurableMode.MOVIE_PASSIVE:
                self._mode = DurableMode.IDLE
                self._notify()
            elif self._mode in (DurableMode.MUSIC_ACTIVE, DurableMode.MANUAL_OVERRIDE):
                self._schedule_session_idle_timeout()
            return

        if new_norm == "on" and (old_norm == "off" or prev_power == "off"):
            self._cancel_handle("_idle_handle")
            self._post_wake_grace_until = self._monotonic() + self._post_wake_grace_s
            self._schedule_wake_reconcile()
        elif new_norm == "on" and old_norm in _UNAVAILABLE_STATES:
            self._maybe_schedule_unconverged_recovery()

    def _is_play_medium_shadowing_source(self) -> bool:
        """Return True while play_medium is active or temporarily unavailable."""
        if self.adapter.read_play_medium() is not None:
            return True
        play_medium_id = self.adapter.capabilities.play_medium
        if not play_medium_id:
            return False
        state = self.hass.states.get(play_medium_id)
        return state is not None and state.state.strip().casefold() == "unavailable"

    async def _handle_source_or_format_change(
        self,
        *,
        entity_id: str,
        is_source_change: bool,
        old_val: str | None,
        new_val: str | None,
    ) -> None:
        # When play_medium is active or temporarily unavailable, caps.source is
        # shadowed and cannot drive effective source transitions.
        is_effective_source_change = is_source_change and not (
            entity_id == self.adapter.capabilities.source
            and self._is_play_medium_shadowing_source()
        )
        source_changed = False
        if is_effective_source_change:
            old_src = normalize_source(old_val)
            new_src = normalize_source(new_val)
            if (
                entity_id == self.adapter.capabilities.play_medium
                and new_src is None
                and (new_val or "").strip().casefold() != "unavailable"
            ):
                new_src = normalize_source(self.adapter.read_effective_source())
            if self._last_effective_source is None and old_src is not None:
                self._last_effective_source = old_src
            prev_src = self._last_effective_source
            if new_src is not None:
                self._last_effective_source = new_src
            source_changed = (
                new_src is not None and prev_src is not None and new_src != prev_src
            )

        eligible = self._active_eligible_music()
        if eligible is not None:
            self._cancel_handle("_pause_grace_handle")
            if not (
                self._has_manual_profile_lock()
                and self.adapter.read_power_state() == "off"
            ):
                self._cancel_handle("_idle_handle")
            if source_changed and self._has_manual_profile_lock():
                self._cancel_handle("_idle_handle")
                self._bump_generation()
                self._manual_profile = None
                self._expected_profile = None
                self._mode = DurableMode.IDLE
                self._notify()
            if (
                self._mode in (DurableMode.MOVIE_PASSIVE, DurableMode.IDLE)
                and not self._has_manual_profile_lock()
            ):
                self._schedule_music_decision(eligible, immediate=False)
            return

        if self._is_video_active():
            if self._has_manual_profile_lock() and not source_changed:
                return
            if not is_effective_source_change and self._pause_grace_handle is not None:
                return
            await self._enter_movie_passive(verify_video=True)
            return

        if not is_effective_source_change:
            return

        if source_changed and (
            self._mode in (DurableMode.MOVIE_PASSIVE, DurableMode.MANUAL_OVERRIDE)
            or self._has_manual_profile_lock()
        ):
            self._reset_to_idle(DecisionReason.NO_DIFF_NOOP)

    async def _handle_audio_param_change(
        self,
        old_val: str | None,
        new_val: str | None,
    ) -> None:
        old_norm = (old_val or "").strip().casefold()
        new_norm = (new_val or "").strip().casefold()
        if new_norm in _UNAVAILABLE_STATES or not new_norm:
            return

        if old_norm in _UNAVAILABLE_STATES:
            self._maybe_schedule_unconverged_recovery()
            return

        if (
            self._mode != DurableMode.MUSIC_ACTIVE
            or self._dry_run
            or self._active_profile == ActiveProfile.UNCONVERGED
            or self._expected_profile is None
            or self._has_manual_profile_lock()
            or self.adapter.read_power_state() != "on"
        ):
            return

        now = self._monotonic()
        if now < self._settle_until or now < self._post_wake_grace_until:
            return

        if not self.adapter.matches_profile(self._expected_profile):
            self._cancel_decision_task()
            self._cancel_handle("_wake_reconcile_handle")
            self._bump_generation()
            self._mode = DurableMode.MANUAL_OVERRIDE
            self._last_reason = DecisionReason.MANUAL_OVERRIDE_ACTIVE
            self._notify()

    def _maybe_schedule_unconverged_recovery(self) -> None:
        if (
            self._dry_run
            or self._has_manual_profile_lock()
            or self.adapter.read_power_state() != "on"
        ):
            return
        if self._mode == DurableMode.MUSIC_ACTIVE and (
            self._active_profile == ActiveProfile.UNCONVERGED
            or (
                self._expected_profile is not None
                and not self.adapter.matches_profile(self._expected_profile)
            )
        ):
            self._schedule_wake_reconcile()
        elif (
            self._mode == DurableMode.MOVIE_PASSIVE
            and self._active_profile == ActiveProfile.UNCONVERGED
            and self.config.restore_cinema
        ):
            generation = self._bump_generation()
            self._spawn_bg_task(self._restore_cinema_profile(generation))

    async def async_reset_override(self) -> None:
        """Clear manual override and re-evaluate immediately if active."""
        if not self._enabled or self._shutting_down:
            return
        self._cancel_decision_task()
        self._cancel_handle("_idle_handle")
        self._cancel_handle("_wake_reconcile_handle")
        self._bump_generation()
        self._manual_profile = None
        if self._mode == DurableMode.MANUAL_OVERRIDE:
            self._mode = DurableMode.IDLE
        self._last_reason = DecisionReason.MANUAL_RESET

        eligible = self._active_eligible_music()
        if eligible is not None:
            self._notify()
            self._schedule_music_decision(eligible, immediate=True)
            return

        if self._is_video_active() and self.adapter.read_power_state() == "on":
            await self._enter_movie_passive(verify_video=True)
            return

        self._notify()

    async def async_select_profile(self, option: str) -> None:
        """Force a manual acoustic profile or return to automatic mode."""
        if not self._enabled or self._shutting_down:
            return
        if option == MANUAL_PROFILE_AUTO:
            await self.async_reset_override()
            return

        target_id = ProfileId(option)
        profile = self._profiles[target_id]

        power = self.adapter.read_power_state()
        if power == "off":
            self._last_source = "manual"
            self._last_latency_ms = 0
            self._last_reason = DecisionReason.SOUNDBAR_OFF
            self._last_error = None
            self._notify()
            return
        if power != "on" or self.adapter.compute_diff(profile) is None:
            self._last_source = "manual"
            self._last_latency_ms = 0
            self._last_reason = DecisionReason.SOUNDBAR_UNAVAILABLE
            self._last_error = None
            self._notify()
            return

        self._cancel_decision_task()
        self._cancel_handle("_idle_handle")
        self._cancel_handle("_pause_grace_handle")
        self._cancel_handle("_wake_reconcile_handle")
        generation = self._bump_generation()
        self._pending_manual_gen = generation
        try:
            result = await self._apply_with_settle(profile, generation)
        finally:
            if self._pending_manual_gen == generation:
                self._pending_manual_gen = None
        if not self._is_generation_active(generation):
            return

        self._last_source = "manual"
        self._last_latency_ms = 0
        self._last_reason = result.reason
        if result.succeeded:
            self._mode = DurableMode.MANUAL_OVERRIDE
            self._manual_profile = target_id
            self._expected_profile = None
            self._active_profile = ActiveProfile(target_id.value)
            self._last_error = None
        elif result.reason == DecisionReason.WRITE_ERROR_UNCONVERGED:
            self._mode = DurableMode.MANUAL_OVERRIDE
            self._manual_profile = target_id
            self._expected_profile = None
            self._active_profile = ActiveProfile.UNCONVERGED
            self._last_error = result.error
        elif result.reason in (
            DecisionReason.SOUNDBAR_OFF,
            DecisionReason.SOUNDBAR_UNAVAILABLE,
        ):
            self._last_error = None
        self._notify()

    async def async_invalidate_current_cache(self) -> None:
        """Invalidate current track cache entry and re-evaluate when active."""
        if not self._enabled or self._shutting_down or not self._last_track_key:
            _LOGGER.debug(
                "Cache invalidation ignored in mode=%s enabled=%s",
                self._mode.value,
                self._enabled,
            )
            return
        self.cache.invalidate(self._last_track_key)
        self.classifier.invalidate_negative(self._last_track_key)
        self._last_reason = DecisionReason.CACHE_INVALIDATED
        self._notify()

        eligible = self._active_eligible_music()
        if (
            eligible is not None
            and not self._has_manual_profile_lock()
            and self._mode
            in (
                DurableMode.MUSIC_ACTIVE,
                DurableMode.IDLE,
            )
        ):
            self._schedule_music_decision(eligible, immediate=True)

    async def async_shutdown(self) -> None:
        """Cancel all background tasks and timers cleanly."""
        self._shutting_down = True
        self._cancel_all_timers()
        self._cancel_all_tasks()

    def _active_eligible_music(self) -> PlayerSnapshot | None:
        return is_music_eligible(
            self._last_snapshots,
            self.config.source_media_players,
            self.adapter.read_effective_source(),
            self.config.video_sources,
            self.config.allow_music_on_video_sources,
        )

    def _is_video_active(self) -> bool:
        return is_video_source(
            self._last_snapshots,
            self.config.source_media_players,
            self.adapter.read_effective_source(),
            self.adapter.read_audio_format(),
            self.config.video_sources,
            self.config.allow_music_on_video_sources,
        )

    def _arm_settle_window(self) -> None:
        self._settle_until = self._monotonic() + self._echo_settle_s

    def _bump_generation(self) -> int:
        self._cancel_decision_task()
        self._generation_id += 1
        return self._generation_id

    def _spawn_bg_task(self, coro: Coroutine[Any, Any, None]) -> asyncio.Task[None]:
        task = self.hass.async_create_task(coro)
        self._bg_tasks.add(task)
        task.add_done_callback(self._bg_tasks.discard)
        return task

    def _schedule_music_decision(
        self,
        snapshot: PlayerSnapshot,
        *,
        immediate: bool,
    ) -> None:
        generation = self._bump_generation()
        self._decision_task = self.hass.async_create_task(
            self._run_music_decision(snapshot, generation, immediate=immediate),
            name=f"auto_equalizer_decision_{self.entry_id}_{generation}",
        )

    async def _run_music_decision(
        self,
        snapshot: PlayerSnapshot,
        generation: int,
        *,
        immediate: bool,
    ) -> None:
        if not immediate and self._coalesce_s > 0:
            await asyncio.sleep(self._coalesce_s)
        if not self._is_generation_active(generation):
            return

        track = normalize_track(snapshot)
        self._last_track_key = track.cache_key
        if track.is_empty or track.is_opaque:
            self._last_reason = DecisionReason.LOW_CONFIDENCE_NOOP
            self._last_source = "none"
            self._last_error = None
            self._notify()
            return

        cached = self.cache.get(track.cache_key)
        if cached is not None:
            self._cache_hits += 1
            self._last_source = "cache"
            self._last_latency_ms = 0
            await self._apply_music_profile(
                self._profiles[cached],
                generation,
                from_cache=True,
            )
            return

        if self.classifier.is_negatively_cached(track.cache_key):
            self._last_source = "cache"
            self._last_reason = DecisionReason.LOW_CONFIDENCE_NOOP
            self._last_error = None
            self._notify()
            return

        if not immediate:
            remaining = max(0.0, self.config.debounce_miss_s - self._coalesce_s)
            if remaining > 0:
                await asyncio.sleep(remaining)
        if not self._is_generation_active(generation):
            return

        await self._classify_and_apply(track, generation)

    async def _classify_and_apply(
        self,
        track: NormalizedTrack,
        generation: int,
    ) -> None:
        result = await self.classifier.async_classify(track)
        if not self._is_generation_active(generation):
            return

        self._last_source = "ai_task"
        self._last_latency_ms = result.latency_ms

        if result.reason != DecisionReason.APPLIED or result.profile_id is None:
            self._last_reason = result.reason
            if result.reason == DecisionReason.LOW_CONFIDENCE_NOOP:
                self._last_error = None
            elif result.error is not None and result.error != "cooldown_active":
                self._last_error = result.error
            self._notify()
            return

        self._last_error = None
        if track.cache_key is not None:
            self.cache.set(track.cache_key, result.profile_id)
        profile = self._profiles[ProfileId(result.profile_id.value)]
        await self._apply_music_profile(profile, generation, from_cache=False)

    async def _apply_music_profile(
        self,
        profile: AcousticProfile,
        generation: int,
        *,
        from_cache: bool,
    ) -> None:
        writes_attempted = 0
        try:
            result = await self.adapter.async_apply_profile(
                profile,
                dry_run=self._dry_run,
                is_cancelled=lambda: not self._is_generation_active(generation),
                from_cache=from_cache,
                on_write=self._arm_settle_window,
            )
            writes_attempted = result.writes_attempted
        finally:
            if writes_attempted > 0:
                self._arm_settle_window()

        if not self._is_generation_active(generation):
            return

        self._last_reason = result.reason
        if self._dry_run and result.succeeded:
            self._mode = DurableMode.MUSIC_ACTIVE
            self._active_profile = ActiveProfile(profile.profile_id.value)
            self._expected_profile = None
            self._last_error = None
        elif result.succeeded:
            self._mode = DurableMode.MUSIC_ACTIVE
            self._active_profile = ActiveProfile(profile.profile_id.value)
            self._expected_profile = profile
            self._last_error = None
        elif result.reason == DecisionReason.WRITE_ERROR_UNCONVERGED:
            self._mode = DurableMode.MUSIC_ACTIVE
            self._active_profile = ActiveProfile.UNCONVERGED
            self._expected_profile = profile
            self._last_error = result.error
        elif result.reason in (
            DecisionReason.SOUNDBAR_OFF,
            DecisionReason.SOUNDBAR_UNAVAILABLE,
        ):
            self._last_error = None
        self._notify()

    async def _enter_movie_passive(self, *, verify_video: bool = False) -> None:
        self._cancel_handle("_pause_grace_handle")
        self._cancel_handle("_idle_handle")
        self._cancel_handle("_wake_reconcile_handle")
        generation = self._bump_generation()

        # Yield one event-loop turn so same-poll DataUpdateCoordinator entity
        # updates (e.g. switch.*_power right after sensor.*_play_medium under
        # HA's eager_task_factory) finish writing to hass.states before acting.
        await asyncio.sleep(0)
        if not self._is_generation_active(generation):
            return
        if verify_video and (
            self._active_eligible_music() is not None or not self._is_video_active()
        ):
            return

        if self.adapter.read_power_state() == "off":
            self._manual_profile = None
            self._expected_profile = None
            self._mode = DurableMode.IDLE
            self._last_reason = DecisionReason.SOUNDBAR_OFF
            self._notify()
            return

        # Cancel again in case _handle_power_change("on") scheduled wake reconcile
        # during the same-poll yield above.
        self._cancel_handle("_wake_reconcile_handle")

        previous_mode = self._mode
        self._mode = DurableMode.MOVIE_PASSIVE
        self._manual_profile = None
        self._expected_profile = None
        self._last_reason = DecisionReason.MOVIE_GUARD_ACTIVE

        if (
            previous_mode != DurableMode.MOVIE_PASSIVE
            or self._active_profile == ActiveProfile.UNCONVERGED
        ) and self.config.restore_cinema:
            await self._restore_cinema_profile(generation)
        else:
            self._notify()

    async def _restore_cinema_profile(self, generation: int) -> None:
        if (
            not self._is_generation_active(generation)
            or self._mode != DurableMode.MOVIE_PASSIVE
        ):
            return
        cinema = self._profiles[ProfileId.CINEMA]
        result = await self._apply_with_settle(cinema, generation)
        if (
            not result.succeeded
            and result.reason == DecisionReason.WRITE_ERROR_UNCONVERGED
            and self.adapter.read_power_state() != "off"
        ):
            if self._cinema_retry_delay_s > 0:
                await asyncio.sleep(self._cinema_retry_delay_s)
            if (
                not self._is_generation_active(generation)
                or self._mode != DurableMode.MOVIE_PASSIVE
                or self.adapter.read_power_state() == "off"
            ):
                return
            result = await self._apply_with_settle(cinema, generation)

        if (
            not self._is_generation_active(generation)
            or self._mode != DurableMode.MOVIE_PASSIVE
        ):
            return

        if result.succeeded:
            self._active_profile = ActiveProfile.CINEMA
            self._last_error = None
            self._last_reason = DecisionReason.MOVIE_GUARD_ACTIVE
        elif result.reason == DecisionReason.SOUNDBAR_OFF or (
            result.reason == DecisionReason.WRITE_ERROR_UNCONVERGED
            and self.adapter.read_power_state() == "off"
        ):
            self._mode = DurableMode.IDLE
            self._last_error = None
            self._last_reason = DecisionReason.SOUNDBAR_OFF
        elif result.reason == DecisionReason.WRITE_ERROR_UNCONVERGED:
            self._active_profile = ActiveProfile.UNCONVERGED
            self._last_error = result.error
            self._last_reason = DecisionReason.MOVIE_GUARD_ACTIVE
            if self._monotonic() < self._post_wake_grace_until:
                self._schedule_wake_reconcile()
        elif result.reason == DecisionReason.SOUNDBAR_UNAVAILABLE:
            self._active_profile = ActiveProfile.UNCONVERGED
            self._last_error = None
            self._last_reason = DecisionReason.SOUNDBAR_UNAVAILABLE
            if self._monotonic() < self._post_wake_grace_until:
                self._schedule_wake_reconcile()
        else:
            self._last_reason = DecisionReason.MOVIE_GUARD_ACTIVE
        self._notify()

    async def _apply_with_settle(
        self,
        profile: AcousticProfile,
        generation: int | None = None,
    ) -> ApplyResult:
        writes_attempted = 0
        is_cancelled = (
            None
            if generation is None
            else (lambda: not self._is_generation_active(generation))
        )
        try:
            result = await self.adapter.async_apply_profile(
                profile,
                dry_run=self._dry_run,
                is_cancelled=is_cancelled,
                on_write=self._arm_settle_window,
            )
            writes_attempted = result.writes_attempted
            return result
        finally:
            if writes_attempted > 0:
                self._arm_settle_window()

    async def _reconcile_expected_profile(self) -> None:
        if (
            not self._enabled
            or self._shutting_down
            or self._has_manual_profile_lock()
            or self.adapter.read_power_state() != "on"
            or (self._decision_task is not None and not self._decision_task.done())
        ):
            return

        if self._mode == DurableMode.IDLE:
            if self._active_eligible_music() is None and self._is_video_active():
                await self._enter_movie_passive(verify_video=True)
            return

        if self._mode == DurableMode.MOVIE_PASSIVE:
            if (
                not self._dry_run
                and self._active_profile == ActiveProfile.UNCONVERGED
                and self.config.restore_cinema
            ):
                generation = self._bump_generation()
                await self._restore_cinema_profile(generation)
            return

        expected = self._expected_profile
        if (
            self._mode != DurableMode.MUSIC_ACTIVE
            or expected is None
            or self._active_eligible_music() is None
        ):
            return
        generation = self._bump_generation()
        result = await self._apply_with_settle(expected, generation)
        if (
            not self._is_generation_active(generation)
            or self._mode != DurableMode.MUSIC_ACTIVE
            or self._expected_profile is not expected
        ):
            return
        if result.succeeded:
            self._active_profile = ActiveProfile(expected.profile_id.value)
            self._last_error = None
            self._last_reason = result.reason
        elif result.reason == DecisionReason.WRITE_ERROR_UNCONVERGED:
            self._active_profile = ActiveProfile.UNCONVERGED
            self._last_error = result.error
            self._last_reason = result.reason
        self._notify()

    def _is_generation_active(self, generation: int) -> bool:
        return (
            generation == self._generation_id
            and self._enabled
            and not self._shutting_down
        )

    def _schedule_session_idle_timeout(self) -> None:
        self._cancel_handle("_idle_handle")
        self._idle_handle = self.hass.loop.call_later(
            self._session_idle_timeout_s,
            self._on_session_idle_timeout,
        )

    def _on_session_idle_timeout(self) -> None:
        self._idle_handle = None
        if not self._enabled or self._shutting_down:
            return
        self._reset_to_idle(DecisionReason.NO_DIFF_NOOP)

    def _schedule_shared_video_pause_grace(self) -> None:
        self._cancel_handle("_pause_grace_handle")
        self._pause_grace_handle = self.hass.loop.call_later(
            self._shared_video_pause_grace_s,
            self._on_shared_video_pause_expired,
        )

    def _on_shared_video_pause_expired(self) -> None:
        self._pause_grace_handle = None
        if not self._enabled or self._shutting_down:
            return
        if self._active_eligible_music() is None and self._is_video_active():
            self._spawn_bg_task(self._enter_movie_passive(verify_video=True))

    def _schedule_wake_reconcile(self) -> None:
        self._cancel_handle("_wake_reconcile_handle")
        self._wake_reconcile_handle = self.hass.loop.call_later(
            self._post_wake_grace_s,
            self._on_wake_reconcile,
        )

    def _on_wake_reconcile(self) -> None:
        self._wake_reconcile_handle = None
        if self._enabled and not self._shutting_down:
            self._spawn_bg_task(self._reconcile_expected_profile())

    def _reset_to_idle(self, reason: DecisionReason) -> None:
        self._cancel_decision_task()
        self._cancel_handle("_idle_handle")
        self._cancel_handle("_wake_reconcile_handle")
        self._bump_generation()
        self._manual_profile = None
        self._expected_profile = None
        self._mode = DurableMode.IDLE
        self._last_reason = reason
        self._notify()

    def _cancel_decision_task(self) -> None:
        if self._decision_task is not None and not self._decision_task.done():
            self._decision_task.cancel()
        self._decision_task = None

    def _cancel_all_tasks(self) -> None:
        self._cancel_decision_task()
        for task in list(self._bg_tasks):
            if not task.done():
                task.cancel()
        self._bg_tasks.clear()

    def _cancel_handle(self, attr: str) -> None:
        handle: asyncio.TimerHandle | None = getattr(self, attr)
        if handle is not None:
            handle.cancel()
            setattr(self, attr, None)

    def _cancel_all_timers(self) -> None:
        self._cancel_handle("_idle_handle")
        self._cancel_handle("_pause_grace_handle")
        self._cancel_handle("_wake_reconcile_handle")

    def _notify(self) -> None:
        async_dispatcher_send(self.hass, self._signal)
