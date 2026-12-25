"""Switch platform for AutoEqualizer."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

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
    """Set up AutoEqualizer switches from a config entry."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            AutoEqualizerEnabledSwitch(coordinator, entry.entry_id),
            AutoEqualizerDryRunSwitch(coordinator, entry.entry_id),
        ]
    )


class _BaseAutoEqualizerSwitch(RestoreEntity, SwitchEntity):
    """Shared base for AutoEqualizer persistent switches."""

    _attr_has_entity_name = True
    _attr_should_poll = False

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

    def _connect_dispatcher(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                self._coordinator.signal_name,
                self.async_write_ha_state,
            )
        )


class AutoEqualizerEnabledSwitch(_BaseAutoEqualizerSwitch):
    """Master switch enabling or disabling AutoEqualizer."""

    def __init__(self, coordinator: AutoEqualizerCoordinator, entry_id: str) -> None:
        super().__init__(coordinator, entry_id, "enabled")

    @property
    def is_on(self) -> bool:
        """Return True if AutoEqualizer is enabled."""
        return self._coordinator.enabled

    async def async_added_to_hass(self) -> None:
        """Restore previous enabled state (defaults to True), then subscribe."""
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None and last_state.state in ("on", "off"):
            self._coordinator.set_enabled(last_state.state == "on")
        else:
            self._coordinator.set_enabled(True)
        self._connect_dispatcher()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable AutoEqualizer."""
        self._coordinator.set_enabled(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable AutoEqualizer."""
        self._coordinator.set_enabled(False)


class AutoEqualizerDryRunSwitch(_BaseAutoEqualizerSwitch):
    """Simulation switch (defaults to True on fresh install)."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: AutoEqualizerCoordinator, entry_id: str) -> None:
        super().__init__(coordinator, entry_id, "dry_run")

    @property
    def is_on(self) -> bool:
        """Return True if dry-run mode is active."""
        return self._coordinator.dry_run

    async def async_added_to_hass(self) -> None:
        """Restore previous dry-run state (defaults to True), then subscribe."""
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None and last_state.state in ("on", "off"):
            self._coordinator.set_dry_run(last_state.state == "on")
        else:
            self._coordinator.set_dry_run(True)
        self._connect_dispatcher()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable dry-run mode."""
        self._coordinator.set_dry_run(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable dry-run mode and allow soundbar writes."""
        self._coordinator.set_dry_run(False)
