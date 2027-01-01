"""Long-form bilingual pillar guide pages (EN/FR) for AutoEqualizer SEO."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class GuideSection:
    """Section heading, paragraphs, optional list items, and optional code block."""

    heading: str
    paragraphs: tuple[str, ...]
    bullets: tuple[str, ...] = ()
    code_block: str | None = None
    code_lang: str = "yaml"


@dataclass(frozen=True, slots=True)
class GuidePage:
    """Complete guide metadata and body content."""

    guide_id: str
    en_path: str
    fr_path: str
    schema_type: str  # "TechArticle" | "HowTo"
    en_nav_label: str
    fr_nav_label: str
    en_title: str
    fr_title: str
    en_description: str
    fr_description: str
    en_h1: str
    fr_h1: str
    en_lead: str
    fr_lead: str
    en_sections: tuple[GuideSection, ...]
    fr_sections: tuple[GuideSection, ...]
    en_faqs: tuple[tuple[str, str], ...] = ()
    fr_faqs: tuple[tuple[str, str], ...] = ()


GUIDES: tuple[GuidePage, ...] = (
    GuidePage(
        guide_id="ai-task-ollama",
        en_path="/en/home-assistant-ai-task-ollama-eq/",
        fr_path="/fr/home-assistant-ai-task-ollama-eq/",
        schema_type="TechArticle",
        en_nav_label="ai_task & Ollama EQ Guide",
        fr_nav_label="Guide ai_task & Ollama",
        en_title="Home Assistant ai_task.generate_data Example: Ollama Auto EQ",
        fr_title="Exemple ai_task.generate_data Home Assistant : EQ Ollama local",
        en_description=(
            "See how AutoEqualizer uses Home Assistant's native ai_task.generate_data with "
            "local Ollama, OpenAI, or Gemini for deterministic, cached 7-band EQ selection."
        ),
        fr_description=(
            "Découvrez comment AutoEqualizer exploite ai_task.generate_data avec Ollama local, "
            "OpenAI ou Gemini pour un égaliseur 7 bandes déterministe et mis en cache."
        ),
        en_h1="Home Assistant ai_task.generate_data in Practice: Deterministic Local EQ with Ollama",
        fr_h1="ai_task.generate_data en pratique : égaliseur IA local déterministe avec Ollama",
        en_lead=(
            "Most LLM smart-home integrations hardcode vendor SDKs and ask models to hallucinate "
            "numeric values. AutoEqualizer takes a safer engineering path: it delegates inference to "
            "Home Assistant's native ai_task.generate_data action, constrains the output to a closed "
            "catalog of 11 semantic profiles, and caches classifications persistently in .storage."
        ),
        fr_lead=(
            "Au lieu de demander à un LLM d'inventer des décibels bruts, AutoEqualizer s'appuie sur "
            "l'action native ai_task.generate_data de Home Assistant, restreint la réponse à un "
            "catalogue fermé de 11 profils sémantiques et met en cache les résultats dans .storage."
        ),
        en_sections=(
            GuideSection(
                heading="1. Why Provider-Agnostic ai_task Beats Direct SDKs",
                paragraphs=(
                    "AutoEqualizer stores zero API keys and has zero third-party Python dependencies. "
                    "You configure your preferred AI provider once in Home Assistant (local Ollama, "
                    "OpenAI, Google Generative AI, Anthropic, or OpenRouter), create an AI Task "
                    "sub-entry (ai_task.<name>), and pick it during setup.",
                ),
                bullets=(
                    "100% local & private option via Ollama (zero subscription cost).",
                    "Instant switching between models without reconfiguring AutoEqualizer.",
                    "Automatic circuit breaker: if ai_task times out, cached albums still apply normally.",
                ),
            ),
            GuideSection(
                heading="2. Closed Taxonomy: Why the LLM Never Outputs dB Numbers",
                paragraphs=(
                    "Asking an LLM for '125Hz: -3.5, 250Hz: -1.5' leads to inconsistent gains, "
                    "clipping, or invalid steps. Instead, AutoEqualizer requests one of 11 active "
                    "semantic labels (classical_orchestral, jazz_acoustic, pop_vocal, rock_metal, "
                    "hip_hop_urban, electronic_bass, vocal_spoken, ambient_chill, cinematic_epic, "
                    "reggae_dub, latin_groove) plus neutral/unknown.",
                    "Each label maps locally to an immutable, hardware-calibrated 7-band curve "
                    "capped at +3.0 dB by default (and editable from -12.0 to +12.0 dB in Options).",
                ),
            ),
            GuideSection(
                heading="3. Persistent Caching & Scope Awareness",
                paragraphs=(
                    "Classifications are stored in Home Assistant's .storage keyed by normalized "
                    "metadata (stripping edition suffixes like '(Remastered)' or '(Deluxe)'). "
                    "Album-level caching means track 2 through track 14 of the same album incur "
                    "zero LLM calls and near-instant EQ switching.",
                    "For live radio and podcasts, AutoEqualizer uses media_content_type, "
                    "media_series_title, media_channel, and app_name to pick vocal_spoken when appropriate.",
                ),
            ),
            GuideSection(
                heading="4. Inspecting Decisions Safely in Dry-Run Mode",
                paragraphs=(
                    "On fresh installs, switch.autoequalizer_dry_run defaults to ON. Enable INFO "
                    "logging to watch every classification and band-by-band diff before writing "
                    "to your JBL Bar:",
                ),
                code_block="action: logger.set_level\ndata:\n  custom_components.auto_equalizer: info",
                code_lang="yaml",
            ),
        ),
        fr_sections=(
            GuideSection(
                heading="1. Pourquoi ai_task surpasse les SDK propriétaires",
                paragraphs=(
                    "AutoEqualizer ne stocke aucune clé API et n'ajoute aucune dépendance Python "
                    "externe. Configurez votre fournisseur IA dans Home Assistant (Ollama local, "
                    "OpenAI, Google Gemini, Anthropic, OpenRouter), créez une entité ai_task.<nom> "
                    "et sélectionnez-la dans l'assistant.",
                ),
                bullets=(
                    "Option 100 % locale et gratuite avec Ollama (zéro abonnement).",
                    "Changement de modèle instantané sans toucher à AutoEqualizer.",
                    "Disjoncteur intégré : en cas de timeout, les albums en cache continuent de fonctionner.",
                ),
            ),
            GuideSection(
                heading="2. Taxonomie fermée : zéro hallucination de dB",
                paragraphs=(
                    "Demander des valeurs dB brutes à un LLM produit des résultats instables ou de "
                    "la saturation. AutoEqualizer impose un choix dans une liste fermée de 11 profils "
                    "sémantiques, associés localement à des courbes 7 bandes calibrées par classe "
                    "matérielle (plafonnées à +3,0 dB par défaut).",
                ),
            ),
            GuideSection(
                heading="3. Cache persistant et portée Album / Série / Titre",
                paragraphs=(
                    "Les résultats sont stockés dans .storage après normalisation (suppression des "
                    "mentions '(Remastered)', '(Deluxe)', etc.). Un album classé au titre 1 ne "
                    "redemande jamais d'inférence IA pour les pistes suivantes.",
                ),
            ),
            GuideSection(
                heading="4. Tester sans risque grâce au mode Dry-Run",
                paragraphs=(
                    "Par défaut, switch.autoequalizer_dry_run est activé. Activez le niveau INFO "
                    "dans Home Assistant pour observer chaque décision et chaque différentiel EQ :",
                ),
                code_block="action: logger.set_level\ndata:\n  custom_components.auto_equalizer: info",
                code_lang="yaml",
            ),
        ),
        en_faqs=(
            (
                "Which Ollama models work well with AutoEqualizer?",
                "Any lightweight instruct model capable of returning a strict label (e.g., 3B–8B "
                "instruct models) works well because the task is pure genre classification.",
            ),
            (
                "How many LLM requests happen during a normal album listening session?",
                "Typically just one request for the entire album—every subsequent track hits "
                "the persistent .storage cache.",
            ),
        ),
        fr_faqs=(
            (
                "Quels modèles Ollama conviennent à AutoEqualizer ?",
                "Tout modèle instruct léger (3B à 8B) suffit largement, car la tâche consiste "
                "uniquement à choisir une étiquette parmi 11 profils fermés.",
            ),
            (
                "Combien d'appels IA sont envoyés par album ?",
                "En général un seul appel pour l'album entier ; les pistes suivantes lisent "
                "instantanément le cache .storage.",
            ),
        ),
    ),
    GuidePage(
        guide_id="smart-mode",
        en_path="/en/jbl-bar-smart-mode-music-vs-movie/",
        fr_path="/fr/jbl-bar-smart-mode-musique-cinema/",
        schema_type="TechArticle",
        en_nav_label="JBL Smart Mode Guide",
        fr_nav_label="Guide Smart Mode",
        en_title="JBL Bar Smart Mode: Music vs Movie Auto-Switching Guide",
        fr_title="JBL Bar Smart Mode : bascule auto Musique vs Cinéma",
        en_description=(
            "Why JBL Bar Smart Mode hurts stereo music and how AutoEqualizer automatically "
            "switches to 7-band EQ for music and restores flat Cinema mode for TV/movies."
        ),
        fr_description=(
            "Pourquoi le Smart Mode JBL altère la musique stéréo et comment AutoEqualizer "
            "bascule automatiquement entre EQ 7 bandes musique et mode Cinéma plat."
        ),
        en_h1="JBL Bar Smart Mode Explained: Why Turn It Off for Music (and Automate It)",
        fr_h1="JBL Bar Smart Mode : pourquoi le couper en musique (et l'automatiser)",
        en_lead=(
            "Every JBL Bar owner eventually notices the same frustration: Smart Mode sounds wide "
            "and exciting on Dolby Atmos movies, yet makes stereo music feel hollow, over-processed, "
            "or boomy. Holding Mute + Volume Up on the remote every evening gets old fast."
        ),
        fr_lead=(
            "Tous les propriétaires de JBL Bar font le même constat : le Smart Mode impressionne sur "
            "les films Dolby Atmos, mais rend la musique stéréo trop traitée ou envahissante. "
            "AutoEqualizer automatise la bascule proprement en local."
        ),
        en_sections=(
            GuideSection(
                heading="What JBL Smart Mode Actually Does",
                paragraphs=(
                    "Smart Mode applies aggressive DSP upmixing, dynamic loudness shaping, and "
                    "virtual surround widening. That enhances explosions and ambience in 5.1/Atmos "
                    "cinema tracks, but disrupts the natural stereo image and vocal tone of music.",
                ),
            ),
            GuideSection(
                heading="Why Write Order Matters When Restoring Cinema",
                paragraphs=(
                    "If you re-enable Smart Mode while residual music EQ boosts are still set on "
                    "the 7-band equalizer, movies inherit colored sound. AutoEqualizer deliberately "
                    "zeros all 7 EQ bands to 0.0 dB FIRST, then switches Smart Mode back ON.",
                    "It also runs wake/standby reconciliation so returning from idle straight into "
                    "TV/HDMI playback reliably clears leftover musical curves.",
                ),
            ),
            GuideSection(
                heading="Resolving Source vs. Smart Mode Conflicts",
                paragraphs=(
                    "When music starts on a configured media_player, AutoEqualizer checks whether "
                    "your soundbar exposes select.*_sound_mode. If present, it selects 'music' "
                    "(preserving exact option casing) before applying only the changed EQ bands.",
                ),
            ),
        ),
        fr_sections=(
            GuideSection(
                heading="Ce que fait réellement le Smart Mode JBL",
                paragraphs=(
                    "Le Smart Mode applique un upmix surround agressif et un traitement dynamique "
                    "conçus pour les films et séries. Sur de la musique stéréo, ce DSP dénature "
                    "souvent les timbres vocaux et la scène sonore.",
                ),
            ),
            GuideSection(
                heading="Pourquoi l'ordre d'écriture compte au retour Cinéma",
                paragraphs=(
                    "Réactiver le Smart Mode en laissant d'anciennes corrections EQ musicales "
                    "colore les films. AutoEqualizer remet donc systématiquement les 7 bandes à "
                    "0,0 dB AVANT de réactiver smart_mode = on, y compris au réveil de la barre.",
                ),
            ),
            GuideSection(
                heading="Transition propre via select.*_sound_mode",
                paragraphs=(
                    "Au démarrage d'une lecture musicale, AutoEqualizer bascule select.*_sound_mode "
                    "sur « music » (en respectant la casse exacte exposée par la barre) puis écrit "
                    "uniquement les bandes EQ qui diffèrent.",
                ),
            ),
        ),
        en_faqs=(
            (
                "How do I turn Smart Mode off manually on a JBL Bar?",
                "Hold the Mute button on the JBL remote for about 3 seconds, then press Volume Up. "
                "With AutoEqualizer, this happens automatically whenever music starts.",
            ),
            (
                "Does AutoEqualizer restore Cinema mode even if I pause music and turn on the TV?",
                "Yes. Both active music stops and wake-from-idle HDMI/TV transitions trigger the "
                "flat 0.0 dB + Smart Mode restoration.",
            ),
        ),
        fr_faqs=(
            (
                "Comment désactiver manuellement le Smart Mode sur une JBL Bar ?",
                "Maintenez le bouton Mute 3 secondes puis appuyez sur Volume+. Avec AutoEqualizer, "
                "cette bascule devient 100 % automatique.",
            ),
            (
                "Le mode Cinéma revient-il même après une mise en veille ?",
                "Oui, la réconciliation post-réveil remet l'EQ à 0,0 dB puis réactive le Smart Mode.",
            ),
        ),
    ),
    GuidePage(
        guide_id="streaming-setup",
        en_path="/en/spotify-airplay-chromecast-jbl-bar/",
        fr_path="/fr/spotify-airplay-chromecast-jbl-bar/",
        schema_type="HowTo",
        en_nav_label="Spotify, AirPlay & Chromecast",
        fr_nav_label="Spotify, AirPlay & Cast",
        en_title="JBL Bar Spotify, AirPlay & Chromecast EQ in Home Assistant",
        fr_title="JBL Bar Spotify, AirPlay & Chromecast EQ Home Assistant",
        en_description=(
            "Fix movie_passive stuck states on JBL Bar during Spotify Connect, AirPlay, or "
            "Chromecast playback by enabling sensor.*_play_medium in SH1FT-W/jbl-bar."
        ),
        fr_description=(
            "Corrigez l'état movie_passive bloqué sur JBL Bar pendant Spotify Connect, AirPlay "
            "ou Chromecast en activant sensor.*_play_medium dans SH1FT-W/jbl-bar."
        ),
        en_h1="Setup Spotify Connect, AirPlay & Chromecast Auto EQ on JBL Bar",
        fr_h1="Configurer Spotify Connect, AirPlay & Chromecast avec AutoEqualizer",
        en_lead=(
            "On many JBL Bar firmwares, sensor.*_source stays stuck on 'tv' or 'hdmi' even when "
            "you stream music via AirPlay, Chromecast, or Spotify Connect. Here is the 2-minute "
            "setup that guarantees accurate music vs. movie detection."
        ),
        fr_lead=(
            "Sur de nombreux firmwares JBL Bar, sensor.*_source reste affiché sur « tv » ou « hdmi » "
            "même pendant une lecture AirPlay, Chromecast ou Spotify Connect. Voici comment garantir "
            "une détection fiable en 2 minutes."
        ),
        en_sections=(
            GuideSection(
                heading="Step 1 — Enable sensor.*_play_medium in SH1FT-W/jbl-bar",
                paragraphs=(
                    "SH1FT-W/jbl-bar provides a diagnostic sensor named Play Medium that is disabled "
                    "by default. When enabled, AutoEqualizer automatically prefers it over source "
                    "to distinguish network audio streams from HDMI/TV inputs.",
                ),
                bullets=(
                    "Open Settings → Devices & services → JBL Bar.",
                    "Expand Disabled entities and open Play Medium (sensor.*_play_medium).",
                    "Enable the entity, wait ~30 seconds, then reload AutoEqualizer.",
                ),
            ),
            GuideSection(
                heading="Step 2 — Music Played Through a TV or HDMI Box",
                paragraphs=(
                    "If you play Spotify, Tidal, YouTube Music, or Plex music on an Apple TV, Nvidia "
                    "Shield, or Chromecast plugged into HDMI, add that media_player inside "
                    "AutoEqualizer → Configure → Players allowed to play music on video sources.",
                ),
            ),
            GuideSection(
                heading="Step 3 — Source Priority Order",
                paragraphs=(
                    "During setup, select your media_player entities in priority order (for example: "
                    "Music Assistant → Spotify Connect → AirPlay/Cast → Apple TV). AutoEqualizer "
                    "evaluates the highest-priority actively playing source cleanly.",
                ),
            ),
        ),
        fr_sections=(
            GuideSection(
                heading="Étape 1 — Activer sensor.*_play_medium dans SH1FT-W/jbl-bar",
                paragraphs=(
                    "SH1FT-W/jbl-bar expose un capteur de diagnostic Play Medium désactivé par "
                    "défaut. Dès qu'il est activé, AutoEqualizer le privilégie par rapport à source "
                    "pour distinguer AirPlay/Cast/Spotify des entrées TV/HDMI.",
                ),
                bullets=(
                    "Ouvrez Paramètres → Appareils et services → JBL Bar.",
                    "Dépliez les entités désactivées et ouvrez Play Medium (sensor.*_play_medium).",
                    "Activez-la, patientez 30 s, puis rechargez AutoEqualizer.",
                ),
            ),
            GuideSection(
                heading="Étape 2 — Musique lue depuis une box TV / HDMI",
                paragraphs=(
                    "Si vous écoutez Spotify, Tidal ou Plex via une Apple TV, Nvidia Shield ou "
                    "Chromecast branché en HDMI, ajoutez ce lecteur dans AutoEqualizer → Configurer "
                    "→ Lecteurs autorisés à jouer de la musique sur des sources vidéo.",
                ),
            ),
            GuideSection(
                heading="Étape 3 — Ordre de priorité des sources",
                paragraphs=(
                    "Listez vos media_player par ordre de priorité (ex. Music Assistant → Spotify "
                    "Connect → AirPlay/Cast → Apple TV). AutoEqualizer arbitre automatiquement la "
                    "source active prioritaire.",
                ),
            ),
        ),
        en_faqs=(
            (
                "Why is sensor.autoequalizer_mode stuck on movie_passive during Spotify?",
                "Because sensor.*_source still reports TV/HDMI. Enable sensor.*_play_medium on the "
                "JBL Bar device and reload AutoEqualizer.",
            ),
        ),
        fr_faqs=(
            (
                "Pourquoi sensor.autoequalizer_mode reste-t-il en movie_passive sous Spotify ?",
                "Parce que sensor.*_source affiche encore TV/HDMI. Activez sensor.*_play_medium "
                "sur l'appareil JBL Bar et rechargez AutoEqualizer.",
            ),
        ),
    ),
)
