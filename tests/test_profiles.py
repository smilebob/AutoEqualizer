"""Tests for immutable acoustic profiles."""

from __future__ import annotations

import pytest

from custom_components.auto_equalizer.const import (
    EQ_BANDS,
    EQ_MAX_DB,
    EQ_MIN_DB,
    EQ_STEP_DB,
    MAX_POSITIVE_GAIN_DB,
    HardwareProfile,
    ProfileId,
    SemanticProfileId,
)
from custom_components.auto_equalizer.profiles import (
    COMPACT_PROFILES,
    DEFAULT_PROFILES,
    get_profiles,
)


def test_all_profiles_present_and_unknown_excluded() -> None:
    """DEFAULT_PROFILES covers every ProfileId and never includes unknown."""
    assert set(DEFAULT_PROFILES.keys()) == set(ProfileId)
    assert SemanticProfileId.UNKNOWN.value not in {
        pid.value for pid in DEFAULT_PROFILES
    }


def test_profiles_band_constraints() -> None:
    """Every profile in both hardware sets meets bounds, step, and gain cap."""
    for table in (DEFAULT_PROFILES, COMPACT_PROFILES):
        assert set(table.keys()) == set(ProfileId)
        for profile_id, profile in table.items():
            assert tuple(profile.bands_db.keys()) == EQ_BANDS, profile_id
            for hz, gain in profile.bands_db.items():
                assert EQ_MIN_DB <= gain <= EQ_MAX_DB, (profile_id, hz, gain)
                assert gain <= MAX_POSITIVE_GAIN_DB, (profile_id, hz, gain)
                assert (gain / EQ_STEP_DB).is_integer(), (profile_id, hz, gain)


def test_get_profiles_selects_hardware_class() -> None:
    """get_profiles returns compact curves for COMPACT and default for SUBWOOFER."""
    assert get_profiles(HardwareProfile.SUBWOOFER) is DEFAULT_PROFILES
    assert get_profiles(HardwareProfile.COMPACT) is COMPACT_PROFILES
    assert (
        COMPACT_PROFILES[ProfileId.CLASSICAL_ORCHESTRAL].bands_db[125]
        > DEFAULT_PROFILES[ProfileId.CLASSICAL_ORCHESTRAL].bands_db[125]
    )


def test_cinema_and_neutral_profiles() -> None:
    """Cinema enables smart_mode with flat EQ; neutral disables smart_mode."""
    for table in (DEFAULT_PROFILES, COMPACT_PROFILES):
        cinema = table[ProfileId.CINEMA]
        assert cinema.smart_mode is True
        assert all(gain == 0.0 for gain in cinema.bands_db.values())

        neutral = table[ProfileId.NEUTRAL]
        assert neutral.smart_mode is False
        assert all(gain == 0.0 for gain in neutral.bands_db.values())


def test_profiles_are_immutable() -> None:
    """Profile tables and band mappings reject mutation."""
    for table in (DEFAULT_PROFILES, COMPACT_PROFILES):
        with pytest.raises(TypeError):
            table[ProfileId.NEUTRAL] = table[ProfileId.CINEMA]  # type: ignore[index]

        classical = table[ProfileId.CLASSICAL_ORCHESTRAL]
        with pytest.raises(TypeError):
            classical.bands_db[125] = 0.0  # type: ignore[index]
