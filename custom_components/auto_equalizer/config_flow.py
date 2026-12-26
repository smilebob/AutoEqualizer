"""Config flow and options flow for AutoEqualizer."""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.selector import (
    BooleanSelector,
    DeviceFilterSelectorConfig,
    DeviceSelector,
    DeviceSelectorConfig,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
)

from .adapter_jbl import discover_jbl_capabilities
from .const import (
    CONF_AI_TASK_ENTITY_ID,
    CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES,
    CONF_DEBOUNCE_MISS_S,
    CONF_HARDWARE_PROFILE,
    CONF_JBL_DEVICE_ID,
    CONF_RESTORE_CINEMA,
    CONF_SOURCE_MEDIA_PLAYERS,
    CONF_VIDEO_SOURCES,
    DEFAULT_DEBOUNCE_MISS_S,
    DEFAULT_VIDEO_SOURCES,
    DOMAIN,
    HardwareProfile,
)

_COMPACT_MODEL_RE = re.compile(r"(?<!\d)300(?:[\s_-]*mk[\s_-]*[12])?(?![\da-z])")
_FLAGSHIP_MODEL_RE = re.compile(
    r"(?<!\d)1300(?:[\s_-]*x\b|[\s_-]*x?[\s_-]*(?:mk[\s_-]*(?:2|ii)|m2)\b)"
)


def _suggest_hardware_profile(
    model: str | None,
    name: str | None = None,
) -> str:
    """Infer initial HardwareProfile suggestion from model first, then name."""
    for raw in (model, name):
        hint = (raw or "").strip().casefold()
        if not hint:
            continue
        if _FLAGSHIP_MODEL_RE.search(hint) is not None:
            return HardwareProfile.FLAGSHIP.value
        if _COMPACT_MODEL_RE.search(hint) is not None:
            return HardwareProfile.COMPACT.value
    return HardwareProfile.SUBWOOFER.value


