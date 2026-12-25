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
) -> str | None:
    """Build composite JSON-safe cache key or None if non-cacheable."""
    norm_album_artist = _normalize_key_part(album_artist)
    norm_artist = _normalize_key_part(artist)
    norm_album = _normalize_key_part(album, strip_edition=True)
    norm_title = _normalize_key_part(title)

    album_artist_eff = norm_album_artist or norm_artist
    if (
        norm_album
        and norm_album not in GENERIC_ALBUM_BLACKLIST
        and album_artist_eff
        and album_artist_eff not in COMPILATION_ARTISTS
    ):
        return f"album:{album_artist_eff}\x1f{norm_album}"

    track_artist_eff = norm_artist if norm_artist not in COMPILATION_ARTISTS else ""
    if track_artist_eff and norm_title:
        return f"title:{track_artist_eff}\x1f{norm_title}"

    return None


def extract_snapshot(entity_id: str, state: State | None) -> PlayerSnapshot:
    """Build a jitter-filtered PlayerSnapshot from a Home Assistant State."""
    if state is None:
        return PlayerSnapshot(entity_id=entity_id, state="unavailable")
    attrs = state.attributes
    raw_dc = attrs.get("device_class")
    raw_ct = attrs.get("media_content_type")
    return PlayerSnapshot(
        entity_id=entity_id,
        state=state.state,
        device_class=raw_dc.casefold() if isinstance(raw_dc, str) else None,
        content_type=raw_ct.casefold() if isinstance(raw_ct, str) else None,
        album_artist=_clean_raw(attrs.get("media_album_artist")),
        artist=_clean_raw(attrs.get("media_artist")),
        album=_clean_raw(attrs.get("media_album_name")),
        title=_clean_raw(attrs.get("media_title")),
    )


def normalize_track(snapshot: PlayerSnapshot) -> NormalizedTrack:
    """Extract cleaned metadata and compute the cache key for a snapshot."""
    album_artist = _clean_raw(snapshot.album_artist)
    artist = _clean_raw(snapshot.artist)
    album = _clean_raw(snapshot.album)
    title = _clean_raw(snapshot.title)

    is_opaque = bool(
        (title and OPAQUE_STREAM_RE.match(title))
        or (album and OPAQUE_STREAM_RE.match(album))
    )
    is_empty = not (title or album)
    cache_key = (
        None
        if is_opaque or is_empty
        else _build_cache_key(album_artist, artist, album, title)
    )
    return NormalizedTrack(
        album_artist=album_artist,
        artist=artist,
        album=album,
        title=title,
        cache_key=cache_key,
        is_opaque=is_opaque,
        is_empty=is_empty,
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


def _is_player_music_playing(
    snapshot: PlayerSnapshot,
    allow_music_on_video_sources: Collection[str],
) -> bool:
    """Check whether a snapshot represents active music playback."""
    if snapshot.state != "playing":
        return False
    if is_shared_video_player(snapshot, allow_music_on_video_sources):
        return snapshot.content_type == "music"
    return snapshot.content_type in (None, "", "music")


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
            if (
                snapshot is not None
                and snapshot.state == "playing"
                and snapshot.content_type == "music"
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
