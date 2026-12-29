"""Tests for AutoEqualizer ConfigFlow and OptionsFlowWithReload."""

from __future__ import annotations

import pytest
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, InvalidData

from custom_components.auto_equalizer.config_flow import AutoEqualizerOptionsFlow
from custom_components.auto_equalizer.const import (
    CONF_AI_TASK_ENTITY_ID,
    CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES,
    CONF_DEBOUNCE_MISS_S,
    CONF_HARDWARE_PROFILE,
    CONF_JBL_DEVICE_ID,
    CONF_PROFILE_OVERRIDES,
    CONF_RESTORE_CINEMA,
    CONF_SOURCE_MEDIA_PLAYERS,
    CONF_VIDEO_SOURCES,
    DOMAIN,
    EQ_BANDS,
    HardwareProfile,
    ProfileId,
)
from custom_components.auto_equalizer.profiles import (
    DEFAULT_PROFILES,
    FLAGSHIP_PROFILES,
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
    assert result["options"][CONF_PROFILE_OVERRIDES] == {}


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
    opt_menu = await hass.config_entries.options.async_init(entry.entry_id)
    assert opt_menu["type"] is FlowResultType.MENU
    assert opt_menu["menu_options"] == ["general", "select_profile"]
    opt_flow = await hass.config_entries.options.async_configure(
        opt_menu["flow_id"], {"next_step_id": "general"}
    )
    assert opt_flow["type"] is FlowResultType.FORM
    assert opt_flow["step_id"] == "general"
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

    menu = await hass.config_entries.options.async_init(entry.entry_id)
    assert menu["type"] is FlowResultType.MENU
    result = await hass.config_entries.options.async_configure(
        menu["flow_id"], {"next_step_id": "general"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "general"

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


async def test_options_flow_edit_profile_overrides_prune_and_reset(
    hass: HomeAssistant,
) -> None:
    """Curve editor saves overrides, preserves across general, prunes, resets."""
    device_id = await setup_jbl_device(hass)
    entry = make_config_entry(device_id)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    # Save custom curve up to +12.0 / -12.0 dB
    menu = await hass.config_entries.options.async_init(entry.entry_id)
    sel = await hass.config_entries.options.async_configure(
        menu["flow_id"], {"next_step_id": "select_profile"}
    )
    assert sel["type"] is FlowResultType.FORM
    assert sel["step_id"] == "select_profile"

    # Schema rejects cinema before handler runs
    with pytest.raises((InvalidData, vol.Invalid)):
        await hass.config_entries.options.async_configure(
            sel["flow_id"], {"profile_id": ProfileId.CINEMA.value}
        )

    edit = await hass.config_entries.options.async_configure(
        sel["flow_id"], {"profile_id": ProfileId.NIGHT_MUSIC.value}
    )
    assert edit["type"] is FlowResultType.FORM
    assert edit["step_id"] == "edit_profile"

    payload = {f"eq_{hz}": 0.0 for hz in EQ_BANDS}
    payload["eq_125"] = -12.0
    payload["eq_8000"] = 12.0
    payload["reset_default"] = False
    saved = await hass.config_entries.options.async_configure(edit["flow_id"], payload)
    assert saved["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    assert (
        entry.options[CONF_PROFILE_OVERRIDES][ProfileId.NIGHT_MUSIC.value]["125"]
        == -12.0
    )
    assert (
        entry.options[CONF_PROFILE_OVERRIDES][ProfileId.NIGHT_MUSIC.value]["8000"]
        == 12.0
    )
    assert entry.runtime_data._profiles[ProfileId.NIGHT_MUSIC].bands_db[125] == -12.0
    assert entry.runtime_data._profiles[ProfileId.NIGHT_MUSIC].bands_db[8000] == 12.0

    # Saving a second profile preserves NIGHT_MUSIC and snaps off-step input (2.26->2.5)
    menu_second = await hass.config_entries.options.async_init(entry.entry_id)
    sel_second = await hass.config_entries.options.async_configure(
        menu_second["flow_id"], {"next_step_id": "select_profile"}
    )
    edit_second = await hass.config_entries.options.async_configure(
        sel_second["flow_id"], {"profile_id": ProfileId.REGGAE_DUB.value}
    )
    reg_base = DEFAULT_PROFILES[ProfileId.REGGAE_DUB].bands_db
    await hass.config_entries.options.async_configure(
        edit_second["flow_id"],
        {**{f"eq_{hz}": reg_base[hz] for hz in EQ_BANDS}, "eq_500": 2.26},
    )
    await hass.async_block_till_done()
    assert ProfileId.NIGHT_MUSIC.value in entry.options[CONF_PROFILE_OVERRIDES]
    # Sparse persistence: only modified band "500" is stored, so switching
    # hardware_profile never pins untouched bands to the previous tier
    assert entry.options[CONF_PROFILE_OVERRIDES][ProfileId.REGGAE_DUB.value] == {
        "500": 2.5
    }

    # Switching hardware_profile keeps edited band 500 while updating untouched bands
    menu_hw = await hass.config_entries.options.async_init(entry.entry_id)
    gen_hw = await hass.config_entries.options.async_configure(
        menu_hw["flow_id"], {"next_step_id": "general"}
    )
    await hass.config_entries.options.async_configure(
        gen_hw["flow_id"],
        {
            CONF_SOURCE_MEDIA_PLAYERS: ["media_player.spotify"],
            CONF_AI_TASK_ENTITY_ID: "ai_task.local_llm",
            CONF_DEBOUNCE_MISS_S: 6,
            CONF_RESTORE_CINEMA: True,
            CONF_VIDEO_SOURCES: ["TV", "HDMI1"],
            CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES: [],
            CONF_HARDWARE_PROFILE: HardwareProfile.FLAGSHIP.value,
        },
    )
    await hass.async_block_till_done()
    reloaded_reggae = entry.runtime_data._profiles[ProfileId.REGGAE_DUB].bands_db
    assert reloaded_reggae[500] == 2.5
    assert reloaded_reggae[125] == FLAGSHIP_PROFILES[ProfileId.REGGAE_DUB].bands_db[125]

    # Reset REGGAE_DUB so later empty-overrides check remains clean
    menu_clear_reg = await hass.config_entries.options.async_init(entry.entry_id)
    sel_clear_reg = await hass.config_entries.options.async_configure(
        menu_clear_reg["flow_id"], {"next_step_id": "select_profile"}
    )
    edit_clear_reg = await hass.config_entries.options.async_configure(
        sel_clear_reg["flow_id"], {"profile_id": ProfileId.REGGAE_DUB.value}
    )
    await hass.config_entries.options.async_configure(
        edit_clear_reg["flow_id"],
        {**{f"eq_{hz}": 0.0 for hz in EQ_BANDS}, "reset_default": True},
    )
    await hass.async_block_till_done()
    assert ProfileId.REGGAE_DUB.value not in entry.options[CONF_PROFILE_OVERRIDES]
    assert ProfileId.NIGHT_MUSIC.value in entry.options[CONF_PROFILE_OVERRIDES]

    # Saving general options preserves CONF_PROFILE_OVERRIDES
    menu2 = await hass.config_entries.options.async_init(entry.entry_id)
    gen = await hass.config_entries.options.async_configure(
        menu2["flow_id"], {"next_step_id": "general"}
    )
    await hass.config_entries.options.async_configure(
        gen["flow_id"],
        {
            CONF_SOURCE_MEDIA_PLAYERS: ["media_player.spotify"],
            CONF_AI_TASK_ENTITY_ID: "ai_task.local_llm",
            CONF_DEBOUNCE_MISS_S: 8,
            CONF_RESTORE_CINEMA: True,
            CONF_VIDEO_SOURCES: ["TV", "HDMI1"],
            CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES: [],
            CONF_HARDWARE_PROFILE: HardwareProfile.SUBWOOFER.value,
        },
    )
    await hass.async_block_till_done()
    assert ProfileId.NIGHT_MUSIC.value in entry.options[CONF_PROFILE_OVERRIDES]

    # Re-opening edit_profile shows persisted override defaults,
    # and reset_default=True removes the active persisted override
    base_night = DEFAULT_PROFILES[ProfileId.NIGHT_MUSIC].bands_db
    menu_reset = await hass.config_entries.options.async_init(entry.entry_id)
    sel_reset = await hass.config_entries.options.async_configure(
        menu_reset["flow_id"], {"next_step_id": "select_profile"}
    )
    edit_reset = await hass.config_entries.options.async_configure(
        sel_reset["flow_id"], {"profile_id": ProfileId.NIGHT_MUSIC.value}
    )
    eq125_saved = next(
        k for k in edit_reset["data_schema"].schema if str(k) == "eq_125"
    )
    eq8000_saved = next(
        k for k in edit_reset["data_schema"].schema if str(k) == "eq_8000"
    )
    assert eq125_saved.default() == -12.0
    assert eq8000_saved.default() == 12.0
    await hass.config_entries.options.async_configure(
        edit_reset["flow_id"],
        {**{f"eq_{hz}": 5.0 for hz in EQ_BANDS}, "reset_default": True},
    )
    await hass.async_block_till_done()
    assert ProfileId.NIGHT_MUSIC.value not in entry.options[CONF_PROFILE_OVERRIDES]
    assert (
        entry.runtime_data._profiles[ProfileId.NIGHT_MUSIC].bands_db[125]
        == base_night[125]
    )

    # Empty source_media_players in async_step_general shows validation error
    menu_err = await hass.config_entries.options.async_init(entry.entry_id)
    gen_err = await hass.config_entries.options.async_configure(
        menu_err["flow_id"], {"next_step_id": "general"}
    )
    gen_invalid = await hass.config_entries.options.async_configure(
        gen_err["flow_id"],
        {
            CONF_SOURCE_MEDIA_PLAYERS: [],
            CONF_AI_TASK_ENTITY_ID: "ai_task.local_llm",
            CONF_DEBOUNCE_MISS_S: 6,
            CONF_RESTORE_CINEMA: True,
            CONF_VIDEO_SOURCES: ["TV", "HDMI1"],
            CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES: [],
            CONF_HARDWARE_PROFILE: HardwareProfile.FLAGSHIP.value,
        },
    )
    assert gen_invalid["type"] is FlowResultType.FORM
    assert gen_invalid["errors"] == {"base": "no_media_player_selected"}

    # Save an override again, then submit exact base preset to verify pruning
    menu3_add = await hass.config_entries.options.async_init(entry.entry_id)
    sel3_add = await hass.config_entries.options.async_configure(
        menu3_add["flow_id"], {"next_step_id": "select_profile"}
    )
    edit3_add = await hass.config_entries.options.async_configure(
        sel3_add["flow_id"], {"profile_id": ProfileId.NIGHT_MUSIC.value}
    )
    await hass.config_entries.options.async_configure(
        edit3_add["flow_id"],
        {**{f"eq_{hz}": base_night[hz] for hz in EQ_BANDS}, "eq_125": -6.0},
    )
    await hass.async_block_till_done()
    assert ProfileId.NIGHT_MUSIC.value in entry.options[CONF_PROFILE_OVERRIDES]

    menu3 = await hass.config_entries.options.async_init(entry.entry_id)
    sel3 = await hass.config_entries.options.async_configure(
        menu3["flow_id"], {"next_step_id": "select_profile"}
    )
    edit3 = await hass.config_entries.options.async_configure(
        sel3["flow_id"], {"profile_id": ProfileId.NIGHT_MUSIC.value}
    )
    await hass.config_entries.options.async_configure(
        edit3["flow_id"],
        {**{f"eq_{hz}": base_night[hz] for hz in EQ_BANDS}, "reset_default": False},
    )
    await hass.async_block_till_done()
    assert ProfileId.NIGHT_MUSIC.value not in entry.options[CONF_PROFILE_OVERRIDES]

    # reset_default=True on already-default profile succeeds cleanly
    menu4 = await hass.config_entries.options.async_init(entry.entry_id)
    sel4 = await hass.config_entries.options.async_configure(
        menu4["flow_id"], {"next_step_id": "select_profile"}
    )
    edit4 = await hass.config_entries.options.async_configure(
        sel4["flow_id"], {"profile_id": ProfileId.NIGHT_MUSIC.value}
    )
    await hass.config_entries.options.async_configure(
        edit4["flow_id"],
        {**{f"eq_{hz}": 5.0 for hz in EQ_BANDS}, "reset_default": True},
    )
    await hass.async_block_till_done()
    assert entry.options[CONF_PROFILE_OVERRIDES] == {}

    # Handler-level invalid_profile, direct _selected_profile None redirect,
    # corrupted CONF_PROFILE_OVERRIDES & invalid CONF_HARDWARE_PROFILE fallback
    hass.config_entries.async_update_entry(
        entry,
        options={
            **entry.options,
            CONF_HARDWARE_PROFILE: "bad_hw",
            CONF_PROFILE_OVERRIDES: "corrupted",
        },
    )
    flow = AutoEqualizerOptionsFlow()
    flow.hass = hass
    flow.handler = entry.entry_id
    bad_sel = await flow.async_step_select_profile({"profile_id": "cinema"})
    assert bad_sel["type"] is FlowResultType.FORM
    assert bad_sel["errors"] == {"profile_id": "invalid_profile"}

    redirected = await flow.async_step_edit_profile()
    assert redirected["type"] is FlowResultType.FORM
    assert redirected["step_id"] == "select_profile"

    flow._selected_profile = ProfileId.AMBIENT_CHILL
    edit_corrupt = await flow.async_step_edit_profile()
    assert edit_corrupt["type"] is FlowResultType.FORM
    assert edit_corrupt["step_id"] == "edit_profile"
    eq125_key = next(
        k for k in edit_corrupt["data_schema"].schema if str(k) == "eq_125"
    )
    assert (
        eq125_key.default() == DEFAULT_PROFILES[ProfileId.AMBIENT_CHILL].bands_db[125]
    )
