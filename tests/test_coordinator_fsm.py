"""FSM and CUJ integration tests for AutoEqualizerCoordinator."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from typing import Any

import pytest
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError

from custom_components.auto_equalizer.adapter_jbl import (
    JblSoundbarAdapter,
    discover_jbl_capabilities,
)
from custom_components.auto_equalizer.cache import ClassificationCache
from custom_components.auto_equalizer.classifier import AiTaskClassifier
from custom_components.auto_equalizer.const import (
    DEFAULT_VIDEO_SOURCES,
    MANUAL_PROFILE_AUTO,
    ActiveProfile,
    DecisionReason,
    DurableMode,
    ProfileId,
)
from custom_components.auto_equalizer.coordinator import (
    AutoEqualizerCoordinator,
    CoordinatorConfig,
)

from .conftest import (
    FakeClock,
    ServiceRecorder,
    register_ai_task_mock,
    setup_jbl_device,
)


async def _build_coordinator(
    hass: HomeAssistant,
    *,
    dry_run: bool = False,
    restore_cinema: bool = True,
    source_players: tuple[str, ...] = ("media_player.spotify",),
    allow_music_on_video: frozenset[str] = frozenset(),
    ai_responses: Any = None,
    clock: FakeClock | None = None,
    profile_overrides: Mapping[str, Mapping[str, float]] | None = None,
) -> tuple[AutoEqualizerCoordinator, ServiceRecorder, list[dict[str, Any]], FakeClock]:
    device_id = await setup_jbl_device(hass)
    caps = discover_jbl_capabilities(hass, device_id)
    recorder = ServiceRecorder(hass)
    recorder.register()
    ai_calls = register_ai_task_mock(
        hass,
        ai_responses or {"profile_id": "classical_orchestral", "confidence": "high"},
    )
    fake_clock = clock or FakeClock()
    cache = ClassificationCache(hass, "fsm_test")
    await cache.async_load()
    classifier = AiTaskClassifier(hass, "ai_task.local_llm", monotonic_fn=fake_clock)
    adapter = JblSoundbarAdapter(hass, caps, write_spacing_s=0.0)
    config = CoordinatorConfig(
        source_media_players=source_players,
        video_sources=DEFAULT_VIDEO_SOURCES,
        allow_music_on_video_sources=allow_music_on_video,
        debounce_miss_s=0.02,
        restore_cinema=restore_cinema,
        profile_overrides=profile_overrides or {},
    )
    coordinator = AutoEqualizerCoordinator(
        hass,
        "fsm_test",
        config,
        adapter,
        cache,
        classifier,
        monotonic_fn=fake_clock,
        coalesce_s=0.01,
        echo_settle_s=22.0,
        post_wake_grace_s=0.05,
        shared_video_pause_grace_s=0.05,
        session_idle_timeout_s=0.1,
        cinema_retry_delay_s=0.01,
    )
    coordinator.set_dry_run(dry_run)
    coordinator.initialize_snapshots()
    return coordinator, recorder, ai_calls, fake_clock


async def _emit_state(
    hass: HomeAssistant,
    coordinator: AutoEqualizerCoordinator,
    entity_id: str,
    new_state: str,
    attrs: dict[str, Any] | None = None,
    *,
    is_jbl: bool = False,
) -> None:
    old = hass.states.get(entity_id)
    hass.states.async_set(entity_id, new_state, attrs or {})
    new = hass.states.get(entity_id)
    event: Event[EventStateChangedData] = Event(
        "state_changed",
        {"entity_id": entity_id, "old_state": old, "new_state": new},
    )
    if is_jbl:
        await coordinator.async_handle_jbl_event(event)
    else:
        await coordinator.async_handle_media_player_event(event)


async def test_startup_passivity_no_writes(hass: HomeAssistant) -> None:
    """Startup initializes snapshots without writing to soundbar."""
    hass.states.async_set(
        "media_player.spotify",
        "playing",
        {
            "media_artist": "Beethoven",
            "media_album_name": "Symphonies",
            "media_title": "1",
        },
    )
    coordinator, recorder, ai_calls, _ = await _build_coordinator(hass)
    assert coordinator.mode == DurableMode.IDLE
    assert coordinator.active_profile == ActiveProfile.NONE
    assert recorder.calls == []
    assert ai_calls == []
    await coordinator.async_shutdown()


async def test_cuj1_cuj2_cache_miss_then_hit_and_post_wake(
    hass: HomeAssistant,
) -> None:
    """CUJ 1 classifies and applies; CUJ 2 uses cache; wake reconciles smart_mode."""
    coordinator, recorder, ai_calls, _ = await _build_coordinator(hass)
    attrs = {
        "media_album_artist": "Karajan",
        "media_artist": "Berlin Phil",
        "media_album_name": "Symphony 9",
        "media_title": "Movement I",
    }
    await _emit_state(hass, coordinator, "media_player.spotify", "playing", attrs)
    await asyncio.sleep(0.06)

    assert coordinator.mode == DurableMode.MUSIC_ACTIVE
    assert coordinator.active_profile == ActiveProfile.CLASSICAL_ORCHESTRAL
    assert len(ai_calls) == 1
    assert len(recorder.calls) == 7

    recorder.calls.clear()
    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {**attrs, "media_title": "Movement II"},
    )
    await asyncio.sleep(0.05)
    assert len(ai_calls) == 1
    assert coordinator.cache_hits == 1
    assert recorder.calls == []
    assert coordinator.last_decision_reason == DecisionReason.CACHE_HIT_NOOP

    await _emit_state(
        hass, coordinator, "switch.jbl_bar_1000_power", "off", is_jbl=True
    )
    await _emit_state(hass, coordinator, "switch.jbl_bar_1000_power", "on", is_jbl=True)
    await _emit_state(
        hass, coordinator, "switch.jbl_bar_1000_smart_mode", "on", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE
    await asyncio.sleep(0.1)
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE
    assert len(recorder.calls) == 1
    assert recorder.calls[0][1] == "turn_off"
    await coordinator.async_shutdown()


async def test_cuj3_cuj4_manual_override_then_movie_restores_cinema(
    hass: HomeAssistant,
) -> None:
    """Settled manual change enters MANUAL_OVERRIDE; HDMI restores cinema."""
    coordinator, recorder, _, clock = await _build_coordinator(hass)
    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {
            "media_artist": "Miles",
            "media_album_name": "Kind of Blue",
            "media_title": "So What",
        },
    )
    await asyncio.sleep(0.06)
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE

    await _emit_state(
        hass, coordinator, "number.jbl_bar_1000_eq_125_hz", "-1.0", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE

    clock.advance(23.0)
    await _emit_state(
        hass, coordinator, "number.jbl_bar_1000_eq_125_hz", "-1.0", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    assert coordinator.last_decision_reason == DecisionReason.MANUAL_OVERRIDE_ACTIVE

    recorder.calls.clear()
    await _emit_state(hass, coordinator, "media_player.spotify", "paused")
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "HDMI1", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MOVIE_PASSIVE
    assert coordinator.active_profile == ActiveProfile.CINEMA
    assert coordinator.last_decision_reason == DecisionReason.MOVIE_GUARD_ACTIVE
    assert recorder.calls[-1][1] == "turn_on"
    assert all(call[0] == "number" for call in recorder.calls[:-1])
    await coordinator.async_shutdown()


async def test_restore_cinema_disabled_stays_passive(hass: HomeAssistant) -> None:
    """When restore_cinema=False, entering movie mode performs zero writes."""
    coordinator, recorder, _, _ = await _build_coordinator(hass, restore_cinema=False)
    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {"media_artist": "Artist", "media_album_name": "Album", "media_title": "T1"},
    )
    await asyncio.sleep(0.06)
    recorder.calls.clear()

    await _emit_state(hass, coordinator, "media_player.spotify", "idle")
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "TV", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MOVIE_PASSIVE
    assert recorder.calls == []
    await coordinator.async_shutdown()


async def test_shared_video_pause_grace(hass: HomeAssistant) -> None:
    """Short pause on shared video source does not immediately trigger cinema."""
    coordinator, recorder, _, _ = await _build_coordinator(
        hass,
        source_players=("media_player.apple_tv",),
        allow_music_on_video=frozenset({"media_player.apple_tv"}),
    )
    hass.states.async_set("sensor.jbl_bar_1000_source", "HDMI1")
    attrs = {
        "device_class": "tv",
        "media_content_type": "music",
        "media_artist": "Artist",
        "media_album_name": "Album",
        "media_title": "Track 1",
    }
    await _emit_state(hass, coordinator, "media_player.apple_tv", "playing", attrs)
    await asyncio.sleep(0.06)
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE

    recorder.calls.clear()
    await _emit_state(hass, coordinator, "media_player.apple_tv", "paused", attrs)
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE
    assert recorder.calls == []

    await asyncio.sleep(0.1)
    assert coordinator.mode == DurableMode.MOVIE_PASSIVE
    assert coordinator.active_profile == ActiveProfile.CINEMA
    await coordinator.async_shutdown()


async def test_cuj5_llm_error_noop_and_cuj6_zapping(hass: HomeAssistant) -> None:
    """LLM error leaves soundbar untouched; rapid zapping applies only last track."""
    coordinator, recorder, ai_calls, _ = await _build_coordinator(
        hass,
        ai_responses=[
            HomeAssistantError("down"),
            {"profile_id": "jazz_acoustic", "confidence": "high"},
        ],
    )
    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {"media_artist": "A", "media_album_name": "B", "media_title": "1"},
    )
    await asyncio.sleep(0.06)
    assert coordinator.mode == DurableMode.IDLE
    assert coordinator.last_decision_reason == DecisionReason.API_ERROR_NOOP
    assert recorder.calls == []

    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {"media_artist": "C", "media_album_name": "D", "media_title": "2"},
    )
    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {"media_artist": "Miles", "media_album_name": "Sketches", "media_title": "3"},
    )
    await asyncio.sleep(0.08)
    assert len(ai_calls) == 2
    assert coordinator.active_profile == ActiveProfile.JAZZ_ACOUSTIC
    await coordinator.async_shutdown()


async def test_dry_run_caches_and_never_overrides(hass: HomeAssistant) -> None:
    """dry_run simulates decisions, caches result, and disables override."""
    coordinator, recorder, ai_calls, clock = await _build_coordinator(
        hass, dry_run=True
    )
    attrs = {"media_artist": "Bach", "media_album_name": "Suites", "media_title": "1"}
    await _emit_state(hass, coordinator, "media_player.spotify", "playing", attrs)
    await asyncio.sleep(0.06)
    assert coordinator.active_profile == ActiveProfile.CLASSICAL_ORCHESTRAL
    assert coordinator.last_decision_reason == DecisionReason.DRY_RUN_WOULD_APPLY
    assert recorder.calls == []

    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {**attrs, "media_title": "2"},
    )
    await asyncio.sleep(0.05)
    assert len(ai_calls) == 1
    assert coordinator.last_source == "cache"
    assert coordinator.last_decision_reason == DecisionReason.DRY_RUN_WOULD_APPLY

    clock.advance(30.0)
    await _emit_state(
        hass, coordinator, "number.jbl_bar_1000_eq_125_hz", "-5.0", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE
    await coordinator.async_shutdown()


async def test_disable_mid_flight_and_unconverged_recovery(hass: HomeAssistant) -> None:
    """Disabling cancels pending work; write error sets unconverged without override."""
    coordinator, recorder, _, clock = await _build_coordinator(hass)
    recorder.fail_on_call = 2

    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {"media_artist": "Artist", "media_album_name": "Album", "media_title": "1"},
    )
    await asyncio.sleep(0.06)
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE
    assert coordinator.active_profile == ActiveProfile.UNCONVERGED
    assert coordinator.last_decision_reason == DecisionReason.WRITE_ERROR_UNCONVERGED

    clock.advance(30.0)
    await _emit_state(
        hass, coordinator, "number.jbl_bar_1000_eq_125_hz", "-2.0", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE

    coordinator.set_enabled(False)
    assert coordinator.mode == DurableMode.IDLE
    assert coordinator.last_decision_reason == DecisionReason.DISABLED_NOOP

    coordinator.set_enabled(True)
    await asyncio.sleep(0.06)
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE
    assert isinstance(hass.states.get("media_player.spotify"), State)
    await coordinator.async_reset_override()
    await coordinator.async_invalidate_current_cache()
    await coordinator.async_shutdown()


async def test_audio_format_jitter_preserves_manual_override(
    hass: HomeAssistant,
) -> None:
    """Unrelated audio_format updates while paused must not clear MANUAL_OVERRIDE."""
    coordinator, _, _, clock = await _build_coordinator(hass)
    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {"media_artist": "Artist", "media_album_name": "Album", "media_title": "T1"},
    )
    await asyncio.sleep(0.06)
    clock.advance(23.0)
    await _emit_state(
        hass, coordinator, "number.jbl_bar_1000_eq_125_hz", "-1.0", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE

    await _emit_state(hass, coordinator, "media_player.spotify", "paused")
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_audio_format", "STEREO", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    await coordinator.async_shutdown()


async def test_dry_run_noop_does_not_arm_expected_profile(
    hass: HomeAssistant,
) -> None:
    """dry_run=True must not arm _expected_profile even on NO_DIFF_NOOP."""
    coordinator, _, _, clock = await _build_coordinator(
        hass,
        dry_run=True,
        ai_responses={"profile_id": "neutral", "confidence": "high"},
    )
    hass.states.async_set("switch.jbl_bar_1000_smart_mode", "off")
    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {"media_artist": "Artist", "media_album_name": "Neutral", "media_title": "1"},
    )
    await asyncio.sleep(0.06)
    assert coordinator.last_decision_reason == DecisionReason.NO_DIFF_NOOP
    assert coordinator._expected_profile is None

    coordinator.set_dry_run(False)
    clock.advance(30.0)
    await _emit_state(
        hass, coordinator, "number.jbl_bar_1000_eq_125_hz", "-2.0", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE
    await coordinator.async_shutdown()


async def test_play_medium_overrides_tv_source_for_network_streams(
    hass: HomeAssistant,
) -> None:
    """Enabled play_medium='AIRPLAY' allows music even when source stays 'tv'."""
    from homeassistant.helpers import entity_registry as er

    device_id = await setup_jbl_device(hass)
    registry = er.async_get(hass)
    registry.async_update_entity(
        "sensor.jbl_bar_1000_play_medium",
        disabled_by=None,
    )
    hass.states.async_set("sensor.jbl_bar_1000_source", "tv")
    hass.states.async_set("sensor.jbl_bar_1000_play_medium", "AIRPLAY")

    caps = discover_jbl_capabilities(hass, device_id)
    recorder = ServiceRecorder(hass)
    recorder.register()
    register_ai_task_mock(
        hass, {"profile_id": "classical_orchestral", "confidence": "high"}
    )
    fake_clock = FakeClock()
    cache = ClassificationCache(hass, "play_medium_test")
    await cache.async_load()
    classifier = AiTaskClassifier(hass, "ai_task.local_llm", monotonic_fn=fake_clock)
    adapter = JblSoundbarAdapter(hass, caps, write_spacing_s=0.0)
    config = CoordinatorConfig(
        source_media_players=("media_player.spotify",),
        video_sources=DEFAULT_VIDEO_SOURCES,
        allow_music_on_video_sources=frozenset(),
        debounce_miss_s=0.02,
        restore_cinema=True,
    )
    coordinator = AutoEqualizerCoordinator(
        hass,
        "play_medium_test",
        config,
        adapter,
        cache,
        classifier,
        monotonic_fn=fake_clock,
        coalesce_s=0.01,
        cinema_retry_delay_s=0.01,
    )
    coordinator.set_dry_run(False)
    coordinator.initialize_snapshots()

    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {
            "media_artist": "Beethoven",
            "media_album_name": "Symphony",
            "media_title": "1",
        },
    )
    await asyncio.sleep(0.06)
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE
    assert coordinator.active_profile == ActiveProfile.CLASSICAL_ORCHESTRAL

    recorder.calls.clear()
    await _emit_state(hass, coordinator, "media_player.spotify", "paused")
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_play_medium", "TV", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MOVIE_PASSIVE
    assert coordinator.active_profile == ActiveProfile.CINEMA
    assert recorder.calls[-1][1] == "turn_on"
    assert all(call[0] == "number" for call in recorder.calls[:-1])
    await coordinator.async_shutdown()


async def test_sound_mode_manual_override_on_mk2(hass: HomeAssistant) -> None:
    """Switching select.*_sound_mode manually after settle triggers MANUAL_OVERRIDE."""
    from homeassistant.helpers import entity_registry as er

    device_id = await setup_jbl_device(hass)
    registry = er.async_get(hass)
    registry.async_get_or_create(
        "select",
        "jbl_bar",
        "jbl_bar_1000_sound_mode",
        suggested_object_id="jbl_bar_1000_sound_mode",
        device_id=device_id,
        translation_key="sound_mode",
    )
    hass.states.async_set(
        "select.jbl_bar_1000_sound_mode",
        "standard",
        {"options": ["standard", "music", "movie"]},
    )

    caps = discover_jbl_capabilities(hass, device_id)
    recorder = ServiceRecorder(hass)
    recorder.register()
    register_ai_task_mock(
        hass, {"profile_id": "classical_orchestral", "confidence": "high"}
    )
    fake_clock = FakeClock()
    cache = ClassificationCache(hass, "mk2_test")
    await cache.async_load()
    classifier = AiTaskClassifier(hass, "ai_task.local_llm", monotonic_fn=fake_clock)
    adapter = JblSoundbarAdapter(hass, caps, write_spacing_s=0.0)
    config = CoordinatorConfig(
        source_media_players=("media_player.spotify",),
        video_sources=DEFAULT_VIDEO_SOURCES,
        allow_music_on_video_sources=frozenset(),
        debounce_miss_s=0.02,
        restore_cinema=True,
    )
    coordinator = AutoEqualizerCoordinator(
        hass,
        "mk2_test",
        config,
        adapter,
        cache,
        classifier,
        monotonic_fn=fake_clock,
        coalesce_s=0.01,
        echo_settle_s=22.0,
    )
    coordinator.set_dry_run(False)
    coordinator.initialize_snapshots()

    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {
            "media_artist": "Beethoven",
            "media_album_name": "Symphony",
            "media_title": "1",
        },
    )
    await asyncio.sleep(0.06)
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE
    assert hass.states.get("select.jbl_bar_1000_sound_mode").state == "music"  # type: ignore[union-attr]

    fake_clock.advance(23.0)
    await _emit_state(
        hass,
        coordinator,
        "select.jbl_bar_1000_sound_mode",
        "movie",
        {"options": ["standard", "music", "movie"]},
        is_jbl=True,
    )
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    assert coordinator.last_decision_reason == DecisionReason.MANUAL_OVERRIDE_ACTIVE
    await coordinator.async_shutdown()


async def test_transient_unavailable_eq_band_reconciles_and_cancels_on_override(
    hass: HomeAssistant,
) -> None:
    """Recovered stale EQ band reconciles; manual override cancels pending timer."""
    coordinator, recorder, _, clock = await _build_coordinator(hass)
    hass.states.async_set("number.jbl_bar_1000_eq_125_hz", "unavailable")
    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {"media_artist": "Beethoven", "media_album_name": "Sym 5", "media_title": "1"},
    )
    await asyncio.sleep(0.06)
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE
    assert coordinator.active_profile == ActiveProfile.CLASSICAL_ORCHESTRAL

    # unavailable -> unknown must NOT schedule wake reconcile
    await _emit_state(
        hass, coordinator, "number.jbl_bar_1000_eq_125_hz", "unknown", is_jbl=True
    )
    assert coordinator._wake_reconcile_handle is None

    # unknown -> stale 0.0 schedules wake reconcile and repairs 125 Hz to -3.0
    recorder.calls.clear()
    await _emit_state(
        hass, coordinator, "number.jbl_bar_1000_eq_125_hz", "0.0", is_jbl=True
    )
    assert coordinator._wake_reconcile_handle is not None
    await asyncio.sleep(0.1)
    assert hass.states.get("number.jbl_bar_1000_eq_125_hz").state == "-3.0"  # type: ignore[union-attr]

    # Manual override after settle cancels any pending wake reconcile handle
    clock.advance(25.0)
    coordinator._schedule_wake_reconcile()
    assert coordinator._wake_reconcile_handle is not None
    await _emit_state(
        hass, coordinator, "number.jbl_bar_1000_eq_250_hz", "4.0", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    assert coordinator._wake_reconcile_handle is None
    await coordinator.async_shutdown()


async def test_movie_passive_recovery_respects_profile_and_restore_flag(
    hass: HomeAssistant,
) -> None:
    """MOVIE_PASSIVE unavailable->valid restores only when UNCONVERGED and enabled."""
    coordinator, recorder, _, _ = await _build_coordinator(hass, restore_cinema=True)
    coordinator._mode = DurableMode.MOVIE_PASSIVE
    coordinator._active_profile = ActiveProfile.UNCONVERGED
    hass.states.async_set("switch.jbl_bar_1000_smart_mode", "off")
    hass.states.async_set("number.jbl_bar_1000_eq_125_hz", "unavailable")

    await _emit_state(
        hass, coordinator, "number.jbl_bar_1000_eq_125_hz", "0.0", is_jbl=True
    )
    await asyncio.sleep(0.08)
    assert coordinator.active_profile == ActiveProfile.CINEMA
    assert hass.states.get("switch.jbl_bar_1000_smart_mode").state == "on"  # type: ignore[union-attr]

    # Already CINEMA -> no writes on subsequent unavailable->valid recovery
    recorder.calls.clear()
    await _emit_state(
        hass, coordinator, "number.jbl_bar_1000_eq_125_hz", "unavailable", is_jbl=True
    )
    await _emit_state(
        hass, coordinator, "number.jbl_bar_1000_eq_125_hz", "0.0", is_jbl=True
    )
    await asyncio.sleep(0.05)
    assert recorder.calls == []
    await coordinator.async_shutdown()

    # restore_cinema=False -> no writes even when UNCONVERGED
    coord_no_restore, recorder2, _, _ = await _build_coordinator(
        hass, restore_cinema=False
    )
    coord_no_restore._mode = DurableMode.MOVIE_PASSIVE
    coord_no_restore._active_profile = ActiveProfile.UNCONVERGED
    hass.states.async_set("switch.jbl_bar_1000_smart_mode", "off")
    hass.states.async_set("number.jbl_bar_1000_eq_125_hz", "unavailable")

    await _emit_state(
        hass, coord_no_restore, "number.jbl_bar_1000_eq_125_hz", "0.0", is_jbl=True
    )
    await asyncio.sleep(0.05)
    assert coord_no_restore.active_profile == ActiveProfile.UNCONVERGED
    assert recorder2.calls == []
    await coord_no_restore.async_shutdown()


async def test_wake_reconcile_handle_cancelled_on_music_active_exits(
    hass: HomeAssistant,
) -> None:
    """_wake_reconcile_handle is cancelled on MOVIE_PASSIVE, IDLE, and dry_run=True."""
    coordinator, _, _, _ = await _build_coordinator(hass)
    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {"media_artist": "Beethoven", "media_album_name": "Sym 5", "media_title": "1"},
    )
    await asyncio.sleep(0.06)
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE

    # Cancel on _enter_movie_passive()
    coordinator._schedule_wake_reconcile()
    assert coordinator._wake_reconcile_handle is not None
    await coordinator._enter_movie_passive()
    assert coordinator._wake_reconcile_handle is None

    # Cancel on _reset_to_idle()
    coordinator._mode = DurableMode.MUSIC_ACTIVE
    coordinator._schedule_wake_reconcile()
    assert coordinator._wake_reconcile_handle is not None
    coordinator._reset_to_idle(DecisionReason.NO_DIFF_NOOP)
    assert coordinator._wake_reconcile_handle is None

    # Cancel on set_dry_run(True)
    coordinator._mode = DurableMode.MUSIC_ACTIVE
    coordinator._schedule_wake_reconcile()
    assert coordinator._wake_reconcile_handle is not None
    coordinator.set_dry_run(True)
    assert coordinator._wake_reconcile_handle is None
    await coordinator.async_shutdown()


async def test_reconcile_expected_profile_inflight_invalidation_and_none_guard(
    hass: HomeAssistant,
) -> None:
    """Pre-entry None and in-flight override/reset/dry_run never crash or clobber."""
    coordinator, recorder, _, clock = await _build_coordinator(hass)
    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {"media_artist": "Beethoven", "media_album_name": "Sym 5", "media_title": "1"},
    )
    await asyncio.sleep(0.06)
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE
    assert coordinator.active_profile == ActiveProfile.CLASSICAL_ORCHESTRAL

    # Pre-entry _expected_profile is None -> clean no-op
    saved_expected = coordinator._expected_profile
    recorder.calls.clear()
    coordinator._expected_profile = None
    await coordinator._reconcile_expected_profile()
    assert recorder.calls == []
    coordinator._expected_profile = saved_expected

    # In-flight MANUAL_OVERRIDE wins over waiting _reconcile_expected_profile()
    clock.advance(25.0)
    recorder.calls.clear()
    await coordinator.adapter._lock.acquire()
    task = asyncio.create_task(coordinator._reconcile_expected_profile())
    await asyncio.sleep(0.01)
    await _emit_state(
        hass, coordinator, "number.jbl_bar_1000_eq_250_hz", "4.0", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    coordinator.adapter._lock.release()
    await task
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    assert coordinator.last_decision_reason == DecisionReason.MANUAL_OVERRIDE_ACTIVE
    assert recorder.calls == []

    # In-flight _reset_to_idle() clears _expected_profile without AttributeError
    coordinator._mode = DurableMode.MUSIC_ACTIVE
    coordinator._expected_profile = saved_expected
    hass.states.async_set("number.jbl_bar_1000_eq_125_hz", "0.0")
    recorder.calls.clear()
    await coordinator.adapter._lock.acquire()
    task_idle = asyncio.create_task(coordinator._reconcile_expected_profile())
    await asyncio.sleep(0.01)
    coordinator._reset_to_idle(DecisionReason.NO_DIFF_NOOP)
    coordinator.adapter._lock.release()
    await task_idle
    assert coordinator.mode == DurableMode.IDLE
    assert coordinator.last_decision_reason == DecisionReason.NO_DIFF_NOOP
    assert recorder.calls == []

    # In-flight set_dry_run(True) clears _expected_profile without AttributeError
    coordinator._mode = DurableMode.MUSIC_ACTIVE
    coordinator._expected_profile = saved_expected
    recorder.calls.clear()
    await coordinator.adapter._lock.acquire()
    task_dry = asyncio.create_task(coordinator._reconcile_expected_profile())
    await asyncio.sleep(0.01)
    coordinator.set_dry_run(True)
    coordinator.adapter._lock.release()
    await task_dry
    assert coordinator._expected_profile is None
    assert recorder.calls == []
    await coordinator.async_shutdown()


async def test_reconcile_skips_when_decision_task_active_and_power_off_invalidates(
    hass: HomeAssistant,
) -> None:
    """Wake reconcile must not cancel an active decision task; power-off bumps gen."""
    coordinator, recorder, _, _ = await _build_coordinator(hass)
    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {"media_artist": "Beethoven", "media_album_name": "Sym 5", "media_title": "1"},
    )
    await asyncio.sleep(0.06)
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE
    assert coordinator.active_profile == ActiveProfile.CLASSICAL_ORCHESTRAL

    # Active _decision_task must survive _reconcile_expected_profile()
    gate = asyncio.Event()

    async def _pending_decision() -> None:
        await gate.wait()

    decision_task = coordinator.hass.async_create_task(_pending_decision())
    coordinator._decision_task = decision_task
    hass.states.async_set("number.jbl_bar_1000_eq_125_hz", "0.0")
    recorder.calls.clear()

    await coordinator._reconcile_expected_profile()
    assert not decision_task.cancelled()
    assert not decision_task.done()
    assert recorder.calls == []
    gate.set()
    await decision_task

    # Power-off during in-flight _reconcile_expected_profile() invalidates it
    prev_gen = coordinator._generation_id
    recorder.calls.clear()
    await coordinator.adapter._lock.acquire()
    task_reconcile = asyncio.create_task(coordinator._reconcile_expected_profile())
    await asyncio.sleep(0.01)
    assert coordinator._generation_id == prev_gen + 1
    await _emit_state(
        hass, coordinator, "switch.jbl_bar_1000_power", "off", is_jbl=True
    )
    assert coordinator._generation_id == prev_gen + 2
    coordinator.adapter._lock.release()
    await task_reconcile
    assert recorder.calls == []
    assert coordinator.active_profile == ActiveProfile.CLASSICAL_ORCHESTRAL
    await coordinator.async_shutdown()


async def test_podcast_playback_triggers_vocal_spoken_and_caches_by_series(
    hass: HomeAssistant,
) -> None:
    """Podcast playback with media_content_type='podcast' classifies & caches series."""
    coordinator, recorder, ai_calls, _ = await _build_coordinator(
        hass,
        ai_responses={"profile_id": "vocal_spoken", "confidence": "high"},
    )
    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {
            "media_content_type": "podcast",
            "media_series_title": "Affaires Sensibles",
            "media_title": "Episode 1",
        },
    )
    await asyncio.sleep(0.06)
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE
    assert coordinator.active_profile == ActiveProfile.VOCAL_SPOKEN
    assert len(ai_calls) == 1
    assert len(recorder.calls) > 0

    recorder.calls.clear()
    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {
            "media_content_type": "podcast",
            "media_series_title": "Affaires Sensibles",
            "media_title": "Episode 2",
        },
    )
    await asyncio.sleep(0.05)
    assert len(ai_calls) == 1
    assert coordinator.cache_hits == 1
    assert recorder.calls == []
    assert coordinator.last_decision_reason == DecisionReason.CACHE_HIT_NOOP
    await coordinator.async_shutdown()


async def test_idle_to_movie_restores_cinema_eq_even_when_smart_mode_already_on(
    hass: HomeAssistant,
) -> None:
    """Entering MOVIE_PASSIVE from IDLE zeroes leftover music EQ bands."""
    coordinator, recorder, _, _ = await _build_coordinator(hass)
    # Soundbar woke up on HDMI with smart_mode already ON, but music EQ still set
    hass.states.async_set("switch.jbl_bar_1000_smart_mode", "on")
    hass.states.async_set("number.jbl_bar_1000_eq_125_hz", "-3.0")
    hass.states.async_set("number.jbl_bar_1000_eq_8000_hz", "1.5")

    assert coordinator.mode == DurableMode.IDLE
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "HDMI1", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MOVIE_PASSIVE
    assert coordinator.active_profile == ActiveProfile.CINEMA
    assert recorder.calls == [
        (
            "number",
            "set_value",
            {"entity_id": "number.jbl_bar_1000_eq_125_hz", "value": 0.0},
        ),
        (
            "number",
            "set_value",
            {"entity_id": "number.jbl_bar_1000_eq_8000_hz", "value": 0.0},
        ),
    ]

    # Once already in MOVIE_PASSIVE, subsequent video events remain passive
    recorder.calls.clear()
    hass.states.async_set("number.jbl_bar_1000_eq_125_hz", "2.0")
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_audio_format", "ATMOS", is_jbl=True
    )
    assert recorder.calls == []
    await coordinator.async_shutdown()


async def test_select_profile_lifecycle_overrides_and_errors(
    hass: HomeAssistant,
) -> None:
    """Manual select applies overrides, validates options, handles errors & disabled."""
    coordinator, recorder, _, _ = await _build_coordinator(
        hass,
        profile_overrides={ProfileId.NIGHT_MUSIC.value: {"125": -10.0, "8000": 6.0}},
    )

    with pytest.raises(ValueError):
        await coordinator.async_select_profile("not_a_profile")

    # Force night_music from IDLE writes custom override to JBL
    await coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    assert coordinator.active_profile == ActiveProfile.NIGHT_MUSIC
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value
    assert coordinator.last_source == "manual"
    assert coordinator.last_latency_ms == 0
    assert coordinator.last_error is None
    assert hass.states.get("number.jbl_bar_1000_eq_125_hz").state == "-10.0"  # type: ignore[union-attr]
    assert hass.states.get("number.jbl_bar_1000_eq_8000_hz").state == "6.0"  # type: ignore[union-attr]

    # Force cinema manually enables smart_mode
    await coordinator.async_select_profile(ProfileId.CINEMA.value)
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    assert coordinator.active_profile == ActiveProfile.CINEMA
    assert hass.states.get("switch.jbl_bar_1000_smart_mode").state == "on"  # type: ignore[union-attr]

    # WRITE_ERROR_UNCONVERGED sets _last_error; subsequent success clears it
    recorder.calls.clear()
    recorder.fail_on_call = recorder._call_count + 1
    await coordinator.async_select_profile(ProfileId.REGGAE_DUB.value)
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    assert coordinator.active_profile == ActiveProfile.UNCONVERGED
    assert coordinator.last_decision_reason == DecisionReason.WRITE_ERROR_UNCONVERGED
    assert coordinator.last_error is not None

    recorder.fail_on_call = None
    await coordinator.async_select_profile(ProfileId.REGGAE_DUB.value)
    assert coordinator.active_profile == ActiveProfile.REGGAE_DUB
    assert coordinator.last_error is None

    # Returning to auto from IDLE clears manual profile
    await coordinator.async_select_profile(MANUAL_PROFILE_AUTO)
    assert coordinator.mode == DurableMode.IDLE
    assert coordinator.manual_profile_option == MANUAL_PROFILE_AUTO
    assert coordinator.last_decision_reason == DecisionReason.MANUAL_RESET

    # Disabled coordinator clears active manual profile and ignores selects
    await coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value
    coordinator.set_enabled(False)
    assert coordinator.mode == DurableMode.IDLE
    assert coordinator.manual_profile_option == MANUAL_PROFILE_AUTO
    await coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    assert coordinator.mode == DurableMode.IDLE
    assert coordinator.manual_profile_option == MANUAL_PROFILE_AUTO
    await coordinator.async_select_profile(MANUAL_PROFILE_AUTO)
    assert coordinator.last_decision_reason == DecisionReason.DISABLED_NOOP
    await coordinator.async_shutdown()


async def test_select_profile_from_music_active_cancels_task_and_holds(
    hass: HomeAssistant,
) -> None:
    """Manual select cancels _decision_task and prevents track clobber."""
    coordinator, _, ai_calls, _ = await _build_coordinator(hass)
    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {"media_artist": "Beethoven", "media_album_name": "Sym 9", "media_title": "1"},
    )
    await asyncio.sleep(0.06)
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE
    assert coordinator._expected_profile is not None

    gate = asyncio.Event()

    async def _slow_decision() -> None:
        await gate.wait()

    pending_task = coordinator.hass.async_create_task(_slow_decision())
    coordinator._decision_task = pending_task

    await coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    await asyncio.sleep(0)
    assert pending_task.cancelled()
    assert coordinator._expected_profile is None
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value

    calls_before = len(ai_calls)
    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {"media_artist": "Daft Punk", "media_album_name": "RAM", "media_title": "Get"},
    )
    await asyncio.sleep(0.06)
    assert len(ai_calls) == calls_before
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value

    # Real source change while eligible music is playing clears _manual_profile
    # and re-evaluates the playing track (fixture starts on "Bluetooth")
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "AIRPLAY", is_jbl=True
    )
    await asyncio.sleep(0.06)
    assert coordinator.mode == DurableMode.MUSIC_ACTIVE
    assert coordinator.manual_profile_option == MANUAL_PROFILE_AUTO
    assert len(ai_calls) == calls_before + 1

    # Source change while power=="off" and _idle_handle armed clears both
    # _idle_handle and stale _expected_profile
    await coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    await _emit_state(
        hass, coordinator, "switch.jbl_bar_1000_power", "off", is_jbl=True
    )
    assert coordinator._idle_handle is not None
    coordinator._expected_profile = coordinator._profiles[
        ProfileId.CLASSICAL_ORCHESTRAL
    ]
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "BLUETOOTH", is_jbl=True
    )
    assert coordinator._idle_handle is None
    assert coordinator._expected_profile is None
    assert coordinator.manual_profile_option == MANUAL_PROFILE_AUTO
    await coordinator.async_shutdown()


async def test_shadowed_source_ignored_when_play_medium_active(
    hass: HomeAssistant,
) -> None:
    """When play_medium is active, caps.source changes do not clear manual profile."""
    from homeassistant.helpers import entity_registry as er

    device_id = await setup_jbl_device(hass)
    registry = er.async_get(hass)
    registry.async_update_entity("sensor.jbl_bar_1000_play_medium", disabled_by=None)
    hass.states.async_set("sensor.jbl_bar_1000_source", "HDMI1")
    hass.states.async_set("sensor.jbl_bar_1000_play_medium", "AIRPLAY")

    caps = discover_jbl_capabilities(hass, device_id)
    recorder = ServiceRecorder(hass)
    recorder.register()
    register_ai_task_mock(
        hass, {"profile_id": "classical_orchestral", "confidence": "high"}
    )
    cache = ClassificationCache(hass, "shadowed_src_test")
    await cache.async_load()
    classifier = AiTaskClassifier(hass, "ai_task.local_llm")
    adapter = JblSoundbarAdapter(hass, caps, write_spacing_s=0.0)
    coordinator = AutoEqualizerCoordinator(
        hass,
        "shadowed_src_test",
        CoordinatorConfig(
            source_media_players=("media_player.spotify",),
            video_sources=DEFAULT_VIDEO_SOURCES,
            allow_music_on_video_sources=frozenset(),
            debounce_miss_s=0.02,
            restore_cinema=True,
        ),
        adapter,
        cache,
        classifier,
        coalesce_s=0.01,
    )
    coordinator.set_dry_run(False)
    coordinator.initialize_snapshots()

    await coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value

    # Background TV source change while play_medium stays AIRPLAY must be ignored
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "HDMI2", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value

    # Real play_medium transition clears manual profile
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_play_medium", "BLUETOOTH", is_jbl=True
    )
    assert coordinator.mode == DurableMode.IDLE
    assert coordinator.manual_profile_option == MANUAL_PROFILE_AUTO

    # Handoff: source="HDMI1" with play_medium="unknown" -> play_medium="AIRPLAY"
    # triggers source_changed and clears manual profile
    hass.states.async_set("sensor.jbl_bar_1000_source", "HDMI1")
    hass.states.async_set("sensor.jbl_bar_1000_play_medium", "unknown")
    coordinator.initialize_snapshots()
    await coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_play_medium", "AIRPLAY", is_jbl=True
    )
    assert coordinator.mode == DurableMode.IDLE
    assert coordinator.manual_profile_option == MANUAL_PROFILE_AUTO

    # Reconnect flap: play_medium goes "unavailable", source emits stale "HDMI1",
    # then play_medium recovers to "AIRPLAY" -> manual profile must survive
    await coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_play_medium", "unavailable", is_jbl=True
    )
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "HDMI1", is_jbl=True
    )
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_play_medium", "AIRPLAY", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value

    # Fallback: play_medium transitions "AIRPLAY" -> "unknown" over source="HDMI1"
    # updates effective source to "hdmi1" and clears manual profile
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_play_medium", "unknown", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MOVIE_PASSIVE
    assert coordinator.manual_profile_option == MANUAL_PROFILE_AUTO
    assert coordinator._last_effective_source == "hdmi1"

    # Backfill: when _last_effective_source is None, old_src seeds prev_src
    coordinator._last_effective_source = None
    coordinator._mode = DurableMode.MANUAL_OVERRIDE
    coordinator._manual_profile = ProfileId.NIGHT_MUSIC
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "AIRPLAY", is_jbl=True
    )
    assert coordinator.mode == DurableMode.IDLE
    assert coordinator.manual_profile_option == MANUAL_PROFILE_AUTO
    assert coordinator._last_effective_source == "airplay"
    await coordinator.async_shutdown()


async def test_select_profile_precheck_and_lock_race(hass: HomeAssistant) -> None:
    """Pre-check preserves timers; post-pre-check race preserves state; auto wins."""
    coordinator, recorder, _, _ = await _build_coordinator(hass)

    # Pre-check SOUNDBAR_OFF preserves timers, generation, and manual state
    coordinator._schedule_session_idle_timeout()
    gen_before = coordinator._generation_id
    hass.states.async_set("switch.jbl_bar_1000_power", "off")
    await coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    assert coordinator.last_decision_reason == DecisionReason.SOUNDBAR_OFF
    assert coordinator.last_error is None
    assert coordinator.mode == DurableMode.IDLE
    assert coordinator.manual_profile_option == MANUAL_PROFILE_AUTO
    assert coordinator._idle_handle is not None
    assert coordinator._generation_id == gen_before

    # Pre-check SOUNDBAR_UNAVAILABLE preserves timers and state
    hass.states.async_set("switch.jbl_bar_1000_power", "unavailable")
    await coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    assert coordinator.last_decision_reason == DecisionReason.SOUNDBAR_UNAVAILABLE
    assert coordinator._idle_handle is not None
    assert coordinator._generation_id == gen_before

    # Pre-check SOUNDBAR_UNAVAILABLE when power=="on" and compute_diff is None
    hass.states.async_set("switch.jbl_bar_1000_power", "on")
    saved_eq = {
        band: hass.states.get(ent).state  # type: ignore[union-attr]
        for band, ent in coordinator.adapter.capabilities.eq_bands.items()
    }
    for ent in coordinator.adapter.capabilities.eq_bands.values():
        hass.states.async_set(ent, "unavailable")
    await coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    assert coordinator.last_decision_reason == DecisionReason.SOUNDBAR_UNAVAILABLE
    assert coordinator._idle_handle is not None
    assert coordinator._generation_id == gen_before
    for band, ent in coordinator.adapter.capabilities.eq_bands.items():
        hass.states.async_set(ent, saved_eq[band])

    # Post-pre-check race: power turns off while awaiting adapter._lock
    hass.states.async_set("switch.jbl_bar_1000_power", "on")
    await coordinator.adapter._lock.acquire()
    task_race = asyncio.create_task(
        coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    )
    await asyncio.sleep(0.01)
    assert coordinator._idle_handle is None
    hass.states.async_set("switch.jbl_bar_1000_power", "off")
    coordinator.adapter._lock.release()
    await task_race
    assert coordinator.last_decision_reason == DecisionReason.SOUNDBAR_OFF
    assert coordinator.last_error is None
    assert coordinator.mode == DurableMode.IDLE
    assert coordinator.manual_profile_option == MANUAL_PROFILE_AUTO

    # Race: "auto" called while earlier async_select_profile awaits adapter._lock
    hass.states.async_set("switch.jbl_bar_1000_power", "on")
    recorder.calls.clear()
    await coordinator.adapter._lock.acquire()
    task_manual = asyncio.create_task(
        coordinator.async_select_profile(ProfileId.LATIN_GROOVE.value)
    )
    await asyncio.sleep(0.01)
    await coordinator.async_select_profile(MANUAL_PROFILE_AUTO)
    coordinator.adapter._lock.release()
    await task_manual
    assert coordinator.mode == DurableMode.IDLE
    assert coordinator.manual_profile_option == MANUAL_PROFILE_AUTO
    assert recorder.calls == []

    # In-flight async_select_profile() is NOT preempted by same-source media/format
    await coordinator.adapter._lock.acquire()
    task_inflight = asyncio.create_task(
        coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    )
    await asyncio.sleep(0.01)
    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {"media_artist": "Miles", "media_album_name": "Blue", "media_title": "1"},
    )
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_audio_format", "ATMOS", is_jbl=True
    )
    coordinator.adapter._lock.release()
    await task_inflight
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    assert coordinator.active_profile == ActiveProfile.NIGHT_MUSIC
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value

    # set_enabled(False) -> set_enabled(True) invalidates in-flight manual select
    await _emit_state(hass, coordinator, "media_player.spotify", "idle")
    coordinator._manual_profile = None
    coordinator._mode = DurableMode.IDLE
    recorder.calls.clear()
    await coordinator.adapter._lock.acquire()
    task_disable = asyncio.create_task(
        coordinator.async_select_profile(ProfileId.REGGAE_DUB.value)
    )
    await asyncio.sleep(0.01)
    coordinator.set_enabled(False)
    coordinator.set_enabled(True)
    coordinator.adapter._lock.release()
    await task_disable
    assert coordinator.manual_profile_option == MANUAL_PROFILE_AUTO
    assert recorder.calls == []

    # source_changed while in-flight from IDLE preempts manual select
    hass.states.async_set("sensor.jbl_bar_1000_audio_format", "STEREO")
    coordinator._manual_profile = None
    coordinator._mode = DurableMode.IDLE
    recorder.calls.clear()
    await coordinator.adapter._lock.acquire()
    task_src = asyncio.create_task(
        coordinator.async_select_profile(ProfileId.AMBIENT_CHILL.value)
    )
    await asyncio.sleep(0.01)
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "AIRPLAY", is_jbl=True
    )
    coordinator.adapter._lock.release()
    await task_src
    assert coordinator.manual_profile_option == MANUAL_PROFILE_AUTO
    assert recorder.calls == []

    # Competing paths do NOT preempt an in-flight manual select
    await _emit_state(
        hass,
        coordinator,
        "media_player.spotify",
        "playing",
        {"media_artist": "Miles", "media_album_name": "Blue", "media_title": "1"},
    )
    await asyncio.sleep(0.06)
    coordinator._mode = DurableMode.MUSIC_ACTIVE
    coordinator._active_profile = ActiveProfile.CLASSICAL_ORCHESTRAL
    coordinator._expected_profile = coordinator._profiles[
        ProfileId.CLASSICAL_ORCHESTRAL
    ]
    coordinator._last_track_key = "album:miles\x1fblue"
    coordinator._settle_until = 0.0
    coordinator._post_wake_grace_until = 0.0
    await coordinator.adapter._lock.acquire()
    task_guarded = asyncio.create_task(
        coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    )
    await asyncio.sleep(0.01)
    await _emit_state(
        hass, coordinator, "number.jbl_bar_1000_eq_125_hz", "2.0", is_jbl=True
    )
    coordinator._maybe_schedule_unconverged_recovery()
    await coordinator._reconcile_expected_profile()
    await coordinator.async_invalidate_current_cache()
    coordinator.adapter._lock.release()
    await task_guarded
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    assert coordinator.active_profile == ActiveProfile.NIGHT_MUSIC
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value
    await coordinator.async_shutdown()


async def test_manual_profile_video_preservation_flaps_and_power_off_auto(
    hass: HomeAssistant,
) -> None:
    """Manual profile survives same-source video/flaps; clears on real source/auto."""
    coordinator, _, _, _ = await _build_coordinator(
        hass,
        source_players=("media_player.apple_tv",),
    )
    hass.states.async_set("sensor.jbl_bar_1000_source", "HDMI1")
    hass.states.async_set("sensor.jbl_bar_1000_audio_format", "ATMOS")
    coordinator.initialize_snapshots()

    await coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value

    # Same-source media_player update preserves manual profile
    await _emit_state(
        hass,
        coordinator,
        "media_player.apple_tv",
        "playing",
        {"device_class": "tv", "media_content_type": "movie", "media_title": "Ep 1"},
    )
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value

    # audio_format update preserves manual profile
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_audio_format", "DDP", is_jbl=True
    )
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value

    # Transient HDMI1 -> unavailable -> HDMI1 flap preserves manual profile
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "unavailable", is_jbl=True
    )
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "HDMI1", is_jbl=True
    )
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value

    # Real source switch across unavailable gap (HDMI1 -> unavailable -> HDMI2)
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "unavailable", is_jbl=True
    )
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "HDMI2", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MOVIE_PASSIVE
    assert coordinator.manual_profile_option == MANUAL_PROFILE_AUTO

    await coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value

    # Returning to "auto" while power == "on" on video restores MOVIE_PASSIVE/cinema
    await coordinator.async_select_profile(MANUAL_PROFILE_AUTO)
    assert coordinator.mode == DurableMode.MOVIE_PASSIVE
    assert coordinator.active_profile == ActiveProfile.CINEMA
    assert coordinator.manual_profile_option == MANUAL_PROFILE_AUTO

    # Returning to "auto" while power == "off" on HDMI1 stays IDLE with MANUAL_RESET
    await coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    await _emit_state(
        hass, coordinator, "switch.jbl_bar_1000_power", "off", is_jbl=True
    )
    assert coordinator._idle_handle is not None
    await coordinator.async_select_profile(MANUAL_PROFILE_AUTO)
    assert coordinator.mode == DurableMode.IDLE
    assert coordinator.last_decision_reason == DecisionReason.MANUAL_RESET
    assert coordinator._idle_handle is None

    # Later wake + video transition restores cinema cleanly
    await _emit_state(hass, coordinator, "switch.jbl_bar_1000_power", "on", is_jbl=True)
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "TV", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MOVIE_PASSIVE
    assert coordinator.active_profile == ActiveProfile.CINEMA

    # Real source change (HDMI1 -> HDMI2) clears manual override
    await coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "HDMI2", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MOVIE_PASSIVE
    assert coordinator.manual_profile_option == MANUAL_PROFILE_AUTO

    # Non-video source change clears manual override to IDLE
    await coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    hass.states.async_set("sensor.jbl_bar_1000_audio_format", "STEREO")
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "AIRPLAY", is_jbl=True
    )
    assert coordinator.mode == DurableMode.IDLE
    assert coordinator.manual_profile_option == MANUAL_PROFILE_AUTO

    # Non-video transient flap (AIRPLAY -> unavailable -> AIRPLAY) preserves manual
    await coordinator.async_select_profile(ProfileId.NIGHT_MUSIC.value)
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "unavailable", is_jbl=True
    )
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "AIRPLAY", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value

    # Pausing/stopping monitored player while power == "on" does NOT arm idle timeout
    await _emit_state(hass, coordinator, "media_player.apple_tv", "idle")
    assert coordinator._idle_handle is None
    await asyncio.sleep(0.15)
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    assert coordinator.manual_profile_option == ProfileId.NIGHT_MUSIC.value

    # power=off expires MANUAL_OVERRIDE after idle timeout even if a player
    # emits a playing update or audio_format changes while power is off
    await _emit_state(
        hass, coordinator, "switch.jbl_bar_1000_power", "off", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MANUAL_OVERRIDE
    assert coordinator._idle_handle is not None
    await _emit_state(
        hass,
        coordinator,
        "media_player.apple_tv",
        "playing",
        {"media_content_type": "music", "media_title": "Late Song"},
    )
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_audio_format", "STEREO", is_jbl=True
    )
    assert coordinator._idle_handle is not None
    await asyncio.sleep(0.15)
    assert coordinator.mode == DurableMode.IDLE
    assert coordinator.manual_profile_option == MANUAL_PROFILE_AUTO
    await coordinator.async_shutdown()


async def _build_coordinator_with_play_medium(
    hass: HomeAssistant,
    *,
    entry_id: str = "wake_race_test",
) -> tuple[AutoEqualizerCoordinator, ServiceRecorder, FakeClock]:
    """Build a coordinator with sensor.jbl_bar_1000_play_medium enabled."""
    from homeassistant.helpers import entity_registry as er

    device_id = await setup_jbl_device(hass)
    registry = er.async_get(hass)
    registry.async_update_entity("sensor.jbl_bar_1000_play_medium", disabled_by=None)
    caps = discover_jbl_capabilities(hass, device_id)
    recorder = ServiceRecorder(hass)
    recorder.register()
    register_ai_task_mock(hass, {"profile_id": "pop_vocal", "confidence": "high"})
    fake_clock = FakeClock()
    cache = ClassificationCache(hass, entry_id)
    await cache.async_load()
    classifier = AiTaskClassifier(hass, "ai_task.local_llm", monotonic_fn=fake_clock)
    adapter = JblSoundbarAdapter(hass, caps, write_spacing_s=0.0)
    coordinator = AutoEqualizerCoordinator(
        hass,
        entry_id,
        CoordinatorConfig(
            source_media_players=("media_player.spotify",),
            video_sources=DEFAULT_VIDEO_SOURCES,
            allow_music_on_video_sources=frozenset(),
            debounce_miss_s=0.02,
            restore_cinema=True,
        ),
        adapter,
        cache,
        classifier,
        monotonic_fn=fake_clock,
        coalesce_s=0.01,
        post_wake_grace_s=0.05,
        cinema_retry_delay_s=0.01,
    )
    coordinator.set_dry_run(False)
    return coordinator, recorder, fake_clock


async def test_same_poll_wake_race_restores_cinema(hass: HomeAssistant) -> None:
    """Same-poll play_medium->TV followed by power->on restores CINEMA cleanly."""
    coordinator, recorder, _ = await _build_coordinator_with_play_medium(
        hass, entry_id="same_poll_wake"
    )
    hass.states.async_set("switch.jbl_bar_1000_power", "off")
    hass.states.async_set("switch.jbl_bar_1000_smart_mode", "off")
    hass.states.async_set("sensor.jbl_bar_1000_source", "tv")
    hass.states.async_set("sensor.jbl_bar_1000_play_medium", "unknown")
    hass.states.async_set("number.jbl_bar_1000_eq_250_hz", "-0.5")
    hass.states.async_set("number.jbl_bar_1000_eq_2000_hz", "1.0")
    coordinator.initialize_snapshots()
    coordinator._active_profile = ActiveProfile.POP_VOCAL

    task = asyncio.create_task(
        _emit_state(
            hass, coordinator, "sensor.jbl_bar_1000_play_medium", "TV", is_jbl=True
        )
    )
    task2 = asyncio.create_task(
        _emit_state(hass, coordinator, "switch.jbl_bar_1000_power", "on", is_jbl=True)
    )
    await asyncio.gather(task, task2)

    assert coordinator.mode == DurableMode.MOVIE_PASSIVE
    assert coordinator.active_profile == ActiveProfile.CINEMA
    assert coordinator.last_decision_reason == DecisionReason.MOVIE_GUARD_ACTIVE
    assert coordinator._wake_reconcile_handle is None
    assert hass.states.get("switch.jbl_bar_1000_smart_mode").state == "on"  # type: ignore[union-attr]
    assert hass.states.get("number.jbl_bar_1000_eq_250_hz").state == "0.0"  # type: ignore[union-attr]
    assert hass.states.get("number.jbl_bar_1000_eq_2000_hz").state == "0.0"  # type: ignore[union-attr]
    assert recorder.calls[-1][1] == "turn_on"
    await coordinator.async_shutdown()


async def test_delayed_wake_on_video_restores_cinema(hass: HomeAssistant) -> None:
    """Video event while power=off stays IDLE; later power=on reconciles CINEMA."""
    coordinator, recorder, _ = await _build_coordinator_with_play_medium(
        hass, entry_id="delayed_wake"
    )
    hass.states.async_set("switch.jbl_bar_1000_power", "off")
    hass.states.async_set("switch.jbl_bar_1000_smart_mode", "off")
    hass.states.async_set("sensor.jbl_bar_1000_source", "tv")
    hass.states.async_set("sensor.jbl_bar_1000_play_medium", "unknown")
    hass.states.async_set("number.jbl_bar_1000_eq_250_hz", "-0.5")
    coordinator.initialize_snapshots()
    coordinator._active_profile = ActiveProfile.POP_VOCAL

    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_play_medium", "TV", is_jbl=True
    )
    assert coordinator.mode == DurableMode.IDLE
    assert coordinator.last_decision_reason == DecisionReason.SOUNDBAR_OFF
    assert recorder.calls == []

    await _emit_state(hass, coordinator, "switch.jbl_bar_1000_power", "on", is_jbl=True)
    assert coordinator._wake_reconcile_handle is not None
    await asyncio.sleep(0.1)

    assert coordinator.mode == DurableMode.MOVIE_PASSIVE
    assert coordinator.active_profile == ActiveProfile.CINEMA
    assert hass.states.get("switch.jbl_bar_1000_smart_mode").state == "on"  # type: ignore[union-attr]
    assert hass.states.get("number.jbl_bar_1000_eq_250_hz").state == "0.0"  # type: ignore[union-attr]
    await coordinator.async_shutdown()


async def test_same_poll_standby_race_no_writes(hass: HomeAssistant) -> None:
    """Same-poll play_medium->unknown over tv followed by power->off emits 0 writes."""
    coordinator, recorder, _ = await _build_coordinator_with_play_medium(
        hass, entry_id="standby_race"
    )
    hass.states.async_set("switch.jbl_bar_1000_power", "on")
    hass.states.async_set("sensor.jbl_bar_1000_source", "tv")
    hass.states.async_set("sensor.jbl_bar_1000_play_medium", "AIRPLAY")
    hass.states.async_set("number.jbl_bar_1000_eq_250_hz", "-0.5")
    coordinator.initialize_snapshots()
    coordinator._active_profile = ActiveProfile.POP_VOCAL

    task = asyncio.create_task(
        _emit_state(
            hass,
            coordinator,
            "sensor.jbl_bar_1000_play_medium",
            "unknown",
            is_jbl=True,
        )
    )
    task2 = asyncio.create_task(
        _emit_state(hass, coordinator, "switch.jbl_bar_1000_power", "off", is_jbl=True)
    )
    await asyncio.gather(task, task2)

    assert recorder.calls == []
    assert coordinator.mode == DurableMode.IDLE
    assert coordinator.last_error is None
    await coordinator.async_shutdown()


async def test_movie_passive_unavailable_sets_unconverged_and_recovers(
    hass: HomeAssistant,
) -> None:
    """Unavailable JBL on MOVIE_PASSIVE sets UNCONVERGED and recovers automatically."""
    coordinator, _, _, _ = await _build_coordinator(hass)
    coordinator._active_profile = ActiveProfile.POP_VOCAL
    hass.states.async_set("switch.jbl_bar_1000_smart_mode", "unavailable")
    for entity_id in coordinator.adapter.capabilities.eq_bands.values():
        hass.states.async_set(entity_id, "unavailable")

    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "HDMI1", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MOVIE_PASSIVE
    assert coordinator.active_profile == ActiveProfile.UNCONVERGED
    assert coordinator.last_decision_reason == DecisionReason.SOUNDBAR_UNAVAILABLE

    hass.states.async_set("switch.jbl_bar_1000_smart_mode", "off")
    for band, entity_id in coordinator.adapter.capabilities.eq_bands.items():
        if band != 125:
            hass.states.async_set(entity_id, "0.0")
    await _emit_state(
        hass, coordinator, "number.jbl_bar_1000_eq_125_hz", "-1.0", is_jbl=True
    )
    await asyncio.sleep(0.05)
    assert coordinator.active_profile == ActiveProfile.CINEMA
    assert hass.states.get("switch.jbl_bar_1000_smart_mode").state == "on"  # type: ignore[union-attr]

    # Also verify recovery when power transitions unavailable -> on
    coordinator._active_profile = ActiveProfile.UNCONVERGED
    hass.states.async_set("switch.jbl_bar_1000_power", "unavailable")
    hass.states.async_set("switch.jbl_bar_1000_smart_mode", "off")
    await _emit_state(hass, coordinator, "switch.jbl_bar_1000_power", "on", is_jbl=True)
    await asyncio.sleep(0.05)
    assert coordinator.active_profile == ActiveProfile.CINEMA
    assert hass.states.get("switch.jbl_bar_1000_smart_mode").state == "on"  # type: ignore[union-attr]
    await coordinator.async_shutdown()


async def test_post_wake_write_error_schedules_wake_reconcile(
    hass: HomeAssistant,
) -> None:
    """Write error during post-wake grace schedules wake reconcile to finish CINEMA."""
    coordinator, recorder, _, _ = await _build_coordinator(hass)
    hass.states.async_set("switch.jbl_bar_1000_power", "off")
    hass.states.async_set("switch.jbl_bar_1000_smart_mode", "off")
    hass.states.async_set("number.jbl_bar_1000_eq_125_hz", "-1.0")
    coordinator.initialize_snapshots()

    should_fail = True
    orig_maybe_fail = recorder._maybe_fail

    def _controlled_fail() -> None:
        if should_fail:
            raise RuntimeError("Simulated wake write error")
        orig_maybe_fail()

    recorder._maybe_fail = _controlled_fail  # type: ignore[method-assign]

    await _emit_state(hass, coordinator, "switch.jbl_bar_1000_power", "on", is_jbl=True)
    await _emit_state(
        hass, coordinator, "sensor.jbl_bar_1000_source", "HDMI1", is_jbl=True
    )
    assert coordinator.mode == DurableMode.MOVIE_PASSIVE
    assert coordinator.active_profile == ActiveProfile.UNCONVERGED
    assert coordinator._wake_reconcile_handle is not None

    should_fail = False
    await asyncio.sleep(0.1)
    assert coordinator.active_profile == ActiveProfile.CINEMA
    assert hass.states.get("switch.jbl_bar_1000_smart_mode").state == "on"  # type: ignore[union-attr]
    assert hass.states.get("number.jbl_bar_1000_eq_125_hz").state == "0.0"  # type: ignore[union-attr]
    await coordinator.async_shutdown()
