"""Bilingual (EN/FR) UI strings, navigation, profile metadata, and homepage copy."""

from __future__ import annotations

from typing import Any

REPO_URL = "https://github.com/smilebob/AutoEqualizer"
JBL_BAR_REPO_URL = "https://github.com/SH1FT-W/jbl-bar"
HACS_REDIRECT_URL = (
    "https://my.home-assistant.io/redirect/hacs_repository/"
    "?owner=smilebob&repository=AutoEqualizer&category=integration"
)
HACS_BADGE_URL = "https://my.home-assistant.io/badges/hacs_repository.svg"
DEFAULT_BASE_URL = "https://smilebob.github.io/AutoEqualizer"

MODEL_SLUGS: tuple[str, ...] = ("300", "500", "700", "800", "1000", "1300", "1300x")

PROFILE_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "classical_orchestral": "Classical & Orchestral",
        "jazz_acoustic": "Jazz & Acoustic",
        "pop_vocal": "Pop & Vocal",
        "rock_metal": "Rock & Metal",
        "hip_hop_urban": "Hip-Hop & Urban",
        "electronic_bass": "Electronic & Bass",
        "vocal_spoken": "Vocal / Podcast / Radio",
        "ambient_chill": "Ambient & Chill",
        "cinematic_epic": "Cinematic & Epic OST",
        "reggae_dub": "Reggae & Dub",
        "latin_groove": "Latin & Groove",
        "night_music": "Night Music (manual)",
        "neutral": "Neutral (flat)",
        "cinema": "Cinema (Smart Mode, fixed)",
    },
    "fr": {
        "classical_orchestral": "Classique & Orchestral",
        "jazz_acoustic": "Jazz & Acoustique",
        "pop_vocal": "Pop & Voix",
        "rock_metal": "Rock & Metal",
        "hip_hop_urban": "Hip-Hop & Urbain",
        "electronic_bass": "Électronique & Basses",
        "vocal_spoken": "Voix / Podcast / Radio",
        "ambient_chill": "Ambient & Chill",
        "cinematic_epic": "Épique & BO de film",
        "reggae_dub": "Reggae & Dub",
        "latin_groove": "Latino & Groove",
        "night_music": "Musique de nuit (manuel)",
        "neutral": "Neutre (plat)",
        "cinema": "Cinéma (Smart Mode, fixe)",
    },
}

PROFILE_DESCRIPTIONS: dict[str, dict[str, str]] = {
    "en": {
        "classical_orchestral": "Cuts low-end boominess, lifts string air and hall detail.",
        "jazz_acoustic": "Warm midrange for double bass, brass, and acoustic guitars.",
        "pop_vocal": "Balanced presence for modern vocals without harsh sibilance.",
        "rock_metal": "Tighter upper-bass punch with controlled 4 kHz guitar bite.",
        "hip_hop_urban": "Deep sub weight while keeping snare and rap vocals crisp.",
        "electronic_bass": "Sub-bass extension and airy highs with scooped lower-mids.",
        "vocal_spoken": "Removes rumble for crystal-clear podcasts, news, and talk radio.",
        "ambient_chill": "Softened high frequencies for relaxed background listening.",
        "cinematic_epic": "Wide dynamic feel for orchestral soundtracks and game OSTs.",
        "reggae_dub": "Full basslines and warm low-mids without fatiguing treble.",
        "latin_groove": "Percussive clarity and forward midrange for brass and rhythms.",
        "night_music": "Manual-only profile trimming bass rumble for late-night sessions.",
        "neutral": "Flat 0.0 dB across all 7 bands with Smart Mode disabled.",
        "cinema": "Fixed TV/movie preset: 0.0 dB flat first, then Smart Mode ON.",
    },
    "fr": {
        "classical_orchestral": "Atténue le grave excessif, libère l'air des cordes et la scène.",
        "jazz_acoustic": "Médiums chaleureux pour contrebasse, cuivres et guitares acoustiques.",
        "pop_vocal": "Présence équilibrée pour les voix modernes sans sibilance agressive.",
        "rock_metal": "Impact net dans le grave avec un 4 kHz maîtrisé pour les guitares.",
        "hip_hop_urban": "Assise sub-grave profonde tout en gardant voix et caisse claire nettes.",
        "electronic_bass": "Extension des basses fréquences et aigus aérés, bas-médiums creusés.",
        "vocal_spoken": "Coupe les grondements pour des podcasts, journaux et radios limpides.",
        "ambient_chill": "Aigus adoucis pour une écoute d'ambiance reposante et longue durée.",
        "cinematic_epic": "Ampleur dynamique pour les bandes originales et musiques épiques.",
        "reggae_dub": "Basses rondes et bas-médiums généreux sans aigus fatigants.",
        "latin_groove": "Clarté des percussions et médiums présents pour cuivres et rythmes.",
        "night_music": "Profil manuel réduisant les basses pour écouter tard sans déranger.",
        "neutral": "Réponse plate à 0,0 dB sur les 7 bandes, Smart Mode désactivé.",
        "cinema": "Préréglage fixe TV/film : 0,0 dB d'abord, puis Smart Mode activé.",
    },
}

