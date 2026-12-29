"""Select platform for manual AutoEqualizer profile override."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import AutoEqualizerConfigEntry
from .const import DOMAIN, MANUAL_PROFILE_AUTO, ProfileId
from .coordinator import AutoEqualizerCoordinator


def _service_device_info(entry_id: str) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, entry_id)},
        name="AutoEqualizer",
        entry_type=DeviceEntryType.SERVICE,
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AutoEqualizerConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up AutoEqualizer select entity from a config entry."""
    coordinator = entry.runtime_data
    async_add_entities([AutoEqualizerProfileSelect(coordinator, entry.entry_id)])


class AutoEqualizerProfileSelect(SelectEntity):
    """Manual acoustic profile selector (intentionally non-restored)."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "profile"
    _attr_options = [MANUAL_PROFILE_AUTO, *(profile.value for profile in ProfileId)]

    def __init__(self, coordinator: AutoEqualizerCoordinator, entry_id: str) -> None:
        self._coordinator = coordinator
        self._attr_unique_id = f"{entry_id}_profile"
        self._attr_device_info = _service_device_info(entry_id)

    async def async_added_to_hass(self) -> None:
        """Subscribe to coordinator state updates."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                self._coordinator.signal_name,
                self.async_write_ha_state,
            )
        )

    @property
    def current_option(self) -> str:
        """Return 'auto' or the explicitly forced manual profile."""
        return self._coordinator.manual_profile_option

    async def async_select_option(self, option: str) -> None:
        """Force a profile manually or return to automatic classification."""
        await self._coordinator.async_select_profile(option)
