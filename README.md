<img src="custom_components/auto_equalizer/brand/icon.png" alt="AutoEqualizer" width="96" />

# AutoEqualizer

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)

Home Assistant custom integration (HACS) that automatically adapts the audio settings of a **JBL Bar (JBL One series: Bar 300, 500, 700, 800, 1000, 1300 MK1 & MK2)** soundbar (controlled locally via [SH1FT-W/jbl-bar](https://github.com/SH1FT-W/jbl-bar)) based on the music currently playing.

AutoEqualizer observes configured `media_player` sources, classifies tracks through Home Assistant's native [`ai_task.generate_data`](https://www.home-assistant.io/integrations/ai_task/) action into a closed catalog of 5 music profiles (plus `neutral` and a fixed `cinema` profile), caches results persistently in `.storage`, writes only the minimal EQ differential to the soundbar, yields to manual overrides, and restores `cinema` when video/TV playback starts.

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
2. Choose the source `media_player` entities to monitor (in priority order), your `ai_task` entity, and your **hardware profile** (`subwoofer` for Bar 500/700/800/1000/1300 MK1 & MK2, or `compact` for Bar 300 / no external subwoofer).
3. On fresh installation, **`switch.auto_equalizer_dry_run` defaults to `on`**: no commands are sent to the soundbar while you verify decisions in `sensor.auto_equalizer_mode` and the logs.
4. To inspect the exact band-by-band diff during `dry_run`, enable `INFO` logging for `custom_components.auto_equalizer` (e.g. via **Developer Tools → Actions → `logger.set_level`**):
   ```yaml
   custom_components.auto_equalizer: info
   ```
5. Switch `dry_run` to `off` once the simulated profiles match your listening preferences.

Home Assistant UI translations are included in **English** and **French**.

## Acoustic Profiles

The LLM never generates raw dB values; it classifies into a closed set of profiles mapped locally to bounded 7-band EQ curves (`-12..+12 dB`, step `0.5 dB`, positive gain capped at `+3.0 dB`).

### Subwoofer Profile (`subwoofer` — Bar 500/700/800/1000/1300 MK1 & MK2)

| Profile | `smart_mode` | 125 Hz | 250 Hz | 500 Hz | 1 kHz | 2 kHz | 4 kHz | 8 kHz |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `classical_orchestral` | `False` | `-3.5` | `-1.5` | `0.0` | `+0.5` | `+1.0` | `+1.5` | `+1.0` |
| `jazz_acoustic` | `False` | `-1.5` | `-0.5` | `+0.5` | `+1.0` | `+1.0` | `+0.5` | `0.0` |
| `vocal_spoken` | `False` | `-4.0` | `-2.0` | `+0.5` | `+2.0` | `+2.0` | `+0.5` | `-0.5` |
| `rock_pop` | `False` | `-1.0` | `-0.5` | `0.0` | `+0.5` | `+1.0` | `+1.5` | `+1.0` |
| `electronic_bass` | `False` | `+1.5` | `-1.5` | `-0.5` | `0.0` | `+0.5` | `+1.5` | `+1.5` |
| `neutral` | `False` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` |
| `cinema` *(fixed)* | `True` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` |

### Compact Profile (`compact` — Bar 300 / no external subwoofer)

| Profile | `smart_mode` | 125 Hz | 250 Hz | 500 Hz | 1 kHz | 2 kHz | 4 kHz | 8 kHz |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `classical_orchestral` | `False` | `-1.0` | `-0.5` | `0.0` | `+0.5` | `+1.0` | `+1.5` | `+1.0` |
| `jazz_acoustic` | `False` | `-0.5` | `0.0` | `+0.5` | `+1.0` | `+1.0` | `+0.5` | `0.0` |
| `vocal_spoken` | `False` | `-1.5` | `-0.5` | `+0.5` | `+2.0` | `+2.0` | `+0.5` | `-0.5` |
| `rock_pop` | `False` | `0.0` | `0.0` | `0.0` | `+0.5` | `+1.0` | `+1.5` | `+1.0` |
| `electronic_bass` | `False` | `+2.0` | `-0.5` | `-0.5` | `0.0` | `+0.5` | `+1.5` | `+1.5` |
| `neutral` | `False` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` |
| `cinema` *(fixed)* | `True` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` |

## Exposed Entities

- `switch.autoequalizer_enabled` — Master switch (disabling leaves the soundbar untouched).
- `switch.autoequalizer_dry_run` — Logged simulation mode with no hardware writes (`CONFIG`).
- `sensor.autoequalizer_active_profile` — Active profile (`classical_orchestral`, `jazz_acoustic`, `vocal_spoken`, `rock_pop`, `electronic_bass`, `neutral`, `cinema`, `unconverged`, `none`).
- `sensor.autoequalizer_mode` — Durable FSM mode (`idle`, `music_active`, `movie_passive`, `manual_override`) with unrecorded diagnostic attributes (`last_decision_reason`, `last_source`, `last_latency_ms`, `cache_hits`, `last_error`).
- `button.autoequalizer_reset_manual_override` — Clears manual override and re-evaluates immediately if music is playing.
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

## License

This project is licensed under the **GNU General Public License v3.0 or later** (`GPL-3.0-or-later`). See [LICENSE](LICENSE) for the full text.