TIER_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "subwoofer": 'Subwoofer (10" Sub: Bar 500, 700, 800, 1000 MK1/MK2 & 1300 MK1)',
        "flagship": 'Flagship (12" / Dual-8" Sub: Bar 1300 MK2 & Bar 1300X)',
        "compact": "Compact (All-in-one, no external sub: Bar 300 MK1/MK2)",
    },
    "fr": {
        "subwoofer": 'Subwoofer (Caisson 10" : Bar 500, 700, 800, 1000 MK1/MK2 & 1300 MK1)',
        "flagship": 'Flagship (Caisson 12" / Dual-8" : Bar 1300 MK2 & Bar 1300X)',
        "compact": "Compact (Tout-en-un sans caisson externe : Bar 300 MK1/MK2)",
    },
}

UI: dict[str, dict[str, Any]] = {
    "en": {
        "brand_short": "AutoEqualizer",
        "brand_tagline": "AI 7-Band EQ for JBL Bar in Home Assistant",
        "lang_name": "English",
        "other_lang": "fr",
        "other_lang_label": "Français",
        "nav": [
            ("Home", "/en/"),
            ("14 Profiles", "/en/profiles/"),
            ("ai_task & Ollama", "/en/home-assistant-ai-task-ollama-eq/"),
            ("Smart Mode Guide", "/en/jbl-bar-smart-mode-music-vs-movie/"),
            ("Spotify & AirPlay", "/en/spotify-airplay-chromecast-jbl-bar/"),
        ],
        "cta_hacs": "Install via My Home Assistant (HACS)",
        "cta_github": "View on GitHub",
        "cta_profiles": "Explore all 14 EQ profiles",
        "footer_note": (
            "AutoEqualizer is an open-source (GPL-3.0-or-later) Home Assistant custom "
            "integration for JBL One soundbars controlled locally via SH1FT-W/jbl-bar. "
            "Not affiliated with JBL or Harman."
        ),
        "footer_models_title": "JBL Bar EQ Guides",
        "footer_guides_title": "Guides & Docs",
        "eq_viz_title": "Interactive 7-Band EQ Curve Visualizer",
        "eq_viz_hint": "Select a profile below to inspect its exact 7-band gain curve (dB).",
        "eq_table_profile": "Profile",
        "eq_table_smart": "Smart Mode",
        "home_title": "AutoEqualizer for Home Assistant — AI 7-Band EQ for JBL Bar",
        "home_description": (
            "Automate JBL Bar 300/500/700/800/1000/1300/1300X 7-band EQ in Home Assistant "
            "(HACS) using ai_task (Ollama, OpenAI, Gemini) with auto Cinema restore."
        ),
        "home_h1": "AutoEqualizer for Home Assistant — AI 7-Band Equalizer for JBL Bar (HACS)",
        "home_lead": (
            "Stop tweaking Bass, Mid, and Treble manually in the JBL One app every time a "
            "playlist changes. AutoEqualizer observes your playing music, podcasts, and radio "
            "streams, classifies them via Home Assistant's native ai_task.generate_data "
            "(local Ollama or cloud LLMs), writes only the minimal 7-band EQ diff locally, "
            "and automatically restores Cinema Smart Mode when TV or movies begin."
        ),
        "home_badges": [
            "Home Assistant >= 2025.8.0",
            "HACS Custom Integration",
            "100% Local Soundbar Control",
            "GPL-3.0 Open Source",
        ],
        "compare_title": "JBL One App vs. AutoEqualizer for Home Assistant",
        "compare_rows": [
            (
                "EQ precision",
                "3-band manual (Bass / Mid / Treble)",
                "7-band automated (125 Hz – 8 kHz, 0.5 dB step)",
            ),
            (
                "Per-genre switching",
                "Manual every time",
                "Automatic via ai_task + persistent .storage cache",
            ),
            (
                "Smart Mode handling",
                "Easy to forget ON for music",
                "OFF for music, auto-restored ON for TV/movies",
            ),
            (
                "Hardware tuning",
                "One generic curve",
                '3 tiers: Compact, Subwoofer 10", Flagship 12"/Dual-8"',
            ),
            (
                "LLM privacy & keys",
                "N/A",
                "Uses HA native ai_task (local Ollama or cloud, 0 keys stored)",
            ),
            (
                "Manual overrides",
                "Overwritten by automations",
                "Yields automatically to manual adjustments",
            ),
        ],
        "compare_headers": ("Feature", "JBL One App (Stock)", "AutoEqualizer (HACS)"),
        "models_section_title": "Dedicated 7-Band EQ Guides by JBL Bar Model",
        "models_section_lead": (
            "Each JBL One soundbar has a distinct subwoofer size, enclosure, and acoustic "
            "signature. Pick your model to inspect its calibrated 7-band EQ profiles and setup tips:"
        ),
        "guides_section_title": "Deep-Dive Technical Guides",
        "entities_title": "Home Assistant Entities Exposed",
        "entities_items": [
            (
                "switch.autoequalizer_enabled",
                "Master switch — disabling leaves the soundbar untouched.",
            ),
            (
                "switch.autoequalizer_dry_run",
                "Safe simulation mode (ON by default on first install).",
            ),
            (
                "select.autoequalizer_profile",
                "Manual override selector (auto or any of 14 profiles).",
            ),
            (
                "sensor.autoequalizer_active_profile",
                "Current acoustic profile applied to the bar.",
            ),
            (
                "sensor.autoequalizer_mode",
                "FSM state: idle, music_active, movie_passive, manual_override.",
            ),
            (
                "button.autoequalizer_reset_manual_override",
                "Clears manual lock and re-evaluates immediately.",
            ),
            (
                "button.autoequalizer_invalidate_current_cache_entry",
                "Purges the active track/album cache entry.",
            ),
        ],
        "faq_title": "Frequently Asked Questions",
        "home_faqs": [
            (
                "How is AutoEqualizer different from AutoEq for headphones?",
                "AutoEq is a static headphone frequency-correction database. AutoEqualizer is a "
                "Home Assistant custom integration (HACS) that dynamically switches 7-band EQ "
                "curves on JBL Bar (JBL One series) soundbars based on the track currently playing.",
            ),
            (
                "Does AutoEqualizer require a paid cloud AI API key?",
                "No. It uses Home Assistant's native ai_task.generate_data action, so you can run "
                "100% locally and free with Ollama, or connect OpenAI, Google Gemini, Anthropic, or "
                "OpenRouter. Cached albums never trigger another LLM call.",
            ),
            (
                "Which JBL Bar models are supported?",
                "All JBL One soundbars exposed by SH1FT-W/jbl-bar: Bar 300, Bar 500, Bar 700, "
                "Bar 800, Bar 1000, Bar 1300, and Bar 1300X across MK1 and MK2 generations.",
            ),
            (
                "What happens when I adjust the EQ manually in the JBL One app?",
                "After a 22-second settle window, AutoEqualizer detects the manual change, switches "
                "to manual_override mode, and stops writing until you press reset, change sources, "
                "or stay idle for 300 seconds.",
            ),
        ],
    },
    "fr": {
        "brand_short": "AutoEqualizer",
        "brand_tagline": "Égaliseur IA 7 bandes pour JBL Bar sous Home Assistant",
        "lang_name": "Français",
        "other_lang": "en",
        "other_lang_label": "English",
        "nav": [
            ("Accueil", "/fr/"),
            ("14 Profils", "/fr/profils/"),
            ("ai_task & Ollama", "/fr/home-assistant-ai-task-ollama-eq/"),
            ("Guide Smart Mode", "/fr/jbl-bar-smart-mode-musique-cinema/"),
            ("Spotify & AirPlay", "/fr/spotify-airplay-chromecast-jbl-bar/"),
        ],
        "cta_hacs": "Installer via My Home Assistant (HACS)",
        "cta_github": "Voir sur GitHub",
        "cta_profiles": "Explorer les 14 profils EQ",
        "footer_note": (
            "AutoEqualizer est une intégration personnalisée Home Assistant open source "
            "(GPL-3.0-or-later) pour les barres de son JBL One pilotées localement via "
            "SH1FT-W/jbl-bar. Non affilié à JBL ni Harman."
        ),
        "footer_models_title": "Guides EQ JBL Bar",
        "footer_guides_title": "Guides & Docs",
        "eq_viz_title": "Visualiseur Interactif des Courbes EQ 7 Bandes",
        "eq_viz_hint": "Sélectionnez un profil ci-dessous pour afficher sa courbe exacte en dB.",
        "eq_table_profile": "Profil",
        "eq_table_smart": "Smart Mode",
        "home_title": "AutoEqualizer Home Assistant — Égaliseur IA 7 bandes JBL Bar",
        "home_description": (
            "Automatisez l'égaliseur 7 bandes des JBL Bar 300/500/700/800/1000/1300/1300X sous "
            "Home Assistant (HACS) avec ai_task (Ollama, OpenAI, Gemini) et retour Cinéma auto."
        ),
        "home_h1": "AutoEqualizer pour Home Assistant — Égaliseur IA 7 bandes pour JBL Bar (HACS)",
        "home_lead": (
            "Ne réglez plus Bass, Mid et Treble à la main dans l'app JBL One à chaque changement "
            "de playlist. AutoEqualizer observe vos flux musique, podcasts et radios, les classe "
            "via l'action native ai_task.generate_data (Ollama local ou LLM cloud), applique "
            "uniquement le différentiel EQ minimal en local, et restaure automatiquement le "
            "Smart Mode Cinéma dès qu'un film ou la TV démarre."
        ),
        "home_badges": [
            "Home Assistant >= 2025.8.0",
            "Intégration HACS",
            "Contrôle local 100 %",
            "Open Source GPL-3.0",
        ],
        "compare_title": "App JBL One vs. AutoEqualizer pour Home Assistant",
        "compare_rows": [
            (
                "Précision EQ",
                "3 bandes manuel (Grave / Médium / Aigu)",
                "7 bandes automatisé (125 Hz – 8 kHz, pas 0,5 dB)",
            ),
            (
                "Adaptation au genre",
                "Manuelle à chaque titre",
                "Automatique via ai_task + cache persistant .storage",
            ),
            (
                "Gestion Smart Mode",
                "Souvent oublié activé en musique",
                "Désactivé en musique, restauré en TV / cinéma",
            ),
            (
                "Calibrage matériel",
                "Une courbe générique",
                '3 classes : Compact, Subwoofer 10", Flagship 12"/Dual-8"',
            ),
            (
                "Confidentialité IA",
                "N/A",
                "Utilise ai_task natif (Ollama local ou cloud, 0 clé stockée)",
            ),
            (
                "Réglages manuels",
                "Écrasés par les automatisations",
                "Respecte la priorité aux ajustements manuels",
            ),
        ],
        "compare_headers": (
            "Fonctionnalité",
            "App JBL One (origine)",
            "AutoEqualizer (HACS)",
        ),
        "models_section_title": "Guides EQ 7 Bandes Dédiés par Modèle JBL Bar",
        "models_section_lead": (
            "Chaque barre JBL One possède un caisson, un volume interne et une signature acoustique "
            "propres. Choisissez votre modèle pour consulter ses courbes calibrées et astuces :"
        ),
        "guides_section_title": "Guides Techniques Approfondis",
        "entities_title": "Entités Home Assistant Exposées",
        "entities_items": [
            (
                "switch.autoequalizer_enabled",
                "Interrupteur maître — la désactivation laisse la barre intacte.",
            ),
            (
                "switch.autoequalizer_dry_run",
                "Mode simulation sûr (activé par défaut à l'installation).",
            ),
            (
                "select.autoequalizer_profile",
                "Sélecteur manuel (auto ou l'un des 14 profils).",
            ),
            (
                "sensor.autoequalizer_active_profile",
                "Profil acoustique actuellement appliqué.",
            ),
            (
                "sensor.autoequalizer_mode",
                "État FSM : idle, music_active, movie_passive, manual_override.",
            ),
            (
                "button.autoequalizer_reset_manual_override",
                "Lève le verrouillage manuel et réévalue.",
            ),
            (
                "button.autoequalizer_invalidate_current_cache_entry",
                "Purge l'entrée du titre/album en cache.",
            ),
        ],
        "faq_title": "Questions Fréquentes",
        "home_faqs": [
            (
                "Quelle différence entre AutoEqualizer et AutoEq (casques) ?",
                "AutoEq est une base statique de correction pour casques audio. AutoEqualizer est une "
                "intégration Home Assistant (HACS) qui pilote dynamiquement l'égaliseur 7 bandes des "
                "barres de son JBL Bar (série JBL One) selon la musique en cours.",
            ),
            (
                "Faut-il une clé API payante pour l'intelligence artificielle ?",
                "Non. AutoEqualizer s'appuie sur ai_task.generate_data de Home Assistant : vous pouvez "
                "fonctionner 100 % en local et gratuitement avec Ollama, ou utiliser OpenAI, Google "
                "Gemini, Anthropic ou OpenRouter. Les albums déjà en cache ne sollicitent plus le LLM.",
            ),
            (
                "Quels modèles JBL Bar sont compatibles ?",
                "Toutes les barres JBL One prises en charge par SH1FT-W/jbl-bar : Bar 300, Bar 500, "
                "Bar 700, Bar 800, Bar 1000, Bar 1300 et Bar 1300X (générations MK1 et MK2).",
            ),
            (
                "Que se passe-t-il si je modifie l'EQ à la main dans l'app JBL One ?",
                "Après la fenêtre de stabilisation de 22 s, AutoEqualizer détecte le réglage manuel, "
                "passe en mode manual_override et cesse d'écrire jusqu'au reset, changement de source "
                "ou fin de session (300 s d'inactivité).",
            ),
        ],
    },
}
