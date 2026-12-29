"""Tests for AutoEqualizer setup lifecycle, switches, sensors, and buttons."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.auto_equalizer.const import (
    MANUAL_PROFILE_AUTO,
    ActiveProfile,
    DurableMode,
    ProfileId,
)
from custom_components.auto_equalizer.sensor import AutoEqualizerModeSensor

from .conftest import make_config_entry, setup_jbl_device


async def test_setup_entry_not_ready_when_jbl_incomplete(hass: HomeAssistant) -> None:
    """Zero EQ bands puts ConfigEntry into SETUP_RETRY."""
    all_eq = {f"jbl_bar_1000_eq_{hz}" for hz in (125, 250, 500, 1000, 2000, 4000, 8000)}
    device_id = await setup_jbl_device(hass, exclude_unique_ids=all_eq)
    entry = make_config_entry(device_id)
    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_entities_setup_controls_and_unload(hass: HomeAssistant) -> None:
    """Setup creates all 7 entities with expected defaults and unloads cleanly."""
    device_id = await setup_jbl_device(hass)
    entry = make_config_entry(device_id)
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    registry = er.async_get(hass)
    entities = er.async_entries_for_config_entry(registry, entry.entry_id)
    assert len(entities) == 7
    by_uid = {ent.unique_id: ent.entity_id for ent in entities}

    enabled_id = by_uid[f"{entry.entry_id}_enabled"]
    dry_run_id = by_uid[f"{entry.entry_id}_dry_run"]
    profile_id = by_uid[f"{entry.entry_id}_active_profile"]
    mode_id = by_uid[f"{entry.entry_id}_mode"]
    select_id = by_uid[f"{entry.entry_id}_profile"]
    reset_btn = by_uid[f"{entry.entry_id}_reset_override"]
    invalidate_btn = by_uid[f"{entry.entry_id}_invalidate_cache"]

    assert hass.states.get(enabled_id).state == "on"  # type: ignore[union-attr]
    assert hass.states.get(dry_run_id).state == "on"  # type: ignore[union-attr]
    assert hass.states.get(profile_id).state == ActiveProfile.NONE.value  # type: ignore[union-attr]
    assert hass.states.get(mode_id).state == DurableMode.IDLE.value  # type: ignore[union-attr]
    assert hass.states.get(select_id).state == MANUAL_PROFILE_AUTO  # type: ignore[union-attr]
    assert select_id == "select.autoequalizer_profile"
    assert hass.states.get(select_id).attributes["options"] == [  # type: ignore[union-attr]
        MANUAL_PROFILE_AUTO,
        *(profile.value for profile in ProfileId),
    ]
    mode_entry = registry.async_get(mode_id)
    select_entry = registry.async_get(select_id)
    assert mode_entry is not None and select_entry is not None
    assert select_entry.device_id == mode_entry.device_id

    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": select_id, "option": "night_music"},
        blocking=True,
    )
    assert hass.states.get(select_id).state == "night_music"  # type: ignore[union-attr]
    assert hass.states.get(mode_id).state == DurableMode.MANUAL_OVERRIDE.value  # type: ignore[union-attr]
    assert hass.states.get(profile_id).state == ActiveProfile.NIGHT_MUSIC.value  # type: ignore[union-attr]

    # Reloading config entry resets non-restored select to 'auto' and mode to 'idle'
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(select_id).state == MANUAL_PROFILE_AUTO  # type: ignore[union-attr]
    assert hass.states.get(mode_id).state == DurableMode.IDLE.value  # type: ignore[union-attr]

    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": select_id, "option": "night_music"},
        blocking=True,
    )
    assert hass.states.get(select_id).state == "night_music"  # type: ignore[union-attr]

    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": select_id, "option": MANUAL_PROFILE_AUTO},
        blocking=True,
    )
    assert hass.states.get(select_id).state == MANUAL_PROFILE_AUTO  # type: ignore[union-attr]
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


async def test_hardware_profile_wiring_and_invalid_fallback(
    hass: HomeAssistant,
) -> None:
    """async_setup_entry applies compact profile and falls back on invalid value."""
    from custom_components.auto_equalizer.const import (
        CONF_HARDWARE_PROFILE,
        HardwareProfile,
    )
    from custom_components.auto_equalizer.profiles import (
        COMPACT_PROFILES,
        DEFAULT_PROFILES,
        FLAGSHIP_PROFILES,
    )

    device_id = await setup_jbl_device(hass)
    entry_compact = make_config_entry(device_id, entry_id="compact_entry")
    entry_compact.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        entry_compact,
        options={**entry_compact.options, CONF_HARDWARE_PROFILE: "compact"},
    )
    assert await hass.config_entries.async_setup(entry_compact.entry_id)
    await hass.async_block_till_done()
    assert entry_compact.runtime_data.config.hardware_profile == HardwareProfile.COMPACT
    assert entry_compact.runtime_data._profiles is COMPACT_PROFILES
    await hass.config_entries.async_unload(entry_compact.entry_id)

    entry_flagship = make_config_entry(device_id, entry_id="flagship_entry")
    entry_flagship.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        entry_flagship,
        options={**entry_flagship.options, CONF_HARDWARE_PROFILE: "flagship"},
    )
    assert await hass.config_entries.async_setup(entry_flagship.entry_id)
    await hass.async_block_till_done()
    assert (
        entry_flagship.runtime_data.config.hardware_profile == HardwareProfile.FLAGSHIP
    )
    assert entry_flagship.runtime_data._profiles is FLAGSHIP_PROFILES
    await hass.config_entries.async_unload(entry_flagship.entry_id)

    entry_invalid = make_config_entry(device_id, entry_id="invalid_entry")
    entry_invalid.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        entry_invalid,
        options={**entry_invalid.options, CONF_HARDWARE_PROFILE: "unknown_model"},
    )
    assert await hass.config_entries.async_setup(entry_invalid.entry_id)
    await hass.async_block_till_done()
    assert (
        entry_invalid.runtime_data.config.hardware_profile == HardwareProfile.SUBWOOFER
    )
    assert entry_invalid.runtime_data._profiles is DEFAULT_PROFILES
    await hass.config_entries.async_unload(entry_invalid.entry_id)

    entry_legacy = make_config_entry(device_id, entry_id="legacy_entry")
    legacy_opts = {
        k: v for k, v in entry_legacy.options.items() if k != CONF_HARDWARE_PROFILE
    }
    entry_legacy.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry_legacy, options=legacy_opts)
    assert await hass.config_entries.async_setup(entry_legacy.entry_id)
    await hass.async_block_till_done()
    assert (
        entry_legacy.runtime_data.config.hardware_profile == HardwareProfile.SUBWOOFER
    )
    assert entry_legacy.runtime_data._profiles is DEFAULT_PROFILES
    await hass.config_entries.async_unload(entry_legacy.entry_id)
