"""Shared pytest fixtures for AutoEqualizer tests."""

from __future__ import annotations

import json
from collections.abc import Generator
from pathlib import Path
from typing import Any

import pytest
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.auto_equalizer.const import (
    CONF_AI_TASK_ENTITY_ID,
    CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES,
    CONF_DEBOUNCE_MISS_S,
    CONF_JBL_DEVICE_ID,
    CONF_RESTORE_CINEMA,
    CONF_SOURCE_MEDIA_PLAYERS,
    CONF_VIDEO_SOURCES,
    DEFAULT_DEBOUNCE_MISS_S,
    DEFAULT_VIDEO_SOURCES,
    DOMAIN,
)

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "jbl_bar_1000_mk1.json"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(
    enable_custom_integrations: None,
) -> Generator[None]:
    """Enable loading custom integrations from custom_components/."""
    yield


def load_jbl_fixture() -> list[dict[str, Any]]:
    """Load the anonymized SH1FT-W/jbl-bar entity fixture."""
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


async def setup_jbl_device(
    hass: HomeAssistant,
    *,
    exclude_unique_ids: set[str] | None = None,
    entity_id_overrides: dict[str, str] | None = None,
    state_overrides: dict[str, str] | None = None,
    device_name: str = "JBL Bar 1000",
    device_model: str = "Bar 1000 MK1",
) -> str:
    """Populate device_registry, entity_registry, and states from JBL fixture."""
    jbl_entry = MockConfigEntry(domain="jbl_bar", title=device_name, data={})
    jbl_entry.add_to_hass(hass)

    device_reg = dr.async_get(hass)
    entity_reg = er.async_get(hass)

    device = device_reg.async_get_or_create(
        config_entry_id=jbl_entry.entry_id,
        identifiers={("jbl_bar", "test_serial_1000")},
        manufacturer="JBL",
        model=device_model,
        name=device_name,
    )

    excluded = exclude_unique_ids or set()
    id_overrides = entity_id_overrides or {}
    st_overrides = state_overrides or {}

    for item in load_jbl_fixture():
        unique_id = item["unique_id"]
        if unique_id in excluded:
            continue
        domain = item["domain"]
        default_entity_id = item["entity_id"]
        object_id = default_entity_id.split(".", 1)[1]
        disabled_by = (
            er.RegistryEntryDisabler.INTEGRATION
            if item["disabled_by"] == "integration"
            else None
        )
        reg_entry = entity_reg.async_get_or_create(
            domain,
            item["platform"],
            unique_id,
            suggested_object_id=object_id,
            config_entry=jbl_entry,
            device_id=device.id,
            translation_key=item["translation_key"],
            disabled_by=disabled_by,
        )
        final_entity_id = reg_entry.entity_id
        if unique_id in id_overrides:
            updated = entity_reg.async_update_entity(
                reg_entry.entity_id,
                new_entity_id=id_overrides[unique_id],
            )
            final_entity_id = updated.entity_id
        if disabled_by is None:
            initial_state = st_overrides.get(unique_id, item["initial_state"])
            hass.states.async_set(final_entity_id, initial_state)

    return device.id