def _options_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Build schema for AutoEqualizerOptionsFlow."""
    raw_hw = defaults.get(CONF_HARDWARE_PROFILE, HardwareProfile.SUBWOOFER.value)
    try:
        hw_default = HardwareProfile(raw_hw).value
    except ValueError:
        hw_default = HardwareProfile.SUBWOOFER.value
    return vol.Schema(
        {
            vol.Required(
                CONF_SOURCE_MEDIA_PLAYERS,
                default=defaults.get(CONF_SOURCE_MEDIA_PLAYERS, []),
            ): EntitySelector(
                EntitySelectorConfig(domain="media_player", multiple=True)
            ),
            vol.Required(
                CONF_AI_TASK_ENTITY_ID,
                default=defaults.get(CONF_AI_TASK_ENTITY_ID, vol.UNDEFINED),
            ): EntitySelector(EntitySelectorConfig(domain="ai_task")),
            vol.Required(
                CONF_DEBOUNCE_MISS_S,
                default=defaults.get(CONF_DEBOUNCE_MISS_S, DEFAULT_DEBOUNCE_MISS_S),
            ): vol.All(
                NumberSelector(
                    NumberSelectorConfig(
                        min=2,
                        max=30,
                        step=1,
                        mode=NumberSelectorMode.BOX,
                    )
                ),
                vol.Coerce(int),
            ),
            vol.Required(
                CONF_RESTORE_CINEMA,
                default=defaults.get(CONF_RESTORE_CINEMA, True),
            ): BooleanSelector(),
            vol.Required(
                CONF_VIDEO_SOURCES,
                default=defaults.get(CONF_VIDEO_SOURCES, list(DEFAULT_VIDEO_SOURCES)),
            ): SelectSelector(
                SelectSelectorConfig(
                    options=list(DEFAULT_VIDEO_SOURCES),
                    multiple=True,
                    custom_value=True,
                )
            ),
            vol.Required(
                CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES,
                default=defaults.get(CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES, []),
            ): EntitySelector(
                EntitySelectorConfig(domain="media_player", multiple=True)
            ),
            vol.Required(
                CONF_HARDWARE_PROFILE,
                default=hw_default,
            ): SelectSelector(
                SelectSelectorConfig(
                    options=[profile.value for profile in HardwareProfile],
                    translation_key="hardware_profile",
                )
            ),
        }
    )


class AutoEqualizerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Two-step ConfigFlow for AutoEqualizer."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize temporary flow state."""
        self._jbl_device_id: str | None = None
        self._device_name: str = "JBL Bar"
        self._suggested_media_player: str | None = None
        self._suggested_hardware_profile: str = HardwareProfile.SUBWOOFER.value

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Step 1: select the SH1FT-W/jbl-bar device and validate entities."""
        errors: dict[str, str] = {}
        if user_input is not None:
            device_id: str = user_input[CONF_JBL_DEVICE_ID]
            caps = discover_jbl_capabilities(self.hass, device_id)
            if caps.missing_eq_bands:
                errors["base"] = "missing_eq_bands"
            else:
                await self.async_set_unique_id(device_id)
                self._abort_if_unique_id_configured()
                device = dr.async_get(self.hass).async_get(device_id)
                self._jbl_device_id = device_id
                self._device_name = (
                    (device.name_by_user or device.name) if device else "JBL Bar"
                ) or "JBL Bar"
                self._suggested_media_player = caps.media_player
                self._suggested_hardware_profile = _suggest_hardware_profile(
                    device.model if device else None,
                    device.name if device else None,
                )
                return await self.async_step_sources()

        schema = vol.Schema(
            {
                vol.Required(CONF_JBL_DEVICE_ID): DeviceSelector(
                    DeviceSelectorConfig(
                        filter=DeviceFilterSelectorConfig(integration="jbl_bar")
                    )
                )
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_sources(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Step 2: select source media_player entities and ai_task entity."""
        errors: dict[str, str] = {}
        if user_input is not None:
            players: list[str] = user_input.get(CONF_SOURCE_MEDIA_PLAYERS, [])
            if not players:
                errors["base"] = "no_media_player_selected"
            elif self._jbl_device_id is None:
                return self.async_abort(reason="already_configured")
            else:
                return self.async_create_entry(
                    title=f"AutoEqualizer ({self._device_name})",
                    data={CONF_JBL_DEVICE_ID: self._jbl_device_id},
                    options={
                        CONF_SOURCE_MEDIA_PLAYERS: players,
                        CONF_AI_TASK_ENTITY_ID: user_input[CONF_AI_TASK_ENTITY_ID],
                        CONF_DEBOUNCE_MISS_S: DEFAULT_DEBOUNCE_MISS_S,
                        CONF_RESTORE_CINEMA: True,
                        CONF_VIDEO_SOURCES: list(DEFAULT_VIDEO_SOURCES),
                        CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES: [],
                        CONF_HARDWARE_PROFILE: user_input.get(
                            CONF_HARDWARE_PROFILE,
                            self._suggested_hardware_profile,
                        ),
                    },
                )

        default_players = (
            [self._suggested_media_player] if self._suggested_media_player else []
        )
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SOURCE_MEDIA_PLAYERS,
                    default=default_players,
                ): EntitySelector(
                    EntitySelectorConfig(domain="media_player", multiple=True)
                ),
                vol.Required(CONF_AI_TASK_ENTITY_ID): EntitySelector(
                    EntitySelectorConfig(domain="ai_task")
                ),
                vol.Required(
                    CONF_HARDWARE_PROFILE,
                    default=self._suggested_hardware_profile,
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=[profile.value for profile in HardwareProfile],
                        translation_key="hardware_profile",
                    )
                ),
            }
        )
        return self.async_show_form(
            step_id="sources",
            data_schema=schema,
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: ConfigEntry,
    ) -> AutoEqualizerOptionsFlow:
        """Return the options flow handler."""
        return AutoEqualizerOptionsFlow()


class AutoEqualizerOptionsFlow(OptionsFlowWithReload):
    """Options flow that reloads the integration automatically on save."""

    async def async_step_init(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Manage AutoEqualizer runtime options."""
        errors: dict[str, str] = {}
        if user_input is not None:
            players: list[str] = user_input.get(CONF_SOURCE_MEDIA_PLAYERS, [])
            if not players:
                errors["base"] = "no_media_player_selected"
            else:
                return self.async_create_entry(data=user_input)

        defaults = (
            user_input if user_input is not None else dict(self.config_entry.options)
        )
        return self.async_show_form(
            step_id="init",
            data_schema=_options_schema(defaults),
            errors=errors,
        )
