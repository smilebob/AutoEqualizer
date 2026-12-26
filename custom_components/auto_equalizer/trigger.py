"""Pure normalization, anti-jitter snapshots, and music/video guard predicates."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass

from homeassistant.core import State

from .const import (
    COMPILATION_ARTISTS,
    EDITION_SUFFIX_RE,
    GENERIC_ALBUM_BLACKLIST,
    MAX_METADATA_LEN,
    OPAQUE_STREAM_RE,
    SPEAKER_AUDIO_CONTENT_TYPES,
    TV_AUDIO_CONTENT_TYPES,
    VIDEO_AUDIO_FORMAT_TOKENS,
)

_WHITESPACE_RE = re.compile(r"\s+")
_UNAVAILABLE_STATES = frozenset({"unknown", "unavailable"})


@dataclass(frozen=True, slots=True)
class PlayerSnapshot:
    """Whitelist projection of a media_player state to filter jitter."""

    entity_id: str
    state: str
    device_class: str | None = None
    content_type: str | None = None
    album_artist: str = ""
    artist: str = ""
    album: str = ""
    title: str = ""
    series_title: str = ""
    channel: str = ""
    playlist: str = ""
    app_name: str = ""


@dataclass(frozen=True, slots=True)
class NormalizedTrack:
    """Cleaned raw metadata (for LLM) and deterministic cache key."""

    album_artist: str
    artist: str
    album: str
    title: str
    cache_key: str | None
    is_opaque: bool
    is_empty: bool
    series_title: str = ""
    channel: str = ""
    playlist: str = ""
    app_name: str = ""
    content_type: str | None = None
    cache_scope: str = "track"


def _clean_raw(value: object) -> str:
    """Normalize whitespace and truncate a raw metadata value."""
    if not isinstance(value, str):
        return ""
    collapsed = _WHITESPACE_RE.sub(" ", value).strip()
    return collapsed[:MAX_METADATA_LEN]


def _normalize_key_part(value: str, *, strip_edition: bool = False) -> str:
    """Apply NFKC, casefold, whitespace collapse, and optional edition strip."""
    text = unicodedata.normalize("NFKC", value)
    text = _WHITESPACE_RE.sub(" ", text).strip()
    if strip_edition:
        text = EDITION_SUFFIX_RE.sub("", text).strip()
    return text.casefold()[:MAX_METADATA_LEN]


def _build_cache_key(
    album_artist: str,
    artist: str,
    album: str,
    title: str,
    *,
    series_title: str = "",
    channel: str = "",
    content_type: str | None = None,
) -> str | None:
    """Build composite JSON-safe cache key or None if non-cacheable."""
    norm_album_artist = _normalize_key_part(album_artist)
    norm_artist = _normalize_key_part(artist)
    norm_album = _normalize_key_part(album, strip_edition=True)
    norm_title = _normalize_key_part(title)
    norm_series = _normalize_key_part(series_title)
    norm_channel = _normalize_key_part(channel)

    if content_type == "podcast":
        podcast_show = norm_series or norm_album
        if podcast_show and podcast_show not in GENERIC_ALBUM_BLACKLIST:
            return f"series:{podcast_show}"

    album_artist_eff = norm_album_artist or norm_artist
    if (
        norm_album
        and norm_album not in GENERIC_ALBUM_BLACKLIST
        and album_artist_eff
        and album_artist_eff not in COMPILATION_ARTISTS
    ):
        return f"album:{album_artist_eff}\x1f{norm_album}"

    if norm_series and norm_series not in GENERIC_ALBUM_BLACKLIST:
        return f"series:{norm_series}"

    track_artist_eff = norm_artist if norm_artist not in COMPILATION_ARTISTS else ""
    if track_artist_eff and norm_title:
        return f"title:{track_artist_eff}\x1f{norm_title}"

    if norm_channel and norm_channel not in GENERIC_ALBUM_BLACKLIST:
        if norm_title:
            return f"channel:{norm_channel}\x1f{norm_title}"
        return f"channel:{norm_channel}"

    return None


def _cache_scope_for_key(cache_key: str | None) -> str:
    """Derive LLM classification scope from deterministic cache key prefix."""
    if cache_key:
        if cache_key.startswith("album:"):
            return "album"
        if cache_key.startswith("series:"):
            return "series"
    return "track"


def extract_snapshot(entity_id: str, state: State | None) -> PlayerSnapshot:
    """Build a jitter-filtered PlayerSnapshot from a Home Assistant State."""
    if state is None:
        return PlayerSnapshot(entity_id=entity_id, state="unavailable")
    attrs = state.attributes
    raw_dc = attrs.get("device_class")
    raw_ct = attrs.get("media_content_type")
    device_class = raw_dc.strip().casefold() if isinstance(raw_dc, str) else None
    content_type = raw_ct.strip().casefold() if isinstance(raw_ct, str) else None
    return PlayerSnapshot(
        entity_id=entity_id,
        state=state.state,
        device_class=device_class or None,
        content_type=content_type or None,
        album_artist=_clean_raw(attrs.get("media_album_artist")),
        artist=_clean_raw(attrs.get("media_artist")),
        album=_clean_raw(attrs.get("media_album_name")),
        title=_clean_raw(attrs.get("media_title")),
        series_title=_clean_raw(attrs.get("media_series_title")),
        channel=_clean_raw(attrs.get("media_channel")),
        playlist=_clean_raw(attrs.get("media_playlist")),
        app_name=_clean_raw(attrs.get("app_name")),
    )


def _strip_opaque_url(value: str) -> tuple[str, bool]:
    """Return ('', True) if value is a raw stream URL, else (value, False)."""
    if value and OPAQUE_STREAM_RE.match(value):
        return "", True
    return value, False


def normalize_track(snapshot: PlayerSnapshot) -> NormalizedTrack:
    """Extract cleaned metadata and compute the cache key for a snapshot."""
    album_artist = _clean_raw(snapshot.album_artist)
    artist = _clean_raw(snapshot.artist)
    album, album_opaque = _strip_opaque_url(_clean_raw(snapshot.album))
    title, title_opaque = _strip_opaque_url(_clean_raw(snapshot.title))
    series_title, series_opaque = _strip_opaque_url(_clean_raw(snapshot.series_title))
    channel, channel_opaque = _strip_opaque_url(_clean_raw(snapshot.channel))
    playlist = _clean_raw(snapshot.playlist)
    app_name = _clean_raw(snapshot.app_name)
    content_type = snapshot.content_type

    has_clean_identity = bool(title or album or series_title or channel)
    any_opaque = album_opaque or title_opaque or series_opaque or channel_opaque
    is_opaque = any_opaque and not has_clean_identity
    is_empty = not has_clean_identity and not any_opaque
    cache_key = (
        None
        if is_opaque or is_empty
        else _build_cache_key(
            album_artist,
            artist,
            album,
            title,
            series_title=series_title,
            channel=channel,
            content_type=content_type,
        )
    )
    return NormalizedTrack(
        album_artist=album_artist,
        artist=artist,
        album=album,
        title=title,
        cache_key=cache_key,
        is_opaque=is_opaque,
        is_empty=is_empty,
        series_title=series_title,
        channel=channel,
        playlist=playlist,
        app_name=app_name,
        content_type=content_type,
        cache_scope=_cache_scope_for_key(cache_key),
    )


def normalize_source(source: str | None) -> str | None:
    """Normalize a JBL source sensor string for case-insensitive matching."""
    if source is None:
        return None
    cleaned = source.strip().casefold()
    if not cleaned or cleaned in _UNAVAILABLE_STATES:
        return None
    return cleaned


def is_shared_video_player(
    snapshot: PlayerSnapshot,
    allow_music_on_video_sources: Collection[str],
) -> bool:
    """Return True if the player can also carry video content."""
    return (
        snapshot.entity_id in allow_music_on_video_sources
        or snapshot.device_class == "tv"
    )


def is_audio_content_type(
    content_type: str | None,
    *,
    is_tv: bool = False,
) -> bool:
    """Return True when media_content_type represents eligible audio content."""
    if is_tv:
        return content_type in TV_AUDIO_CONTENT_TYPES
    return (
        content_type is None
        or content_type == ""
        or content_type in SPEAKER_AUDIO_CONTENT_TYPES
    )


def _is_player_music_playing(
    snapshot: PlayerSnapshot,
    allow_music_on_video_sources: Collection[str],
) -> bool:
    """Check whether a snapshot represents active music or podcast playback."""
    if snapshot.state != "playing":
        return False
    return is_audio_content_type(
        snapshot.content_type,
        is_tv=(snapshot.device_class == "tv"),
    )


def select_active_music_player(
    snapshots: Mapping[str, PlayerSnapshot],
    ordered_ids: Sequence[str],
    allow_music_on_video_sources: Collection[str],
) -> PlayerSnapshot | None:
    """Return the first playing music player according to configured order."""
    for entity_id in ordered_ids:
        snapshot = snapshots.get(entity_id)
        if snapshot is not None and _is_player_music_playing(
            snapshot, allow_music_on_video_sources
        ):
            return snapshot
    return None


def _normalized_video_sources(video_sources: Collection[str]) -> frozenset[str]:
    """Normalize configured video source names."""
    return frozenset(
        norm for src in video_sources if (norm := normalize_source(src)) is not None
    )


def is_music_eligible(
    snapshots: Mapping[str, PlayerSnapshot],
    ordered_ids: Sequence[str],
    source: str | None,
    video_sources: Collection[str],
    allow_music_on_video_sources: Collection[str],
) -> PlayerSnapshot | None:
    """Return the active eligible music player, or None if blocked by video."""
    active = select_active_music_player(
        snapshots, ordered_ids, allow_music_on_video_sources
    )
    if active is None:
        return None
    norm_source = normalize_source(source)
    norm_video = _normalized_video_sources(video_sources)
    if (
        norm_source is not None
        and norm_source in norm_video
        and active.entity_id not in allow_music_on_video_sources
    ):
        return None
    return active


def is_video_source(
    snapshots: Mapping[str, PlayerSnapshot],
    ordered_ids: Sequence[str],
    source: str | None,
    audio_format: str | None,
    video_sources: Collection[str],
    allow_music_on_video_sources: Collection[str],
) -> bool:
    """Return True when the soundbar is serving a movie/TV video source."""
    norm_source = normalize_source(source)
    norm_video = _normalized_video_sources(video_sources)

    if norm_source is not None and norm_source in norm_video:
        for entity_id in allow_music_on_video_sources:
            if entity_id not in ordered_ids:
                continue
            snapshot = snapshots.get(entity_id)
            if snapshot is not None and _is_player_music_playing(
                snapshot, allow_music_on_video_sources
            ):
                return False
        return True

    active = select_active_music_player(
        snapshots, ordered_ids, allow_music_on_video_sources
    )
    if active is not None:
        return False

    if not audio_format:
        return False
    fmt_lower = audio_format.strip().casefold()
    if fmt_lower in _UNAVAILABLE_STATES:
        return False
    return any(token in fmt_lower for token in VIDEO_AUDIO_FORMAT_TOKENS)
