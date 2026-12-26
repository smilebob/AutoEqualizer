"""Tests for dynamic JBL entity discovery and JblSoundbarAdapter."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant.core import HomeAssistant

from custom_components.auto_equalizer.adapter_jbl import (
    JblSoundbarAdapter,
    discover_jbl_capabilities,
)
from custom_components.auto_equalizer.const import (
    EQ_BANDS,
    DecisionReason,
    ProfileId,
)
from custom_components.auto_equalizer.profiles import DEFAULT_PROFILES

from .conftest import ServiceRecorder, setup_jbl_device


async def test_discover_capabilities_handles_renames_and_exclusions(
    hass: HomeAssistant,
) -> None:
    """Discovery resolves renamed entities by registry keys and excludes unsafe ones."""
    device_id = await setup_jbl_device(
        hass,
        entity_id_overrides={
            "jbl_bar_1000_eq_125": "number.salon_basses_custom",
            "jbl_bar_1000_smart_mode": "switch.salon_spatial",
        },
    )
    caps = discover_jbl_capabilities(hass, device_id)
    assert caps.is_valid
    assert caps.eq_bands[125] == "number.salon_basses_custom"
    assert set(caps.eq_bands.keys()) == set(EQ_BANDS)
    assert caps.smart_mode == "switch.salon_spatial"
    assert caps.power == "switch.jbl_bar_1000_power"
    assert caps.source == "sensor.jbl_bar_1000_source"
    assert caps.audio_format == "sensor.jbl_bar_1000_audio_format"
    assert caps.media_player == "media_player.jbl_bar_1000"

    watched = set(caps.watched_entity_ids)
    assert "number.jbl_bar_1000_audio_sync" not in watched
    assert "button.jbl_bar_1000_bass" not in watched
    assert "switch.jbl_bar_1000_nightmode" not in watched
    assert "switch.jbl_bar_1000_pure_voice" not in watched
    assert "select.jbl_bar_1000_rear_volume" not in watched
    assert "select.jbl_bar_1000_eq_preset" not in watched
    assert "sensor.jbl_bar_1000_play_medium" not in watched


async def test_discover_capabilities_detects_missing_required(
    hass: HomeAssistant,
) -> None:
    """Zero EQ bands marks invalid; partial EQ + missing smart_mode remain valid."""
    all_eq = {f"jbl_bar_1000_eq_{hz}" for hz in EQ_BANDS}
    dev_empty = await setup_jbl_device(
        hass,
        exclude_unique_ids=all_eq | {"jbl_bar_1000_smart_mode"},
    )
    caps_empty = discover_jbl_capabilities(hass, dev_empty)
    assert not caps_empty.is_valid
    assert caps_empty.missing_eq_bands is True
    assert caps_empty.smart_mode is None


async def test_apply_profile_order_spacing_and_noop(hass: HomeAssistant) -> None:
    """Writes smart_mode first, then ascending EQ bands, with no trailing sleep."""
    device_id = await setup_jbl_device(hass)
    caps = discover_jbl_capabilities(hass, device_id)
    recorder = ServiceRecorder(hass)
    recorder.register()
    adapter = JblSoundbarAdapter(hass, caps, write_spacing_s=0.2)

    classical = DEFAULT_PROFILES[ProfileId.CLASSICAL_ORCHESTRAL]
    with patch(
        "custom_components.auto_equalizer.adapter_jbl.asyncio.sleep",
        new_callable=AsyncMock,
    ) as mock_sleep:
        result = await adapter.async_apply_profile(classical, dry_run=False)

    assert result.succeeded is True
    assert result.reason == DecisionReason.APPLIED
    assert result.writes_attempted == 7  # smart_mode + 6 non-zero bands (500Hz is 0.0)
    assert mock_sleep.await_count == 6  # spacing only BETWEEN calls

    assert recorder.calls[0] == (
        "switch",
        "turn_off",
        {"entity_id": "switch.jbl_bar_1000_smart_mode"},
    )
    written_bands = [call[2]["entity_id"] for call in recorder.calls[1:]]
    assert written_bands == [
        "number.jbl_bar_1000_eq_125_hz",
        "number.jbl_bar_1000_eq_250_hz",
        "number.jbl_bar_1000_eq_1000_hz",
        "number.jbl_bar_1000_eq_2000_hz",
        "number.jbl_bar_1000_eq_4000_hz",
        "number.jbl_bar_1000_eq_8000_hz",
    ]

    noop = await adapter.async_apply_profile(classical, dry_run=False, from_cache=True)
    assert noop.succeeded is True
    assert noop.writes_attempted == 0
    assert noop.reason == DecisionReason.CACHE_HIT_NOOP


async def test_apply_profile_power_off_unavailable_and_dry_run(
    hass: HomeAssistant,
) -> None:
    """Power off, unavailable states, and dry_run never emit service calls."""
    device_id = await setup_jbl_device(hass)
    caps = discover_jbl_capabilities(hass, device_id)
    recorder = ServiceRecorder(hass)
    recorder.register()
    adapter = JblSoundbarAdapter(hass, caps, write_spacing_s=0.0)
    classical = DEFAULT_PROFILES[ProfileId.CLASSICAL_ORCHESTRAL]

    dry = await adapter.async_apply_profile(classical, dry_run=True)
    assert dry.reason == DecisionReason.DRY_RUN_WOULD_APPLY
    assert dry.writes_attempted == 0
    assert dry.diff_count == 7
    assert recorder.calls == []

    hass.states.async_set("switch.jbl_bar_1000_power", "off")
    off_res = await adapter.async_apply_profile(classical, dry_run=False)
    assert off_res.reason == DecisionReason.SOUNDBAR_OFF
    assert off_res.writes_attempted == 0

    hass.states.async_set("switch.jbl_bar_1000_power", "on")
    for hz in EQ_BANDS:
        hass.states.async_set(f"number.jbl_bar_1000_eq_{hz}_hz", "unavailable")
    unavail_res = await adapter.async_apply_profile(classical, dry_run=False)
    assert unavail_res.reason == DecisionReason.SOUNDBAR_UNAVAILABLE
    assert unavail_res.writes_attempted == 0


async def test_apply_profile_stops_on_first_write_error(hass: HomeAssistant) -> None:
    """Partial write stops immediately and reports exact writes_attempted."""
    device_id = await setup_jbl_device(hass)
    caps = discover_jbl_capabilities(hass, device_id)
    recorder = ServiceRecorder(hass)
    recorder.fail_on_call = 2
    recorder.register()
    adapter = JblSoundbarAdapter(hass, caps, write_spacing_s=0.0)

    res = await adapter.async_apply_profile(
        DEFAULT_PROFILES[ProfileId.CLASSICAL_ORCHESTRAL],
        dry_run=False,
    )
    assert res.succeeded is False
    assert res.reason == DecisionReason.WRITE_ERROR_UNCONVERGED
    assert res.writes_attempted == 2
    assert res.error is not None
    assert len(recorder.calls) == 2


async def test_on_write_callback_and_non_finite_eq_guard(hass: HomeAssistant) -> None:
    """on_write fires before each service call; nan/inf EQ values return None."""
    device_id = await setup_jbl_device(hass)
    caps = discover_jbl_capabilities(hass, device_id)
    recorder = ServiceRecorder(hass)
    recorder.register()
    adapter = JblSoundbarAdapter(hass, caps, write_spacing_s=0.0)

    callbacks = 0

    def _on_write() -> None:
        nonlocal callbacks
        callbacks += 1

    res = await adapter.async_apply_profile(
        DEFAULT_PROFILES[ProfileId.CLASSICAL_ORCHESTRAL],
        dry_run=False,
        on_write=_on_write,
    )
    assert res.writes_attempted == 7
    assert callbacks == 7

    hass.states.async_set("number.jbl_bar_1000_eq_125_hz", "nan")
    assert adapter.read_eq_band(125) is None
    hass.states.async_set("number.jbl_bar_1000_eq_125_hz", "inf")
    assert adapter.read_eq_band(125) is None


async def test_play_medium_discovery_and_effective_source_fallback(
    hass: HomeAssistant,
) -> None:
    """Disabled play_medium is ignored; enabled one overrides source until unknown."""
    from homeassistant.helpers import entity_registry as er

    device_id = await setup_jbl_device(hass)
    caps_disabled = discover_jbl_capabilities(hass, device_id)
    assert caps_disabled.play_medium is None

    registry = er.async_get(hass)
    registry.async_update_entity(
        "sensor.jbl_bar_1000_play_medium",
        disabled_by=None,
    )
    hass.states.async_set("sensor.jbl_bar_1000_source", "tv")
    hass.states.async_set("sensor.jbl_bar_1000_play_medium", "AIRPLAY")

    caps_enabled = discover_jbl_capabilities(hass, device_id)
    assert caps_enabled.play_medium == "sensor.jbl_bar_1000_play_medium"
    assert "sensor.jbl_bar_1000_play_medium" in caps_enabled.watched_entity_ids

    adapter = JblSoundbarAdapter(hass, caps_enabled, write_spacing_s=0.0)
    assert adapter.read_play_medium() == "AIRPLAY"
    assert adapter.read_effective_source() == "AIRPLAY"

    hass.states.async_set("sensor.jbl_bar_1000_play_medium", "unknown")
    assert adapter.read_play_medium() is None
    assert adapter.read_effective_source() == "tv"


async def test_partial_eq_and_no_smart_mode(hass: HomeAssistant) -> None:
    """EQ-only bar with partial readable bands applies available bands cleanly."""
    device_id = await setup_jbl_device(
        hass,
        exclude_unique_ids={
            "jbl_bar_1000_smart_mode",
            "jbl_bar_1000_eq_4000",
            "jbl_bar_1000_eq_8000",
        },
        state_overrides={"jbl_bar_1000_eq_2000": "unknown"},
    )
    caps = discover_jbl_capabilities(hass, device_id)
    assert caps.is_valid
    assert caps.smart_mode is None
    recorder = ServiceRecorder(hass)
    recorder.register()
    adapter = JblSoundbarAdapter(hass, caps, write_spacing_s=0.0)

    res = await adapter.async_apply_profile(
        DEFAULT_PROFILES[ProfileId.CLASSICAL_ORCHESTRAL],
        dry_run=False,
    )
    assert res.succeeded is True
    assert res.reason == DecisionReason.APPLIED
    assert all(call[0] == "number" for call in recorder.calls)
    assert [call[2]["entity_id"] for call in recorder.calls] == [
        "number.jbl_bar_1000_eq_125_hz",
        "number.jbl_bar_1000_eq_250_hz",
        "number.jbl_bar_1000_eq_1000_hz",
    ]


async def test_sound_mode_music_on_bar_1300_mk2(hass: HomeAssistant) -> None:
    """Bar 1300 MK2 uses select.select_option('music') instead of switch.turn_off."""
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
        "movie",
        {"options": ["standard", "music", "movie"]},
    )

    caps = discover_jbl_capabilities(hass, device_id)
    assert caps.sound_mode == "select.jbl_bar_1000_sound_mode"
    assert "select.jbl_bar_1000_sound_mode" in caps.watched_entity_ids

    recorder = ServiceRecorder(hass)
    recorder.register()
    adapter = JblSoundbarAdapter(hass, caps, write_spacing_s=0.0)

    res = await adapter.async_apply_profile(
        DEFAULT_PROFILES[ProfileId.CLASSICAL_ORCHESTRAL],
        dry_run=False,
    )
    assert res.succeeded is True
    assert recorder.calls[0] == (
        "select",
        "select_option",
        {"entity_id": "select.jbl_bar_1000_sound_mode", "option": "music"},
    )
    assert not any(call[0] == "switch" for call in recorder.calls)

    # Cinema zeroes EQ bands first, then restores smart_mode=on last
    recorder.calls.clear()
    cinema_res = await adapter.async_apply_profile(
        DEFAULT_PROFILES[ProfileId.CINEMA],
        dry_run=False,
    )
    assert cinema_res.succeeded is True
    assert all(call[0] == "number" for call in recorder.calls[:-1])
    assert recorder.calls[-1] == (
        "switch",
        "turn_on",
        {"entity_id": "switch.jbl_bar_1000_smart_mode"},
    )


async def test_sound_mode_edge_cases_and_new_exclusions(hass: HomeAssistant) -> None:
    """Cover mixed-case options, unavailable sound_mode, fallback, and exclusions."""
    from homeassistant.helpers import entity_registry as er

    device_id = await setup_jbl_device(hass)
    registry = er.async_get(hass)
    for key, domain in (
        ("volume", "number"),
        ("feedback_tone", "switch"),
        ("deep_sleep", "switch"),
        ("sleep_timer", "select"),
        ("broadcast", "select"),
        ("atmos_level", "sensor"),
    ):
        registry.async_get_or_create(
            domain,
            "jbl_bar",
            f"jbl_bar_1000_{key}",
            suggested_object_id=f"jbl_bar_1000_{key}",
            device_id=device_id,
            translation_key=key,
        )
    registry.async_get_or_create(
        "select",
        "jbl_bar",
        "jbl_bar_1000_sound_mode",
        suggested_object_id="jbl_bar_1000_sound_mode",
        device_id=device_id,
        translation_key="sound_mode",
    )

    caps = discover_jbl_capabilities(hass, device_id)
    watched = set(caps.watched_entity_ids)
    for key, domain in (
        ("volume", "number"),
        ("feedback_tone", "switch"),
        ("deep_sleep", "switch"),
        ("sleep_timer", "select"),
        ("broadcast", "select"),
        ("atmos_level", "sensor"),
    ):
        assert f"{domain}.jbl_bar_1000_{key}" not in watched

    recorder = ServiceRecorder(hass)
    recorder.register()
    adapter = JblSoundbarAdapter(hass, caps, write_spacing_s=0.0)
    classical = DEFAULT_PROFILES[ProfileId.CLASSICAL_ORCHESTRAL]

    # Unavailable/unknown sound_mode must return SOUNDBAR_UNAVAILABLE
    hass.states.async_set(
        "select.jbl_bar_1000_sound_mode",
        "unavailable",
        {"options": ["Standard", "Music", "Movie"]},
    )
    assert (
        await adapter.async_apply_profile(classical, dry_run=False)
    ).reason == DecisionReason.SOUNDBAR_UNAVAILABLE
    hass.states.async_set("select.jbl_bar_1000_sound_mode", "unknown", {})
    assert (
        await adapter.async_apply_profile(classical, dry_run=False)
    ).reason == DecisionReason.SOUNDBAR_UNAVAILABLE

    # Mixed-case option string is preserved in select.select_option
    hass.states.async_set(
        "select.jbl_bar_1000_sound_mode",
        "Standard",
        {"options": ["Standard", "Music", "Movie"]},
    )
    import pytest
    from homeassistant.exceptions import ServiceValidationError

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            "select",
            "select_option",
            {"entity_id": "select.jbl_bar_1000_sound_mode", "option": "music"},
            blocking=True,
        )
    assert hass.states.get("select.jbl_bar_1000_sound_mode").state == "Standard"  # type: ignore[union-attr]

    recorder.calls.clear()
    res_case = await adapter.async_apply_profile(classical, dry_run=False)
    assert res_case.succeeded is True
    assert recorder.calls[0] == (
        "select",
        "select_option",
        {"entity_id": "select.jbl_bar_1000_sound_mode", "option": "Music"},
    )
    assert hass.states.get("switch.jbl_bar_1000_smart_mode").state == "off"  # type: ignore[union-attr]
    assert adapter.matches_profile(classical) is True

    # Already aligned mixed-case Music + smart_mode off -> NO_DIFF_NOOP
    noop_res = await adapter.async_apply_profile(classical, dry_run=False)
    assert noop_res.reason == DecisionReason.NO_DIFF_NOOP
    assert noop_res.writes_attempted == 0

    # Individual unavailable EQ band still matches when readable bands match
    hass.states.async_set("number.jbl_bar_1000_eq_125_hz", "unavailable")
    assert adapter.matches_profile(classical) is True
    hass.states.async_set("number.jbl_bar_1000_eq_125_hz", "-3.0")

    # Missing sound_mode state returns SOUNDBAR_UNAVAILABLE and matches_profile False
    hass.states.async_remove("select.jbl_bar_1000_sound_mode")
    assert (
        await adapter.async_apply_profile(classical, dry_run=False)
    ).reason == DecisionReason.SOUNDBAR_UNAVAILABLE
    assert adapter.matches_profile(classical) is False

    # Fallback to switch.turn_off(smart_mode) when 'music' is absent from options
    recorder.calls.clear()
    hass.states.async_set("switch.jbl_bar_1000_smart_mode", "on")
    hass.states.async_set(
        "select.jbl_bar_1000_sound_mode",
        "Standard",
        {"options": ["Standard", "Movie"]},
    )
    res_fallback = await adapter.async_apply_profile(classical, dry_run=False)
    assert res_fallback.succeeded is True
    assert recorder.calls[0] == (
        "switch",
        "turn_off",
        {"entity_id": "switch.jbl_bar_1000_smart_mode"},
    )


async def test_sound_mode_already_music_with_smart_mode_on_reemits_select_option(
    hass: HomeAssistant,
) -> None:
    """Re-emit select_option when smart_mode is on and sound_mode is music/Music."""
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

    caps = discover_jbl_capabilities(hass, device_id)
    recorder = ServiceRecorder(hass)
    recorder.register()
    adapter = JblSoundbarAdapter(hass, caps, write_spacing_s=0.0)
    classical = DEFAULT_PROFILES[ProfileId.CLASSICAL_ORCHESTRAL]

    for current_opt, options in (
        ("music", ["standard", "music", "movie"]),
        ("Music", ["Standard", "Music", "Movie"]),
    ):
        recorder.calls.clear()
        hass.states.async_set("switch.jbl_bar_1000_smart_mode", "on")
        hass.states.async_set(
            "select.jbl_bar_1000_sound_mode",
            current_opt,
            {"options": options},
        )
        res = await adapter.async_apply_profile(classical, dry_run=False)
        assert res.succeeded is True
        assert recorder.calls[0] == (
            "select",
            "select_option",
            {"entity_id": "select.jbl_bar_1000_sound_mode", "option": current_opt},
        )
        assert not any(
            domain == "switch" and service == "turn_off"
            for domain, service, _ in recorder.calls
        )
        assert hass.states.get("switch.jbl_bar_1000_smart_mode").state == "off"  # type: ignore[union-attr]
        assert adapter.matches_profile(classical) is True

        # Unreadable smart_mode while sound_mode is music/Music -> SOUNDBAR_UNAVAILABLE
        for smart_state in ("unknown", "unavailable"):
            recorder.calls.clear()
            hass.states.async_set("switch.jbl_bar_1000_smart_mode", smart_state)
            hass.states.async_set(
                "select.jbl_bar_1000_sound_mode",
                current_opt,
                {"options": options},
            )
            unavail = await adapter.async_apply_profile(classical, dry_run=False)
            assert unavail.reason == DecisionReason.SOUNDBAR_UNAVAILABLE
            assert unavail.writes_attempted == 0
            assert adapter.matches_profile(classical) is False
