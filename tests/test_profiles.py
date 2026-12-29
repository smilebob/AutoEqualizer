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
    EDITABLE_PROFILES,
    FLAGSHIP_PROFILES,
    apply_profile_overrides,
    get_profiles,
    snap_eq_gain,
)

ALL_TABLES = (DEFAULT_PROFILES, FLAGSHIP_PROFILES, COMPACT_PROFILES)
ACTIVE_MUSIC_PROFILES = tuple(
    pid for pid in ProfileId if pid not in (ProfileId.NEUTRAL, ProfileId.CINEMA)
)


def test_all_profiles_present_and_unknown_excluded() -> None:
    """Every hardware table covers all 14 ProfileIds and never includes unknown."""
    assert len(ProfileId) == 14
    assert len(SemanticProfileId) == 13
    assert len(EDITABLE_PROFILES) == 13
    assert ProfileId.CINEMA not in EDITABLE_PROFILES
    assert ProfileId.NIGHT_MUSIC in ProfileId
    assert ProfileId.NIGHT_MUSIC.value not in {p.value for p in SemanticProfileId}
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


def test_snap_eq_gain_clamps_and_snaps() -> None:
    """snap_eq_gain clamps to [-12, +12], snaps to 0.5 dB, and avoids -0.0."""
    assert snap_eq_gain(15.0) == 12.0
    assert snap_eq_gain(-15.0) == -12.0
    assert snap_eq_gain(0.51) == 0.5
    assert snap_eq_gain(-0.1) == 0.0
    assert snap_eq_gain(3.74) == 3.5
    assert snap_eq_gain(3.76) == 4.0


def test_apply_profile_overrides_validation_and_fast_path() -> None:
    """apply_profile_overrides sanitizes, preserves identity, and stays immutable."""
    assert apply_profile_overrides(DEFAULT_PROFILES, None) is DEFAULT_PROFILES
    assert apply_profile_overrides(DEFAULT_PROFILES, {}) is DEFAULT_PROFILES
    assert apply_profile_overrides(DEFAULT_PROFILES, ["bad"]) is DEFAULT_PROFILES

    # Post-snap equal-to-base value (0.51 -> 0.5) keeps identity fast-path
    base_pop_1000 = DEFAULT_PROFILES[ProfileId.POP_VOCAL].bands_db[1000]
    assert (
        apply_profile_overrides(
            DEFAULT_PROFILES,
            {ProfileId.POP_VOCAL.value: {"1000": base_pop_1000 + 0.01}},
        )
        is DEFAULT_PROFILES
    )

    # Unknown keys, cinema, non-mapping entries, bool, non-numeric, NaN, inf ignored
    assert (
        apply_profile_overrides(
            DEFAULT_PROFILES,
            {
                "not_a_profile": {"125": 4.0},
                ProfileId.CINEMA.value: {"125": 4.0},
                ProfileId.POP_VOCAL.value: "not_a_mapping",
                ProfileId.ROCK_METAL.value: {
                    "125": True,
                    "250": "2.5",
                    "500": None,
                    "1000": float("nan"),
                    "2000": float("inf"),
                },
            },
        )
        is DEFAULT_PROFILES
    )

    # Valid override up to +12.0 / -12.0 dB with clamping and snapping
    merged = apply_profile_overrides(
        DEFAULT_PROFILES,
        {
            ProfileId.AMBIENT_CHILL.value: {
                "125": -15.0,
                "250": 15.0,
                "500": 2.26,
                "1000": "bad",
            }
        },
    )
    assert merged is not DEFAULT_PROFILES
    ambient = merged[ProfileId.AMBIENT_CHILL]
    assert ambient.bands_db[125] == -12.0
    assert ambient.bands_db[250] == 12.0
    assert ambient.bands_db[500] == 2.5
    assert (
        ambient.bands_db[1000]
        == DEFAULT_PROFILES[ProfileId.AMBIENT_CHILL].bands_db[1000]
    )
    assert ambient.smart_mode is False
    with pytest.raises(TypeError):
        ambient.bands_db[125] = 0.0  # type: ignore[index]
    with pytest.raises(TypeError):
        merged[ProfileId.NEUTRAL] = ambient  # type: ignore[index]
