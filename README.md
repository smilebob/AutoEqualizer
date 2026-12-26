# AutoEqualizer

Intégration personnalisée Home Assistant (HACS) pour adapter automatiquement les réglages audio d'une barre de son **JBL Bar 1000 MK1** (pilotée via [SH1FT-W/jbl-bar](https://github.com/SH1FT-W/jbl-bar)) en fonction de la musique en cours de lecture.

## Prérequis

- Home Assistant `>= 2025.8.0`
- Intégration [SH1FT-W/jbl-bar](https://github.com/SH1FT-W/jbl-bar) configurée pour la JBL Bar 1000 MK1
- Une intégration fournisseur exposant une entité `ai_task` (Ollama local, OpenAI, Anthropic, Google Generative AI, OpenRouter, etc.)
- *(Recommandé pour AirPlay / Chromecast / Spotify Connect)* : activez le capteur `sensor.*_play_medium` dans l'intégration `SH1FT-W/jbl-bar` (désactivé par défaut). Lorsqu'il est activé, AutoEqualizer l'utilise en priorité sur `sensor.*_source` pour distinguer les flux réseau audio d'une entrée `TV`/`HDMI`.

## Installation via HACS

1. Dans HACS, ajoutez `https://github.com/smilebob/AutoEqualizer` comme dépôt personnalisé (catégorie **Integration**).
2. Installez **AutoEqualizer** et redémarrez Home Assistant.
3. Rendez-vous dans **Paramètres → Appareils et services → Ajouter une intégration → AutoEqualizer**.

## Configuration et démarrage en mode simulation (`dry_run`)

1. Sélectionnez votre appareil JBL Bar 1000 MK1 (les 7 bandes EQ et `smart_mode` sont découverts dynamiquement via le registre d'entités HA).
2. Choisissez les lecteurs `media_player` sources à surveiller et l'entité `ai_task` à utiliser.
3. À la première installation, **`switch.auto_equalizer_dry_run` est activé par défaut** (`on`) : aucune écriture n'est envoyée à la barre tant que vous n'avez pas vérifié les décisions dans `sensor.auto_equalizer_mode` et les journaux.
4. Passez `switch.auto_equalizer_dry_run` sur `off` lorsque les profils simulés correspondent à vos écoutes.

## Entités exposées

- `switch.auto_equalizer_enabled` : interrupteur maître (désactiver laisse la barre intacte)
- `switch.auto_equalizer_dry_run` : simulation journalisée sans écriture matérielle (`CONFIG`)
- `sensor.auto_equalizer_active_profile` : profil actif (`classical_orchestral`, `jazz_acoustic`, `vocal_spoken`, `rock_pop`, `electronic_bass`, `neutral`, `cinema`, `unconverged`, `none`)
- `sensor.auto_equalizer_mode` : mode FSM durable (`idle`, `music_active`, `movie_passive`, `manual_override`) avec attributs diagnostiques non enregistrés dans Recorder
- `button.auto_equalizer_reset_override` : réarme après retouche manuelle et réévalue immédiatement si de la musique joue
- `button.auto_equalizer_invalidate_cache` : invalide l'entrée de cache de la piste/album courant

## Dépannage

- **`missing_eq_bands` / `missing_smart_mode`** : vérifiez que `SH1FT-W/jbl-bar` expose bien les 7 bandes `number.*_eq_{hz}` et `switch.*_smart_mode` activées dans le registre d'entités.
- **Bloqué en `movie_passive` pendant une écoute AirPlay / Chromecast / Spotify** : si `sensor.*_source` reste sur `tv`/`hdmi`, activez `sensor.*_play_medium` sur l'appareil JBL dans Home Assistant (Paramètres → Appareils et services → JBL Bar → entité désactivée *Play Medium*), puis rechargez AutoEqualizer.
- **`api_error_noop`** : l'entité `ai_task` est injoignable ou a expiré ; les albums déjà en cache continuent d'être appliqués.
- **`manual_override_active`** : une retouche manuelle a été détectée après stabilisation (`22 s`). Appuyez sur `button.auto_equalizer_reset_override` ou attendez la fin de session (`300 s`).

## Développement et tests

```bash
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python pytest-homeassistant-custom-component pytest-cov ruff mypy
.venv/bin/ruff check . && .venv/bin/ruff format --check .
.venv/bin/mypy custom_components/auto_equalizer
.venv/bin/pytest --cov=custom_components/auto_equalizer --cov-report=term-missing --cov-fail-under=80
```
