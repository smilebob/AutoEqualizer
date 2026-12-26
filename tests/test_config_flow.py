"""Tests for AutoEqualizer ConfigFlow and OptionsFlowWithReload."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.auto_equalizer.const import (
    CONF_AI_TASK_ENTITY_ID,
    CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES,
    CONF_DEBOUNCE_MISS_S,
    CONF_HARDWARE_PROFILE,
    CONF_JBL_DEVICE_ID,
    CONF_RESTORE_CINEMA,
    CONF_SOURCE_MEDIA_PLAYERS,
    CONF_VIDEO_SOURCES,
    DOMAIN,
    HardwareProfile,
)

from .conftest import make_config_entry, setup_jbl_device


async def test_config_flow_full_success_and_prefill(hass: HomeAssistant) -> None:
    """Two-step flow validates JBL device, prefills media_player, creates entry."""
    device_id = await setup_jbl_device(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_JBL_DEVICE_ID: device_id},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "sources"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_SOURCE_MEDIA_PLAYERS: ["media_player.spotify"],
            CONF_AI_TASK_ENTITY_ID: "ai_task.local_llm",
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "AutoEqualizer (JBL Bar 1000)"
    assert result["data"] == {CONF_JBL_DEVICE_ID: device_id}
    assert result["options"][CONF_RESTORE_CINEMA] is True


async def test_config_flow_validation_errors(hass: HomeAssistant) -> None:
    """Flow reports missing_eq_bands when zero EQ bands exist."""
    all_eq = {f"jbl_bar_1000_eq_{hz}" for hz in (125, 250, 500, 1000, 2000, 4000, 8000)}
    missing_eq = await setup_jbl_device(hass, exclude_unique_ids=all_eq)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_JBL_DEVICE_ID: missing_eq}
    )
    assert result["errors"] == {"base": "missing_eq_bands"}


async def test_config_flow_optional_smart_mode_and_bar_300_default(
    hass: HomeAssistant,
) -> None:
    """Missing smart_mode is allowed; Bar 300 defaults hardware_profile to compact."""
    bar_300 = await setup_jbl_device(
        hass,
        exclude_unique_ids={"jbl_bar_1000_smart_mode"},
        device_name="JBL Bar 300",
        device_model="Bar 300",
    )
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_JBL_DEVICE_ID: bar_300}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "sources"

    created = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_SOURCE_MEDIA_PLAYERS: ["media_player.spotify"],
            CONF_AI_TASK_ENTITY_ID: "ai_task.local_llm",
        },
    )
    assert created["type"] is FlowResultType.CREATE_ENTRY
    assert created["options"][CONF_HARDWARE_PROFILE] == HardwareProfile.COMPACT.value


async def test_config_flow_bar_1300_mk2_and_mk1_defaults(
    hass: HomeAssistant,
) -> None:
    """Bar 1300 MK2 / 1300X default to flagship; Bar 1300 MK1 defaults to subwoofer."""
    bar_1300_mk2 = await setup_jbl_device(
        hass,
        device_name="JBL Bar 1300 MK2",
        device_model="Bar 1300 MK2",
    )
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_JBL_DEVICE_ID: bar_1300_mk2}
    )
    created = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_SOURCE_MEDIA_PLAYERS: ["media_player.spotify"],
            CONF_AI_TASK_ENTITY_ID: "ai_task.local_llm",
        },
    )
    assert created["type"] is FlowResultType.CREATE_ENTRY
    assert created["options"][CONF_HARDWARE_PROFILE] == HardwareProfile.FLAGSHIP.value
    await hass.config_entries.async_remove(created["result"].entry_id)

    bar_1300x = await setup_jbl_device(
        hass,
        device_name="JBL Bar 1300X",
        device_model="Bar 1300X",
    )
    r_x = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    r_x = await hass.config_entries.flow.async_configure(
        r_x["flow_id"], {CONF_JBL_DEVICE_ID: bar_1300x}
    )
    c_x = await hass.config_entries.flow.async_configure(
        r_x["flow_id"],
        {
            CONF_SOURCE_MEDIA_PLAYERS: ["media_player.spotify"],
            CONF_AI_TASK_ENTITY_ID: "ai_task.local_llm",
        },
    )
    assert c_x["options"][CONF_HARDWARE_PROFILE] == HardwareProfile.FLAGSHIP.value
    await hass.config_entries.async_remove(c_x["result"].entry_id)

    bar_1300_mk1 = await setup_jbl_device(
        hass,
        device_name="JBL Bar 1300",
        device_model="Bar 1300 MK1",
    )
    r_1 = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    r_1 = await hass.config_entries.flow.async_configure(
        r_1["flow_id"], {CONF_JBL_DEVICE_ID: bar_1300_mk1}
    )
    c_1 = await hass.config_entries.flow.async_configure(
        r_1["flow_id"],
        {
            CONF_SOURCE_MEDIA_PLAYERS: ["media_player.spotify"],
            CONF_AI_TASK_ENTITY_ID: "ai_task.local_llm",
        },
    )
    assert c_1["options"][CONF_HARDWARE_PROFILE] == HardwareProfile.SUBWOOFER.value

    from custom_components.auto_equalizer.config_flow import _suggest_hardware_profile

    assert _suggest_hardware_profile("Bar 1300 MK2", "Room 300") == "flagship"
    assert _suggest_hardware_profile("Bar 1300-MK2", None) == "flagship"
    assert _suggest_hardware_profile("Bar 1300 MKII", None) == "flagship"
    assert _suggest_hardware_profile("Bar 1300XM2", None) == "flagship"
    assert _suggest_hardware_profile("Bar 1000", "Suite 300W") == "subwoofer"
    assert _suggest_hardware_profile("Bar 1300", "X - Living") == "subwoofer"
    assert _suggest_hardware_profile("Bar 300MK2", None) == "compact"


async def test_config_flow_bar_3000_and_invalid_options_default(
    hass: HomeAssistant,
) -> None:
    """Bar 3000 defaults to subwoofer; invalid stored value normalizes in options."""
    bar_3000 = await setup_jbl_device(
        hass,
        device_name="JBL Bar 3000",
        device_model="Bar 3000",
    )
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_JBL_DEVICE_ID: bar_3000}
    )
    created = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_SOURCE_MEDIA_PLAYERS: ["media_player.spotify"],
            CONF_AI_TASK_ENTITY_ID: "ai_task.local_llm",
        },
    )
    assert created["options"][CONF_HARDWARE_PROFILE] == HardwareProfile.SUBWOOFER.value

    entry = hass.config_entries.async_get_entry(created["result"].entry_id)
    assert entry is not None
    hass.config_entries.async_update_entry(
        entry,
        options={**entry.options, CONF_HARDWARE_PROFILE: "invalid_hw"},
    )
    opt_flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert opt_flow["type"] is FlowResultType.FORM
    data_schema = opt_flow["data_schema"]
    hw_key = next(k for k in data_schema.schema if str(k) == CONF_HARDWARE_PROFILE)
    assert hw_key.default() == HardwareProfile.SUBWOOFER.value


async def test_config_flow_already_configured_and_empty_sources(
    hass: HomeAssistant,
) -> None:
    """Duplicate device aborts; empty media_player list shows error."""
    device_id = await setup_jbl_device(hass)
    existing = make_config_entry(device_id)
    existing.add_to_hass(hass)

    dup = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    dup = await hass.config_entries.flow.async_configure(
        dup["flow_id"], {CONF_JBL_DEVICE_ID: device_id}
    )
    assert dup["type"] is FlowResultType.ABORT
    assert dup["reason"] == "already_configured"

    await hass.config_entries.async_remove(existing.entry_id)
    flow = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    flow = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {CONF_JBL_DEVICE_ID: device_id}
    )
    flow = await hass.config_entries.flow.async_configure(
        flow["flow_id"],
        {
            CONF_SOURCE_MEDIA_PLAYERS: [],
            CONF_AI_TASK_ENTITY_ID: "ai_task.local_llm",
        },
    )
    assert flow["type"] is FlowResultType.FORM
    assert flow["errors"] == {"base": "no_media_player_selected"}


async def test_options_flow_coerces_int_and_reloads(hass: HomeAssistant) -> None:
    """OptionsFlowWithReload coerces debounce_miss_s float to int and updates."""
    device_id = await setup_jbl_device(hass)
    entry = make_config_entry(device_id)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM

    updated = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_SOURCE_MEDIA_PLAYERS: ["media_player.apple_tv"],
            CONF_AI_TASK_ENTITY_ID: "ai_task.cloud_llm",
            CONF_DEBOUNCE_MISS_S: 10.0,
            CONF_RESTORE_CINEMA: False,
            CONF_VIDEO_SOURCES: ["TV", "HDMI1"],
            CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES: ["media_player.apple_tv"],
            CONF_HARDWARE_PROFILE: HardwareProfile.COMPACT.value,
        },
    )
    assert updated["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_DEBOUNCE_MISS_S] == 10
    assert isinstance(entry.options[CONF_DEBOUNCE_MISS_S], int)
    assert entry.options[CONF_RESTORE_CINEMA] is False
    assert entry.options[CONF_SOURCE_MEDIA_PLAYERS] == ["media_player.apple_tv"]
    assert entry.options[CONF_HARDWARE_PROFILE] == HardwareProfile.COMPACT.value
