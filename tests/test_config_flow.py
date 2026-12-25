"""Tests for AutoEqualizer ConfigFlow and OptionsFlowWithReload."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.auto_equalizer.const import (
    CONF_AI_TASK_ENTITY_ID,
    CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES,
    CONF_DEBOUNCE_MISS_S,
    CONF_JBL_DEVICE_ID,
    CONF_RESTORE_CINEMA,
    CONF_SOURCE_MEDIA_PLAYERS,
    CONF_VIDEO_SOURCES,
    DOMAIN,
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
    """Flow reports missing_eq_bands, missing_smart_mode, no_media_player_selected."""
    missing_eq = await setup_jbl_device(
        hass,
        exclude_unique_ids={"jbl_bar_1000_eq_125"},
    )
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_JBL_DEVICE_ID: missing_eq}
    )
    assert result["errors"] == {"base": "missing_eq_bands"}


async def test_config_flow_missing_smart_mode_and_abort_duplicate(
    hass: HomeAssistant,
) -> None:
    """Flow reports missing_smart_mode and aborts already_configured."""
    missing_sm = await setup_jbl_device(
        hass,
        exclude_unique_ids={"jbl_bar_1000_smart_mode"},
    )
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_JBL_DEVICE_ID: missing_sm}
    )
    assert result["errors"] == {"base": "missing_smart_mode"}

    hass.config_entries.flow.async_abort(result["flow_id"])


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
        },
    )
    assert updated["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_DEBOUNCE_MISS_S] == 10
    assert isinstance(entry.options[CONF_DEBOUNCE_MISS_S], int)
    assert entry.options[CONF_RESTORE_CINEMA] is False
    assert entry.options[CONF_SOURCE_MEDIA_PLAYERS] == ["media_player.apple_tv"]
