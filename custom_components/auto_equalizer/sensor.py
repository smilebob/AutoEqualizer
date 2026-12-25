"""Sensor platform for AutoEqualizer."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import AutoEqualizerConfigEntry
from .const import DOMAIN, ActiveProfile, DurableMode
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
    """Set up AutoEqualizer sensors from a config entry."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            AutoEqualizerActiveProfileSensor(coordinator, entry.entry_id),
            AutoEqualizerModeSensor(coordinator, entry.entry_id),
        ]
    )


class _BaseAutoEqualizerSensor(SensorEntity):
    """Shared base for AutoEqualizer enum sensors."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_device_class = SensorDeviceClass.ENUM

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


class AutoEqualizerActiveProfileSensor(_BaseAutoEqualizerSensor):
    """Sensor exposing the active acoustic profile."""

    _attr_options = [member.value for member in ActiveProfile]

    def __init__(self, coordinator: AutoEqualizerCoordinator, entry_id: str) -> None:
        super().__init__(coordinator, entry_id, "active_profile")

    @property
    def native_value(self) -> str:
        """Return active profile enum value."""
        return self._coordinator.active_profile.value


class AutoEqualizerModeSensor(_BaseAutoEqualizerSensor):
    """Sensor exposing the durable FSM mode with unrecorded diagnostics."""

    _attr_options = [member.value for member in DurableMode]
    _unrecorded_attributes = frozenset(
        {
            "last_decision_reason",
            "last_source",
            "last_latency_ms",
            "cache_hits",
            "last_error",
        }
    )

    def __init__(self, coordinator: AutoEqualizerCoordinator, entry_id: str) -> None:
        super().__init__(coordinator, entry_id, "mode")

    @property
    def native_value(self) -> str:
        """Return durable FSM mode enum value."""
        return self._coordinator.mode.value

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return volatile diagnostic attributes excluded from Recorder."""
        return self._coordinator.diagnostic_attributes
