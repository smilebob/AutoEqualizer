"""Tests for AutoEqualizer setup lifecycle, switches, sensors, and buttons."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.auto_equalizer.const import ActiveProfile, DurableMode
from custom_components.auto_equalizer.sensor import AutoEqualizerModeSensor

from .conftest import make_config_entry, setup_jbl_device


async def test_setup_entry_not_ready_when_jbl_incomplete(hass: HomeAssistant) -> None:
    """Missing required JBL entities puts ConfigEntry into SETUP_RETRY."""
    device_id = await setup_jbl_device(
        hass,
        exclude_unique_ids={"jbl_bar_1000_eq_8000"},
    )
    entry = make_config_entry(device_id)
    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_entities_setup_controls_and_unload(hass: HomeAssistant) -> None:
    """Setup creates all 6 entities with expected defaults and unloads cleanly."""
    device_id = await setup_jbl_device(hass)
    entry = make_config_entry(device_id)
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    registry = er.async_get(hass)
    entities = er.async_entries_for_config_entry(registry, entry.entry_id)
    assert len(entities) == 6
    by_uid = {ent.unique_id: ent.entity_id for ent in entities}

    enabled_id = by_uid[f"{entry.entry_id}_enabled"]
    dry_run_id = by_uid[f"{entry.entry_id}_dry_run"]
    profile_id = by_uid[f"{entry.entry_id}_active_profile"]
    mode_id = by_uid[f"{entry.entry_id}_mode"]
    reset_btn = by_uid[f"{entry.entry_id}_reset_override"]
    invalidate_btn = by_uid[f"{entry.entry_id}_invalidate_cache"]

    assert hass.states.get(enabled_id).state == "on"  # type: ignore[union-attr]
    assert hass.states.get(dry_run_id).state == "on"  # type: ignore[union-attr]
    assert hass.states.get(profile_id).state == ActiveProfile.NONE.value  # type: ignore[union-attr]
    assert hass.states.get(mode_id).state == DurableMode.IDLE.value  # type: ignore[union-attr]

    assert AutoEqualizerModeSensor._unrecorded_attributes == frozenset(
        {
            "last_decision_reason",
            "last_source",
            "last_latency_ms",
            "cache_hits",
            "last_error",
        }
    )

    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": dry_run_id}, blocking=True
    )
    assert hass.states.get(dry_run_id).state == "off"  # type: ignore[union-attr]

    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": enabled_id}, blocking=True
    )
    assert hass.states.get(enabled_id).state == "off"  # type: ignore[union-attr]

    # Buttons are safe no-ops when disabled / idle.
    await hass.services.async_call(
        "button", "press", {"entity_id": reset_btn}, blocking=True
    )
    await hass.services.async_call(
        "button", "press", {"entity_id": invalidate_btn}, blocking=True
    )

    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": enabled_id}, blocking=True
    )
    assert hass.states.get(enabled_id).state == "on"  # type: ignore[union-attr]

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED
