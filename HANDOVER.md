# HANDOVER — AutoEqualizer

> Fichier de passage de relais pour agent IA — généré le 2026-12-26.
> Dépôt : `https://github.com/smilebob/AutoEqualizer` (licence `GPL-3.0-or-later`, README et commits en anglais, UI Home Assistant EN + FR).

---

## 1. Résumé exécutif

**AutoEqualizer** est une intégration personnalisée Home Assistant (compatible HACS) qui adapte automatiquement l'égaliseur des barres de son **JBL One** (contrôlées localement via `SH1FT-W/jbl-bar`) en fonction de la musique en cours de lecture. Elle s'appuie sur `ai_task.generate_data`, met en cache les classifications dans `.storage`, laisse la priorité aux réglages manuels (`MANUAL_OVERRIDE`) et restaure le profil `cinema` (`smart_mode`) pour les sources vidéo/TV.

Durant la session, le projet a été amené de la conception initiale jusqu'à la version **v0.4.1** (en préparation locale) :

- **v0.1.0 → v0.1.3** : implémentation complète de l'intégration, préférence `play_medium` sur `source` pour les flux réseau, licence GPLv3, internationalisation du `README.md`, correction des lecteurs non-TV sans `media_content_type`, réévaluation à la réactivation, icône de marque (`brand/icon.png` et `brand/icon@2x.png`).
- **v0.2.0** (`144eb11`) : support multi-modèles JBL One (**Bar 300, 500, 700, 800, 1000, 1300 MK1 & MK2**), conçu et vérifié via EGM-Lite (`[✅ LGTM]` après 5 passes de revue).
- **CI & découvrabilité HACS** (`70b15f0`, `6d8d670`) : métadonnées GitHub mises à jour (description + 7 topics), ajout de `.github/workflows/validate.yml` (`hassfest` + `hacs/action`), tri des clés de `manifest.json`.
- **v0.4.1** : correction des courses au réveil et à la mise en veille lors de la restauration `cinema` (`_enter_movie_passive()` cède un tour de boucle pour laisser `switch.*_power` se mettre à jour, gestion explicite de `SOUNDBAR_OFF`/`SOUNDBAR_UNAVAILABLE`/`WRITE_ERROR_UNCONVERGED`, réconciliation post-réveil pour `IDLE` et `MOVIE_PASSIVE`, récupération sur `power: unavailable -> on`, 5 tests de régression).
- **v0.4.0** (`67d8326`) : ajout de 4 profils psychoacoustiques LLM (`ambient_chill`, `cinematic_epic`, `reggae_dub`, `latin_groove`) + 1 profil manuel (`night_music`) sur les 3 tiers matériels (14 `ProfileId`s, `CACHE_TAXONOMY_VERSION = 3`), éditeur de courbes EQ par profil (`-12.0..+12.0 dB`, pas `0.5 dB`) via menu dans `OptionsFlowWithReload` (avec reset par profil et prunage auto), et entité `select.autoequalizer_profile` (`auto` + forçage manuel non restauré au redémarrage).
- **v0.3.1** : restauration `cinema` déclenchée également depuis `idle` (Veille) lors d'un passage en film HDMI/TV (remet à `0.0` les bandes EQ musicales résiduelles même si la barre a réactivé `smart_mode` toute seule), et inversion de l'ordre d'écriture pour `cinema` (remise à `0.0` des bandes EQ avant `smart_mode = on`).
- **v0.3.0** : refonte acoustique complète — 9 profils (`pop_vocal`, `rock_metal`, `hip_hop_urban`, `vocal_spoken` strictement parlé + `classical_orchestral`, `jazz_acoustic`, `electronic_bass`, `neutral`, `cinema`), 3 classes matérielles (`compact`, `subwoofer`, `flagship`), support podcasts & radios (`media_content_type`, `media_series_title`, `media_channel`, `media_playlist`, `app_name`), prompt LLM orienté portée (`album` / `series` / `track`), et purge auto du cache via `CACHE_TAXONOMY_VERSION = 2`.
- **Communication communautaire** : brouillons prêts à poster dans `community_posts.md` (artéfact de session) et issue ouverte sur `SH1FT-W/jbl-bar` (`https://github.com/SH1FT-W/jbl-bar/issues/16`).

---

## 2. Fichiers modifiés & créés

