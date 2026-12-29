"""Immutable acoustic profiles for JBL Bar (JBL One series) soundbars."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

from .const import (
    EQ_BANDS,
    EQ_MAX_DB,
    EQ_MIN_DB,
    HardwareProfile,
    ProfileId,
)

EDITABLE_PROFILES: tuple[ProfileId, ...] = tuple(
    profile for profile in ProfileId if profile != ProfileId.CINEMA
)


@dataclass(frozen=True, slots=True)
class AcousticProfile:
    """Target soundbar state for a named acoustic profile."""

    profile_id: ProfileId
    smart_mode: bool
    bands_db: Mapping[int, float]


def _make_profile(
    profile_id: ProfileId,
    *,
    smart_mode: bool,
    gains: tuple[float, float, float, float, float, float, float],
) -> AcousticProfile:
    """Build an immutable AcousticProfile from ordered 7-band gains."""
    return AcousticProfile(
        profile_id=profile_id,
        smart_mode=smart_mode,
        bands_db=MappingProxyType(dict(zip(EQ_BANDS, gains, strict=True))),
    )


DEFAULT_PROFILES: Mapping[ProfileId, AcousticProfile] = MappingProxyType(
    {
        ProfileId.CLASSICAL_ORCHESTRAL: _make_profile(
            ProfileId.CLASSICAL_ORCHESTRAL,
            smart_mode=False,
            gains=(-3.0, -1.5, 0.0, 0.5, 0.5, 0.5, 1.5),
        ),
        ProfileId.JAZZ_ACOUSTIC: _make_profile(
            ProfileId.JAZZ_ACOUSTIC,
            smart_mode=False,
            gains=(-1.0, -0.5, 0.5, 0.5, 0.5, 0.0, 1.0),
        ),
        ProfileId.POP_VOCAL: _make_profile(
            ProfileId.POP_VOCAL,
            smart_mode=False,
            gains=(0.0, -0.5, 0.0, 0.5, 1.0, 0.5, 1.0),
        ),
        ProfileId.ROCK_METAL: _make_profile(
            ProfileId.ROCK_METAL,
            smart_mode=False,
            gains=(0.5, -1.0, -0.5, 0.0, 0.5, -0.5, 1.0),
        ),
        ProfileId.HIP_HOP_URBAN: _make_profile(
            ProfileId.HIP_HOP_URBAN,
            smart_mode=False,
            gains=(1.0, -1.5, -0.5, 0.5, 1.0, 0.5, 1.5),
        ),
        ProfileId.ELECTRONIC_BASS: _make_profile(
            ProfileId.ELECTRONIC_BASS,
            smart_mode=False,
            gains=(1.5, -1.5, -1.0, -0.5, 0.0, 1.0, 1.5),
        ),
        ProfileId.VOCAL_SPOKEN: _make_profile(
            ProfileId.VOCAL_SPOKEN,
            smart_mode=False,
            gains=(-4.0, -2.5, 0.0, 1.5, 2.0, 0.5, -1.0),
        ),
        ProfileId.AMBIENT_CHILL: _make_profile(
            ProfileId.AMBIENT_CHILL,
            smart_mode=False,
            gains=(0.0, 0.0, 0.0, -0.5, -0.5, -1.0, -1.0),
        ),
        ProfileId.CINEMATIC_EPIC: _make_profile(
            ProfileId.CINEMATIC_EPIC,
            smart_mode=False,
            gains=(1.0, -0.5, 0.5, 0.0, 0.5, 0.5, 1.5),
        ),
        ProfileId.REGGAE_DUB: _make_profile(
            ProfileId.REGGAE_DUB,
            smart_mode=False,
            gains=(1.5, 0.5, -0.5, 0.0, 0.5, -0.5, -0.5),
        ),
        ProfileId.LATIN_GROOVE: _make_profile(
            ProfileId.LATIN_GROOVE,
            smart_mode=False,
            gains=(0.5, 0.5, -0.5, 0.5, 1.0, 0.5, 0.5),
        ),
        ProfileId.NIGHT_MUSIC: _make_profile(
            ProfileId.NIGHT_MUSIC,
            smart_mode=False,
            gains=(-3.0, -1.0, 0.0, 1.0, 1.0, 0.0, 0.5),
        ),
        ProfileId.NEUTRAL: _make_profile(
            ProfileId.NEUTRAL,
            smart_mode=False,
            gains=(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
        ),
        ProfileId.CINEMA: _make_profile(
            ProfileId.CINEMA,
            smart_mode=True,
            gains=(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
        ),
    }
)

FLAGSHIP_PROFILES: Mapping[ProfileId, AcousticProfile] = MappingProxyType(
    {
        ProfileId.CLASSICAL_ORCHESTRAL: _make_profile(
            ProfileId.CLASSICAL_ORCHESTRAL,
            smart_mode=False,
            gains=(-3.5, -1.5, 0.0, 0.5, 0.5, 0.0, 1.0),
        ),
        ProfileId.JAZZ_ACOUSTIC: _make_profile(
            ProfileId.JAZZ_ACOUSTIC,
            smart_mode=False,
            gains=(-1.5, -0.5, 0.5, 0.5, 0.5, 0.0, 0.5),
        ),
        ProfileId.POP_VOCAL: _make_profile(
            ProfileId.POP_VOCAL,
            smart_mode=False,
            gains=(-0.5, -1.0, 0.0, 0.5, 1.0, 0.0, 1.0),
        ),
        ProfileId.ROCK_METAL: _make_profile(
            ProfileId.ROCK_METAL,
            smart_mode=False,
            gains=(0.0, -1.0, -0.5, 0.0, 0.5, -0.5, 0.5),
        ),
        ProfileId.HIP_HOP_URBAN: _make_profile(
            ProfileId.HIP_HOP_URBAN,
            smart_mode=False,
            gains=(0.5, -1.5, -0.5, 0.5, 1.0, 0.5, 1.0),
        ),
        ProfileId.ELECTRONIC_BASS: _make_profile(
            ProfileId.ELECTRONIC_BASS,
            smart_mode=False,
            gains=(1.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0),
        ),
        ProfileId.VOCAL_SPOKEN: _make_profile(
            ProfileId.VOCAL_SPOKEN,
            smart_mode=False,
            gains=(-4.5, -2.5, 0.0, 1.5, 2.0, 0.0, -1.0),
        ),
        ProfileId.AMBIENT_CHILL: _make_profile(
            ProfileId.AMBIENT_CHILL,
            smart_mode=False,
            gains=(-0.5, 0.0, 0.0, -0.5, -0.5, -1.0, -1.0),
        ),
        ProfileId.CINEMATIC_EPIC: _make_profile(
            ProfileId.CINEMATIC_EPIC,
            smart_mode=False,
            gains=(0.5, -0.5, 0.5, 0.0, 0.5, 0.0, 1.0),
        ),
        ProfileId.REGGAE_DUB: _make_profile(
            ProfileId.REGGAE_DUB,
            smart_mode=False,
            gains=(1.0, 0.5, -0.5, 0.0, 0.5, -0.5, -0.5),
        ),
        ProfileId.LATIN_GROOVE: _make_profile(
            ProfileId.LATIN_GROOVE,
            smart_mode=False,
            gains=(0.0, 0.5, -0.5, 0.5, 1.0, 0.0, 0.5),
        ),
        ProfileId.NIGHT_MUSIC: _make_profile(
            ProfileId.NIGHT_MUSIC,
            smart_mode=False,
            gains=(-3.5, -1.0, 0.0, 1.0, 1.0, -0.5, 0.0),
        ),
        ProfileId.NEUTRAL: _make_profile(
            ProfileId.NEUTRAL,
            smart_mode=False,
            gains=(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
        ),
        ProfileId.CINEMA: _make_profile(
            ProfileId.CINEMA,
            smart_mode=True,
            gains=(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
        ),
    }
)

COMPACT_PROFILES: Mapping[ProfileId, AcousticProfile] = MappingProxyType(
    {
        ProfileId.CLASSICAL_ORCHESTRAL: _make_profile(
            ProfileId.CLASSICAL_ORCHESTRAL,
            smart_mode=False,
            gains=(-1.5, -1.0, 0.0, 0.5, 0.5, 0.5, 1.5),
        ),
        ProfileId.JAZZ_ACOUSTIC: _make_profile(
            ProfileId.JAZZ_ACOUSTIC,
            smart_mode=False,
            gains=(0.0, -0.5, 0.5, 0.5, 0.5, 0.0, 1.0),
        ),
        ProfileId.POP_VOCAL: _make_profile(
            ProfileId.POP_VOCAL,
            smart_mode=False,
            gains=(0.5, -1.0, 0.0, 0.5, 1.0, 0.5, 1.0),
        ),
        ProfileId.ROCK_METAL: _make_profile(
            ProfileId.ROCK_METAL,
            smart_mode=False,
            gains=(1.0, -1.0, -0.5, 0.0, 0.5, -0.5, 1.0),
        ),
        ProfileId.HIP_HOP_URBAN: _make_profile(
            ProfileId.HIP_HOP_URBAN,
            smart_mode=False,
            gains=(1.5, -1.5, -0.5, 0.5, 1.0, 0.5, 1.5),
        ),
        ProfileId.ELECTRONIC_BASS: _make_profile(
            ProfileId.ELECTRONIC_BASS,
            smart_mode=False,
            gains=(1.5, -1.5, -1.0, -0.5, 0.0, 1.0, 1.5),
        ),
        ProfileId.VOCAL_SPOKEN: _make_profile(
            ProfileId.VOCAL_SPOKEN,
            smart_mode=False,
            gains=(-2.5, -1.5, 0.0, 1.5, 2.0, 0.5, -1.0),
        ),
        ProfileId.AMBIENT_CHILL: _make_profile(
            ProfileId.AMBIENT_CHILL,
            smart_mode=False,
            gains=(0.5, 0.0, 0.0, -0.5, -0.5, -1.0, -1.0),
        ),
        ProfileId.CINEMATIC_EPIC: _make_profile(
            ProfileId.CINEMATIC_EPIC,
            smart_mode=False,
            gains=(1.5, -0.5, 0.5, 0.0, 0.5, 0.5, 1.5),
        ),
        ProfileId.REGGAE_DUB: _make_profile(
            ProfileId.REGGAE_DUB,
            smart_mode=False,
            gains=(1.5, 0.5, -0.5, 0.0, 0.5, -0.5, -0.5),
        ),
        ProfileId.LATIN_GROOVE: _make_profile(
            ProfileId.LATIN_GROOVE,
            smart_mode=False,
            gains=(1.0, 0.5, -0.5, 0.5, 1.0, 0.5, 0.5),
        ),
        ProfileId.NIGHT_MUSIC: _make_profile(
            ProfileId.NIGHT_MUSIC,
            smart_mode=False,
            gains=(-1.5, -0.5, 0.0, 1.0, 1.0, 0.0, 0.5),
        ),
        ProfileId.NEUTRAL: _make_profile(
            ProfileId.NEUTRAL,
            smart_mode=False,
            gains=(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
        ),
        ProfileId.CINEMA: _make_profile(
            ProfileId.CINEMA,
            smart_mode=True,
            gains=(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
        ),
    }
)


def get_profiles(
    hardware_profile: HardwareProfile,
) -> Mapping[ProfileId, AcousticProfile]:
    """Return the immutable profile map for the selected hardware class."""
    if hardware_profile == HardwareProfile.COMPACT:
        return COMPACT_PROFILES
    if hardware_profile == HardwareProfile.FLAGSHIP:
        return FLAGSHIP_PROFILES
    return DEFAULT_PROFILES


def snap_eq_gain(value: float) -> float:
    """Clamp gain to JBL hardware bounds and snap to 0.5 dB steps."""
    clamped = max(EQ_MIN_DB, min(EQ_MAX_DB, value))
    snapped = round(clamped * 2) / 2
    return 0.0 if snapped == 0.0 else float(snapped)


def apply_profile_overrides(
    base_profiles: Mapping[ProfileId, AcousticProfile],
    raw_overrides: Any,
) -> Mapping[ProfileId, AcousticProfile]:
    """Merge validated per-profile EQ overrides onto immutable base presets.

    Returns ``base_profiles`` directly (identity fast-path) when no valid
    override changes any band after clamping and 0.5 dB snapping.
    """
    if not isinstance(raw_overrides, Mapping) or not raw_overrides:
        return base_profiles

    merged: dict[ProfileId, AcousticProfile] = dict(base_profiles)
    changed = False

    for raw_key, band_map in raw_overrides.items():
        if not isinstance(raw_key, str) or not isinstance(band_map, Mapping):
            continue
        try:
            profile_id = ProfileId(raw_key)
        except ValueError:
            continue
        if profile_id == ProfileId.CINEMA or profile_id not in base_profiles:
            continue

        base_profile = base_profiles[profile_id]
        new_bands: dict[int, float] = {}
        profile_changed = False
        for hz in EQ_BANDS:
            base_val = base_profile.bands_db[hz]
            raw_val = band_map.get(str(hz))
            if (
                isinstance(raw_val, (int, float))
                and not isinstance(raw_val, bool)
                and math.isfinite(raw_val)
            ):
                snapped = snap_eq_gain(float(raw_val))
            else:
                snapped = base_val
            new_bands[hz] = snapped
            if snapped != base_val:
                profile_changed = True

        if profile_changed:
            merged[profile_id] = AcousticProfile(
                profile_id=profile_id,
                smart_mode=base_profile.smart_mode,
                bands_db=MappingProxyType(new_bands),
            )
            changed = True

    if not changed:
        return base_profiles
    return MappingProxyType(merged)
