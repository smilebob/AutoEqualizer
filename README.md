<img src="custom_components/auto_equalizer/brand/icon.png" alt="AutoEqualizer for Home Assistant" width="96" />

# AutoEqualizer for Home Assistant — AI 7-Band Equalizer for JBL Bar (HACS)

[![Validate](https://github.com/smilebob/AutoEqualizer/actions/workflows/validate.yml/badge.svg)](https://github.com/smilebob/AutoEqualizer/actions/workflows/validate.yml)
[![Latest Release](https://img.shields.io/github/v/release/smilebob/AutoEqualizer)](https://github.com/smilebob/AutoEqualizer/releases/latest)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
[![EQ Guide](https://img.shields.io/badge/Interactive_EQ_Guide-EN%20%7C%20FR-ff6b2c)](https://smilebob.github.io/AutoEqualizer/)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=smilebob&repository=AutoEqualizer&category=integration)

Home Assistant custom integration (HACS) that automatically adapts the **7-band equalizer** and `smart_mode` of a **JBL Bar (JBL One series: Bar 300, 500, 700, 800, 1000, 1300, 1300X MK1 & MK2)** soundbar (controlled locally via [SH1FT-W/jbl-bar](https://github.com/SH1FT-W/jbl-bar)) based on the music, podcast, or radio currently playing.

AutoEqualizer observes configured `media_player` sources, classifies audio through Home Assistant's native [`ai_task.generate_data`](https://www.home-assistant.io/integrations/ai_task/) action (local **Ollama** or cloud LLMs) into a closed catalog of 11 active acoustic profiles (plus manual-only `night_music`, `neutral`, and fixed `cinema`), caches results persistently in `.storage`, writes only the minimal EQ differential locally, yields to manual overrides, and restores flat `0.0 dB` + `cinema` Smart Mode when video/TV playback starts.

## Why AutoEqualizer vs. JBL One App

| Feature | JBL One App (Stock) | AutoEqualizer (HACS) |
| :--- | :--- | :--- |
| **EQ Precision** | 3-band manual (Bass / Mid / Treble) | **7-band automated** (`125 Hz – 8 kHz`, `0.5 dB` step) |
| **Per-Genre Switching** | Manual every track/playlist | **Automatic** via `ai_task` + persistent `.storage` cache |
| **Smart Mode Handling** | Easy to leave ON during music | **OFF for music**, auto-restored ON for TV/movies |
| **Hardware Voicing** | One generic curve | **3 calibrated tiers**: `compact`, `subwoofer` (10"), `flagship` (12" / dual-8") |
| **AI Privacy & Keys** | N/A | **0 API keys stored** — supports 100% local Ollama |
| **Manual Overrides** | Overwritten by naive automations | **Yields cleanly** after the `22 s` settle window |

## Architecture

```mermaid
flowchart LR
    MP["media_player\n(Spotify / AirPlay / Cast / MA)"] --> AE["AutoEqualizer FSM"]
    AE --> CACHE[".storage Cache\n(0 LLM calls on hits)"]
    CACHE -->|miss| AI["ai_task.generate_data\n(Ollama / OpenAI / Gemini / Anthropic)"]
    AI --> PROF["14 Immutable 7-Band Profiles\n(profiles.py)"]
    CACHE -->|hit| PROF
    PROF -->|"minimal diff (local)"| JBL["SH1FT-W/jbl-bar\n(JBL One Soundbar)"]
```

## Compatible JBL Bar Models & Interactive 7-Band EQ Guides

| Model | Channels & Subwoofer | AutoEqualizer Tier | Dedicated EQ Guide |
| :--- | :--- | :---: | :--- |
| **JBL Bar 300 (MK1 & MK2)** | 5.0 all-in-one (no external sub) | `compact` | [Bar 300 EQ Settings](https://smilebob.github.io/AutoEqualizer/en/jbl-bar-300-eq-settings/) |
| **JBL Bar 500 (MK1 & MK2)** | 5.1 · 10" wireless sub | `subwoofer` | [Bar 500 EQ Settings](https://smilebob.github.io/AutoEqualizer/en/jbl-bar-500-eq-settings/) |
| **JBL Bar 700 (MK1 & MK2)** | 5.1 detachable · 10" sub | `subwoofer` | [Bar 700 EQ Settings](https://smilebob.github.io/AutoEqualizer/en/jbl-bar-700-eq-settings/) |
| **JBL Bar 800 (MK1 & MK2)** | 5.1.2 Dolby Atmos · 10" sub | `subwoofer` | [Bar 800 EQ Settings](https://smilebob.github.io/AutoEqualizer/en/jbl-bar-800-eq-settings/) |
| **JBL Bar 1000 (MK1 & MK2)** | 7.1.4 Dolby Atmos · 10" sub | `subwoofer` | [Bar 1000 EQ Settings](https://smilebob.github.io/AutoEqualizer/en/jbl-bar-1000-eq-settings/) |
| **JBL Bar 1300 (MK1 & MK2)** | 11.1.4 · 10" (MK1) / 12" (MK2) | `subwoofer` / `flagship` | [Bar 1300 EQ Settings](https://smilebob.github.io/AutoEqualizer/en/jbl-bar-1300-eq-settings/) |
| **JBL Bar 1300X (MK1 & MK2)** | 11.1.4 · 12" / dual-8" sub | `flagship` | [Bar 1300X EQ Settings](https://smilebob.github.io/AutoEqualizer/en/jbl-bar-1300x-eq-settings/) |

Browse the full [Interactive 14-Profile Visualizer (EN/FR)](https://smilebob.github.io/AutoEqualizer/en/profiles/), the [`ai_task` & Ollama guide](https://smilebob.github.io/AutoEqualizer/en/home-assistant-ai-task-ollama-eq/), the [Smart Mode guide](https://smilebob.github.io/AutoEqualizer/en/jbl-bar-smart-mode-music-vs-movie/), and the [Spotify/AirPlay/Chromecast setup](https://smilebob.github.io/AutoEqualizer/en/spotify-airplay-chromecast-jbl-bar/).

## Prerequisites

- Home Assistant `>= 2025.8.0`
- [SH1FT-W/jbl-bar](https://github.com/SH1FT-W/jbl-bar) configured for your JBL Bar (Bar 300, 500, 700, 800, 1000, 1300 MK1 & MK2)
- An AI provider integration exposing an `ai_task` entity (Ollama local, OpenAI, Google Generative AI, Anthropic, OpenRouter, etc.)
- *(Recommended for AirPlay / Chromecast / Spotify Connect)*: enable the `sensor.*_play_medium` entity in `SH1FT-W/jbl-bar` (disabled by default). When enabled, AutoEqualizer prefers it over `sensor.*_source` to distinguish network audio streams from `TV`/`HDMI` inputs.

## Installation via HACS

1. In HACS, open the menu `⋮` → **Custom repositories** and add `https://github.com/smilebob/AutoEqualizer` (category: **Integration**).
2. Install **AutoEqualizer** and restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration → AutoEqualizer**.

## Configuration & Dry-Run Rollout

AutoEqualizer does not store any API key directly. Configure your API key (or local Ollama URL) in Home Assistant's native provider integration, create an **AI Task** sub-entry (`ai_task.<name>`), and select it during setup.

1. Select your JBL Bar device (EQ bands, optional `smart_mode`, optional `sound_mode`, `power`, `source`, `audio_format`, and optional `play_medium` are discovered dynamically from the entity registry).
2. Choose the source `media_player` entities to monitor (in priority order), your `ai_task` entity, and your **hardware profile** (`subwoofer` for 10" sub Bar 500/700/800/1000 MK1 & MK2 and Bar 1300 MK1, `flagship` for 12" / dual-8" multi-tweeter Bar 1300 MK2 & Bar 1300X, or `compact` for Bar 300 MK1 & MK2 without external subwoofer).
3. On fresh installation, **`switch.auto_equalizer_dry_run` defaults to `on`**: no commands are sent to the soundbar while you verify decisions in `sensor.auto_equalizer_mode` and the logs.
4. To inspect the exact band-by-band diff during `dry_run`, enable `INFO` logging for `custom_components.auto_equalizer` (e.g. via **Developer Tools → Actions → `logger.set_level`**):
   ```yaml
   custom_components.auto_equalizer: info
   ```
5. Switch `dry_run` to `off` once the simulated profiles match your listening preferences.

Home Assistant UI translations are included in **English** and **French**.

## Acoustic Profiles

The LLM never generates raw dB values; it classifies into a closed set of 11 active semantic profiles (plus `neutral` and `unknown`) mapped locally to bounded 7-band EQ curves (`-12..+12 dB`, step `0.5 dB`, built-in positive gain capped at `+3.0 dB`). `night_music` is manual-only (excluded from LLM classification) and `cinema` stays fixed (`smart_mode=True`, flat `0.0 dB`).

You can customize any profile except `cinema` under **Settings → Devices & services → AutoEqualizer → Configure → Customize EQ curves** over the full JBL hardware range (`-12.0..+12.0 dB`, step `0.5 dB`), with a per-profile reset button. Values above `+3.0 dB` may trigger the soundbar's internal DSP limiter or clipping at high volume.

### Subwoofer Profile (`subwoofer` — 10" Sub: Bar 500/700/800/1000 MK1 & MK2, Bar 1300 MK1)

| Profile | `smart_mode` | 125 Hz | 250 Hz | 500 Hz | 1 kHz | 2 kHz | 4 kHz | 8 kHz |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `classical_orchestral` | `False` | `-3.0` | `-1.5` | `0.0` | `+0.5` | `+0.5` | `+0.5` | `+1.5` |
| `jazz_acoustic` | `False` | `-1.0` | `-0.5` | `+0.5` | `+0.5` | `+0.5` | `0.0` | `+1.0` |
| `pop_vocal` | `False` | `0.0` | `-0.5` | `0.0` | `+0.5` | `+1.0` | `+0.5` | `+1.0` |
| `rock_metal` | `False` | `+0.5` | `-1.0` | `-0.5` | `0.0` | `+0.5` | `-0.5` | `+1.0` |
| `hip_hop_urban` | `False` | `+1.0` | `-1.5` | `-0.5` | `+0.5` | `+1.0` | `+0.5` | `+1.5` |
| `electronic_bass` | `False` | `+1.5` | `-1.5` | `-1.0` | `-0.5` | `0.0` | `+1.0` | `+1.5` |
| `vocal_spoken` | `False` | `-4.0` | `-2.5` | `0.0` | `+1.5` | `+2.0` | `+0.5` | `-1.0` |
| `ambient_chill` | `False` | `0.0` | `0.0` | `0.0` | `-0.5` | `-0.5` | `-1.0` | `-1.0` |
| `cinematic_epic` | `False` | `+1.0` | `-0.5` | `+0.5` | `0.0` | `+0.5` | `+0.5` | `+1.5` |
| `reggae_dub` | `False` | `+1.5` | `+0.5` | `-0.5` | `0.0` | `+0.5` | `-0.5` | `-0.5` |
| `latin_groove` | `False` | `+0.5` | `+0.5` | `-0.5` | `+0.5` | `+1.0` | `+0.5` | `+0.5` |
| `night_music` *(manual)* | `False` | `-3.0` | `-1.0` | `0.0` | `+1.0` | `+1.0` | `0.0` | `+0.5` |
| `neutral` | `False` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` |
| `cinema` *(fixed)* | `True` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` |

### Flagship Profile (`flagship` — 12" / Dual-8" Sub + Multi-Tweeters: Bar 1300 MK2, Bar 1300X)

| Profile | `smart_mode` | 125 Hz | 250 Hz | 500 Hz | 1 kHz | 2 kHz | 4 kHz | 8 kHz |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `classical_orchestral` | `False` | `-3.5` | `-1.5` | `0.0` | `+0.5` | `+0.5` | `0.0` | `+1.0` |
| `jazz_acoustic` | `False` | `-1.5` | `-0.5` | `+0.5` | `+0.5` | `+0.5` | `0.0` | `+0.5` |
| `pop_vocal` | `False` | `-0.5` | `-1.0` | `0.0` | `+0.5` | `+1.0` | `0.0` | `+1.0` |
| `rock_metal` | `False` | `0.0` | `-1.0` | `-0.5` | `0.0` | `+0.5` | `-0.5` | `+0.5` |
| `hip_hop_urban` | `False` | `+0.5` | `-1.5` | `-0.5` | `+0.5` | `+1.0` | `+0.5` | `+1.0` |
| `electronic_bass` | `False` | `+1.0` | `-1.5` | `-1.0` | `-0.5` | `0.0` | `+0.5` | `+1.0` |
| `vocal_spoken` | `False` | `-4.5` | `-2.5` | `0.0` | `+1.5` | `+2.0` | `0.0` | `-1.0` |
| `ambient_chill` | `False` | `-0.5` | `0.0` | `0.0` | `-0.5` | `-0.5` | `-1.0` | `-1.0` |
| `cinematic_epic` | `False` | `+0.5` | `-0.5` | `+0.5` | `0.0` | `+0.5` | `0.0` | `+1.0` |
| `reggae_dub` | `False` | `+1.0` | `+0.5` | `-0.5` | `0.0` | `+0.5` | `-0.5` | `-0.5` |
| `latin_groove` | `False` | `0.0` | `+0.5` | `-0.5` | `+0.5` | `+1.0` | `0.0` | `+0.5` |
| `night_music` *(manual)* | `False` | `-3.5` | `-1.0` | `0.0` | `+1.0` | `+1.0` | `-0.5` | `0.0` |
| `neutral` | `False` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` |
| `cinema` *(fixed)* | `True` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` |

### Compact Profile (`compact` — Bar 300 MK1 & MK2 / no external subwoofer)

| Profile | `smart_mode` | 125 Hz | 250 Hz | 500 Hz | 1 kHz | 2 kHz | 4 kHz | 8 kHz |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `classical_orchestral` | `False` | `-1.5` | `-1.0` | `0.0` | `+0.5` | `+0.5` | `+0.5` | `+1.5` |
| `jazz_acoustic` | `False` | `0.0` | `-0.5` | `+0.5` | `+0.5` | `+0.5` | `0.0` | `+1.0` |
| `pop_vocal` | `False` | `+0.5` | `-1.0` | `0.0` | `+0.5` | `+1.0` | `+0.5` | `+1.0` |
| `rock_metal` | `False` | `+1.0` | `-1.0` | `-0.5` | `0.0` | `+0.5` | `-0.5` | `+1.0` |
| `hip_hop_urban` | `False` | `+1.5` | `-1.5` | `-0.5` | `+0.5` | `+1.0` | `+0.5` | `+1.5` |
| `electronic_bass` | `False` | `+1.5` | `-1.5` | `-1.0` | `-0.5` | `0.0` | `+1.0` | `+1.5` |
| `vocal_spoken` | `False` | `-2.5` | `-1.5` | `0.0` | `+1.5` | `+2.0` | `+0.5` | `-1.0` |
| `ambient_chill` | `False` | `+0.5` | `0.0` | `0.0` | `-0.5` | `-0.5` | `-1.0` | `-1.0` |
| `cinematic_epic` | `False` | `+1.5` | `-0.5` | `+0.5` | `0.0` | `+0.5` | `+0.5` | `+1.5` |
| `reggae_dub` | `False` | `+1.5` | `+0.5` | `-0.5` | `0.0` | `+0.5` | `-0.5` | `-0.5` |
| `latin_groove` | `False` | `+1.0` | `+0.5` | `-0.5` | `+0.5` | `+1.0` | `+0.5` | `+0.5` |
| `night_music` *(manual)* | `False` | `-1.5` | `-0.5` | `0.0` | `+1.0` | `+1.0` | `0.0` | `+0.5` |
| `neutral` | `False` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` |
| `cinema` *(fixed)* | `True` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` |

## Exposed Entities

- `switch.autoequalizer_enabled` — Master switch (disabling leaves the soundbar untouched).
- `switch.autoequalizer_dry_run` — Logged simulation mode with no hardware writes (`CONFIG`).
- `select.autoequalizer_profile` — Manual profile selector (`auto` or any of the 14 profiles). It never mirrors automatic per-track changes and intentionally resets to `auto` on HA restart/reload to preserve startup passivity. Forced selections survive same-source video/`audio_format` updates and transient `unavailable` source flaps, and clear on real source changes, `auto`, `button.autoequalizer_reset_manual_override`, disable, or `300 s` after `power=off`.
- `sensor.autoequalizer_active_profile` — Active profile (`classical_orchestral`, `jazz_acoustic`, `pop_vocal`, `rock_metal`, `hip_hop_urban`, `electronic_bass`, `vocal_spoken`, `ambient_chill`, `cinematic_epic`, `reggae_dub`, `latin_groove`, `night_music`, `neutral`, `cinema`, `unconverged`, `none`).
- `sensor.autoequalizer_mode` — Durable FSM mode (`idle`, `music_active`, `movie_passive`, `manual_override`) with unrecorded diagnostic attributes (`last_decision_reason`, `last_source`, `last_latency_ms`, `cache_hits`, `last_error`).
- `button.autoequalizer_reset_manual_override` — Clears manual override and re-evaluates immediately if music is playing (or restores `cinema` when video is active and power is on).
- `button.autoequalizer_invalidate_current_cache_entry` — Removes the current track/album from cache and re-evaluates if active.

## Troubleshooting

- **`missing_eq_bands`**: ensure `SH1FT-W/jbl-bar` exposes at least one enabled `number.*_eq_{hz}` entity in the entity registry (`smart_mode` and `sound_mode` are optional).
- **Stuck in `movie_passive` during AirPlay / Chromecast / Spotify**: if `sensor.*_source` stays on `tv`/`hdmi`, enable `sensor.*_play_medium` on the JBL Bar device (**Settings → Devices & services → JBL Bar → disabled entity *Play Medium***), then reload AutoEqualizer. For music played through a TV/HDMI box, add that `media_player` to **Options → Players allowed to play music on video sources**.
- **`api_error_noop`**: the configured `ai_task` entity is unreachable or timed out; cached albums continue to apply normally.
- **`manual_override_active`**: a manual adjustment was detected after the `22 s` settle window. Press the reset override button or wait for the `300 s` idle session timeout.

## Development & Testing

```bash
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python pytest-homeassistant-custom-component pytest-cov ruff mypy
.venv/bin/ruff check . && .venv/bin/ruff format --check .
.venv/bin/mypy custom_components/auto_equalizer
.venv/bin/pytest --cov=custom_components/auto_equalizer --cov-report=term-missing --cov-fail-under=80
```

## FAQ

- **How is AutoEqualizer different from AutoEq?** AutoEq is a static headphone frequency-correction database. AutoEqualizer is a Home Assistant custom integration (HACS) that dynamically switches 7-band EQ curves on JBL Bar soundbars based on currently playing media.
- **Does it require a paid cloud API?** No. It uses Home Assistant's native `ai_task.generate_data` action, so you can run 100% locally with **Ollama** (or connect OpenAI, Gemini, Anthropic, or OpenRouter). Cached albums trigger zero extra LLM calls.
- **Is it safe to try?** Yes. `switch.autoequalizer_dry_run` defaults to `on` on first install so you can inspect decisions before allowing hardware writes.

## License

This project is licensed under the **GNU General Public License v3.0 or later** (`GPL-3.0-or-later`). See [LICENSE](LICENSE) for the full text.
