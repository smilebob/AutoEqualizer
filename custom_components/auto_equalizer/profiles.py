"""Immutable acoustic profiles for JBL Bar (JBL One series) soundbars."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from .const import EQ_BANDS, HardwareProfile, ProfileId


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
