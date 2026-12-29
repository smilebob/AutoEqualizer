# AutoEqualizer — Intégration Home Assistant (HACS) pour JBL Bar (série JBL One)

*   **Author :** smilebob
*   **Status :** Implemented (v0.4.0)
*   **Date :** 2026-12-28

--------------------------------------------------------------------------------

## Overview

AutoEqualizer est une intégration custom Home Assistant en Python, distribuée via HACS (*Home Assistant Community Store*) depuis le dépôt GitHub personnel de l'auteur (`smilebob/AutoEqualizer`, licence `GPL-3.0-or-later`). Elle adapte automatiquement les réglages audio d'une barre de son **JBL Bar série JBL One (Bar 300, 500, 700, 800, 1000, 1300 et 1300X, MK1 & MK2)** pilotée localement par [SH1FT-W/jbl-bar](https://github.com/SH1FT-W/jbl-bar) en fonction de l'audio en cours de lecture (musique, podcasts, radios).

L'intégration observe une liste configurée de lecteurs `media_player` et classe le contenu via l'action native Home Assistant [`ai_task.generate_data`](https://www.home-assistant.io/integrations/ai_task/) vers un catalogue fermé de **11 profils audio actifs nommés** (complétés par le profil manuel `night_music`, `neutral`, le signal `unknown` et le profil fixe `cinema`), déclinés en **3 classes matérielles** (`subwoofer`, `flagship`, `compact`). Les résultats validés sont mis en cache localement dans `.storage` avec versionnement de taxonomie (`CACHE_TAXONOMY_VERSION = 3`). AutoEqualizer n'écrit sur la barre que le différentiel entre l'état courant observé et le profil cible, permet de personnaliser les courbes dans l'Options Flow (`-12.0..+12.0 dB`, pas `0.5 dB`), expose `select.autoequalizer_profile` (`auto` + forçage manuel non restauré), cède la main sur retouche manuelle pour la session musicale en cours, et restaure le profil fixe « Cinéma » dès qu'une source vidéo/TV démarre (y compris depuis `idle`).

## The Problem

La JBL Bar 1000 MK1 est réglée d'usine pour le home-cinéma : son caisson de 10 pouces accentue les basses fréquences au détriment de l'équilibre tonal en écoute musicale, et son traitement `Smart Mode` (spatialisation surround virtuelle) se réactive automatiquement à chaque sortie de veille. Sur le répertoire classique ou acoustique, ce comportement réduit la séparation stéréo des instruments et surcharge les graves (timbales, contrebasses).

Ajuster manuellement les 7 bandes d'égalisation et `Smart Mode` dans l'application mobile JBL One ou Home Assistant à chaque changement de style, puis rétablir les réglages cinéma avant un film, demande une intervention répétée. À l'inverse, une automatisation sans catalogue fermé ni gestion d'état demandant à un LLM de générer librement 7 gains en dB à chaque piste entraîne :

*   un risque d'écrêtage numérique (gains positifs cumulés) et des variations non reproductibles d'une écoute à l'autre ;
*   des changements de timbre tardifs au milieu d'un morceau (latence d'inférence, zapping dans une playlist, rafale d'écritures sur l'API locale de la barre) ;
*   la persistance d'un profil musical à basses atténuées lors du visionnage d'un film ;
*   des conflits avec les retouches manuelles de l'utilisateur ou des comportements indésirables sur les entités sans état ou disruptives de `SH1FT-W/jbl-bar` (`button.*_bass` sans état, `switch.*_nightmode` qui coupe la barre principale et le caisson).

AutoEqualizer sépare la classification sémantique (catalogue fermé via `ai_task.generate_data` + cache persistant) des préréglages EQ locaux (courbes à atténuation dans le grave et gain positif plafonné à `+3.0 dB`, découverte dynamique des entités JBL, écritures sérialisées sur différentiel réel et restauration du profil `cinema`).

## Goals

*   **Distribution HACS autonome :** livrer une intégration custom Home Assistant en Python, installable via HACS et configurable via l'interface Home Assistant (Config Flow + Options Flow) sans édition YAML.
*   **Découverte dynamique multi-modèles JBL One (300/500/700/800/1000/1300/1300X MK1 & MK2) :** à partir d'un unique appareil JBL (`device_id`) sélectionné dans le Config Flow, découvrir dynamiquement les bandes EQ disponibles (`125 Hz`–`8 kHz`, tolérance partielle `>= 1` bande), `smart_mode` (optionnel), `sound_mode` (`select`, optionnel), `power`, `source`, `play_medium` (si activé) et `audio_format` via le registre d'entités HA, en excluant les 13 clés de `EXCLUDED_ENTITY_KEYS` (`audio_sync`, `bass`, `night_mode`, `nightmode`, `pure_voice`, `rear_volume`, `eq_preset`, `volume`, `feedback_tone`, `deep_sleep`, `sleep_timer`, `broadcast`, `atmos_level`).
*   **Rendu reproductible adapté au matériel :** borner la classification à un catalogue fermé de **7 profils audio actifs nommés** (`classical_orchestral`, `jazz_acoustic`, `pop_vocal`, `rock_metal`, `hip_hop_urban`, `electronic_bass`, `vocal_spoken`), plus `neutral`, `unknown` et le profil fixe `cinema`, traduits localement en 3 jeux de courbes EQ (`subwoofer`, `flagship`, `compact`) à gain positif plafonné à `+3.0 dB`.
*   **Stabilité d'écoute et écritures minimales :** ignorer les rafraîchissements de position/volume des `media_player`, absorber le zapping rapide, annuler les classifications périmées, et n'envoyer en série que les paramètres qui diffèrent réellement de l'état courant de la barre (y compris après une sortie de veille où `Smart Mode` repasse à `ON`).
*   **Isolation des sessions cinéma et des retouches manuelles :** restaurer le profil fixe `cinema` au passage sur une source TV/HDMI/vidéo puis rester passif pendant le film ; suspendre les écritures pour la session musicale en cours lorsqu'une retouche manuelle est détectée après stabilisation.
*   **Indépendance fournisseur LLM et tolérance aux pannes :** s'appuyer en v1 sur l'action native `ai_task.generate_data` (compatible Ollama local, OpenAI, Anthropic, Google Generative AI, OpenRouter), avec cache persistant `.storage`, déduplication négative en mémoire et comportement passif journalisé en cas d'indisponibilité.
*   **Observabilité à faible fréquence de transition et testabilité sans matériel :** exposer des entités de contrôle et de diagnostic qui limitent les écritures dans Home Assistant Recorder (`switch` maître, `switch` de simulation `dry_run`, capteurs de profil actif et de mode durable, boutons de réarmement manuel et d'invalidation de cache) et couvrir le code par des tests automatisés sans barre JBL physique.

## Non-Goals

*   **Génération libre de valeurs en dB par un LLM :** le modèle de langage ne calcule jamais de gains en dB ni d'états matériels JBL.
*   **Pilotage des contrôles sans état ou disruptifs :** aucune écriture sur `button.*_bass`, `switch.*_nightmode` (`night_mode`), `number.*_audio_sync`, `switch.*_pure_voice`, `select.*_rear_volume`, `select.*_eq_preset`, `volume`, `feedback_tone`, `deep_sleep`, `sleep_timer`, `broadcast` ou `atmos_level`.
*   **Client HTTP LLM personnalisé :** aucun client `OpenAICompatClassifier` dédié ni stockage de clé API propre à AutoEqualizer (les fournisseurs cloud et locaux passent par `ai_task.generate_data` ; un client HTTP direct est reporté en v2).
*   **Export diagnostics dédié (`diagnostics.py`) :** aucun secret n'étant stocké par AutoEqualizer, le module de diagnostics avec masquage de secrets est reporté en v2.
*   **Éditeur de courbes multi-profils en Options Flow :** les courbes des 3 classes matérielles sont prédéfinies ; l'édition par bande dans l'UI est reportée en v2.
*   **Enrichissement externe (MusicBrainz / Last.fm / Music Assistant) :** AutoEqualizer utilise uniquement les attributs natifs des `media_player` Home Assistant (`media_album_artist`, `media_artist`, `media_album_name`, `media_title`, `media_series_title`, `media_channel`, `media_playlist`, `app_name`, `media_content_type`).
*   **Écoute non filtrée de tous les `media_player` :** seules les entités sélectionnées dans le Config Flow ou Options Flow déclenchent l'intégration.
*   **Traitement audio et synchronisation applicative :** l'analyse audio temps réel (DSP/FFT), ReplayGain, l'égalisation par genre de film et la synchronisation avec l'application mobile JBL One sont hors périmètre.
*   **Double runtime et multi-marques :** Node-RED est exclu et le support en v1 se limite aux barres JBL pilotées par `SH1FT-W/jbl-bar`.

## Open Questions

*   **Question 1 (Persistance matérielle par entrée sur JBL Bar 1000 MK1) :** le firmware de la Bar 1000 MK1 partage-t-il les réglages EQ et `Smart Mode` globalement entre toutes les entrées (`HDMI`, `TV`, `Bluetooth`, `AirPlay`, `Cast`) ou les isole-t-il par entrée ? L'implémentation v1 procède derrière le drapeau configurable `CONF_RESTORE_CINEMA` (défaut `True`) ; si une vérification manuelle sur la barre physique montre que le firmware isole déjà les entrées, l'utilisateur désactive simplement l'option sans modification de code.

## Critical User Journeys (CUJs)

### CUJ 1 : Première lecture d'un album classique (cache miss)

*   **Given :** AutoEqualizer est activé (`dry_run = off`), lié à la JBL Bar 1000 MK1 et au `media_player` musical configuré ; la barre sort de veille avec `Smart Mode = ON` ; l'album n'est pas en cache.
*   **When :** l'utilisateur lance un album symphonique et laisse la lecture se stabiliser au-delà de la temporisation anti-zapping.
*   **Then :** AutoEqualizer classe l'album dans le profil `classical_orchestral`, enregistre le résultat en cache persistant, désactive `Smart Mode` puis ajuste uniquement les bandes EQ qui diffèrent de l'état courant ; le profil actif affiche `classical_orchestral` et le mode passe à `music_active`.

### CUJ 2 : Piste suivante du même album ou album déjà en cache (cache hit)

*   **Given :** l'album en cours est déjà enregistré en cache avec le profil `classical_orchestral`.
*   **When :** la piste suivante démarre, ou l'utilisateur relance le même album le lendemain après mise en veille de la barre.
*   **Then :** aucun appel LLM n'est émis. Si la barre correspond déjà au profil cible, aucune commande n'est envoyée. Si la barre a réactivé `Smart Mode = ON` à la sortie de veille, seul le différentiel nécessaire est réappliqué.

### CUJ 3 : Basculement de la musique vers un film ou la TV

*   **Given :** un profil musical (ex. `classical_orchestral`, `Smart Mode = OFF`, graves atténués) a été appliqué pendant une session musicale active (ou après une retouche manuelle pendant la musique).
*   **When :** la lecture musicale s'arrête et la barre bascule sur une source vidéo/TV (`sensor.*_source` dans les sources cinéma configurées ou `sensor.*_audio_format` multicanal hors lecteur musical autorisé sur source vidéo).
*   **Then :** AutoEqualizer restaure le profil fixe `cinema` (`Smart Mode = ON`, 7 bandes à `0.0 dB`), passe en mode `movie_passive` et n'émet plus aucune écriture pendant toute la lecture vidéo.

### CUJ 4 : Retouche manuelle pendant la musique

*   **Given :** une session musicale est en mode `music_active` et les écritures d'AutoEqualizer sont stabilisées.
*   **When :** l'utilisateur modifie manuellement une bande EQ ou `Smart Mode` depuis l'application mobile JBL One, la télécommande ou Home Assistant.
*   **Then :** AutoEqualizer constate une divergence par rapport au profil attendu, passe en mode `manual_override` et n'émet plus d'écriture pour le reste de la session musicale. Le mode revient à `idle` après arrêt prolongé de la lecture, changement vers une autre entrée non vidéo sans lecture active, ou appui sur le bouton de réarmement (et restaure `cinema` si une source vidéo démarre).

### CUJ 5 : Indisponibilité du fournisseur LLM ou métadonnées ambiguës

*   **Given :** l'entité `ai_task` configurée est injoignable, expire ou renvoie une réponse hors schéma, OU les métadonnées sont vides, opaques (flux radio) ou classées `unknown` / `ambiguous`.
*   **When :** un changement de piste ou d'album survient.
*   **Then :** aucune commande n'est envoyée à la barre, aucune entrée incertaine n'est écrite en cache persistant, la raison (`api_error_noop` ou `low_confidence_noop`) est journalisée et visible sur le capteur de mode. Les albums déjà présents en cache restent appliqués depuis le cache pendant une panne du fournisseur LLM.

### CUJ 6 : Zapping rapide dans une playlist

*   **Given :** l'utilisateur parcourt une playlist mixte en sautant 5 morceaux en 12 secondes.
*   **When :** chaque saut modifie le titre ou l'album avant la fin de la temporisation ou pendant qu'une classification précédente est encore en cours.
*   **Then :** toute classification en vol devenue obsolète est annulée ou ignorée, aucun réglage d'un morceau déjà passé n'est appliqué, et seule la piste sur laquelle l'utilisateur s'arrête déclenche une classification puis, si le profil cible change, une mise à jour de la barre.

--------------------------------------------------------------------------------

## Technical Plan (Architecture)

### 1. Vue d'ensemble et découpage en couches

L'intégration `auto_equalizer` (`custom_components/auto_equalizer/`) sépare le domaine métier (Python asynchrone testable sans matériel JBL) de la couche d'intégration Home Assistant :

*   [`__init__.py`](../../custom_components/auto_equalizer/__init__.py) — cycle de vie `ConfigEntry` (`async_setup_entry`, `async_unload_entry`, `async_remove_entry`).
*   [`const.py`](../../custom_components/auto_equalizer/const.py) — constantes, `EXCLUDED_ENTITY_KEYS`, `DEFAULT_VIDEO_SOURCES`, `CACHE_TAXONOMY_VERSION`, énumérations (`HardwareProfile`, `SemanticProfileId`, `ProfileId`, `ActiveProfile`, `ConfidenceLevel`, `DurableMode`, `DecisionReason`).
*   [`profiles.py`](../../custom_components/auto_equalizer/profiles.py) — courbes immuables `DEFAULT_PROFILES` (`subwoofer`), `FLAGSHIP_PROFILES` (`flagship`), `COMPACT_PROFILES` (`compact`).
*   [`trigger.py`](../../custom_components/auto_equalizer/trigger.py) — snapshots anti-jitter, normalisation, stripping URL par champ, clés composites (`album:`/`series:`/`title:`/`channel:`), prédicats audio/vidéo.
*   [`cache.py`](../../custom_components/auto_equalizer/cache.py) — cache FIFO persistant `.storage` avec `taxonomy_version`.
*   [`classifier.py`](../../custom_components/auto_equalizer/classifier.py) — client `ai_task.generate_data` orienté portée (`album`/`series`/`track`).
*   [`adapter_jbl.py`](../../custom_components/auto_equalizer/adapter_jbl.py) — découverte dynamique `entity_registry` et écritures sérialisées protégées par `asyncio.Lock`.
*   [`coordinator.py`](../../custom_components/auto_equalizer/coordinator.py) — FSM 4 modes durables, réconciliation post-réveil et reprise après `unavailable`/`unknown`.
*   [`config_flow.py`](../../custom_components/auto_equalizer/config_flow.py), [`switch.py`](../../custom_components/auto_equalizer/switch.py), [`sensor.py`](../../custom_components/auto_equalizer/sensor.py), [`button.py`](../../custom_components/auto_equalizer/button.py), [`select.py`](../../custom_components/auto_equalizer/select.py) — UI Home Assistant.

```text
+-------------------------------------------------------------------------+
|                    Entrées Home Assistant (Read-only)                   |
|  media_player sources (liste configurée) |   Entités SH1FT-W/jbl-bar    |
|  (state, device_class, album_artist,     |   (power, source,            |
|   artist, album, title, content_type)    |    audio_format, smart_mode, |
|                                          |    eq_125..eq_8000)          |
+---------------------+--------------------+---------------+--------------+
                      |                                    |
                      v                                    v
+-----------------------------------+    +--------------------------------+
|  1. Contexte & Garde (trigger.py) |    |  Découverte registre HA        |
|  - Snapshot liste blanche jitter  |    |  (adapter_jbl.py)              |
|  - Normalisation & clé composite  |    |  - device_id -> unique_id/key  |
|  - Prédicats Musique / Vidéo      |    |  - Verrou asyncio.Lock +       |
+---------------------+-------------+    |    écritures série blocking    |
                      |                  +-----------------+--------------+
                      v                                    ^
+-----------------------------------+                      |
|  2. Classification & Cache        |                      |
|  (classifier.py, cache.py)        |                      |
|  - Cache .storage par entry_id    |                      |
|  - ai_task.generate_data (v1)     |                      |
|  - Cooldown erreurs + dédupe nég. |                      |
+---------------------+-------------+                      |
                      | SemanticProfileId                  |
                      v                                    |
+----------------------------------------------------------+--------------+
|  3. Coordinateur & FSM 4 modes (coordinator.py, profiles.py)            |
|  - Modes durables : IDLE | MUSIC_ACTIVE | MOVIE_PASSIVE |               |
|                     MANUAL_OVERRIDE                                     |
|  - Tâche décisionnelle annulable (generation_id) + verrou écriture      |
|  - Profil -> 7 bandes (-12..+12 dB, pas 0.5, gain positif <= +3.0 dB)   |
|  - Convergence par valeur : settle_until = last_write_end + 22 s        |
|  - Notification entités via homeassistant.helpers.dispatcher            |
+-------------------------------------------------------------------------+
                      |
                      v
+-------------------------------------------------------------------------+
|  Entités AutoEqualizer exposées dans Home Assistant                     |
|  switch.enabled | switch.dry_run (CONFIG) | sensor.active_profile |     |
|  sensor.mode (_unrecorded_attributes) | button.reset_override |         |
|  button.invalidate_cache                                                |
+-------------------------------------------------------------------------+
```

### 2. Contrat matériel `SH1FT-W/jbl-bar` et découverte dynamique

Les clés et paramètres ci-dessous ont été vérifiés dans le dépôt [SH1FT-W/jbl-bar](https://github.com/SH1FT-W/jbl-bar) au commit `fe6dca263549` (2026-12-22, fichiers `custom_components/jbl_bar/{const,coordinator,number,switch,select,sensor,button}.py`) :

*   `SCAN_INTERVAL = timedelta(seconds=10)` (période de polling du coordinateur `jbl_bar`).
*   `EQ_SETTLE = 10.0` s : après `setActiveEQ`, `getEQList` ne reflète le nouvel égaliseur qu'au bout d'environ 4 s, et `jbl_bar` ignore les anciennes lectures jusqu'à 10 s.
*   `SOURCES = {"TV": "TV", "HDMI": "HDMI", "BT": "Bluetooth"}` et `HDMI_INPUTS = ("HDMI1", "HDMI2", "HDMI3")` (normalisés vers `"HDMI"` via `SOURCE_ALIASES`).
*   `play_medium` est désactivé par défaut (`entity_registry_enabled_default=False`) ; lorsqu'il est activé par l'utilisateur, AutoEqualizer le découvre, s'y abonne et le préfère à `source` via `read_effective_source()` afin de distinguer les flux réseau (`AIRPLAY`, `CAST`, `SPOTIFY`) des entrées `TV`/`HDMI`.

À partir du seul `device_id` JBL sélectionné dans le Config Flow, [`adapter_jbl.py`](../../custom_components/auto_equalizer/adapter_jbl.py) interroge `entity_registry.async_entries_for_device(registry, device_id, include_disabled_entities=False)` et résout `JblCapabilities` par `(domain, translation_key / suffixe unique_id ancré)` — jamais par `entity_id` codé en dur :

| Champ `JblCapabilities` | Requis ? | Domaine HA | Règle de matching `SH1FT-W/jbl-bar` | Accès | Remarque matérielle |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `eq_bands: Mapping[int, str]` | **Oui (`>= 1`)** | `number` | `translation_key == "eq_band"` et suffixe `unique_id` `_eq_{hz}` pour `hz in (125, 250, 500, 1000, 2000, 4000, 8000)` | L/E | Plage `-12..+12 dB`, pas `0.5`. Tolérance partielle : seules les bandes lisibles sont écrites (`SOUNDBAR_UNAVAILABLE` uniquement si 0 bande lisible). |
| `smart_mode: str \| None` | Optionnel | `switch` | suffixe `unique_id` `_smart_mode` ou `translation_key == "smart_mode"` | L/E | Repasse à `ON` à chaque sortie de veille ; activé en **dernier** sur `cinema` (et désactivé en premier sur musique si `sound_mode` absent). |
| `sound_mode: str \| None` | Optionnel | `select` | suffixe `unique_id` `_sound_mode` ou `translation_key == "sound_mode"` | L/E | Sur musique (`smart_mode=False`), sélectionne l'option `"music"` (casse exacte préservée) au lieu de `switch.turn_off(smart_mode)`. |
| `power: str \| None` | Optionnel | `switch` | suffixe `unique_id` `_power` ou `translation_key == "power"` | Lecture | Si présent et `!= "on"`, aucune écriture (`soundbar_off` ou `soundbar_unavailable`). |
| `source: str \| None` | Optionnel | `sensor` | suffixe `unique_id` `_source` ou `translation_key == "source"` | Lecture | Signal de repli pour le garde Musique vs Film/TV. |
| `play_medium: str \| None` | Optionnel | `sensor` | suffixe `unique_id` `_play_medium` ou `translation_key == "play_medium"` | Lecture | Si activé et disponible, prioritaire sur `source` (`read_effective_source()`). |
| `audio_format: str \| None` | Optionnel | `sensor` | suffixe `unique_id` `_audio_format` ou `translation_key == "audio_format"` | Lecture | Ex. `ATMOS`, `DDP`, `DTS`, `6ch`, `PCM`. |
| `media_player: str \| None` | Optionnel | `media_player` | première entité `media_player` active sur le même `device_id` | Pré-remplissage | Pré-remplit l'étape 2 du Config Flow (liste vide si absent). |

**Entités `SH1FT-W/jbl-bar` exclues (`EXCLUDED_ENTITY_KEYS`) :** `audio_sync`, `bass`, `night_mode`, `nightmode`, `pure_voice`, `rear_volume`, `eq_preset`, `volume`, `feedback_tone`, `deep_sleep`, `sleep_timer`, `broadcast` et `atmos_level`. Toute entité correspondant à l'une de ces 13 clés (par suffixe `unique_id`, `translation_key` ou `object_id`) est ignorée lors de la découverte.

**Comportement dégradé si une entité optionnelle est absente :** `power is None` suppose la barre allumée ; `play_medium is None` retombe sur `source` ; `source is None` ne bloque pas `is_music_eligible` (seul `audio_format` multicanal détecte alors les films) ; `smart_mode is None` applique uniquement les bandes EQ (et `sound_mode` s'il est présent). Avant toute conversion numérique ou booléenne, les états `None`, `"unknown"` et `"unavailable"` sont rejetés (`soundbar_unavailable` si aucune bande EQ lisible ou si `sound_mode`/`smart_mode` requis est illisible).

**Ordre d'écriture sérialisé, verrou matériel et convergence par valeur :**

1.  Acquérir le verrou dédié `asyncio.Lock` de l'adaptateur (empêche tout chevauchement entre un appel musique et une restauration `cinema`).
2.  Vérifier `power` (si présent : `"off"` → `soundbar_off`, `"unknown"`/`"unavailable"` → `soundbar_unavailable`).
3.  Calculer le différentiel contre les états HA courants (`sound_mode` / `smart_mode` différent ou `|cible - actuel| >= 0.5 dB` dans l'ordre croissant `125..8000 Hz`).
4.  Si le différentiel est vide, sortir sans écriture : `cache_hit_noop` si la classification venait du cache, sinon `no_diff_noop`.
5.  Si `dry_run` est activé, journaliser le différentiel prévu et sortir (`dry_run_would_apply`), sans armer `expected_profile`.
6.  Sinon, dans un bloc `try / finally` :
    *   exécuter chaque appel `hass.services.async_call(..., blocking=True)` en série avec `asyncio.sleep(0.2)` uniquement **entre** deux appels consécutifs (aucune pause après le dernier appel), en vérifiant `generation_id` avant chaque appel :
        *   **Musique (`smart_mode=False`)** : `sound_mode="music"` (ou `smart_mode=False`) en **premier**, puis bandes EQ par ordre croissant ;
        *   **Cinéma (`smart_mode=True`)** : remise à `0.0 dB` des bandes EQ en **premier**, puis `switch.turn_on(smart_mode)` en **dernier** (`_execute_diff()`).
    *   si au moins une écriture a été émise avant fin normale, annulation (`CancelledError`) ou erreur, armer dans `finally` `settle_until = now + 22.0 s` (`ECHO_SETTLE_S = 22.0`, soit `EQ_SETTLE 10 s + SCAN_INTERVAL 10 s + 2 s` de marge) ;
    *   sur succès complet : `expected_profile = target_profile` et `active_profile = target_profile.profile_id` ;
    *   sur erreur en cours de séquence d'écriture : interrompre la séquence, journaliser l'erreur et passer `active_profile = "unconverged"` (et pour la restauration du profil `cinema`, effectuer au plus **1** nouvelle tentative après `1.5 s` en cas d'erreur transitoire).

### 3. Catalogue fermé de 7 profils audio actifs (9 profils) et 3 classes matérielles

Le LLM ne produit jamais de gains en dB. Il classe vers l'énumération fermée `SemanticProfileId` (`classical_orchestral`, `jazz_acoustic`, `pop_vocal`, `rock_metal`, `hip_hop_urban`, `electronic_bass`, `vocal_spoken`, `neutral`, `unknown`). [`profiles.py`](../../custom_components/auto_equalizer/profiles.py) expose 3 tables immuables indexées par `ProfileId` (les 7 profils actifs + `neutral` + `cinema`) selon `HardwareProfile`, avec gain positif plafonné à `+3.0 dB` (pas `0.5 dB`) et distance L1 pairwise `>= 2.5 dB` entre profils actifs :

#### `DEFAULT_PROFILES` (`HardwareProfile.SUBWOOFER` — caisson 10" : Bar 500/700/800/1000 MK1 & MK2, Bar 1300 MK1)

| `ProfileId` | `smart_mode` | 125 Hz | 250 Hz | 500 Hz | 1 kHz | 2 kHz | 4 kHz | 8 kHz |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `classical_orchestral` | `False` | `-3.0` | `-1.5` | `0.0` | `+0.5` | `+0.5` | `+0.5` | `+1.5` |
| `jazz_acoustic` | `False` | `-1.0` | `-0.5` | `+0.5` | `+0.5` | `+0.5` | `0.0` | `+1.0` |
| `pop_vocal` | `False` | `0.0` | `-0.5` | `0.0` | `+0.5` | `+1.0` | `+0.5` | `+1.0` |
| `rock_metal` | `False` | `+0.5` | `-1.0` | `-0.5` | `0.0` | `+0.5` | `-0.5` | `+1.0` |
| `hip_hop_urban` | `False` | `+1.0` | `-1.5` | `-0.5` | `+0.5` | `+1.0` | `+0.5` | `+1.5` |
| `electronic_bass` | `False` | `+1.5` | `-1.5` | `-1.0` | `-0.5` | `0.0` | `+1.0` | `+1.5` |
| `vocal_spoken` | `False` | `-4.0` | `-2.5` | `0.0` | `+1.5` | `+2.0` | `+0.5` | `-1.0` |
| `neutral` | `False` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` |
| `cinema` *(fixe)* | `True` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` |

#### `FLAGSHIP_PROFILES` (`HardwareProfile.FLAGSHIP` — caisson 12" / double 8" + multi-tweeters : Bar 1300 MK2, Bar 1300X)

| `ProfileId` | `smart_mode` | 125 Hz | 250 Hz | 500 Hz | 1 kHz | 2 kHz | 4 kHz | 8 kHz |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `classical_orchestral` | `False` | `-3.5` | `-1.5` | `0.0` | `+0.5` | `+0.5` | `0.0` | `+1.0` |
| `jazz_acoustic` | `False` | `-1.5` | `-0.5` | `+0.5` | `+0.5` | `+0.5` | `0.0` | `+0.5` |
| `pop_vocal` | `False` | `-0.5` | `-1.0` | `0.0` | `+0.5` | `+1.0` | `0.0` | `+1.0` |
| `rock_metal` | `False` | `0.0` | `-1.0` | `-0.5` | `0.0` | `+0.5` | `-0.5` | `+0.5` |
| `hip_hop_urban` | `False` | `+0.5` | `-1.5` | `-0.5` | `+0.5` | `+1.0` | `+0.5` | `+1.0` |
| `electronic_bass` | `False` | `+1.0` | `-1.5` | `-1.0` | `-0.5` | `0.0` | `+0.5` | `+1.0` |
| `vocal_spoken` | `False` | `-4.5` | `-2.5` | `0.0` | `+1.5` | `+2.0` | `0.0` | `-1.0` |
| `neutral` | `False` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` |
| `cinema` *(fixe)* | `True` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` |

#### `COMPACT_PROFILES` (`HardwareProfile.COMPACT` — compacte sans caisson : Bar 300 MK1 & MK2)

| `ProfileId` | `smart_mode` | 125 Hz | 250 Hz | 500 Hz | 1 kHz | 2 kHz | 4 kHz | 8 kHz |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `classical_orchestral` | `False` | `-1.5` | `-1.0` | `0.0` | `+0.5` | `+0.5` | `+0.5` | `+1.5` |
| `jazz_acoustic` | `False` | `0.0` | `-0.5` | `+0.5` | `+0.5` | `+0.5` | `0.0` | `+1.0` |
| `pop_vocal` | `False` | `+0.5` | `-1.0` | `0.0` | `+0.5` | `+1.0` | `+0.5` | `+1.0` |
| `rock_metal` | `False` | `+1.0` | `-1.0` | `-0.5` | `0.0` | `+0.5` | `-0.5` | `+1.0` |
| `hip_hop_urban` | `False` | `+1.5` | `-1.5` | `-0.5` | `+0.5` | `+1.0` | `+0.5` | `+1.5` |
| `electronic_bass` | `False` | `+1.5` | `-1.5` | `-1.0` | `-0.5` | `0.0` | `+1.0` | `+1.5` |
| `vocal_spoken` | `False` | `-2.5` | `-1.5` | `0.0` | `+1.5` | `+2.0` | `+0.5` | `-1.0` |
| `neutral` | `False` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` |
| `cinema` *(fixe)* | `True` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` |

`SemanticProfileId.UNKNOWN` est exclu des 3 tables : il laisse la barre intacte (`low_confidence_noop`) et n'est jamais écrit en cache persistant. `vocal_spoken` est réservé strictement à la voix parlée / podcasts (les ballades chantées vont vers `pop_vocal` / `jazz_acoustic`).

### 4. Machine à états (4 modes durables) et garde Musique vs Film/TV

Afin d'éviter les états bloquants et de limiter les écritures dans Home Assistant Recorder, la FSM comporte **4 modes durables** (`DurableMode`) : `IDLE`, `MUSIC_ACTIVE`, `MOVIE_PASSIVE`, `MANUAL_OVERRIDE`. Les tâches de temporisation et de classification s'exécutent dans une `asyncio.Task` décisionnelle unique annulable par jeton monotone `generation_id` (`max_in_flight = 1`), tandis que l'écriture matérielle est protégée par le verrou `asyncio.Lock` de l'adaptateur. Le minuteur d'inactivité de session (`SESSION_IDLE_TIMEOUT_S = 300 s`) vit dans un `TimerHandle` séparé. Le backoff d'erreur LLM vit dans `classifier.py` (`cooldown_until`), afin que les albums en cache restent appliqués pendant une panne du fournisseur LLM.

```text
  +------+  lecture musicale éligible (classifiée & appliquée)  +--------------+
  | IDLE | ---------------------------------------------------> | MUSIC_ACTIVE | <--+
  +------+                                                      +--------------+    | (piste/album suivant :
     ^ ^                                                          |     |      |    |  tâche annulable)
     | | (arrêt/veille >= 300 s,                                  |     +------+----+
     | |  source non-vidéo sans lecture ou bouton reset)          |
     | |                                       divergence settled |   source vidéo/TV (si restore_cinema: 1× cinema)
     | +---------------------+                                    v       |
     |                       |                         +-----------------+ |
     |                       +-------------------------| MANUAL_OVERRIDE | |
     |                                                 +-----------------+ |
     |                                                            |        |
     |  (musique éligible reprend / arrêt barre)                  | vidéo  |
     +--------------------------+                                 v        v
                                |                         +--------------------+
                                +-------------------------|   MOVIE_PASSIVE    |
                                                          +--------------------+
```

**Table des transitions :**

| Mode courant | Événement | Action | Mode suivant |
| :--- | :--- | :--- | :--- |
| `IDLE` | Lecture musicale éligible | Lancer tâche décisionnelle (coalesce → cache/`ai_task`), appliquer diff si valide | `MUSIC_ACTIVE` (ou reste `IDLE` si `unknown`/erreur) |
| `IDLE` | Source vidéo/TV détectée | Si `CONF_RESTORE_CINEMA = True`, appliquer profil `cinema` (remet à `0.0 dB` les bandes EQ résiduelles même si `smart_mode` est déjà `ON`, 0 écriture si déjà aligné), raison `movie_guard_active` | `MOVIE_PASSIVE` |
| `MUSIC_ACTIVE` | Nouvelle piste/album musical éligible | Annuler tâche décisionnelle (`generation_id + 1`), évaluer cache/`ai_task`, appliquer diff | `MUSIC_ACTIVE` |
| `MUSIC_ACTIVE` | `power: off -> on` (sortie de veille) ou récupération `unavailable`/`unknown -> valid` | Ouvrir grâce `POST_WAKE_GRACE_S = 5 s` (bloque `MANUAL_OVERRIDE`), planifier réconciliation du diff `expected_profile` à `t + 5 s` si lecture active (`_maybe_schedule_unconverged_recovery`) | `MUSIC_ACTIVE` |
| `MUSIC_ACTIVE` | Delta sur `smart_mode`/`sound_mode`/EQ avec `now >= settle_until`, `dry_run = off`, `active_profile != "unconverged"`, `power == "on"` et hors grâce post-réveil, divergeant de `expected_profile` (`>= 0.5 dB` ou mode différent) | Annuler tâche décisionnelle et `_wake_reconcile_handle`, raison `manual_override_active` | `MANUAL_OVERRIDE` |
| `MUSIC_ACTIVE` | Source vidéo/TV détectée (après grâce `10 s` si le dernier lecteur actif est dans `CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES` et vient de passer en pause) | Annuler tâche décisionnelle ; si `CONF_RESTORE_CINEMA = True`, appliquer profil `cinema` (EQ `0.0 dB` puis `smart_mode=on`, 1 retry à `1.5 s` sur erreur transitoire) ; raison `movie_guard_active` | `MOVIE_PASSIVE` |
| `MUSIC_ACTIVE` | Arrêt/pause/veille `>= 300 s` | Effacer `expected_profile` et la session active (aucune écriture) | `IDLE` |
| `MANUAL_OVERRIDE` | Source vidéo/TV détectée | Si `CONF_RESTORE_CINEMA = True`, appliquer profil `cinema` ; raison `movie_guard_active` | `MOVIE_PASSIVE` |
| `MANUAL_OVERRIDE` | Arrêt/pause/veille `>= 300 s`, entrée non-vidéo sans lecture active, ou `button.reset_override` | Effacer verrou manuel ; sur `button.reset_override` avec musique active, réévaluer immédiatement | `IDLE` (ou `MUSIC_ACTIVE` si musique active) |
| `MOVIE_PASSIVE` | Lecture musicale éligible (sortie de source vidéo) | Lancer évaluation musicale (cache/`ai_task`) | `MUSIC_ACTIVE` si profil appliqué, sinon `IDLE` |
| `MOVIE_PASSIVE` | Récupération `unavailable`/`unknown -> valid` lorsque `active_profile == "unconverged"` et `restore_cinema = True` | Réessayer `_restore_cinema_profile()` (`_maybe_schedule_unconverged_recovery`) | `MOVIE_PASSIVE` |
| `MOVIE_PASSIVE` | `power == off` ou entrée non-vidéo sans musique | Aucune écriture | `IDLE` |
| **Tout mode** | `switch.enabled` basculé sur `OFF` | Annuler tâche décisionnelle et timers, aucune écriture, raison `disabled_noop` | `IDLE` |
| `IDLE` | `switch.enabled` basculé sur `ON` | Réinitialiser `DISABLED_NOOP` → `NO_DIFF_NOOP` ; si une lecture audio éligible est active, planifier immédiatement `_schedule_music_decision(eligible, immediate=True)` | `MUSIC_ACTIVE` si profil appliqué, sinon `IDLE` |
| **Démarrage HA** | `async_setup_entry` | Initialiser `last_snapshots` sans écriture ; attente de la prochaine transition d'état | `IDLE` |

**Comportement en `unconverged` et `dry_run` :**

*   **`unconverged` :** si une écriture musicale échoue en cours de séquence, le mode reste `MUSIC_ACTIVE` mais `active_profile` passe à `"unconverged"` (raison `write_error_unconverged`) et la détection `MANUAL_OVERRIDE` est suspendue jusqu'à la prochaine convergence réussie (au morceau suivant ou sur réapparition `unavailable -> available`). Si la restauration `cinema` échoue après ses 2 tentatives, le mode passe tout de même à `MOVIE_PASSIVE` avec `active_profile = "unconverged"` et `last_error` renseigné.
*   **`dry_run = on` :** les classifications et mises en cache s'exécutent normalement, le diff est calculé et journalisé (`dry_run_would_apply`), `mode` et `active_profile` reflètent la décision simulée pour l'observation du rollout, **aucune** écriture n'est envoyée à la barre, `expected_profile` n'est jamais armé et la détection `MANUAL_OVERRIDE` est désactivée.

**Prédicats de garde ([`trigger.py`](../../custom_components/auto_equalizer/trigger.py)) et réconciliation push/poll :**

*   Le coordinateur s'abonne aux événements `state_changed` des `media_player` configurés et des entités JBL (`power`, `source`, `play_medium` si activé, `audio_format`, `smart_mode`, `sound_mode` si présent, bandes EQ) afin de réconcilier l'état malgré le décalage entre événements push des lecteurs et polling de `SH1FT-W/jbl-bar`.
*   **`is_audio_content_type` :** un lecteur avec `device_class == "tv"` doit exposer `media_content_type` dans `TV_AUDIO_CONTENT_TYPES = {"music", "podcast"}` ; un lecteur non-TV accepte `None`, `""` ou `SPEAKER_AUDIO_CONTENT_TYPES = {"music", "podcast", "audiobook", "radio", "track", "album", "playlist"}` (même s'il figure dans `CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES`).
*   **`select_active_music_player` :** parcourt `CONF_SOURCE_MEDIA_PLAYERS` dans l'ordre configuré et retourne le premier lecteur en état `playing` satisfaisant `is_audio_content_type` (ignore les lecteurs en train de lire de la vidéo).
*   **`is_music_eligible` :** un lecteur actif est retourné par `select_active_music_player`, **et** (`effective_source` normalisé par `strip().casefold()` n'appartient pas à `CONF_VIDEO_SOURCES`, **ou** ce lecteur appartient à `CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES`).
*   **`is_video_source` :**
    *   si `effective_source` normalisé appartient à `CONF_VIDEO_SOURCES` : vrai dès qu'aucun lecteur de `CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES` n'est en `playing` avec un `media_content_type` audio valide ;
    *   sinon : vrai si aucun lecteur éligible n'est en `playing` **et** `audio_format` (insensible à la casse) contient l'un des jetons `("atmos", "ddp", "dts", "6ch")`.

### 5. Classification `ai_task.generate_data`, cache persistant et temporisation

*   **Backend unique en v1 (`ai_task.generate_data`) :**
    *   Appel Python : `await hass.services.async_call("ai_task", "generate_data", payload, blocking=True, return_response=True)` sous `asyncio.timeout(LLM_TIMEOUT_S)` (`30.0 s`, dimensionné pour les démarrages à froid d'Ollama local sans encombrer l'UI).
    *   `payload` : `{"task_name": "auto_equalizer_classify", "entity_id": ai_task_entity_id, "instructions": prompt, "structure": STRUCTURE_SCHEMA}`.
    *   **`STRUCTURE_SCHEMA` (dicts de sélecteurs sérialisés exigés par le service HA `2025.8+`) :**
        ```json
        {
          "profile_id": {
            "description": "Most suitable acoustic profile for the track",
            "required": true,
            "selector": {"select": {"options": ["classical_orchestral", "jazz_acoustic", "pop_vocal", "rock_metal", "hip_hop_urban", "electronic_bass", "vocal_spoken", "neutral", "unknown"]}}
          },
          "confidence": {
            "description": "Classification confidence level",
            "required": true,
            "selector": {"select": {"options": ["high", "medium", "ambiguous"]}}
          }
        }
        ```
    *   **Enveloppe de réponse :** `hass.services.async_call(..., return_response=True)` retourne `{"conversation_id": str, "data": {"profile_id": str, "confidence": str}}`. `AiTaskClassifier` lit `response["data"]` et valide les deux champs contre `SemanticProfileId` et `ConfidenceLevel`. *(Note : `ai_task.generate_data` ne prend pas de paramètre `temperature` ; celle-ci est réglée côté intégration fournisseur dans HA.)*
    *   **Prompt et sécurisation des métadonnées ([`classifier.py`](../../custom_components/auto_equalizer/classifier.py)) :** les chaînes brutes nettoyées (espaces normalisés, tronquées à `200` caractères par champ) sont sérialisées en JSON (`json.dumps(..., ensure_ascii=False)`, `<`/`>` échappés en `\u003c`/`\u003e`) à l'intérieur d'un bloc `<metadata>...</metadata>`. Le payload inclut `"scope"` (`"album"`, `"series"`, ou `"track"`), les champs de base (`album_artist`, `artist`, `album`, `title`) et tout champ contextuel non vide (`series_title`, `channel`, `playlist`, `app_name`, `content_type`), avec des règles explicites de portée (un titre `"Intro"`/`"Interlude"`/`"Skit"` ne doit pas biaiser un album), de distinction `vocal_spoken` (voix parlée uniquement) et de confiance (`high`/`medium`/`ambiguous`, `unknown` plutôt que `neutral` en cas d'incertitude).
    *   **Politique de confiance et erreurs :**
        *   `(profile_id in {7 actifs, neutral}, confidence in {"high", "medium"})` → **appliquer et mettre en cache** (`consecutive_errors = 0`).
        *   `(profile_id == "unknown", toute confiance)` ou `(tout profil, confidence == "ambiguous")` → **ne pas appliquer, ne pas mettre en cache persistant**, enregistrer la clé dans une **déduplication négative bornée en mémoire** (200 clés max, vidée sur `button.invalidate_cache` ou redémarrage) pour éviter les appels répétés sur un flux ambigu (`low_confidence_noop`, `consecutive_errors = 0`).
        *   Exceptions `(TimeoutError, HomeAssistantError, ServiceNotFound, vol.Invalid, KeyError, TypeError, ValueError)` ou payload invalide → `api_error_noop`, incrément de `consecutive_errors` ; après `3` erreurs consécutives, armement de `cooldown_until` exponentiel (`60 s`, `120 s`, ..., max `900 s`, raison `api_error_noop` pendant le cooldown).
*   **Cache persistant (`.storage/auto_equalizer_cache_{entry_id}` via [`cache.py`](../../custom_components/auto_equalizer/cache.py) et `homeassistant.helpers.storage.Store`) :**
    *   Isolé par `entry.entry_id` pour prévenir toute course multi-entrées (`STORAGE_VERSION = 1`, `CACHE_TAXONOMY_VERSION = 3`).
    *   **Migration de taxonomie :** si `data.get("taxonomy_version") != CACHE_TAXONOMY_VERSION`, le cache obsolète est réinitialisé à vide, marqué `_dirty = True` et reprogrammé via `async_delay_save`.
    *   **Normalisation ([`trigger.py`](../../custom_components/auto_equalizer/trigger.py)) :** Unicode NFKC, `casefold`, espaces réduits, troncature à `200` caractères par composante. `EDITION_SUFFIX_RE` s'applique uniquement sur `album` (retire `remaster|deluxe|anniversary|expanded|edition` sans retirer `live` ni `mono`). `_strip_opaque_url()` neutralise par champ toute URL brute correspondant à `OPAQUE_STREAM_RE` (`^(https?|rtsp)://`) ; l'entrée n'est marquée `is_opaque` que si aucune identité propre ne subsiste parmi `(title, album, series_title, channel)`.
    *   **Clé composite string (compatible JSON) :**
        1. `content_type == "podcast"` avec `series_title` ou `album` hors `GENERIC_ALBUM_BLACKLIST` → `series:{podcast_show}` (`scope="series"`).
        2. `album` valide et `album_artist_eff` (`album_artist or artist`) hors `COMPILATION_ARTISTS` → `album:{album_artist_eff}\x1f{album}` (`scope="album"`).
        3. `series_title` hors `GENERIC_ALBUM_BLACKLIST` → `series:{norm_series}` (`scope="series"`).
        4. `artist` hors `COMPILATION_ARTISTS` et `title` non vide → `title:{track_artist_eff}\x1f{norm_title}` (`scope="track"`).
        5. `channel` non vide hors `GENERIC_ALBUM_BLACKLIST` → `channel:{norm_channel}\x1f{norm_title}` ou `channel:{norm_channel}` (`scope="track"`).
        6. Sinon `None` (classifiable mais non écrit en cache persistant).
    *   **Limitation des écritures flash/SD :** payload `{"taxonomy_version": 2, "entries": {key_str: {"profile_id": str, "created_at": str (ISO UTC)}}}`. Capacité bornée à `5 000` entrées (éviction FIFO des plus anciennes ; la mise à jour d'une entrée la déplace en fin de file). Aucune écriture disque sur cache hit ; sur `set`/`invalidate`, `_dirty = True` et `self._store.async_delay_save(self._serialize, CACHE_SAVE_DELAY_S)` (`30 s`). `async_flush()` n'appelle `await self._store.async_save(self._serialize())` que si `_dirty` est vrai. En cas de JSON corrompu au chargement, journalisation d'un avertissement et réinitialisation à vide. `async_remove_entry()` supprime le fichier de stockage lors de la suppression de l'entrée de configuration.
*   **Temporisation anti-zapping linéaire :** tout changement de `PlayerSnapshot` éligible attend d'abord `DEBOUNCE_COALESCE_S = 2.0 s` (coalescing des mises à jour séparées `media_title` / `media_album_name`), puis interroge le cache (et la déduplication négative). Sur cache hit, application immédiate ; sur cache miss, attente du complément `max(0, CONF_DEBOUNCE_MISS_S - 2.0)` (défaut `4.0 s`, total `6.0 s`) avant d'appeler `ai_task.generate_data`.

### 6. Configuration (`ConfigEntry` / Config Flow / Options Flow) et entités exposées

*   **`ConfigEntry` (`VERSION = 1`, `unique_id = jbl_device_id`, `entry.runtime_data: AutoEqualizerCoordinator`) :**
    *   **Config Flow en 2 étapes :**
        1.  `step_id = "user"` : `CONF_JBL_DEVICE_ID` via `DeviceSelector(DeviceSelectorConfig(filter=DeviceFilterSelectorConfig(integration="jbl_bar")))`. Valide la présence d'au moins une bande EQ (`missing_eq_bands` ; `smart_mode` est optionnel), puis appelle `async_set_unique_id(device_id)` + `_abort_if_unique_id_configured()` (clé `config.abort.already_configured`).
        2.  `step_id = "sources"` : `CONF_SOURCE_MEDIA_PLAYERS` via `EntitySelector(EntitySelectorConfig(domain="media_player", multiple=True))` (pré-rempli avec `capabilities.media_player` s'il existe, validation non vide `no_media_player_selected`), `CONF_AI_TASK_ENTITY_ID` via `EntitySelector(EntitySelectorConfig(domain="ai_task"))` et `CONF_HARDWARE_PROFILE` (`SelectSelector`, pré-rempli via `_suggest_hardware_profile(device.model, device.name)`). Crée l'entrée avec titre `"AutoEqualizer ({device_name})"` et initialise `entry.options` avec les valeurs par défaut.
    *   **Options Flow (`OptionsFlowWithReload`, sans `__init__` personnalisé et sans `entry.add_update_listener` dans [`__init__.py`](../../custom_components/auto_equalizer/__init__.py)) :**
        *   `CONF_SOURCE_MEDIA_PLAYERS` (`EntitySelector(EntitySelectorConfig(domain="media_player", multiple=True))`, non vide) — permet d'ajouter/modifier un lecteur sans recréer l'entrée.
        *   `CONF_AI_TASK_ENTITY_ID` (`EntitySelector(EntitySelectorConfig(domain="ai_task"))`) — permet de basculer cloud ↔ Ollama local sans recréer l'entrée.
        *   `CONF_DEBOUNCE_MISS_S` (`NumberSelector(NumberSelectorConfig(min=2, max=30, step=1, mode=NumberSelectorMode.BOX))` + `vol.Coerce(int)`, défaut `6`).
        *   `CONF_RESTORE_CINEMA` (`BooleanSelector()`, défaut `True`).
        *   `CONF_VIDEO_SOURCES` (`SelectSelector(SelectSelectorConfig(options=list(DEFAULT_VIDEO_SOURCES), multiple=True, custom_value=True))`, défaut `["TV", "HDMI", "HDMI1", "HDMI2", "HDMI3", "HDMI_1", "HDMI_2", "HDMI_3", "OPTICAL"]`).
        *   `CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES` (`EntitySelector(EntitySelectorConfig(domain="media_player", multiple=True))`, défaut `[]`).
        *   `CONF_HARDWARE_PROFILE` (`SelectSelector`, options `["subwoofer", "flagship", "compact"]`, défaut `"subwoofer"`).
*   **Entités exposées** (toutes avec `has_entity_name = True`, `should_poll = False`, `unique_id = f"{entry.entry_id}_{key}"`, notifications via `homeassistant.helpers.dispatcher`, rattachées à `DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name="AutoEqualizer", entry_type=DeviceEntryType.SERVICE)`) :
    *   `switch` (`translation_key = "enabled"`, `RestoreEntity`, défaut `True`) : interrupteur maître.
    *   `switch` (`translation_key = "dry_run"`, `RestoreEntity`, `EntityCategory.CONFIG`, défaut `True` à l'installation, source de vérité unique) : simulation journalisée sans écriture.
    *   `sensor` (`translation_key = "active_profile"`, `SensorDeviceClass.ENUM`, `_attr_options = [7 profils actifs, "neutral", "cinema", "unconverged", "none"]`, valeur initiale `"none"`).
    *   `sensor` (`translation_key = "mode"`, `SensorDeviceClass.ENUM`, `_attr_options = ["idle", "music_active", "movie_passive", "manual_override"]`) avec `_unrecorded_attributes = frozenset({"last_decision_reason", "last_source", "last_latency_ms", "cache_hits", "last_error"})` afin de ne pas générer d'écritures Recorder à chaque piste. `last_error` est réinitialisé à `None` au prochain succès.
    *   `button` (`translation_key = "reset_override"`, `EntityCategory.CONFIG`) : efface `MANUAL_OVERRIDE` et réévalue immédiatement si de la musique joue.
    *   `button` (`translation_key = "invalidate_cache"`, `EntityCategory.CONFIG`) : supprime l'entrée du morceau/album courant (cache persistant + déduplication négative) et réévalue s'il est en lecture active (no-op journalisé si `IDLE`, `MOVIE_PASSIVE`, `MANUAL_OVERRIDE` ou `enabled = off`).
    *   Aucun service custom (`services.yaml`) en v1.

## Alternatives Considered

### Alternative A : Génération libre des 7 valeurs en dB par le LLM à chaque piste

*   **Pros :** capable d'émettre une courbe distincte pour chaque titre sans maintenir de catalogue de profils.
*   **Cons :** risque accru d'écrêtage numérique (gains positifs cumulés), dérive non déterministe entre écoutes (+1 dB vs +2 dB) générant des écritures redondantes, risque accru de réponses hors schéma sur les petits modèles locaux, exposition à l'injection de prompt et couplage au nombre de bandes du firmware.
*   **Reason for Rejection :** remplacée par un catalogue fermé de 5 profils musicaux à courbes EQ prédéfinies (atténuation dans le grave et gain positif plafonné à `+3.0 dB`).

### Alternative B : Déclenchement uniquement sur changement de `media_album_name`

*   **Pros :** peu d'appels LLM lors de l'écoute d'albums complets.
*   **Cons :** échoue dans les playlists et lectures aléatoires (où chaque piste change d'album), sur les radios/singles (album vide) et sur les compilations multi-genres.
*   **Reason for Rejection :** remplacée par une évaluation par piste filtrée par un cache composite (`media_album_artist` / `artist` + `album`, repli sur `media_artist` + `title`) et un anti-zapping, avec écriture uniquement lorsque l'état réel de la barre diffère.

### Alternative C : Implémentation dans Node-RED

*   **Pros :** prototypage visuel rapide, inspection en direct des payloads dans Debug et ajustement sans redémarrer Home Assistant.
*   **Cons :** dépendance à un runtime WebSocket externe, perte du cache mémoire au redémarrage sans configuration manuelle `localfilesystem`, besoin de `node-red-companion` pour exposer des entités HA, faible lisibilité en diff Git et tests unitaires limités sans matériel.
*   **Reason for Rejection :** une intégration custom Home Assistant (HACS / Python) offre nativement le stockage `.storage`, un Config Flow, des entités intégrées et une suite `pytest` sans barre physique.

### Alternative D : Automatisation / Blueprint YAML natif Home Assistant + `ai_task.generate_data`

*   **Pros :** aucun code Python à maintenir et réutilisation directe de `for:` et `ai_task.generate_data`.
*   **Cons :** absence de cache clé-valeur persistant adapté (`input_text` limité à 255 caractères), calcul de diff sur 7 bandes + `smart_mode` et détection de retouche manuelle par convergence complexe à écrire et tester en YAML, et pas de découverte dynamique par `device_id`.
*   **Reason for Rejection :** insuffisante pour porter un cache persistant multi-milliers d'entrées, la découverte dynamique `device_id` et des tests unitaires automatisés.

### Alternative E : Client HTTP OpenAI-compatible ou SDK natifs par fournisseur en v1

*   **Pros :** contrôle direct de `base_url` (LM Studio, vLLM) et de `temperature = 0`.
*   **Cons :** duplique l'infrastructure `ai_task` native de Home Assistant, ajoute gestion de clés API, contrôles SSRF/TLS, blocage des redirections, plafond de taille de réponse, extraction JSON hors blocs Markdown et branches Config Flow supplémentaires pour un besoin non avéré en v1.
*   **Reason for Rejection :** reportée en v2 ; la v1 s'appuie uniquement sur `ai_task.generate_data`, qui couvre déjà Ollama, OpenAI, Anthropic, Google Generative AI et OpenRouter.

### Alternative F : Passivité au basculement vers un film ou la TV

*   **Pros :** aucune écriture supplémentaire lors des transitions vers HDMI/TV.
*   **Cons :** si le firmware de la JBL Bar 1000 MK1 partage les réglages EQ globalement entre entrées, un profil musical (ex. `classical_orchestral` avec `Smart Mode = OFF` et graves atténués) reste actif pendant tout un film Dolby Atmos.
*   **Reason for Rejection :** la restauration du profil fixe `cinema` protège l'écoute cinéma tout en restant désactivable dans Options Flow si le firmware isole déjà les entrées.

### Alternative G : Classification déterministe par tags de genre (sans LLM)

*   **Pros :** latence `< 5 ms`, coût nul, zéro dépendance IA et fonctionnement hors ligne.
*   **Cons :** les entités `media_player` standard Home Assistant n'exposent pas d'attribut `genre` (de nombreux lecteurs HA n'exposent que le titre, l'artiste et l'album), rendant une table de genres locale inopérante sans intégrations tierces ou appels API externes (MusicBrainz/Last.fm).
*   **Reason for Rejection :** insuffisante seule compte tenu des métadonnées disponibles nativement dans Home Assistant ; l'enrichissement déterministe en amont du LLM est conservé en v2.

### Alternative H : Pilotage direct de l'API HTTPS locale de la JBL Bar (sans `SH1FT-W/jbl-bar`)

*   **Pros :** contrôle direct des écritures sans latence de polling ni fenêtre `EQ_SETTLE`.
*   **Cons :** oblige à dupliquer la rétro-ingénierie du protocole local JBL One et ses certificats clients, et entre en concurrence avec `SH1FT-W/jbl-bar` déjà installé sur Home Assistant.
*   **Reason for Rejection :** la délégation aux entités `SH1FT-W/jbl-bar` évite toute duplication de protocole matériel, au prix assumé d'une fenêtre `ECHO_SETTLE_S = 22 s`.

## Risks & Mitigations

| Risque / Limite | Impact | Mitigation |
| :--- | :--- | :--- |
| **Dérive amont de `SH1FT-W/jbl-bar`** (changement de `unique_id`, `translation_key` ou `SCAN_INTERVAL`) | Rupture de la découverte dynamique ou faux positifs d'override. | Découverte par `(domain, translation_key / suffixe unique_id)`, fixture contractuelle épinglée sur le commit `fe6dca263549`, `after_dependencies: ["jbl_bar"]`, et validation au Config Flow. |
| **Évolution d'API `ai_task.generate_data` ou sorties hors schéma sur petits modèles locaux** | Échec de classification ou profil erroné mis en cache. | Home Assistant `>= 2025.8.0`, validation de `response["data"]` contre `SemanticProfileId` + `ConfidenceLevel`, refus de cache persistant sur `unknown`/`ambiguous`, repli passif journalisé (`api_error_noop` / `low_confidence_noop`). |
| **Injection de prompt via métadonnées `media_player` non fiables** | Tentative de détournement du prompt LLM. | Troncature à `200` caractères, encodage JSON dans `<metadata>...</metadata>` et validation sur énumération fermée (aucun texte libre exécuté ni écrit). |
| **Décalage push (`media_player`) vs poll (`SH1FT-W/jbl-bar`) et concurrence d'écriture** | Démarrage musical manqué, chevauchement d'appels ou faux `MANUAL_OVERRIDE`. | Abonnement aux capteurs JBL (`source`, `audio_format`, `power`), verrou `asyncio.Lock` + `blocking=True`, `settle_until` armé dans `finally` à `+22 s`, grâce post-réveil `5 s` et désactivation d'override en `unconverged` / `dry_run` / `power != "on"`. |
| **Écriture partielle ou bascule HDMI-CEC transitoire** | Égaliseur hybride ou profil musical conservé sur un film. | Arrêt de la séquence + `active_profile = "unconverged"` (réconcilié par diff au prochain événement) et 1 nouvelle tentative (`1.5 s`) pour la restauration `cinema`. |
| **Hypothèse matérielle Question 1 non vérifiée** | Restauration `cinema` superflue si le firmware isole déjà les entrées. | Option `CONF_RESTORE_CINEMA` désactivable dans Options Flow sans changement de code. |
| **Quotas LLM et limites opérationnelles v1** | Coût sur fournisseur cloud ou perte de cache sur gros catalogues. | Cache persistant borné à `5 000` entrées (`≤ 2 Mo`), déduplication négative en mémoire (`200` clés), anti-zapping (`6 s`), backoff exponentiel (`60–900 s`), `max_in_flight = 1`, et un appareil JBL par `ConfigEntry`. |

## Non-Functional Requirements

*   **Sécurité et confidentialité :**
    *   Seules les métadonnées `(scope, album_artist, artist, album, title)` et, lorsqu'ils sont non vides, `(series_title, channel, playlist, app_name, content_type)` — tronqués à `200` caractères — sont transmises à l'entité `ai_task` configurée (aucun identifiant d'appareil ou d'utilisateur). AutoEqualizer n'émet aucune requête réseau directe ; lorsqu'il est configuré avec une entité `ai_task` locale (ex. Ollama sur le réseau local), le traitement ne dépend pas d'une API cloud externe.
    *   AutoEqualizer ne stocke aucune clé API propre en v1 ; les identifiants du fournisseur LLM restent gérés par l'intégration Home Assistant correspondante (dans `.storage/core.config_entries`, JSON protégé par les permissions système de l'hôte HA).
    *   Les métadonnées musicales sont encodées en JSON dans `<metadata>...</metadata>` et la réponse est validée contre l'énumération fermée `SemanticProfileId`.
*   **Performance et latence :**
    *   I/O asynchrone (`hass.services.async_call`, `homeassistant.helpers.storage.Store`) sans appel bloquant sur la boucle d'événements Home Assistant.
    *   Objectif de consultation mémoire du cache `< 5 ms` (hors temporisation de coalescing de `2 s` et écritures série de `200 ms` par bande modifiée) ; appels `ai_task` bornés à `30 s` (`max_in_flight = 1`).
    *   Empreinte disque bornée : `≤ 2 Mo` estimés pour `5 000` entrées JSON dans `.storage/auto_equalizer_cache_{entry_id}`, écrit uniquement sur miss/invalidation (`Store.async_delay_save`, `30 s`) et sur arrêt propre si `_dirty` est vrai.
*   **Déploiement, compatibilité et retour arrière :**
    *   Distribution HACS (`hacs.json` exigeant `Home Assistant >= 2025.8.0`), licence `GPL-3.0-or-later`, icônes de marque `brand/icon.png` (256px) et `brand/icon@2x.png` (512px), et validation CI GitHub Actions (`.github/workflows/validate.yml` : `hassfest` + `hacs/action`).
    *   Versionnement `0.4.0` (`manifest.json` avec clés triées `domain`, `name`, puis ordre alphabétique pour `hassfest`, et `pyproject.toml`), `ConfigEntry` (`VERSION = 1`), store (`STORAGE_VERSION = 1`), et taxonomie de cache (`CACHE_TAXONOMY_VERSION = 3`).
    *   La désactivation de `switch.auto_equalizer_enabled` ou la désinstallation de l'intégration laisse les entités `SH1FT-W/jbl-bar` et la barre de son intactes.

## Future Improvements

*   **Éditeur de courbes par profil en Options Flow (v2) :** menu multi-étapes (`async_show_menu`) permettant d'ajuster les 7 bandes par profil avec surcharges utilisateur conservées lors des mises à jour.
*   **Backend HTTP OpenAI-compatible optionnel (v2) :** client `aiohttp` pour LM Studio / vLLM non reliés à `ai_task`, avec TLS obligatoire hors réseau local, `allow_redirects=False`, plafond de taille de réponse (`64 KiB`), `max_tokens` et module `diagnostics.py` avec masquage `async_redact_data`.
*   **Enrichissement déterministe optionnel en amont du LLM (v2) :** lecture de genre `Music Assistant` ou `MusicBrainz` (opt-in pour préserver le fonctionnement hors ligne).
*   **Continuité de session et repli local (v2) :** temporisation adaptative sur vélocité de zapping, persistance de la session musicale active entre redémarrages HA, et repli local par unanimité d'artiste en cas de panne LLM.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

Le périmètre **v1** couvre le backend natif `ai_task.generate_data`, les 5 profils musicaux prédéfinis (+ `neutral`, `cinema`), et les attributs natifs des `media_player` Home Assistant. Le travail est découpé en **4 étapes incrémentales**, chacune passant son checkpoint (lint, formatage, typage et tests).

### Étape 1 — Socle projet, manifest, fixtures et domaine pur

#### 1. `pyproject.toml` (Create)
*   **Type / Scope :** Configuration Python, lint, typage et tests.
*   **Proposed Changes :** `requires-python = ">=3.13"`, dépendances dev (`pytest-homeassistant-custom-component>=0.13.272`, `pytest-cov`, `ruff`, `mypy`), `[tool.pytest.ini_options]` (`asyncio_mode = "auto"`, `asyncio_default_fixture_loop_scope = "function"`, `testpaths = ["tests"]`, `pythonpath = ["."]`), `[tool.coverage.report]` (`fail_under = 80`), `[tool.ruff]` (`target-version = "py313"`) + `[tool.ruff.lint]` (`select = ["E", "F", "I", "UP", "B", "SIM"]`), et `[tool.mypy]` (`python_version = "3.13"`, `disallow_untyped_defs = true`, `ignore_missing_imports = true`).

#### 2. `custom_components/auto_equalizer/manifest.json` (Create)
*   **Type / Scope :** Manifest Home Assistant.
*   **Proposed Changes :** JSON exact (clés triées pour `hassfest`) : `{"domain": "auto_equalizer", "name": "AutoEqualizer", "after_dependencies": ["jbl_bar", "ai_task"], "codeowners": ["@smilebob"], "config_flow": true, "dependencies": [], "documentation": "https://github.com/smilebob/AutoEqualizer", "iot_class": "local_push", "issue_tracker": "https://github.com/smilebob/AutoEqualizer/issues", "requirements": [], "version": "0.4.0"}`.

#### 3. `custom_components/auto_equalizer/__init__.py` (Create — squelette minimal, complété à l'Étape 4)
*   **Type / Scope :** Package Python Home Assistant.
*   **Proposed Changes :** Déclaration minimale de `DOMAIN` et `PLATFORMS` pour permettre la résolution de package sous `mypy` et `pytest` dès l'Étape 1.

#### 4. `custom_components/auto_equalizer/const.py` (Create)
*   **Type / Scope :** Constantes, énumérations et clés de configuration.
*   **Proposed Changes :**
    *   Identifiants et clés `CONF_*` (`CONF_JBL_DEVICE_ID` dans `data` ; `CONF_SOURCE_MEDIA_PLAYERS`, `CONF_AI_TASK_ENTITY_ID`, `CONF_DEBOUNCE_MISS_S`, `CONF_RESTORE_CINEMA`, `CONF_VIDEO_SOURCES`, `CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES` dans `options` — avec initialisation au Config Flow).
    *   Constantes `SH1FT-W/jbl-bar` (commit `fe6dca263549`) : `EQ_BANDS = (125, 250, 500, 1000, 2000, 4000, 8000)`, `EQ_MIN_DB = -12.0`, `EQ_MAX_DB = 12.0`, `EQ_STEP_DB = 0.5`, `EXCLUDED_ENTITY_KEYS = frozenset({"audio_sync", "bass", "night_mode", "nightmode", "pure_voice", "rear_volume", "eq_preset"})`.
    *   Plafonds de sécurité : `MAX_POSITIVE_GAIN_DB = 3.0`, `WRITE_SPACING_S = 0.2`, `MAX_METADATA_LEN = 200`.
    *   Paramètres de temporisation, backoff et cache : `ECHO_SETTLE_S = 22.0`, `POST_WAKE_GRACE_S = 5.0`, `DEBOUNCE_COALESCE_S = 2.0`, `DEFAULT_DEBOUNCE_MISS_S = 6`, `SHARED_VIDEO_PAUSE_GRACE_S = 10.0`, `SESSION_IDLE_TIMEOUT_S = 300`, `CINEMA_RETRY_DELAY_S = 1.5`, `LLM_TIMEOUT_S = 30.0`, `LLM_FAILURE_THRESHOLD = 3`, `LLM_COOLDOWN_BASE_S = 60.0`, `LLM_COOLDOWN_MAX_S = 900.0`, `CACHE_STORAGE_KEY_PREFIX = "auto_equalizer_cache"`, `CACHE_MAX_ENTRIES = 5000`, `CACHE_SAVE_DELAY_S = 30.0`, `NEGATIVE_CACHE_MAX_ENTRIES = 200`, `SIGNAL_STATE_UPDATED = f"{DOMAIN}_state_updated"`.
    *   Filtrage : `EDITION_SUFFIX_RE` (sur `album` uniquement : `remaster|deluxe|anniversary|expanded|edition`), `OPAQUE_STREAM_RE` (`^(https?|rtsp)://`), `GENERIC_ALBUM_BLACKLIST`, `COMPILATION_ARTISTS`, `DEFAULT_VIDEO_SOURCES = ("TV", "HDMI", "HDMI1", "HDMI2", "HDMI3", "OPTICAL")`, `VIDEO_AUDIO_FORMAT_TOKENS = ("atmos", "ddp", "dts", "6ch")`.
    *   Énumérations (`StrEnum`) : `SemanticProfileId` (5 musicaux + `neutral` + `unknown`), `ProfileId` (5 musicaux + `neutral` + `cinema`), `ActiveProfile` (membres de `ProfileId` + `unconverged` + `none`), `ConfidenceLevel` (`high`, `medium`, `ambiguous`), `DurableMode` (`idle`, `music_active`, `movie_passive`, `manual_override`), `DecisionReason` (`applied`, `cache_hit_noop`, `no_diff_noop`, `debounced`, `manual_override_active`, `movie_guard_active`, `low_confidence_noop`, `api_error_noop`, `soundbar_off`, `soundbar_unavailable`, `dry_run_would_apply`, `write_error_unconverged`, `disabled_noop`, `manual_reset`, `cache_invalidated`).

#### 5. `custom_components/auto_equalizer/profiles.py` (Create)
*   **Type / Scope :** Domaine pur — Catalogue des profils acoustiques.
*   **Proposed Changes :** Dataclass immuable `AcousticProfile(profile_id: ProfileId, smart_mode: bool, bands_db: Mapping[int, float])` et dictionnaire immuable `DEFAULT_PROFILES: Mapping[ProfileId, AcousticProfile]` contenant les 7 courbes du tableau §3 (les assertions de bornes et de pas `0.5 dB` vivent dans `tests/test_profiles.py`).

#### 6. `custom_components/auto_equalizer/trigger.py` (Create)
*   **Type / Scope :** Domaine pur — Normalisation, anti-jitter et gardes Musique/Vidéo.
*   **Proposed Changes :**
    *   `PlayerSnapshot(entity_id, state, device_class, content_type, album_artist, artist, album, title)` en liste blanche pour ignorer tout jitter (`media_position`, `volume_level`, `entity_picture`, etc.).
    *   Normalisation : NFKC + `casefold` + espaces réduits + troncature `200` caractères ; `EDITION_SUFFIX_RE` appliqué sur `album` uniquement ; rejet `OPAQUE_STREAM_RE` si `title` ou `album` matche ; les chaînes brutes nettoyées/tronquées sont passées à `ai_task`.
    *   Construction de clé string : `album:{album_artist_eff}\x1f{album}` si `album` valide et `album_artist_eff` non vide hors `COMPILATION_ARTISTS` ; sinon `title:{artist}\x1f{title}` si `artist` non vide hors `COMPILATION_ARTISTS` et `title` non vide ; sinon `None` (classifiable mais non mis en cache persistant).
    *   Prédicats purs : `is_audio_content_type(content_type, is_tv=...)`, `select_active_music_player(snapshots, ordered_ids, allow_music_on_video_sources)`, `is_music_eligible(...)`, `is_video_source(...)` (matching `strip().casefold()` sur `source`).

#### 7. `custom_components/auto_equalizer/cache.py` (Create)
*   **Type / Scope :** Cache persistant versionné sur `homeassistant.helpers.storage.Store`.
*   **Proposed Changes :** Classe `ClassificationCache(hass, entry_id)` avec clé `f"{CACHE_STORAGE_KEY_PREFIX}_{entry_id}"` et `STORAGE_VERSION = 1`. Payload `{"entries": {key_str: {"profile_id": str, "created_at": iso_utc}}}`. Suivi `_dirty: bool` : aucune écriture sur `get()` ; sur `set()`/`invalidate()`, `_dirty = True` et `self._store.async_delay_save(self._serialize, CACHE_SAVE_DELAY_S)` ; `async_flush()` appelle `await self._store.async_save(self._serialize())` uniquement si `_dirty` est vrai (puis remet `_dirty = False`). Éviction FIFO au-delà de `5 000` entrées (`set` rafraîchit la position en fin de file), rejet de `UNKNOWN`, et réinitialisation journalisée sur `(json.JSONDecodeError, OSError, ValueError, TypeError)` ou schéma invalide lors d'`async_load()`.

#### 8. `tests/fixtures/jbl_bar_1000_mk1.json` (Create)
*   **Type / Scope :** Fixture contractuelle anonymisée (`SH1FT-W/jbl-bar` commit `fe6dca263549`).
*   **Proposed Changes :** Liste JSON d'objets `{entity_id, unique_id, domain, platform, translation_key, disabled_by, initial_state}` couvrant `eq_125..eq_8000` (`translation_key="eq_band"`), `smart_mode`, `power`, `source`, `audio_format`, `media_player`, ainsi que `audio_sync`, `bass`, `night_mode`/`nightmode`, `pure_voice`, `rear_volume`, `eq_preset` et `play_medium` (`disabled_by: "integration"`).

#### 9. `tests/__init__.py` et `tests/conftest.py` (Create)
*   **Type / Scope :** Infrastructure de tests `pytest-homeassistant-custom-component`.
*   **Proposed Changes :** `tests/__init__.py` et `tests/conftest.py` fournissant `auto_enable_custom_integrations`, le helper de peuplement `device_registry`/`entity_registry`/`hass.states` depuis `tests/fixtures/jbl_bar_1000_mk1.json`, les mocks de services `switch.turn_on`, `switch.turn_off` et `number.set_value` (avec enregistrement des appels et injection d'erreur), un mock `ai_task.generate_data` enregistré avec `supports_response=SupportsResponse.ONLY` retournant `{"conversation_id": "test", "data": {...}}`, une horloge injectable / `freezer`, et des factories `MockConfigEntry`.

#### 10. `tests/test_profiles.py` et `tests/test_trigger_and_cache.py` (Create)
*   **Type / Scope :** Tests unitaires du domaine pur.
*   **Proposed Changes :** Validation statique des 7 courbes `DEFAULT_PROFILES` (`EQ_BANDS`, pas `0.5`, `-12..+12`, `<= +3.0 dB`, absence de `UNKNOWN`) ; filtrage anti-jitter en liste blanche, `media_album_artist` (album classique multi-solistes), repli compilation `Various Artists` vers `media_artist`, refus de cache sur artiste vide, rejet d'URL opaques, prédicats `is_music_eligible` / `is_video_source` (dont appareil vidéo partagé et zone morte), `_dirty` / `async_delay_save(self._serialize, ...)` / `async_flush()`, éviction FIFO, aucune écriture disque sur cache hit, reprise après JSON corrompu.

*   **Checkpoint Étape 1 :** `ruff check . && ruff format --check . && mypy custom_components/auto_equalizer && pytest tests/test_profiles.py tests/test_trigger_and_cache.py`

---

### Étape 2 — Classifieur `ai_task` et adaptateur `SH1FT-W/jbl-bar`

#### 11. `custom_components/auto_equalizer/classifier.py` (Create)
*   **Type / Scope :** Client de classification `ai_task.generate_data`.
*   **Proposed Changes :** Dataclass `ClassificationResult(profile_id: SemanticProfileId | None, confidence: ConfidenceLevel | None, reason: DecisionReason, latency_ms: int, error: str | None)` ; classe `AiTaskClassifier` construisant le prompt (métadonnées JSON de la piste courante uniquement dans `<metadata>...</metadata>`), appelant `hass.services.async_call("ai_task", "generate_data", payload, blocking=True, return_response=True)` avec `STRUCTURE_SCHEMA` en dicts sérialisés sous `asyncio.timeout(LLM_TIMEOUT_S)`, validant `response["data"]` contre `SemanticProfileId` et `ConfidenceLevel`, gérant la déduplication négative en mémoire (`NEGATIVE_CACHE_MAX_ENTRIES = 200`, vidée sur `invalidate`) et `cooldown_until` exponentiel (`60..900 s` après `3` erreurs consécutives sur `(TimeoutError, HomeAssistantError, ServiceNotFound, vol.Invalid, KeyError, TypeError, ValueError)`).

#### 12. `custom_components/auto_equalizer/adapter_jbl.py` (Create)
*   **Type / Scope :** Adaptateur dynamique pour `SH1FT-W/jbl-bar`.
*   **Proposed Changes :** Dataclass `JblCapabilities` ; découverte via `entity_registry.async_entries_for_device(..., include_disabled_entities=False)` en excluant `EXCLUDED_ENTITY_KEYS` (testé sur suffixe `unique_id`, `translation_key` et `object_id`) ; lecture tolérante à `None`/`unknown`/`unavailable` ; calcul du diff (`smart_mode` + bandes dans l'ordre croissant `EQ_BANDS` avec `|cible - actuel| >= 0.5 dB`) ; exécution sérialisée protégée par `asyncio.Lock` avec `blocking=True` et `asyncio.sleep(WRITE_SPACING_S)` uniquement entre deux appels consécutifs, arrêt immédiat sur première erreur en cours de séquence d'écriture et retour du nombre d'écritures effectuées pour armer `settle_until` dans `finally`.

#### 13. `tests/test_classifier.py` et `tests/test_adapter_jbl.py` (Create)
*   **Type / Scope :** Tests unitaires mockés du classifieur et de l'adaptateur.
*   **Proposed Changes :** `test_classifier.py` couvre `high`/`medium`/`ambiguous`/`unknown`, enveloppe `response["data"]`, valeur hors enum, timeout, erreur service, `cooldown_until`, déduplication négative en mémoire et troncature à `MAX_METADATA_LEN` (200 caractères) + échappement JSON ; `test_adapter_jbl.py` couvre découverte par `device_id` malgré renommages, exclusion de `EXCLUDED_ENTITY_KEYS`, états `unknown`/`unavailable`, `blocking=True`, ordre `smart_mode` → bandes croissantes sans pause finale, verrou `asyncio.Lock`, et arrêt sur erreur en cours de séquence d'écriture.

*   **Checkpoint Étape 2 :** `ruff check . && ruff format --check . && mypy custom_components/auto_equalizer && pytest tests/test_classifier.py tests/test_adapter_jbl.py`

---

### Étape 3 — Coordinateur et machine à états (4 modes)

#### 14. `custom_components/auto_equalizer/coordinator.py` (Create)
*   **Type / Scope :** Orchestrateur FSM 4 modes et cycle de vie asynchrone.
*   **Proposed Changes :** Classe `AutoEqualizerCoordinator` gérant les 4 modes durables (`IDLE`, `MUSIC_ACTIVE`, `MOVIE_PASSIVE`, `MANUAL_OVERRIDE`), initialisation des `last_snapshots` au démarrage sans écriture, filtrage anti-jitter avant toute annulation de tâche, `asyncio.Task` décisionnelle unique annulable (`generation_id`), debounce linéaire (`2 s` coalesce → cache → complément `CONF_DEBOUNCE_MISS_S - 2 s`), grâce de pause `10 s` sur source vidéo partagée, verrou d'écriture + `finally:` `settle_until = now + 22 s`, `TimerHandle` séparé pour `SESSION_IDLE_TIMEOUT_S = 300 s`, réconciliation post-réveil à `t + 5 s`, restauration du profil `cinema` (derrière `CONF_RESTORE_CINEMA`, depuis `MUSIC_ACTIVE` et `MANUAL_OVERRIDE`, 1 retry à `1.5 s`), sémantique `dry_run = on` (override désactivé) et `unconverged` (override désactivé), notification via `async_dispatcher_send(hass, f"{SIGNAL_STATE_UPDATED}_{entry.entry_id}")`, et méthodes `async_reset_override()`, `async_invalidate_current_cache()`, `async_shutdown()`.

#### 15. `tests/test_coordinator_fsm.py` (Create)
*   **Type / Scope :** Tests d'intégration de la machine à états et des CUJs.
*   **Proposed Changes :** Scénarios CUJ 1 à CUJ 6, plus les **8 cas limites** : passivité au démarrage HA, réveil de veille (`power` + `smart_mode` dans le même tick sans faux `MANUAL_OVERRIDE`), convergence d'écho vs retouche manuelle après `22 s`, transition `MANUAL_OVERRIDE` → film (restauration `cinema`) et `CONF_RESTORE_CINEMA = False` → `MOVIE_PASSIVE`, pause courte sur source vidéo partagée (grâce `10 s`) et absence de zone morte, bascule `switch.auto_equalizer_enabled = off` pendant une tâche en vol, `dry_run = on` (second passage = `dry_run_would_apply` + `last_source = "cache"`, zéro faux override), et récupération après écriture partielle (`unconverged`).

*   **Checkpoint Étape 3 :** `ruff check . && ruff format --check . && mypy custom_components/auto_equalizer && pytest tests/test_coordinator_fsm.py`

---

### Étape 4 — Intégration Home Assistant, UI et packaging HACS

#### 16. `custom_components/auto_equalizer/__init__.py` (Modify)
*   **Type / Scope :** Point d'entrée Home Assistant complet.
*   **Proposed Changes :** `PLATFORMS = [Platform.SWITCH, Platform.SENSOR, Platform.BUTTON]`. Séquence `async_setup_entry` : (1) `await cache.async_load()`, (2) `discover_jbl_capabilities(...)` levant `ConfigEntryNotReady` si les entités requises manquent, (3) création du coordinateur dans `entry.runtime_data`, (4) `await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)` **avant** les abonnements (pour que `RestoreEntity` restaure `enabled` et `dry_run`), (5) abonnements `async_track_state_change_event` et `EVENT_HOMEASSISTANT_STOP` enregistrés via `entry.async_on_unload(...)` (sans `entry.add_update_listener`, incompatible avec `OptionsFlowWithReload`). `async_unload_entry` appelle `async_unload_platforms`, `coordinator.async_shutdown()` et `cache.async_flush()`.

#### 17. `custom_components/auto_equalizer/config_flow.py` (Create)
*   **Type / Scope :** Config Flow (2 étapes) et `OptionsFlowWithReload`.
*   **Proposed Changes :** Étapes `user` (`DeviceSelectorConfig(filter=DeviceFilterSelectorConfig(integration="jbl_bar"))`, validation `missing_eq_bands`, `async_set_unique_id` + `_abort_if_unique_id_configured`) et `sources` (`EntitySelectorConfig(domain="media_player", multiple=True)` pré-rempli si présent + validation `no_media_player_selected`, `EntitySelectorConfig(domain="ai_task")`, `CONF_HARDWARE_PROFILE` pré-rempli via `_suggest_hardware_profile()`, titre `"AutoEqualizer ({device_name})"`). `OptionsFlowWithReload` exposant `CONF_SOURCE_MEDIA_PLAYERS`, `CONF_AI_TASK_ENTITY_ID`, `CONF_DEBOUNCE_MISS_S` (`NumberSelector` + `vol.Coerce(int)`), `CONF_RESTORE_CINEMA`, `CONF_VIDEO_SOURCES` (`SelectSelector(..., multiple=True, custom_value=True)`), `CONF_ALLOW_MUSIC_ON_VIDEO_SOURCES` et `CONF_HARDWARE_PROFILE`.

#### 18. `custom_components/auto_equalizer/switch.py` (Create)
*   **Type / Scope :** Plateforme `switch`.
*   **Proposed Changes :** `AutoEqualizerEnabledSwitch` (`translation_key = "enabled"`, défaut `True`) et `AutoEqualizerDryRunSwitch` (`translation_key = "dry_run"`, `EntityCategory.CONFIG`, défaut `True`), tous deux `RestoreEntity`, `has_entity_name = True`, `should_poll = False`, `unique_id = f"{entry.entry_id}_{key}"`, `DeviceInfo(entry_type=DeviceEntryType.SERVICE)`.

#### 19. `custom_components/auto_equalizer/sensor.py` (Create)
*   **Type / Scope :** Plateforme `sensor`.
*   **Proposed Changes :** `AutoEqualizerActiveProfileSensor` (`translation_key = "active_profile"`, `SensorDeviceClass.ENUM`, `_attr_options = [e.value for e in ActiveProfile]`, valeur initiale `"none"`) et `AutoEqualizerModeSensor` (`translation_key = "mode"`, `SensorDeviceClass.ENUM`, `_attr_options = [e.value for e in DurableMode]`, `_unrecorded_attributes = frozenset({"last_decision_reason", "last_source", "last_latency_ms", "cache_hits", "last_error"})`), abonnés au dispatcher.

#### 20. `custom_components/auto_equalizer/button.py` (Create)
*   **Type / Scope :** Plateforme `button`.
*   **Proposed Changes :** `AutoEqualizerResetOverrideButton` (`translation_key = "reset_override"`) et `AutoEqualizerInvalidateCacheButton` (`translation_key = "invalidate_cache"`), tous deux `EntityCategory.CONFIG`, `has_entity_name = True`, `should_poll = False`.

#### 21. `custom_components/auto_equalizer/strings.json`, `custom_components/auto_equalizer/translations/fr.json`, `custom_components/auto_equalizer/translations/en.json` (Create)
*   **Type / Scope :** Traductions UI Home Assistant.
*   **Proposed Changes :** Libellés FR/EN pour `config.step.user`, `config.step.sources`, `config.error.{missing_eq_bands,no_media_player_selected}`, `config.abort.already_configured`, `options.step.init`, `selector.hardware_profile.options.{subwoofer,flagship,compact}` et les 6 clés d'entités (`enabled`, `dry_run`, `active_profile`, `mode`, `reset_override`, `invalidate_cache`) ainsi que les états traduits des capteurs `ENUM`.

#### 22. `hacs.json` et `README.md` (Create)
*   **Type / Scope :** Métadonnées HACS et documentation utilisateur.
*   **Proposed Changes :** `hacs.json` exact (`{"name": "AutoEqualizer", "homeassistant": "2025.8.0", "content_in_root": false}`) ; `README.md` documentant les prérequis (`SH1FT-W/jbl-bar`, `Home Assistant >= 2025.8.0`, intégration `ai_task`), installation HACS, configuration, démarrage en `dry_run`, et dépannage.

#### 23. `tests/test_config_flow.py` et `tests/test_entities.py` (Create)
*   **Type / Scope :** Tests Config Flow, Options Flow, entités HA et cycle de vie.
*   **Proposed Changes :** `test_config_flow.py` couvre validation JBL (succès, `missing_eq_bands`, `smart_mode` optionnel, auto-suggestion `hardware_profile` pour Bar 300/1300/1300 MK2/1300X, `config.abort.already_configured`), pré-remplissage `media_player` (présent ou absent), `no_media_player_selected` et `OptionsFlowWithReload` (incluant changement de `media_player` / `ai_task` / `hardware_profile` et coercion `int`) ; `test_entities.py` couvre `ConfigEntryNotReady`, ordre plateformes-avant-listeners, `async_unload_entry`, restauration `AutoEqualizerEnabledSwitch`/`AutoEqualizerDryRunSwitch`, `_unrecorded_attributes` des capteurs et boutons en états actifs/inactifs.

*   **Checkpoint Étape 4 :** `ruff check . && ruff format --check . && mypy custom_components/auto_equalizer && pytest tests/test_config_flow.py tests/test_entities.py`

### Verification Plan

*   **Analyse statique et formatage :** `ruff check . && ruff format --check . && mypy custom_components/auto_equalizer`
*   **Tests unitaires et d'intégration (sans matériel JBL) :** `pytest --cov=custom_components/auto_equalizer --cov-report=term-missing --cov-fail-under=80`
*   **Seuil de couverture :** bloquant à `≥ 80 %` sur `custom_components/auto_equalizer`.
*   **Validation manuelle sur la JBL Bar 1000 MK1 (Rollout) :**
    1. Installer l'intégration via HACS ; laisser `switch.auto_equalizer_dry_run = on` (valeur par défaut).
    2. Lancer au moins 3 styles musicaux distincts (classique, vocal/jazz, rock/électro), relancer un titre déjà classifié, puis basculer vers un film TV/HDMI ; vérifier dans `sensor.auto_equalizer_mode` et les journaux : découverte des 7 bandes, `dry_run_would_apply` avec le profil attendu (`last_source = "cache"` au second passage), zéro faux positif `manual_override_active` et détection `movie_guard_active`.
    3. Passer `switch.auto_equalizer_dry_run = off` à volume d'écoute habituel : rejouer un titre en cache (vérifier `cache_hit_noop` une fois la barre alignée), tester une transition `classique → cinéma` puis une retouche manuelle télécommande ; si une saturation ou coupure audio survient, réactiver immédiatement `switch.auto_equalizer_dry_run = on` et ajuster les courbes de `profiles.py` ou `WRITE_SPACING_S`.

--------------------------------------------------------------------------------

*Drafted with EGM*
