"""AutoEqualizer Home Assistant custom integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP, Platform
from homeassistant.core import Event, HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.event import async_track_state_change_event

from .adapter_jbl import JblSoundbarAdapter, discover_jbl_capabilities
from .cache import ClassificationCache
from .classifier import AiTaskClassifier
from .const import (
    CONF_AI_TASK_ENTITY_ID,
    CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES,
    CONF_DEBOUNCE_MISS_S,
    CONF_HARDWARE_PROFILE,
    CONF_JBL_DEVICE_ID,
    CONF_PROFILE_OVERRIDES,
    CONF_RESTORE_CINEMA,
    CONF_SOURCE_MEDIA_PLAYERS,
    CONF_VIDEO_SOURCES,
    DEFAULT_DEBOUNCE_MISS_S,
    DEFAULT_VIDEO_SOURCES,
    DOMAIN,
    HardwareProfile,
)
from .coordinator import AutoEqualizerCoordinator, CoordinatorConfig

PLATFORMS: list[Platform] = [
    Platform.SWITCH,
    Platform.SENSOR,
    Platform.BUTTON,
    Platform.SELECT,
]

type AutoEqualizerConfigEntry = ConfigEntry[AutoEqualizerCoordinator]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AutoEqualizerConfigEntry,
) -> bool:
    """Set up AutoEqualizer from a config entry."""
    cache = ClassificationCache(hass, entry.entry_id)
    await cache.async_load()

    device_id: str = entry.data[CONF_JBL_DEVICE_ID]
    capabilities = discover_jbl_capabilities(hass, device_id)
    if not capabilities.is_valid:
        raise ConfigEntryNotReady(
            f"JBL device {device_id} missing required EQ band entities "
            f"(eq_bands={len(capabilities.eq_bands)})"
        )

    options = entry.options
    raw_hw = options.get(CONF_HARDWARE_PROFILE, HardwareProfile.SUBWOOFER.value)
    try:
        hardware_profile = HardwareProfile(raw_hw)
    except ValueError:
        hardware_profile = HardwareProfile.SUBWOOFER
    source_players = tuple(options.get(CONF_SOURCE_MEDIA_PLAYERS, ()))
    config = CoordinatorConfig(
        source_media_players=source_players,
        video_sources=tuple(options.get(CONF_VIDEO_SOURCES, DEFAULT_VIDEO_SOURCES)),
        allow_music_on_video_sources=frozenset(
            options.get(CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES, ())
        ),
        debounce_miss_s=float(
            options.get(CONF_DEBOUNCE_MISS_S, DEFAULT_DEBOUNCE_MISS_S)
        ),
        restore_cinema=bool(options.get(CONF_RESTORE_CINEMA, True)),
        hardware_profile=hardware_profile,
        profile_overrides=options.get(CONF_PROFILE_OVERRIDES) or {},
    )

    ai_task_entity_id: str | None = options.get(CONF_AI_TASK_ENTITY_ID)
    if not ai_task_entity_id:
        raise ConfigEntryNotReady(
            f"AutoEqualizer entry {entry.entry_id} missing {CONF_AI_TASK_ENTITY_ID}"
        )
    adapter = JblSoundbarAdapter(hass, capabilities)
    classifier = AiTaskClassifier(hass, ai_task_entity_id)
    coordinator = AutoEqualizerCoordinator(
        hass,
        entry.entry_id,
        config,
        adapter,
        cache,
        classifier,
    )
    entry.runtime_data = coordinator

    # Forward platforms BEFORE subscribing to state changes so RestoreEntity
    # restores switch.enabled and switch.dry_run first.
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    coordinator.initialize_snapshots()

    if source_players:
        entry.async_on_unload(
            async_track_state_change_event(
                hass,
                list(source_players),
                coordinator.async_handle_media_player_event,
            )
        )

    watched_jbl = capabilities.watched_entity_ids
    if watched_jbl:
        entry.async_on_unload(
            async_track_state_change_event(
                hass,
                list(watched_jbl),
                coordinator.async_handle_jbl_event,
            )
        )

    async def _on_ha_stop(_event: Event) -> None:
        await coordinator.async_shutdown()
        await cache.async_flush()

    entry.async_on_unload(
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _on_ha_stop)
    )

    return True


async def async_unload_entry(
    hass: HomeAssistant,
    entry: AutoEqualizerConfigEntry,
) -> bool:
    """Unload an AutoEqualizer config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        coordinator: AutoEqualizerCoordinator = entry.runtime_data
        await coordinator.async_shutdown()
        await coordinator.cache.async_flush()
    return unload_ok


async def async_remove_entry(
    hass: HomeAssistant,
    entry: AutoEqualizerConfigEntry,
) -> None:
    """Remove persisted cache file when a config entry is deleted."""
    cache = ClassificationCache(hass, entry.entry_id)
    await cache.async_remove()


__all__ = [
    "DOMAIN",
    "PLATFORMS",
    "async_remove_entry",
    "async_setup_entry",
    "async_unload_entry",
]
