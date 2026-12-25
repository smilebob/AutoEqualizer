"""Tests for immutable acoustic profiles."""

from __future__ import annotations

import pytest

from custom_components.auto_equalizer.const import (
    EQ_BANDS,
    EQ_MAX_DB,
    EQ_MIN_DB,
    EQ_STEP_DB,
    MAX_POSITIVE_GAIN_DB,
    ProfileId,
    SemanticProfileId,
)
from custom_components.auto_equalizer.profiles import DEFAULT_PROFILES


def test_all_profiles_present_and_unknown_excluded() -> None:
    """DEFAULT_PROFILES covers every ProfileId and never includes unknown."""
    assert set(DEFAULT_PROFILES.keys()) == set(ProfileId)
    assert SemanticProfileId.UNKNOWN.value not in {
        pid.value for pid in DEFAULT_PROFILES
    }


def test_profiles_band_constraints() -> None:
    """Every profile has 7 EQ bands in bounds, step 0.5 dB, gain <= +3.0 dB."""
    for profile_id, profile in DEFAULT_PROFILES.items():
        assert tuple(profile.bands_db.keys()) == EQ_BANDS, profile_id
        for hz, gain in profile.bands_db.items():
            assert EQ_MIN_DB <= gain <= EQ_MAX_DB, (profile_id, hz, gain)
            assert gain <= MAX_POSITIVE_GAIN_DB, (profile_id, hz, gain)
            assert (gain / EQ_STEP_DB).is_integer(), (profile_id, hz, gain)


def test_cinema_and_neutral_profiles() -> None:
    """Cinema enables smart_mode with flat EQ; neutral disables smart_mode."""
    cinema = DEFAULT_PROFILES[ProfileId.CINEMA]
    assert cinema.smart_mode is True
    assert all(gain == 0.0 for gain in cinema.bands_db.values())

    neutral = DEFAULT_PROFILES[ProfileId.NEUTRAL]
    assert neutral.smart_mode is False
    assert all(gain == 0.0 for gain in neutral.bands_db.values())


def test_profiles_are_immutable() -> None:
    """DEFAULT_PROFILES and band mappings reject mutation."""
    with pytest.raises(TypeError):
        DEFAULT_PROFILES[ProfileId.NEUTRAL] = DEFAULT_PROFILES[ProfileId.CINEMA]  # type: ignore[index]

    classical = DEFAULT_PROFILES[ProfileId.CLASSICAL_ORCHESTRAL]
    with pytest.raises(TypeError):
        classical.bands_db[125] = 0.0  # type: ignore[index]
