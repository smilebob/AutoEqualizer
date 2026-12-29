"""Tests for trigger normalization, guard predicates, and persistent cache."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, patch

from homeassistant.core import HomeAssistant, State

from custom_components.auto_equalizer.cache import ClassificationCache
from custom_components.auto_equalizer.const import (
    CACHE_TAXONOMY_VERSION,
    DEFAULT_VIDEO_SOURCES,
    MAX_METADATA_LEN,
    ProfileId,
    SemanticProfileId,
)
from custom_components.auto_equalizer.trigger import (
    PlayerSnapshot,
    extract_snapshot,
    is_audio_content_type,
    is_music_eligible,
    is_video_source,
    normalize_track,
)


def test_extract_snapshot_ignores_jitter_attributes() -> None:
    """media_position, volume_level, and entity_picture produce equal snapshots."""
    s1 = State(
        "media_player.spotify",
        "playing",
        {
            "media_artist": "Berlin Philharmonic",
            "media_album_name": "Symphony No. 9",
            "media_title": "Adagio",
            "media_position": 10,
            "volume_level": 0.3,
            "entity_picture": "/api/a.jpg",
        },
    )
    s2 = State(
        "media_player.spotify",
        "playing",
        {
            "media_artist": "Berlin Philharmonic",
            "media_album_name": "Symphony No. 9",
            "media_title": "Adagio",
            "media_position": 42,
            "volume_level": 0.7,
            "entity_picture": "/api/b.jpg",
        },
    )
    assert extract_snapshot("media_player.spotify", s1) == extract_snapshot(
        "media_player.spotify", s2
    )


def test_normalize_track_album_artist_and_edition_suffix() -> None:
    """Classical multi-soloist albums share one key; edition suffixes strip."""
    snap1 = PlayerSnapshot(
        entity_id="media_player.spotify",
        state="playing",
        album_artist="Herbert von Karajan",
        artist="Soloist A",
        album="Beethoven: Symphonies (Remastered 2018)",
        title="Movement I",
    )
    snap2 = PlayerSnapshot(
        entity_id="media_player.spotify",
        state="playing",
        album_artist="Herbert von Karajan",
        artist="Soloist B",
        album="Beethoven: Symphonies [Deluxe Edition]",
        title="Movement II",
    )
    t1 = normalize_track(snap1)
    t2 = normalize_track(snap2)
    assert t1.cache_key is not None
    assert t1.cache_key == t2.cache_key
    assert t1.cache_key.startswith("album:")
    assert t1.cache_scope == "album"


def test_normalize_track_preserves_live_and_mono() -> None:
    """Live/mono tags must not collapse into studio albums."""
    studio = normalize_track(
        PlayerSnapshot(
            entity_id="media_player.s",
            state="playing",
            artist="Miles Davis",
            album="Kind of Blue",
            title="So What",
        )
    )
    live = normalize_track(
        PlayerSnapshot(
            entity_id="media_player.s",
            state="playing",
            artist="Miles Davis",
            album="Kind of Blue (Live)",
            title="So What",
        )
    )
    assert studio.cache_key != live.cache_key


def test_normalize_track_compilation_falls_back_to_track_artist() -> None:
    """Various Artists compilations key by track artist + title."""
    t = normalize_track(
        PlayerSnapshot(
            entity_id="media_player.s",
            state="playing",
            album_artist="Various Artists",
            artist="Daft Punk",
            album="Summer Mix",
            title="Around the World",
        )
    )
    assert t.cache_key == "title:daft punk\x1faround the world"
    assert t.cache_scope == "track"


def test_normalize_track_podcast_series_and_radio_channel_keys() -> None:
    """Podcasts key by series; radio streams key by channel and preserve context."""
    pod_state = State(
        "media_player.spotify",
        "playing",
        {
            "media_content_type": "podcast",
            "media_series_title": "Affaires Sensibles",
            "media_title": "Episode 42",
            "app_name": "Pocket Casts",
        },
    )
    pod_snap = extract_snapshot("media_player.spotify", pod_state)
    pod_track = normalize_track(pod_snap)
    assert pod_track.cache_key == "series:affaires sensibles"
    assert pod_track.cache_scope == "series"
    assert pod_track.series_title == "Affaires Sensibles"
    assert pod_track.app_name == "Pocket Casts"
    assert pod_track.content_type == "podcast"

    pod_album = normalize_track(
        PlayerSnapshot(
            entity_id="media_player.spotify",
            state="playing",
            content_type="podcast",
            album="Lex Fridman Podcast",
            title="Ep. 400",
        )
    )
    assert pod_album.cache_key == "series:lex fridman podcast"
    assert pod_album.cache_scope == "series"

    radio_show = normalize_track(
        PlayerSnapshot(
            entity_id="media_player.radio",
            state="playing",
            channel="France Inter",
            title="Le 7/10",
        )
    )
    assert radio_show.cache_key == "channel:france inter\x1fle 7/10"
    assert radio_show.cache_scope == "track"

    radio_station_only = normalize_track(
        PlayerSnapshot(
            entity_id="media_player.radio",
            state="playing",
            channel="TSF Jazz",
        )
    )
    assert radio_station_only.is_empty is False
    assert radio_station_only.cache_key == "channel:tsf jazz"
    assert radio_station_only.cache_scope == "track"

    # URL in title does not block known radio station; URL-only channel is opaque
    radio_with_url_title = normalize_track(
        PlayerSnapshot(
            entity_id="media_player.radio",
            state="playing",
            channel="TSF Jazz",
            title="https://stream.example.com/live.mp3",
        )
    )
    assert radio_with_url_title.is_opaque is False
    assert radio_with_url_title.title == ""
    assert radio_with_url_title.cache_key == "channel:tsf jazz"

    opaque_channel = normalize_track(
        PlayerSnapshot(
            entity_id="media_player.radio",
            state="playing",
            channel="https://stream.example.com/live.mp3",
        )
    )
    assert opaque_channel.is_opaque is True
    assert opaque_channel.cache_key is None

    generic_channel = normalize_track(
        PlayerSnapshot(
            entity_id="media_player.radio",
            state="playing",
            channel="Unknown",
        )
    )
    assert generic_channel.cache_key is None


def test_audio_content_type_eligibility_for_podcasts_and_tv() -> None:
    """Podcasts are eligible on both speakers and TVs; video types stay excluded."""
    assert is_audio_content_type("music", is_tv=True) is True
    assert is_audio_content_type("podcast", is_tv=True) is True
    assert is_audio_content_type("movie", is_tv=True) is False
    assert is_audio_content_type("channel", is_tv=True) is False
    assert is_audio_content_type(None, is_tv=True) is False

    for audio_type in (None, "", "music", "podcast", "track", "album", "playlist"):
        assert is_audio_content_type(audio_type, is_tv=False) is True
    for video_type in ("movie", "video", "tvshow", "game"):
        assert is_audio_content_type(video_type, is_tv=False) is False

    pod_snap = PlayerSnapshot(
        entity_id="media_player.spotify",
        state="playing",
        content_type="podcast",
        series_title="History Daily",
        title="Ep 1",
    )
    assert (
        is_music_eligible(
            {"media_player.spotify": pod_snap},
            ["media_player.spotify"],
            "AIRPLAY",
            DEFAULT_VIDEO_SOURCES,
            [],
        )
        is pod_snap
    )


def test_normalize_track_no_artist_not_cacheable() -> None:
    """Tracks without usable artist are classifiable but not cacheable."""
    t = normalize_track(
        PlayerSnapshot(
            entity_id="media_player.s",
            state="playing",
            album_artist="",
            artist="",
            album="",
            title="Intro",
        )
    )
    assert t.is_empty is False
    assert t.is_opaque is False
    assert t.cache_key is None


def test_normalize_track_opaque_url_and_truncation() -> None:
    """HTTP/RTSP stream URLs are flagged opaque and long fields are truncated."""
    opaque = normalize_track(
        PlayerSnapshot(
            entity_id="media_player.radio",
            state="playing",
            title="https://stream.example.com/live.mp3",
        )
    )
    assert opaque.is_opaque is True
    assert opaque.cache_key is None

    long_title = "A" * (MAX_METADATA_LEN + 50)
    normalized = normalize_track(
        PlayerSnapshot(
            entity_id="media_player.s",
            state="playing",
            artist="Artist",
            title=long_title,
        )
    )
    assert len(normalized.title) == MAX_METADATA_LEN


def test_music_and_video_predicates_shared_video_source() -> None:
    """Shared video player requires content_type == music; video guard holds."""
    tv_music = PlayerSnapshot(
        entity_id="media_player.apple_tv",
        state="playing",
        device_class="tv",
        content_type="music",
        title="Nocturne",
    )
    tv_movie = PlayerSnapshot(
        entity_id="media_player.apple_tv",
        state="playing",
        device_class="tv",
        content_type="movie",
        title="Dune",
    )
    ordered = ["media_player.apple_tv"]
    allow = ["media_player.apple_tv"]

    assert (
        is_music_eligible(
            {"media_player.apple_tv": tv_music},
            ordered,
            "hdmi1",
            DEFAULT_VIDEO_SOURCES,
            allow,
        )
        is not None
    )
    assert (
        is_video_source(
            {"media_player.apple_tv": tv_music},
            ordered,
            "HDMI1",
            "PCM",
            DEFAULT_VIDEO_SOURCES,
            allow,
        )
        is False
    )
    assert (
        is_music_eligible(
            {"media_player.apple_tv": tv_movie},
            ordered,
            "HDMI1",
            DEFAULT_VIDEO_SOURCES,
            allow,
        )
        is None
    )
    assert (
        is_video_source(
            {"media_player.apple_tv": tv_movie},
            ordered,
            "HDMI1",
            "ATMOS",
            DEFAULT_VIDEO_SOURCES,
            allow,
        )
        is True
    )


def test_video_source_not_blocked_by_unallowed_music_player() -> None:
    """A music player on another input does not block HDMI cinema restore."""
    spotify = PlayerSnapshot(
        entity_id="media_player.spotify",
        state="playing",
        content_type="music",
        title="Song",
    )
    assert (
        is_video_source(
            {"media_player.spotify": spotify},
            ["media_player.spotify"],
            "HDMI2",
            "DDP",
            DEFAULT_VIDEO_SOURCES,
            [],
        )
        is True
    )


def test_speaker_without_content_type_allowed_on_video_source() -> None:
    """Non-TV speaker without media_content_type stays eligible on video source."""
    speaker = PlayerSnapshot(
        entity_id="media_player.salon_3",
        state="playing",
        device_class="speaker",
        content_type=None,
        title="Minas Morgul",
    )
    tv_no_type = PlayerSnapshot(
        entity_id="media_player.tv_box",
        state="playing",
        device_class="tv",
        content_type=None,
        title="Some Show",
    )
    assert (
        is_music_eligible(
            {"media_player.salon_3": speaker},
            ["media_player.salon_3"],
            "tv",
            DEFAULT_VIDEO_SOURCES,
            ["media_player.salon_3"],
        )
        is not None
    )
    assert (
        is_video_source(
            {"media_player.salon_3": speaker},
            ["media_player.salon_3"],
            "tv",
            None,
            DEFAULT_VIDEO_SOURCES,
            ["media_player.salon_3"],
        )
        is False
    )
    assert (
        is_music_eligible(
            {"media_player.tv_box": tv_no_type},
            ["media_player.tv_box"],
            "tv",
            DEFAULT_VIDEO_SOURCES,
            ["media_player.tv_box"],
        )
        is None
    )


async def test_cache_fifo_dirty_and_corrupt_recovery(hass: HomeAssistant) -> None:
    """Cache avoids disk write on hit, evicts FIFO, and resets on corrupt JSON."""
    cache = ClassificationCache(hass, "entry_1", max_entries=2, save_delay_s=30.0)
    with (
        patch.object(cache._store, "async_delay_save") as mock_delay,
        patch.object(cache._store, "async_save", new_callable=AsyncMock) as mock_save,
    ):
        await cache.async_load()
        assert cache.get("k1") is None
        mock_delay.assert_not_called()

        cache.set("k1", SemanticProfileId.UNKNOWN)
        assert len(cache) == 0
        mock_delay.assert_not_called()

        cache.set("k1", SemanticProfileId.CLASSICAL_ORCHESTRAL)
        cache.set("k2", SemanticProfileId.JAZZ_ACOUSTIC)
        assert mock_delay.call_count == 2
        assert mock_delay.call_args[0][1] == 30.0
        assert callable(mock_delay.call_args[0][0])

        assert cache.get("k1") == ProfileId.CLASSICAL_ORCHESTRAL
        assert mock_delay.call_count == 2

        cache.set("k3", SemanticProfileId.ROCK_METAL)
        assert cache.get("k1") is None
        assert cache.get("k2") == ProfileId.JAZZ_ACOUSTIC
        assert cache.get("k3") == ProfileId.ROCK_METAL

        await cache.async_flush()
        mock_save.assert_awaited_once()
        await cache.async_flush()
        mock_save.assert_awaited_once()

        assert cache.invalidate("k2") is True
        assert cache.invalidate("missing") is False
        await cache.async_flush()
        assert mock_save.await_count == 2

    with patch.object(
        cache._store,
        "async_load",
        new_callable=AsyncMock,
        side_effect=json.JSONDecodeError("bad", "{", 1),
    ):
        await cache.async_load()
        assert len(cache) == 0

    with patch.object(
        cache._store,
        "async_load",
        new_callable=AsyncMock,
        return_value={"wrong": "schema"},
    ):
        await cache.async_load()
        assert len(cache) == 0

    # Legacy v1 cache (missing or old taxonomy_version) resets and flushes v2 schema
    for legacy_payload in (
        {
            "entries": {
                "album:artist\x1flegacy": {
                    "profile_id": "rock_pop",
                    "created_at": "2026-12-25T10:00:00+00:00",
                },
            }
        },
        {
            "taxonomy_version": 1,
            "entries": {
                "album:artist\x1flegacy": {
                    "profile_id": "rock_pop",
                    "created_at": "2026-12-25T10:00:00+00:00",
                },
            },
        },
        {
            "taxonomy_version": 2,
            "entries": {
                "album:artist\x1fv2": {
                    "profile_id": "electronic_bass",
                    "created_at": "2026-12-26T10:00:00+00:00",
                },
            },
        },
    ):
        with (
            patch.object(
                cache._store,
                "async_load",
                new_callable=AsyncMock,
                return_value=legacy_payload,
            ),
            patch.object(cache._store, "async_delay_save") as mock_reset_save,
            patch.object(
                cache._store, "async_save", new_callable=AsyncMock
            ) as mock_flush_save,
        ):
            await cache.async_load()
            assert len(cache) == 0
            mock_reset_save.assert_called_once()
            await cache.async_flush()
            mock_flush_save.assert_awaited_once_with(
                {"taxonomy_version": CACHE_TAXONOMY_VERSION, "entries": {}}
            )

    with patch.object(
        cache._store,
        "async_load",
        new_callable=AsyncMock,
        return_value={
            "taxonomy_version": CACHE_TAXONOMY_VERSION,
            "entries": {
                "album:artist\x1fvalid": {
                    "profile_id": "hip_hop_urban",
                    "created_at": "2026-12-25T10:00:00+00:00",
                },
                "bad_entry": {"profile_id": "unknown", "created_at": "x"},
                "stale_removed": {"profile_id": "rock_pop", "created_at": "x"},
                "tampered_night": {"profile_id": "night_music", "created_at": "x"},
                "tampered_cinema": {"profile_id": "cinema", "created_at": "x"},
            },
        },
    ):
        await cache.async_load()
        assert len(cache) == 1
        assert cache.get("album:artist\x1fvalid") == ProfileId.HIP_HOP_URBAN

    cache.set("k_night", ProfileId.NIGHT_MUSIC)  # type: ignore[arg-type]
    assert cache.get("k_night") is None
