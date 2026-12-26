"""Tests for immutable acoustic profiles across all JBL hardware tiers."""

from __future__ import annotations

from itertools import combinations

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
    FLAGSHIP_PROFILES,
    get_profiles,
)

ALL_TABLES = (DEFAULT_PROFILES, FLAGSHIP_PROFILES, COMPACT_PROFILES)
ACTIVE_MUSIC_PROFILES = tuple(
    pid for pid in ProfileId if pid not in (ProfileId.NEUTRAL, ProfileId.CINEMA)
)


def test_all_profiles_present_and_unknown_excluded() -> None:
    """Every hardware table covers all 9 ProfileIds and never includes unknown."""
    assert len(ProfileId) == 9
    for table in ALL_TABLES:
        assert set(table.keys()) == set(ProfileId)
        assert SemanticProfileId.UNKNOWN.value not in {pid.value for pid in table}


def test_profiles_band_constraints() -> None:
    """Every profile in all 3 hardware sets meets bounds, step, and gain cap."""
    for table in ALL_TABLES:
        assert set(table.keys()) == set(ProfileId)
        for profile_id, profile in table.items():
            assert tuple(profile.bands_db.keys()) == EQ_BANDS, profile_id
            for hz, gain in profile.bands_db.items():
                assert EQ_MIN_DB <= gain <= EQ_MAX_DB, (profile_id, hz, gain)
                assert gain <= MAX_POSITIVE_GAIN_DB, (profile_id, hz, gain)
                assert (gain / EQ_STEP_DB).is_integer(), (profile_id, hz, gain)


def test_get_profiles_selects_hardware_class() -> None:
    """get_profiles dispatches COMPACT, FLAGSHIP, and SUBWOOFER cleanly."""
    assert get_profiles(HardwareProfile.SUBWOOFER) is DEFAULT_PROFILES
    assert get_profiles(HardwareProfile.FLAGSHIP) is FLAGSHIP_PROFILES
    assert get_profiles(HardwareProfile.COMPACT) is COMPACT_PROFILES


def test_acoustic_invariants_across_hardware_tiers() -> None:
    """Enforce distinctness (>=2.5 dB L1), 125 Hz scaling, and flagship HF restraint."""
    for table in ALL_TABLES:
        for p1, p2 in combinations(ACTIVE_MUSIC_PROFILES, 2):
            l1 = sum(
                abs(table[p1].bands_db[hz] - table[p2].bands_db[hz]) for hz in EQ_BANDS
            )
            assert l1 >= 2.5, f"{p1.value} vs {p2.value}: L1={l1} dB < 2.5 dB"

    for pid in ACTIVE_MUSIC_PROFILES:
        assert (
            FLAGSHIP_PROFILES[pid].bands_db[125]
            <= DEFAULT_PROFILES[pid].bands_db[125]
            <= COMPACT_PROFILES[pid].bands_db[125]
        ), pid
        assert (
            FLAGSHIP_PROFILES[pid].bands_db[4000]
            <= DEFAULT_PROFILES[pid].bands_db[4000]
        ), pid
        assert (
            FLAGSHIP_PROFILES[pid].bands_db[8000]
            <= DEFAULT_PROFILES[pid].bands_db[8000]
        ), pid
        # Bar 300 compact excursion cap at 125 Hz
        assert COMPACT_PROFILES[pid].bands_db[125] <= 1.5, pid


def test_cinema_and_neutral_profiles() -> None:
    """Cinema enables smart_mode with flat EQ; neutral disables smart_mode."""
    for table in ALL_TABLES:
        cinema = table[ProfileId.CINEMA]
        assert cinema.smart_mode is True
        assert all(gain == 0.0 for gain in cinema.bands_db.values())

        neutral = table[ProfileId.NEUTRAL]
        assert neutral.smart_mode is False
        assert all(gain == 0.0 for gain in neutral.bands_db.values())


def test_profiles_are_immutable() -> None:
    """Profile tables and band mappings reject mutation."""
    for table in ALL_TABLES:
        with pytest.raises(TypeError):
            table[ProfileId.NEUTRAL] = table[ProfileId.CINEMA]  # type: ignore[index]

        classical = table[ProfileId.CLASSICAL_ORCHESTRAL]
        with pytest.raises(TypeError):
            classical.bands_db[125] = 0.0  # type: ignore[index]
