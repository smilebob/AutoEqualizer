"""Button platform for AutoEqualizer."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import AutoEqualizerConfigEntry
from .const import DOMAIN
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
    """Set up AutoEqualizer buttons from a config entry."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            AutoEqualizerResetOverrideButton(coordinator, entry.entry_id),
            AutoEqualizerInvalidateCacheButton(coordinator, entry.entry_id),
        ]
    )


class _BaseAutoEqualizerButton(ButtonEntity):
    """Shared base for AutoEqualizer configuration buttons."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self,
        coordinator: AutoEqualizerCoordinator,
        entry_id: str,
        key: str,
    ) -> None:
        self._coordinator = coordinator
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry_id}_{key}"
        self._attr_device_info = _service_device_info(entry_id)


class AutoEqualizerResetOverrideButton(_BaseAutoEqualizerButton):
    """Clear manual override and re-evaluate immediately if music plays."""

    def __init__(self, coordinator: AutoEqualizerCoordinator, entry_id: str) -> None:
        super().__init__(coordinator, entry_id, "reset_override")

    async def async_press(self) -> None:
        """Handle button press."""
        await self._coordinator.async_reset_override()


class AutoEqualizerInvalidateCacheButton(_BaseAutoEqualizerButton):
    """Invalidate the cached classification of the current track."""

    def __init__(self, coordinator: AutoEqualizerCoordinator, entry_id: str) -> None:
        super().__init__(coordinator, entry_id, "invalidate_cache")

    async def async_press(self) -> None:
        """Handle button press."""
        await self._coordinator.async_invalidate_current_cache()
