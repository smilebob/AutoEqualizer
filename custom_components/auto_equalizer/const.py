"""Constants and enumerations for AutoEqualizer."""

from __future__ import annotations

import re
from enum import StrEnum

DOMAIN = "auto_equalizer"
STORAGE_VERSION = 1

# ConfigEntry data & options keys
CONF_JBL_DEVICE_ID = "jbl_device_id"
CONF_SOURCE_MEDIA_PLAYERS = "source_media_players"
CONF_AI_TASK_ENTITY_ID = "ai_task_entity_id"
CONF_DEBOUNCE_MISS_S = "debounce_miss_s"
CONF_RESTORE_CINEMA = "restore_cinema"
CONF_VIDEO_SOURCES = "video_sources"
CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES = "allow_music_on_video_sources"
CONF_HARDWARE_PROFILE = "hardware_profile"
CONF_PROFILE_OVERRIDES = "profile_overrides"
MANUAL_PROFILE_AUTO = "auto"

# SH1FT-W/jbl-bar contract (Bar 300/500/700/800/1000/1300 MK1 & MK2)
EQ_BANDS: tuple[int, ...] = (125, 250, 500, 1000, 2000, 4000, 8000)
EQ_MIN_DB = -12.0
EQ_MAX_DB = 12.0
EQ_STEP_DB = 0.5
SOUND_MODE_MUSIC = "music"
EXCLUDED_ENTITY_KEYS: frozenset[str] = frozenset(
    {
        "audio_sync",
        "bass",
        "night_mode",
        "nightmode",
        "pure_voice",
        "rear_volume",
        "eq_preset",
        "volume",
        "feedback_tone",
        "deep_sleep",
        "sleep_timer",
        "broadcast",
        "atmos_level",
    }
)

# Safety & timing parameters
MAX_POSITIVE_GAIN_DB = 3.0
WRITE_SPACING_S = 0.2
MAX_METADATA_LEN = 200

ECHO_SETTLE_S = 22.0
POST_WAKE_GRACE_S = 5.0
DEBOUNCE_COALESCE_S = 2.0
DEFAULT_DEBOUNCE_MISS_S = 6
SHARED_VIDEO_PAUSE_GRACE_S = 10.0
SESSION_IDLE_TIMEOUT_S = 300
CINEMA_RETRY_DELAY_S = 1.5

LLM_TIMEOUT_S = 30.0
LLM_FAILURE_THRESHOLD = 3
LLM_COOLDOWN_BASE_S = 60.0
LLM_COOLDOWN_MAX_S = 900.0

CACHE_STORAGE_KEY_PREFIX = "auto_equalizer_cache"
CACHE_TAXONOMY_VERSION = 3
CACHE_MAX_ENTRIES = 5000
CACHE_SAVE_DELAY_S = 30.0
NEGATIVE_CACHE_MAX_ENTRIES = 200

SIGNAL_STATE_UPDATED = f"{DOMAIN}_state_updated"

# Normalization & source filtering
EDITION_SUFFIX_RE = re.compile(
    r"\s*[\(\[]\s*(?:[^)\]]*\b(?:remaster(?:ed)?|deluxe|anniversary|expanded|edition)\b[^)\]]*)\s*[\)\]]\s*$",
    re.IGNORECASE,
)
OPAQUE_STREAM_RE = re.compile(r"^(?:https?|rtsp)://", re.IGNORECASE)

GENERIC_ALBUM_BLACKLIST: frozenset[str] = frozenset(
    {
        "unknown",
        "unknown album",
        "singles",
        "single",
        "greatest hits",
        "best of",
        "compilation",
    }
)
COMPILATION_ARTISTS: frozenset[str] = frozenset(
    {
        "various",
        "various artists",
        "va",
        "multi-artistes",
        "multi artistes",
        "compilation",
        "unknown",
        "unknown artist",
    }
)

DEFAULT_VIDEO_SOURCES: tuple[str, ...] = (
    "TV",
    "HDMI",
    "HDMI1",
    "HDMI2",
    "HDMI3",
    "HDMI_1",
    "HDMI_2",
    "HDMI_3",
    "OPTICAL",
)
VIDEO_AUDIO_FORMAT_TOKENS: tuple[str, ...] = ("atmos", "ddp", "dts", "6ch")
TV_AUDIO_CONTENT_TYPES: frozenset[str] = frozenset({"music", "podcast"})
SPEAKER_AUDIO_CONTENT_TYPES: frozenset[str] = frozenset(
    {"music", "podcast", "audiobook", "radio", "track", "album", "playlist"}
)