class ServiceRecorder:
    """Record calls to mocked switch/number services and update hass.states."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.calls: list[tuple[str, str, dict[str, Any]]] = []
        self.fail_on_call: int | None = None
        self.fail_exc: Exception | None = None
        self._call_count = 0

    def register(self) -> None:
        """Register switch, number, and select service mocks."""
        self.hass.services.async_register("switch", "turn_on", self._handle_switch_on)
        self.hass.services.async_register("switch", "turn_off", self._handle_switch_off)
        self.hass.services.async_register("number", "set_value", self._handle_number)
        self.hass.services.async_register(
            "select", "select_option", self._handle_select
        )

    def _maybe_fail(self) -> None:
        self._call_count += 1
        if self.fail_on_call is not None and self._call_count == self.fail_on_call:
            exc = self.fail_exc or RuntimeError("Simulated JBL write error")
            raise exc

    async def _handle_switch_on(self, call: ServiceCall) -> None:
        self.calls.append(("switch", "turn_on", dict(call.data)))
        self._maybe_fail()
        self.hass.states.async_set(call.data["entity_id"], "on")

    async def _handle_switch_off(self, call: ServiceCall) -> None:
        self.calls.append(("switch", "turn_off", dict(call.data)))
        self._maybe_fail()
        self.hass.states.async_set(call.data["entity_id"], "off")

    async def _handle_number(self, call: ServiceCall) -> None:
        self.calls.append(("number", "set_value", dict(call.data)))
        self._maybe_fail()
        self.hass.states.async_set(call.data["entity_id"], str(call.data["value"]))

    async def _handle_select(self, call: ServiceCall) -> None:
        self.calls.append(("select", "select_option", dict(call.data)))
        self._maybe_fail()
        entity_id = call.data["entity_id"]
        option = call.data["option"]
        old = self.hass.states.get(entity_id)
        attrs = dict(old.attributes) if old is not None else {}
        options = attrs.get("options")
        if not isinstance(options, (list, tuple)) or option not in options:
            raise ServiceValidationError(
                f"Option {option} is not valid for {entity_id}"
            )
        self.hass.states.async_set(entity_id, option, attrs)
        if (
            entity_id.endswith("_sound_mode")
            and str(option).strip().casefold() == "music"
        ):
            sm_id = entity_id.replace("select.", "switch.", 1).replace(
                "_sound_mode", "_smart_mode"
            )
            if self.hass.states.get(sm_id) is not None:
                self.hass.states.async_set(sm_id, "off")


def register_ai_task_mock(
    hass: HomeAssistant,
    response_data: dict[str, Any] | list[dict[str, Any] | Exception],
) -> list[dict[str, Any]]:
    """Register a mock ai_task.generate_data service with SupportsResponse.ONLY."""
    calls: list[dict[str, Any]] = []

    async def _handle(call: ServiceCall) -> dict[str, Any]:
        calls.append(dict(call.data))
        if isinstance(response_data, list):
            item = response_data[len(calls) - 1]
            if isinstance(item, Exception):
                raise item
            return {"conversation_id": f"test-{len(calls)}", "data": item}
        return {"conversation_id": f"test-{len(calls)}", "data": response_data}

    hass.services.async_register(
        "ai_task",
        "generate_data",
        _handle,
        supports_response=SupportsResponse.ONLY,
    )
    return calls


class FakeClock:
    """Injectable monotonic clock for deterministic tests."""

    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def make_config_entry(
    jbl_device_id: str,
    *,
    source_media_players: list[str] | None = None,
    ai_task_entity_id: str = "ai_task.local_llm",
    debounce_miss_s: int = DEFAULT_DEBOUNCE_MISS_S,
    restore_cinema: bool = True,
    video_sources: list[str] | None = None,
    allow_music_on_video_sources: list[str] | None = None,
    entry_id: str = "test_entry_id",
) -> MockConfigEntry:
    """Create a MockConfigEntry for AutoEqualizer."""
    return MockConfigEntry(
        domain=DOMAIN,
        entry_id=entry_id,
        unique_id=jbl_device_id,
        title="AutoEqualizer (JBL Bar 1000)",
        data={CONF_JBL_DEVICE_ID: jbl_device_id},
        options={
            CONF_SOURCE_MEDIA_PLAYERS: source_media_players or ["media_player.spotify"],
            CONF_AI_TASK_ENTITY_ID: ai_task_entity_id,
            CONF_DEBOUNCE_MISS_S: debounce_miss_s,
            CONF_RESTORE_CINEMA: restore_cinema,
            CONF_VIDEO_SOURCES: video_sources or list(DEFAULT_VIDEO_SOURCES),
            CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES: allow_music_on_video_sources or [],
        },
    )
