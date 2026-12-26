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
    """Missing EQ band or smart_mode marks capabilities invalid."""
    device_id = await setup_jbl_device(
        hass,
        exclude_unique_ids={"jbl_bar_1000_eq_8000", "jbl_bar_1000_smart_mode"},
    )
    caps = discover_jbl_capabilities(hass, device_id)
    assert not caps.is_valid
    assert caps.missing_eq_bands is True
    assert caps.missing_smart_mode is True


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
    hass.states.async_set("number.jbl_bar_1000_eq_125_hz", "unavailable")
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