class HardwareProfile(StrEnum):
    """Hardware acoustic class selecting subwoofer, flagship, or compact EQ curves."""

    SUBWOOFER = "subwoofer"
    FLAGSHIP = "flagship"
    COMPACT = "compact"


class SemanticProfileId(StrEnum):
    """Closed taxonomy returned by ai_task classification."""

    CLASSICAL_ORCHESTRAL = "classical_orchestral"
    JAZZ_ACOUSTIC = "jazz_acoustic"
    POP_VOCAL = "pop_vocal"
    ROCK_METAL = "rock_metal"
    HIP_HOP_URBAN = "hip_hop_urban"
    ELECTRONIC_BASS = "electronic_bass"
    VOCAL_SPOKEN = "vocal_spoken"
    AMBIENT_CHILL = "ambient_chill"
    CINEMATIC_EPIC = "cinematic_epic"
    REGGAE_DUB = "reggae_dub"
    LATIN_GROOVE = "latin_groove"
    NEUTRAL = "neutral"
    UNKNOWN = "unknown"


class ProfileId(StrEnum):
    """Concrete acoustic profiles mapped to 7-band EQ presets."""

    CLASSICAL_ORCHESTRAL = "classical_orchestral"
    JAZZ_ACOUSTIC = "jazz_acoustic"
    POP_VOCAL = "pop_vocal"
    ROCK_METAL = "rock_metal"
    HIP_HOP_URBAN = "hip_hop_urban"
    ELECTRONIC_BASS = "electronic_bass"
    VOCAL_SPOKEN = "vocal_spoken"
    AMBIENT_CHILL = "ambient_chill"
    CINEMATIC_EPIC = "cinematic_epic"
    REGGAE_DUB = "reggae_dub"
    LATIN_GROOVE = "latin_groove"
    NIGHT_MUSIC = "night_music"
    NEUTRAL = "neutral"
    CINEMA = "cinema"


class ActiveProfile(StrEnum):
    """State exposed by sensor.auto_equalizer_active_profile."""

    CLASSICAL_ORCHESTRAL = "classical_orchestral"
    JAZZ_ACOUSTIC = "jazz_acoustic"
    POP_VOCAL = "pop_vocal"
    ROCK_METAL = "rock_metal"
    HIP_HOP_URBAN = "hip_hop_urban"
    ELECTRONIC_BASS = "electronic_bass"
    VOCAL_SPOKEN = "vocal_spoken"
    AMBIENT_CHILL = "ambient_chill"
    CINEMATIC_EPIC = "cinematic_epic"
    REGGAE_DUB = "reggae_dub"
    LATIN_GROOVE = "latin_groove"
    NIGHT_MUSIC = "night_music"
    NEUTRAL = "neutral"
    CINEMA = "cinema"
    UNCONVERGED = "unconverged"
    NONE = "none"


class ConfidenceLevel(StrEnum):
    """Confidence returned by ai_task classification."""

    HIGH = "high"
    MEDIUM = "medium"
    AMBIGUOUS = "ambiguous"


class DurableMode(StrEnum):
    """Four durable states of the AutoEqualizer FSM."""

    IDLE = "idle"
    MUSIC_ACTIVE = "music_active"
    MOVIE_PASSIVE = "movie_passive"
    MANUAL_OVERRIDE = "manual_override"


class DecisionReason(StrEnum):
    """Diagnostic reason exposed in sensor.auto_equalizer_mode attributes."""

    APPLIED = "applied"
    CACHE_HIT_NOOP = "cache_hit_noop"
    NO_DIFF_NOOP = "no_diff_noop"
    DEBOUNCED = "debounced"
    MANUAL_OVERRIDE_ACTIVE = "manual_override_active"
    MOVIE_GUARD_ACTIVE = "movie_guard_active"
    LOW_CONFIDENCE_NOOP = "low_confidence_noop"
    API_ERROR_NOOP = "api_error_noop"
    SOUNDBAR_OFF = "soundbar_off"
    SOUNDBAR_UNAVAILABLE = "soundbar_unavailable"
    DRY_RUN_WOULD_APPLY = "dry_run_would_apply"
    WRITE_ERROR_UNCONVERGED = "write_error_unconverged"
    DISABLED_NOOP = "disabled_noop"
    MANUAL_RESET = "manual_reset"
    CACHE_INVALIDATED = "cache_invalidated"