### Code de l'intégration ([`custom_components/auto_equalizer/`](custom_components/auto_equalizer/))
- [`__init__.py`](custom_components/auto_equalizer/__init__.py) : cycle de vie de l'intégration, setup/unload de la config entry.
- [`adapter_jbl.py`](custom_components/auto_equalizer/adapter_jbl.py) : couche d'adaptation vers `jbl_bar` (support optionnel de `select.*_sound_mode`, préservation de la casse des options, tolérance aux bandes EQ partielles et à `smart_mode` absent).
- [`classifier.py`](custom_components/auto_equalizer/classifier.py) : classification musicale via `ai_task.generate_data`.
- [`cache.py`](custom_components/auto_equalizer/cache.py) : cache persistant `.storage`.
- [`config_flow.py`](custom_components/auto_equalizer/config_flow.py) : Config Flow & Options Flow incluant `CONF_HARDWARE_PROFILE` (`subwoofer` vs `compact`), pré-rempli en `compact` uniquement sur la regex `(?<!\d)300(?!\d)`.
- [`const.py`](custom_components/auto_equalizer/const.py) : constantes partagées.
- [`coordinator.py`](custom_components/auto_equalizer/coordinator.py) : machine à états (FSM), gestion de `_wake_reconcile_handle`, `_reconcile_expected_profile()`, génération anti-course sur les écritures asynchrones.
- [`profiles.py`](custom_components/auto_equalizer/profiles.py) : profils EQ (`SUBWOOFER` et `COMPACT` pour Bar 300 / sans caisson externe).
- [`trigger.py`](custom_components/auto_equalizer/trigger.py) : détection de lecture et source (préférence pour `sensor.*_play_medium` activé, contrôle strict `device_class == "tv"`).
- [`button.py`](custom_components/auto_equalizer/button.py), [`sensor.py`](custom_components/auto_equalizer/sensor.py), [`switch.py`](custom_components/auto_equalizer/switch.py), [`select.py`](custom_components/auto_equalizer/select.py) : entités HA exposées.
- [`manifest.json`](custom_components/auto_equalizer/manifest.json) : v`0.4.1`, clés triées (`domain`, `name`, puis ordre alphabétique) pour `hassfest`.
- [`strings.json`](custom_components/auto_equalizer/strings.json), `translations/en.json`, `translations/fr.json` : traductions EN/FR.
- `brand/icon.png` (256px) et `brand/icon@2x.png` (512px) : icône de l'intégration.

### Tests ([`tests/`](tests/))
- [`conftest.py`](tests/conftest.py)
- [`test_adapter_jbl.py`](tests/test_adapter_jbl.py)
- [`test_classifier.py`](tests/test_classifier.py)
- [`test_config_flow.py`](tests/test_config_flow.py)
- [`test_coordinator_fsm.py`](tests/test_coordinator_fsm.py)
- [`test_entities.py`](tests/test_entities.py)
- [`test_profiles.py`](tests/test_profiles.py)
- [`test_trigger_and_cache.py`](tests/test_trigger_and_cache.py)

### Dépôt, CI & documentation
- [`.github/workflows/validate.yml`](.github/workflows/validate.yml) : validation `home-assistant/actions/hassfest@master` + `hacs/action@main` (`category: integration`).
- [`README.md`](README.md), [`LICENSE`](LICENSE) (GPLv3), [`hacs.json`](hacs.json), [`pyproject.toml`](pyproject.toml).

### Artéfacts de session (hors dépôt)
- `egm_lite_checklist.md` : checklist EGM-Lite v0.2.0 signée `[✅ LGTM]`.
- `community_posts.md` : brouillons EN/FR pour `community.home-assistant.io`, `r/homeassistant` et `forum.hacf.fr`.

---

## 3. Décisions d'architecture

1. **Agnostique fournisseur LLM** : utilisation de l'API native Home Assistant `ai_task.generate_data` afin de rester compatible cloud et local sans dépendance directe à un SDK tiers. En cas d'indisponibilité, ne rien faire et journaliser.
2. **Respect de `DeviceInfo.model` dans `SH1FT-W/jbl-bar`** : en amont (`entity.py:29`), `model` contient souvent le nom de la pièce (ex. `"Salon"`). `CONF_HARDWARE_PROFILE` reste donc explicitement configurable par l'utilisateur (`subwoofer` par défaut pour rétrocompatibilité, `compact` pré-rempli uniquement sur `(?<!\d)300(?!\d)`).
3. **Transition `sound_mode` & `smart_mode`** : lorsque `select.*_sound_mode` est présent, sélection de `"music"` en préservant la casse exacte de l'option exposée par l'entité (évite un `switch.turn_off(smart_mode)` redondant). Si `sound_mode` ou un `smart_mode` requis est illisible (`missing`/`unknown`/`unavailable`), retour `None` (`SOUNDBAR_UNAVAILABLE`). Restauration de `smart_mode` en mode `cinema`.
4. **Tolérance aux bandes EQ partielles** : `SOUNDBAR_UNAVAILABLE` uniquement si 0 bande n'est lisible, ou si `sound_mode` / `smart_mode` requis est illisible.
5. **Concurrence & reprise après veille (FSM)** :
   - `_wake_reconcile_handle` est annulé sur `_enter_movie_passive()`, `_reset_to_idle()`, `set_dry_run(True)`, `MANUAL_OVERRIDE`, `power == "off"`, `set_enabled(False)` et `async_shutdown()`.
   - `_reconcile_expected_profile()` ignore l'exécution si `_decision_task` est actif (ne pas interrompre une transition en cours), incrémente la génération, passe la génération à `_apply_with_settle()` et revérifie génération/mode/état attendu après chaque `await`.
   - `_handle_power_change("off")` incrémente aussi la génération.
   - `MOVIE_PASSIVE` reste volontairement passif une fois convergé (décision validée lors de la passe 5 EGM-Lite).
6. **Priorité à `sensor.*_play_medium`** : dans `SH1FT-W/jbl-bar`, `play_medium` est désactivé par défaut ; lorsqu'il est activé, il est préféré à `source` pour distinguer AirPlay/Cast/Spotify des entrées TV/HDMI.
7. **Environnement Python** : ne **pas** installer le projet en mode éditable (`uv pip install -e .`), car cela casse `loader._get_custom_components()` de Home Assistant. Les imports passent par `pythonpath = ["."]` dans `pyproject.toml`.

---

## 4. État actuel & Tests

- **Branche / HEAD** : `main` à `67d8326` (modifications `v0.4.1` indexées en local).
- **Arbre de travail** : modifications `v0.4.1` non commitées.
- **Release GitHub** : `v0.4.0` (`https://github.com/smilebob/AutoEqualizer/releases/tag/v0.4.0`).
- **Python / venv** : utiliser impérativement `.venv/bin/{ruff,mypy,pytest,python}` (Python `3.13.17`, `homeassistant==2026.2.3`, `pytest-homeassistant-custom-component==0.13.316`). Le `python3` système (`3.14.11`) est incompatible avec Home Assistant.
- **Vérifications locales validées pour `v0.4.1`** :
  - `.venv/bin/ruff format --check .` : 25 fichiers conformes.
  - `.venv/bin/ruff check .` : 0 erreur.
  - `.venv/bin/mypy custom_components/auto_equalizer` : 0 erreur (13 fichiers source).
  - `.venv/bin/pytest --cov=custom_components/auto_equalizer --cov-report=term-missing --cov-fail-under=80` : **79/79 tests passés, 95,64 % de couverture**.
- **CI GitHub Actions (`51942104315`)** :
  - `hassfest` : ✅ vert (17 s).
  - `HACS validation` : ✅ vert (30 s) — seul avertissement non bloquant : champ optionnel `categories` absent de `manifest.json`.
- **Instance live** : `https://ha.smilebob.fr` (utilisée pour le débogage v0.1.x).
- **Issue externe** : `https://github.com/SH1FT-W/jbl-bar/issues/16` (ouverte le 2026-12-26).

---

## 5. Prochaines étapes (TODO)

- [ ] **Soumission HACS par défaut (`hacs/default`)** : tous les prérequis CI passent déjà. Optionnellement ajouter `"categories"` dans `manifest.json` et soumettre l'icône à `home-assistant/brands`.
- [ ] **Publication communautaire** *(requiert validation explicite de l'utilisateur)* : publier les annonces préparées dans `community_posts.md` sur `community.home-assistant.io` (*Share your Projects!*), Reddit `r/homeassistant` et `forum.hacf.fr`.
- [ ] **Suivi matériel (`[⚠️ UNVERIFIED]`)** — à vérifier sur matériel physique au fil des retours utilisateurs (notamment via `SH1FT-W/jbl-bar#16`) :
  1. Délai `WRITE_SPACING_S = 0.2 s` sur Bar 1300 MK2 après `select.select_option(sound_mode, "music")`.
  2. Nombre exact de bandes EQ retournées par `getEQList` sur les anciens firmwares MK1 (Bar 300 / 500 / 800).
  3. Équilibre tonal subjectif de `COMPACT_PROFILES` sur une vraie Bar 300.
  4. Comportement firmware d'une Bar 1300 MK2 physique lorsqu'un `select.select_option(sound_mode, "music")` est ré-émis alors que `sound_mode == "music"` et `smart_mode == "on"`.
- [ ] **Décider si `HANDOVER.md` doit être commité** ou ajouté à `.gitignore`.
