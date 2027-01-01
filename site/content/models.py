"""Programmatic SEO editorial database for JBL Bar MK1 & MK2 models (EN/FR)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ModelContent:
    """Localized content for a single JBL Bar model page."""

    slug: str
    display_name: str
    hardware_tier: str  # "compact" | "subwoofer" | "flagship"
    secondary_tier: str | None
    channels: str
    subwoofer_spec: str
    siblings: tuple[str, ...]
    en_path: str
    fr_path: str
    en_title: str
    fr_title: str
    en_description: str
    fr_description: str
    en_h1: str
    fr_h1: str
    en_intro: str
    fr_intro: str
    en_acoustic_notes: list[str]
    fr_acoustic_notes: list[str]
    en_faqs: list[tuple[str, str]]
    fr_faqs: list[tuple[str, str]]


MODELS: tuple[ModelContent, ...] = (
    ModelContent(
        slug="300",
        display_name="JBL Bar 300 (MK1 & MK2)",
        hardware_tier="compact",
        secondary_tier=None,
        channels="5.0 all-in-one",
        subwoofer_spec="Built-in bass port (no external subwoofer)",
        siblings=("500", "700", "800"),
        en_path="/en/jbl-bar-300-eq-settings/",
        fr_path="/fr/reglages-eq-jbl-bar-300/",
        en_title="JBL Bar 300 Best EQ Settings (MK1 & MK2) — AutoEqualizer",
        fr_title="Réglages EQ JBL Bar 300 (MK1 & MK2) — AutoEqualizer",
        en_description=(
            "Best 7-band EQ settings for JBL Bar 300 MK1 & MK2 (music, movies, podcasts, night). "
            "Automate them in Home Assistant with AutoEqualizer & ai_task."
        ),
        fr_description=(
            "Meilleurs réglages EQ 7 bandes pour JBL Bar 300 MK1 & MK2 (musique, films, podcasts, nuit). "
            "Automatisez-les sous Home Assistant avec AutoEqualizer."
        ),
        en_h1="JBL Bar 300 Best EQ Settings (MK1 & MK2) — 7-Band Auto EQ Guide",
        fr_h1="Meilleurs réglages EQ pour JBL Bar 300 (MK1 & MK2) — Guide 7 bandes",
        en_intro=(
            "The JBL Bar 300 MK1 and MK2 deliver surprising punch from a compact 5.0 chassis "
            "without an external subwoofer. Because its internal drivers carry both mid-bass and "
            "vocals, aggressive 125 Hz cuts make music sound thin. AutoEqualizer assigns the "
            "calibrated compact hardware tier to preserve warmth while keeping vocals articulated."
        ),
        fr_intro=(
            "La JBL Bar 300 (MK1 et MK2) offre une scène 5.0 compacte sans caisson externe. "
            "Ses haut-parleurs internes gérant à la fois le bas-médium et les voix, couper trop "
            "fort à 125 Hz appauvrit la musique. AutoEqualizer applique la classe matérielle "
            "compact pour préserver la chaleur tout en gardant des voix précises."
        ),
        en_acoustic_notes=[
            'Uses the compact profile tier: milder 125 Hz attenuation (-1.5 dB on classical vs -3.0 dB on 10" sub models) to prevent thin playback.',
            "Gentle +0.5 dB to +1.5 dB bass lift on pop, rock, hip-hop, and electronic compensates for the absence of a dedicated subwoofer.",
            "Disabling Smart Mode during stereo music keeps the MultiBeam soundstage focused instead of artificially widened.",
            "In Home Assistant config flow, AutoEqualizer pre-selects the compact profile automatically if your device name contains '300'.",
        ],
        fr_acoustic_notes=[
            'Utilise le profil compact : atténuation plus douce à 125 Hz (-1,5 dB en classique contre -3,0 dB sur les modèles à caisson 10").',
            "Un léger renfort de +0,5 à +1,5 dB en pop, rock, hip-hop et électro compense l'absence de caisson de basses externe.",
            "Désactiver le Smart Mode en stéréo évite un traitement surround artificiel sur la musique.",
            "Dans l'assistant Home Assistant, AutoEqualizer présélectionne automatiquement compact si le nom de la barre contient « 300 ».",
        ],
        en_faqs=[
            (
                "Which AutoEqualizer hardware profile should I select for JBL Bar 300?",
                "Choose 'compact'. It is specifically voiced for all-in-one JBL Bar 300 MK1 and MK2 "
                "soundbars that do not include an external wireless subwoofer.",
            ),
            (
                "What are the best EQ settings for music on JBL Bar 300?",
                "Turn Smart Mode off and use moderate 7-band offsets: slight 250 Hz dip (-0.5 to -1.5 dB) "
                "to clear upper-bass muddiness, +0.5 to +1.0 dB around 2 kHz for vocal presence, and "
                "+1.0 to +1.5 dB at 8 kHz for air.",
            ),
            (
                "Should I keep Smart Mode on for movies on the Bar 300?",
                "Yes. AutoEqualizer automatically resets all 7 EQ bands to 0.0 dB before enabling "
                "Smart Mode whenever TV or HDMI video playback starts.",
            ),
            (
                "Does AutoEqualizer work with both JBL Bar 300 MK1 and MK2?",
                "Yes, as long as the bar is integrated locally in Home Assistant via SH1FT-W/jbl-bar "
                "and exposes at least one enabled EQ band entity.",
            ),
        ],
        fr_faqs=[
            (
                "Quel profil matériel choisir pour une JBL Bar 300 ?",
                "Sélectionnez « compact ». Il est calibré pour les barres tout-en-un JBL Bar 300 MK1 "
                "et MK2 dépourvues de caisson externe.",
            ),
            (
                "Quels sont les meilleurs réglages EQ musique pour JBL Bar 300 ?",
                "Coupez le Smart Mode et appliquez de légères corrections : -0,5 à -1,5 dB à 250 Hz "
                "pour dégager le bas-médium, +0,5 à +1,0 dB à 2 kHz pour les voix et +1,0 à +1,5 dB "
                "à 8 kHz pour l'ouverture.",
            ),
            (
                "Faut-il laisser le Smart Mode activé pour les films ?",
                "Oui. AutoEqualizer remet automatiquement les 7 bandes à 0,0 dB avant d'activer "
                "le Smart Mode dès que la source TV/HDMI est détectée.",
            ),
            (
                "AutoEqualizer fonctionne-t-il sur JBL Bar 300 MK1 et MK2 ?",
                "Oui, dès lors que la barre est pilotée en local par SH1FT-W/jbl-bar sous Home Assistant.",
            ),
        ],
    ),
    ModelContent(
        slug="500",
        display_name="JBL Bar 500 (MK1 & MK2)",
        hardware_tier="subwoofer",
        secondary_tier=None,
        channels="5.1 MultiBeam",
        subwoofer_spec="10-inch wireless subwoofer",
        siblings=("300", "700", "800"),
        en_path="/en/jbl-bar-500-eq-settings/",
        fr_path="/fr/reglages-eq-jbl-bar-500/",
        en_title="JBL Bar 500 Best EQ Settings (MK1 & MK2) — AutoEqualizer",
        fr_title="Réglages EQ JBL Bar 500 (MK1 & MK2) — AutoEqualizer",
        en_description=(
            "Optimize JBL Bar 500 MK1 & MK2 7-band EQ settings for music, movies, and podcasts. "
            "Control the 10-inch sub automatically with Home Assistant."
        ),
        fr_description=(
            "Optimisez l'égaliseur 7 bandes des JBL Bar 500 MK1 & MK2 (musique, films, podcasts). "
            "Domptez le caisson 10 pouces automatiquement avec Home Assistant."
        ),
        en_h1='JBL Bar 500 Best EQ Settings (MK1 & MK2) — Tame the 10" Subwoofer',
        fr_h1="Meilleurs réglages EQ pour JBL Bar 500 (MK1 & MK2) — Guide 7 bandes",
        en_intro=(
            "With its dedicated 10-inch wireless subwoofer, the JBL Bar 500 (MK1 & MK2) easily fills "
            "medium and large living rooms. However, factory tuning that shines in action movies can "
            "make acoustic jazz, classical strings, or talk radio sound boomy. AutoEqualizer's "
            "subwoofer tier pulls back 125–250 Hz dynamically whenever subtle genres play."
        ),
        fr_intro=(
            "Grâce à son caisson sans fil de 10 pouces, la JBL Bar 500 (MK1 & MK2) remplit facilement "
            "un grand salon. En revanche, le réglage d'usine taillé pour le cinéma peut alourdir le "
            "jazz, le classique ou les podcasts. Le profil subwoofer d'AutoEqualizer module 125–250 Hz "
            "automatiquement selon le genre écouté."
        ),
        en_acoustic_notes=[
            "Calibrated for JBL's 10-inch wireless subwoofer: cuts -3.0 dB at 125 Hz for classical and -4.0 dB for spoken podcasts.",
            "Carves -1.5 dB at 250 Hz on hip-hop and electronic tracks to stop the crossover region from muddying vocals.",
            "Switches sound_mode to music automatically so MultiBeam upmixing stays off during stereo playback.",
            "Restores flat 0.0 dB + Smart Mode ON for TV, HDMI ARC/eARC, and cinema viewing.",
        ],
        fr_acoustic_notes=[
            "Calibré pour le caisson 10 pouces : -3,0 dB à 125 Hz en classique et -4,0 dB sur les podcasts et voix parlées.",
            "Creuse -1,5 dB à 250 Hz en hip-hop et électro pour garder le bas-médium propre et des voix lisibles.",
            "Bascule automatiquement en sound_mode music pour désactiver le traitement surround artificiel.",
            "Restaure 0,0 dB puis Smart Mode ON dès que la lecture TV ou HDMI eARC reprend.",
        ],
        en_faqs=[
            (
                "Why does the JBL Bar 500 sound boomy with music and podcasts?",
                "The 10-inch subwoofer emphasizes low frequencies tailored for movie explosions. "
                "Applying -3.0 to -4.0 dB at 125 Hz with Smart Mode disabled immediately tightens bass.",
            ),
            (
                "Which hardware profile matches JBL Bar 500?",
                "Select 'subwoofer' (the default tier in AutoEqualizer), calibrated for all 10-inch "
                "subwoofer JBL One soundbars including Bar 500, 700, 800, 1000, and 1300 MK1.",
            ),
            (
                "Can I customize individual bands beyond +3.0 dB?",
                "Yes. In Settings → Devices & services → AutoEqualizer → Configure → Customize EQ curves, "
                "any editable profile can be tuned from -12.0 dB to +12.0 dB in 0.5 dB steps.",
            ),
            (
                "Is Smart Mode disabled automatically when Spotify or AirPlay starts?",
                "Yes, especially when you enable sensor.*_play_medium in SH1FT-W/jbl-bar so network "
                "streams are separated reliably from TV/HDMI inputs.",
            ),
        ],
        fr_faqs=[
            (
                "Pourquoi la JBL Bar 500 est-elle trop basseuse en musique ou podcast ?",
                "Le caisson 10 pouces est orienté cinéma. Appliquer -3,0 à -4,0 dB à 125 Hz sans "
                "Smart Mode nettoie immédiatement le grave.",
            ),
            (
                "Quel profil matériel choisir pour JBL Bar 500 ?",
                "Sélectionnez « subwoofer », calibré pour toutes les barres JBL One à caisson 10 pouces "
                "(Bar 500, 700, 800, 1000 et 1300 MK1).",
            ),
            (
                "Puis-je personnaliser les courbes à ma pièce ?",
                "Oui, via Paramètres → Appareils et services → AutoEqualizer → Configurer → "
                "Personnaliser les courbes EQ (-12,0 à +12,0 dB, pas de 0,5 dB).",
            ),
            (
                "Le Smart Mode se coupe-t-il tout seul sur Spotify ou AirPlay ?",
                "Oui, surtout après activation de l'entité sensor.*_play_medium dans SH1FT-W/jbl-bar.",
            ),
        ],
    ),
    ModelContent(
        slug="700",
        display_name="JBL Bar 700 (MK1 & MK2)",
        hardware_tier="subwoofer",
        secondary_tier=None,
        channels="5.1 detachable surround",
        subwoofer_spec="10-inch wireless subwoofer",
        siblings=("500", "800", "1000"),
        en_path="/en/jbl-bar-700-eq-settings/",
        fr_path="/fr/reglages-eq-jbl-bar-700/",
        en_title="JBL Bar 700 Best EQ Settings (MK1 & MK2) — AutoEqualizer",
        fr_title="Réglages EQ JBL Bar 700 (MK1 & MK2) — AutoEqualizer",
        en_description=(
            "Best 7-band EQ settings for JBL Bar 700 MK1 & MK2 with detachable rear speakers. "
            "Automate music vs movie profiles in Home Assistant via HACS."
        ),
        fr_description=(
            "Meilleurs réglages EQ 7 bandes pour JBL Bar 700 MK1 & MK2 à enceintes détachables. "
            "Automatisez musique et cinéma sous Home Assistant via HACS."
        ),
        en_h1="JBL Bar 700 Best EQ Settings (MK1 & MK2) — Detachable 5.1 Auto EQ",
        fr_h1="Meilleurs réglages EQ pour JBL Bar 700 (MK1 & MK2) — Guide 7 bandes",
        en_intro=(
            "The JBL Bar 700 pairs detachable battery-powered rear speakers with a 10-inch subwoofer "
            "for immersive 5.1 movies. When switching to music, AutoEqualizer turns off Smart Mode, "
            "shapes all 7 frequency bands for the active track's genre, and returns cleanly to "
            "Cinema tuning the moment TV playback resumes."
        ),
        fr_intro=(
            "La JBL Bar 700 associe des enceintes arrière détachables sans fil à un caisson 10 pouces "
            "pour un vrai 5.1 cinéma. Pour la musique, AutoEqualizer désactive le Smart Mode, ajuste "
            "les 7 bandes selon le genre détecté et revient en profil Cinéma dès que la TV reprend."
        ),
        en_acoustic_notes=[
            'Matches the subwoofer tier (10" wireless sub) for tight low-end control across 14 acoustic profiles.',
            "Separates music dynamics (Smart Mode OFF) from cinema surround immersion (Smart Mode ON).",
            "Vocal/podcast profile cuts -4.0 dB at 125 Hz and lifts +2.0 dB at 2 kHz for crisp dialogue clarity.",
            "Includes a manual night_music profile so late-night music stays gentle on the 10-inch sub.",
        ],
        fr_acoustic_notes=[
            'Utilise le profil subwoofer (caisson 10") pour un grave précis sur les 14 profils acoustiques.',
            "Sépare nettement la fidélité musicale (Smart Mode OFF) de l'immersion cinéma (Smart Mode ON).",
            "Le profil vocal_spoken coupe -4,0 dB à 125 Hz et relève +2,0 dB à 2 kHz pour des dialogues limpides.",
            "Inclut un profil manuel night_music pour écouter le soir sans réveiller le caisson.",
        ],
        en_faqs=[
            (
                "Which AutoEqualizer profile tier should JBL Bar 700 owners use?",
                "Use the 'subwoofer' tier, designed for JBL Bar soundbars with the 10-inch wireless sub.",
            ),
            (
                "Does AutoEqualizer interfere with detachable rear speaker volume?",
                "No. It intentionally excludes rear_volume, night_mode, pure_voice, bass, and atmos_level "
                "so your personal surround balance stays untouched.",
            ),
            (
                "How do I temporarily force Night Music on JBL Bar 700?",
                "Select 'night_music' on select.autoequalizer_profile in Home Assistant. It remains "
                "locked until you switch back to 'auto', change sources, or reset override.",
            ),
            (
                "Will it stop writing if I adjust the EQ myself?",
                "Yes. Manual overrides detected after the 22 s settle window halt automatic writes cleanly.",
            ),
        ],
        fr_faqs=[
            (
                "Quel profil matériel utiliser pour la JBL Bar 700 ?",
                "Le profil « subwoofer », calibré pour les barres JBL équipées du caisson 10 pouces.",
            ),
            (
                "AutoEqualizer modifie-t-il le volume des enceintes arrière détachables ?",
                "Non. Les entités rear_volume, night_mode, pure_voice, bass et atmos_level sont "
                "explicitement exclues pour préserver vos réglages personnels.",
            ),
            (
                "Comment forcer le mode musique de nuit ?",
                "Choisissez « night_music » dans select.autoequalizer_profile sous Home Assistant.",
            ),
            (
                "Et si je règle l'EQ à la main ?",
                "Après 22 s de stabilisation, AutoEqualizer détecte votre réglage manuel et passe en "
                "manual_override sans vous contredire.",
            ),
        ],
    ),
    ModelContent(
        slug="800",
        display_name="JBL Bar 800 (MK1 & MK2)",
        hardware_tier="subwoofer",
        secondary_tier=None,
        channels="5.1.2 Dolby Atmos",
        subwoofer_spec="10-inch wireless subwoofer",
        siblings=("500", "700", "1000"),
        en_path="/en/jbl-bar-800-eq-settings/",
        fr_path="/fr/reglages-eq-jbl-bar-800/",
        en_title="JBL Bar 800 Best EQ Settings (MK1 & MK2) — AutoEqualizer",
        fr_title="Réglages EQ JBL Bar 800 (MK1 & MK2) — AutoEqualizer",
        en_description=(
            "Best 7-band EQ settings for JBL Bar 800 MK1 & MK2 (5.1.2 Dolby Atmos). "
            "Switch automatically between music genres and movies in Home Assistant."
        ),
        fr_description=(
            "Meilleurs réglages EQ 7 bandes pour JBL Bar 800 MK1 & MK2 (Dolby Atmos 5.1.2). "
            "Bascule automatique musique / films sous Home Assistant."
        ),
        en_h1="JBL Bar 800 Best EQ Settings (MK1 & MK2) — 5.1.2 Atmos Auto EQ",
        fr_h1="Meilleurs réglages EQ pour JBL Bar 800 (MK1 & MK2) — Guide 7 bandes",
        en_intro=(
            "The JBL Bar 800 (MK1 & MK2) adds true up-firing Dolby Atmos height channels to JBL's "
            "5.1 detachable-rear platform. While Atmos movies thrive with Smart Mode active, stereo "
            "music loses clarity unless EQ and processing change together. AutoEqualizer handles "
            "both transitions automatically inside Home Assistant."
        ),
        fr_intro=(
            "La JBL Bar 800 (MK1 & MK2) ajoute des canaux Dolby Atmos dirigés vers le plafond à "
            "l'architecture 5.1 à enceintes détachables. Si les films profitent du Smart Mode, la "
            "musique stéréo gagne nettement en précision avec un EQ 7 bandes adapté et Smart Mode coupé."
        ),
        en_acoustic_notes=[
            'Uses the subwoofer tier (10" wireless sub) with conservative +3.0 dB max positive gain to prevent DSP limiter clipping.',
            "Rock & metal profile tightens 250 Hz (-1.0 dB) and tames harsh 4 kHz (-0.5 dB) while adding +1.0 dB sparkle at 8 kHz.",
            "Zeroes all 7 bands before re-enabling Smart Mode on HDMI/TV Atmos playback so residual music EQ never colors movies.",
            "Supports both MK1 and MK2 generations exposed via SH1FT-W/jbl-bar.",
        ],
        fr_acoustic_notes=[
            'Utilise le profil subwoofer (caisson 10") plafonné à +3,0 dB par défaut pour éviter toute saturation DSP.',
            "Le profil rock_metal nettoie 250 Hz (-1,0 dB), adoucit 4 kHz (-0,5 dB) et ouvre l'aigu à 8 kHz (+1,0 dB).",
            "Remet les 7 bandes à 0,0 dB avant d'activer le Smart Mode pour ne jamais colorer un film Atmos.",
            "Compatible MK1 et MK2 via l'intégration locale SH1FT-W/jbl-bar.",
        ],
        en_faqs=[
            (
                "How do I stop my JBL Bar 800 from sounding muffled on vocals?",
                "Use AutoEqualizer's pop_vocal (+0.5 dB at 1 kHz, +1.0 dB at 2 kHz) or vocal_spoken "
                "(-4.0 dB at 125 Hz, +2.0 dB at 2 kHz) curve with Smart Mode disabled.",
            ),
            (
                "Does AutoEqualizer work with Dolby Atmos movies on Bar 800?",
                "Yes. When TV/HDMI video or Atmos playback starts, it enters movie_passive mode, "
                "zeros all EQ bands, and restores Smart Mode ON.",
            ),
            (
                "Can I run AutoEqualizer fully locally with Ollama?",
                "Yes. Configure Home Assistant's Ollama integration with an ai_task entity and "
                "select it during AutoEqualizer setup—no cloud API key required.",
            ),
            (
                "Which hardware profile is recommended for JBL Bar 800 MK2?",
                "Keep 'subwoofer', matching the 10-inch wireless subwoofer acoustic class.",
            ),
        ],
        fr_faqs=[
            (
                "Comment rendre les voix plus claires sur la JBL Bar 800 ?",
                "Les profils pop_vocal (+1,0 dB à 2 kHz) et vocal_spoken (-4,0 dB à 125 Hz, +2,0 dB "
                "à 2 kHz) sans Smart Mode dégagent instantanément la clarté vocale.",
            ),
            (
                "Est-ce compatible avec les films Dolby Atmos ?",
                "Oui. En vidéo/TV, AutoEqualizer passe en movie_passive, remet l'EQ à zéro et "
                "restaure le Smart Mode.",
            ),
            (
                "Puis-je l'utiliser 100 % en local avec Ollama ?",
                "Oui, via l'intégration native Ollama de Home Assistant exposant une entité ai_task.",
            ),
            (
                "Quel profil matériel choisir pour JBL Bar 800 MK2 ?",
                "Conservez « subwoofer », adapté au caisson sans fil de 10 pouces.",
            ),
        ],
    ),
    ModelContent(
        slug="1000",
        display_name="JBL Bar 1000 (MK1 & MK2)",
        hardware_tier="subwoofer",
        secondary_tier=None,
        channels="7.1.4 Dolby Atmos / DTS:X",
        subwoofer_spec="10-inch wireless subwoofer",
        siblings=("800", "1300", "1300x"),
        en_path="/en/jbl-bar-1000-eq-settings/",
        fr_path="/fr/reglages-eq-jbl-bar-1000/",
        en_title="JBL Bar 1000 Best EQ Settings (MK1 & MK2) — AutoEqualizer",
        fr_title="Réglages EQ JBL Bar 1000 (MK1 & MK2) — AutoEqualizer",
        en_description=(
            "Best 7-band EQ settings for JBL Bar 1000 MK1 & MK2 (7.1.4 Atmos). "
            "Replace manual JBL One 3-band sliders with automated AI EQ in Home Assistant."
        ),
        fr_description=(
            "Meilleurs réglages EQ 7 bandes pour JBL Bar 1000 MK1 & MK2 (7.1.4 Atmos). "
            "Automatisez chaque genre musical et le retour cinéma sous Home Assistant."
        ),
        en_h1="JBL Bar 1000 Best EQ Settings (MK1 & MK2) — Complete 7-Band EQ Guide",
        fr_h1="Meilleurs réglages EQ pour JBL Bar 1000 (MK1 & MK2) — Guide 7 bandes",
        en_intro=(
            "The JBL Bar 1000 (MK1 & MK2) is one of the most popular 7.1.4 Dolby Atmos soundbars "
            "for home theaters, yet its stock JBL One app offers only 3 manual EQ bands. "
            "Through SH1FT-W/jbl-bar, AutoEqualizer unlocks automated 7-band tuning (125 Hz – 8 kHz) "
            "calibrated specifically for the Bar 1000's 10-inch wireless subwoofer and MultiBeam array."
        ),
        fr_intro=(
            "La JBL Bar 1000 (MK1 & MK2) est une référence du home-cinéma 7.1.4, mais l'app JBL One "
            "se limite à 3 réglages manuels. Couplée à SH1FT-W/jbl-bar, AutoEqualizer débloque un "
            "pilotage automatique sur 7 bandes (125 Hz – 8 kHz) taillé pour son caisson 10 pouces."
        ),
        en_acoustic_notes=[
            "Developed and battle-tested first on real JBL Bar 1000 hardware with SH1FT-W/jbl-bar.",
            'Cuts lower-mid mud (250 Hz: -1.5 dB on electronic/hip-hop, -2.5 dB on spoken voice) while preserving 10" sub weight.',
            "Sends only the minimal band-by-band diff over the local network to avoid audio glitches or unnecessary writes.",
            "Automatically detects AirPlay, Chromecast, and Spotify Connect via sensor.*_play_medium when enabled.",
        ],
        fr_acoustic_notes=[
            "Développé et testé en conditions réelles sur une JBL Bar 1000 avec SH1FT-W/jbl-bar.",
            "Allège le bas-médium (250 Hz : -1,5 dB en électro/hip-hop, -2,5 dB en voix) tout en gardant l'impact du caisson 10\".",
            "Écrit uniquement les bandes EQ modifiées sur le réseau local pour éviter toute coupure audio.",
            "Détecte AirPlay, Chromecast et Spotify Connect via sensor.*_play_medium lorsqu'il est activé.",
        ],
        en_faqs=[
            (
                "Why use 7-band EQ on JBL Bar 1000 instead of JBL One's 3-band sliders?",
                "Three coarse bands (Bass/Mid/Treble) cannot separate sub-bass rumble (125 Hz) from "
                "muddy lower-mids (250 Hz) or vocal intelligibility (2 kHz) from harshness (4 kHz).",
            ),
            (
                "What are the best JBL Bar 1000 EQ settings for music vs movies?",
                "For movies: flat 0.0 dB across all 7 bands with Smart Mode ON. For music: Smart Mode "
                "OFF and genre-specific 7-band curves (see the interactive visualizer above).",
            ),
            (
                "Does AutoEqualizer fix JBL Bar 1000 staying stuck in Movie mode during AirPlay?",
                "Yes. Enable the hidden sensor.*_play_medium entity on your JBL Bar device in Home "
                "Assistant so AutoEqualizer recognizes AirPlay, Chromecast, and Spotify Connect.",
            ),
            (
                "Is AutoEqualizer safe to try without changing my soundbar?",
                "Yes. On first installation, switch.autoequalizer_dry_run defaults to ON so you can "
                "inspect every profile decision in logs and sensors before allowing live writes.",
            ),
        ],
        fr_faqs=[
            (
                "Pourquoi 7 bandes plutôt que les 3 bandes de l'app JBL One ?",
                "Trois bandes larges ne permettent pas de dissocier le sub-grave (125 Hz) du bas-médium "
                "boueux (250 Hz), ni la présence vocale (2 kHz) de la dureté (4 kHz).",
            ),
            (
                "Quels sont les meilleurs réglages JBL Bar 1000 musique vs films ?",
                "En film : 0,0 dB plat + Smart Mode activé. En musique : Smart Mode désactivé et "
                "courbe 7 bandes adaptée au genre (voir le visualiseur ci-dessus).",
            ),
            (
                "Comment éviter que la Bar 1000 reste en mode cinéma pendant AirPlay ?",
                "Activez l'entité sensor.*_play_medium (désactivée par défaut) dans l'appareil JBL Bar "
                "sous Home Assistant, puis rechargez AutoEqualizer.",
            ),
            (
                "Puis-je tester sans modifier réellement ma barre de son ?",
                "Oui : switch.autoequalizer_dry_run est activé par défaut à l'installation.",
            ),
        ],
    ),
    ModelContent(
        slug="1300",
        display_name="JBL Bar 1300 (MK1 & MK2)",
        hardware_tier="flagship",
        secondary_tier="subwoofer",
        channels="11.1.4 Dolby Atmos / DTS:X",
        subwoofer_spec='10" sub (MK1) / 12" sub (MK2)',
        siblings=("1000", "1300x", "800"),
        en_path="/en/jbl-bar-1300-eq-settings/",
        fr_path="/fr/reglages-eq-jbl-bar-1300/",
        en_title="JBL Bar 1300 Best EQ Settings (MK1 & MK2) — AutoEqualizer",
        fr_title="Réglages EQ JBL Bar 1300 (MK1 & MK2) — AutoEqualizer",
        en_description=(
            'Best 7-band EQ settings for JBL Bar 1300 MK1 (10" sub) and MK2 (12" sub). '
            "Automate genre-aware EQ and Cinema Smart Mode in Home Assistant."
        ),
        fr_description=(
            'Meilleurs réglages EQ 7 bandes pour JBL Bar 1300 MK1 (10") et MK2 (12"). '
            "Automatisez les profils musicaux et le retour Cinéma sous Home Assistant."
        ),
        en_h1="JBL Bar 1300 Best EQ Settings (MK1 & MK2) — Flagship 11.1.4 Guide",
        fr_h1="Meilleurs réglages EQ pour JBL Bar 1300 (MK1 & MK2) — Guide 7 bandes",
        en_intro=(
            "The JBL Bar 1300 spans two distinct subwoofer classes: MK1 ships with a 10-inch sub "
            "(use the subwoofer tier), while MK2 upgrades to a massive 12-inch sub and multi-tweeter "
            "array (use the flagship tier shown below). AutoEqualizer keeps both generations crisp "
            "for music without overpowering your room."
        ),
        fr_intro=(
            "La JBL Bar 1300 couvre deux classes de caisson : le MK1 intègre un 10 pouces (profil "
            "subwoofer), tandis que le MK2 passe à un imposant 12 pouces et multi-tweeters (profil "
            "flagship ci-dessous). AutoEqualizer maîtrise les deux générations avec précision."
        ),
        en_acoustic_notes=[
            'Flagship tier (MK2) applies an extra -0.5 dB low-end and treble trim (125 Hz & 4–8 kHz) to tame the 12" sub and multi-tweeters.',
            "MK1 owners should select the 'subwoofer' tier in AutoEqualizer Options for exact 10-inch voicing.",
            "Automatically turns off Smart Mode during music and re-applies flat 0.0 dB before Smart Mode ON for movies.",
            "Per-profile overrides allow fine tuning from -12.0 to +12.0 dB if your room has strong standing waves.",
        ],
        fr_acoustic_notes=[
            'Le profil flagship (MK2) réduit encore de -0,5 dB le grave (125 Hz) et les aigus (4–8 kHz) pour équilibrer le caisson 12".',
            'Les propriétaires de MK1 peuvent choisir la classe « subwoofer » dans les options pour un calibrage 10".',
            "Coupe automatiquement le Smart Mode en musique et remet 0,0 dB avant de réactiver le cinéma.",
            "Chaque courbe reste personnalisable de -12,0 à +12,0 dB selon l'acoustique de votre pièce.",
        ],
        en_faqs=[
            (
                "Which AutoEqualizer profile should I pick: MK1 vs MK2?",
                "Pick 'subwoofer' for JBL Bar 1300 MK1 (10-inch sub) and 'flagship' for JBL Bar 1300 "
                "MK2 (12-inch sub + multi-tweeters).",
            ),
            (
                "Why are flagship curves slightly lower at 125 Hz and 8 kHz?",
                "The larger 12-inch subwoofer moves more air and the multi-tweeter array projects "
                "brighter highs, so a -0.5 dB trim keeps long listening sessions balanced.",
            ),
            (
                "Can I switch back to Cinema mode manually for a concert video?",
                "Yes. Choose 'cinema' in select.autoequalizer_profile to lock Smart Mode ON and flat "
                "0.0 dB until you return to 'auto'.",
            ),
            (
                "Does AutoEqualizer require editing YAML?",
                "No. Setup, hardware tier selection, and per-profile 7-band curve editing all live "
                "in the Home Assistant UI.",
            ),
        ],
        fr_faqs=[
            (
                "Quel profil choisir entre Bar 1300 MK1 et MK2 ?",
                'Choisissez « subwoofer » pour la MK1 (caisson 10") et « flagship » pour la MK2 '
                '(caisson 12" et multi-tweeters).',
            ),
            (
                "Pourquoi les courbes flagship sont-elles légèrement plus douces à 125 Hz et 8 kHz ?",
                "Le caisson 12 pouces et les tweeters multiples offrent davantage d'énergie ; -0,5 dB "
                "garantit un équilibre naturel sur les longues écoutes.",
            ),
            (
                "Puis-je forcer le mode Cinéma sur un concert vidéo ?",
                "Oui, sélectionnez « cinema » dans select.autoequalizer_profile.",
            ),
            (
                "Faut-il écrire du YAML pour configurer l'intégration ?",
                "Non, toute la configuration et l'éditeur de courbes se font dans l'interface graphique.",
            ),
        ],
    ),
    ModelContent(
        slug="1300x",
        display_name="JBL Bar 1300X (MK1 & MK2)",
        hardware_tier="flagship",
        secondary_tier=None,
        channels="11.1.4 Dolby Atmos / DTS:X",
        subwoofer_spec='12-inch / dual-8" flagship subwoofer',
        siblings=("1300", "1000", "800"),
        en_path="/en/jbl-bar-1300x-eq-settings/",
        fr_path="/fr/reglages-eq-jbl-bar-1300x/",
        en_title="JBL Bar 1300X Best EQ Settings — Flagship 7-Band Auto EQ",
        fr_title="Réglages EQ JBL Bar 1300X — Guide 7 bandes AutoEqualizer",
        en_description=(
            'Best 7-band EQ settings for JBL Bar 1300X (12" / dual-8" sub & 11.1.4 Atmos). '
            "Automate music genre tuning and Cinema restore in Home Assistant."
        ),
        fr_description=(
            'Meilleurs réglages EQ 7 bandes pour JBL Bar 1300X (caisson 12" / dual-8"). '
            "Automatisez les profils musicaux et le mode Cinéma sous Home Assistant."
        ),
        en_h1='JBL Bar 1300X Best EQ Settings — Flagship 12" Subwoofer Auto EQ',
        fr_h1="Meilleurs réglages EQ pour JBL Bar 1300X — Guide Flagship 7 bandes",
        en_intro=(
            "Built for large home theaters, the JBL Bar 1300X pairs a massive flagship subwoofer "
            "with JBL's widest 11.1.4 soundstage. AutoEqualizer's flagship tier keeps the 12-inch / "
            'dual-8" low end disciplined across orchestral, jazz, vocal, and electronic tracks '
            "while restoring full theatrical immersion for films."
        ),
        fr_intro=(
            "Conçue pour les grands salons home-cinéma, la JBL Bar 1300X associe un caisson flagship "
            "à une scène 11.1.4 massive. Le profil flagship d'AutoEqualizer discipline les basses en "
            "classique, jazz, voix et électro, puis restitue toute l'ampleur cinéma pour les films."
        ),
        en_acoustic_notes=[
            'Tuned for flagship 12" / dual-8" subwoofers: -3.5 dB at 125 Hz for classical and -4.5 dB for spoken podcasts.',
            "Restrains 4 kHz and 8 kHz brightness slightly compared to the 10-inch subwoofer tier to avoid listening fatigue.",
            "Applies only changed EQ bands locally, keeping HDMI/eARC switching seamless.",
            "All 13 editable profiles remain fully customizable inside the Home Assistant Options Flow.",
        ],
        fr_acoustic_notes=[
            'Calibré pour les caissons 12" / dual-8" : -3,5 dB à 125 Hz en classique et -4,5 dB en podcast.',
            'Adoucit légèrement 4 kHz et 8 kHz par rapport à la classe 10" pour limiter la fatigue auditive.',
            "N'écrit que les bandes EQ modifiées en local pour préserver la fluidité des sources HDMI/eARC.",
            "Les 13 profils éditables sont ajustables à la demande dans les options Home Assistant.",
        ],
        en_faqs=[
            (
                "Which AutoEqualizer hardware profile fits the JBL Bar 1300X?",
                "Always select 'flagship'—calibrated specifically for 12-inch / dual-8\" subwoofers "
                "and multi-tweeter arrays.",
            ),
            (
                "Does AutoEqualizer work with the US JBL Bar 1300X as well as the 1300?",
                "Yes. Both are supported locally through SH1FT-W/jbl-bar in Home Assistant.",
            ),
            (
                "Can I adjust the curves for a bass-heavy room?",
                "Yes. Open Configure → Customize EQ curves in Home Assistant to lower 125 Hz and "
                "250 Hz down to -12.0 dB on any editable profile.",
            ),
            (
                "Does it automatically restore Cinema mode for Dolby Atmos movies?",
                "Yes. AutoEqualizer zeroes all 7 bands before turning Smart Mode back on when video starts.",
            ),
        ],
        fr_faqs=[
            (
                "Quel profil matériel sélectionner pour la JBL Bar 1300X ?",
                'Choisissez « flagship », conçu pour les caissons 12" / dual-8" et multi-tweeters.',
            ),
            (
                "La version US JBL Bar 1300X est-elle compatible comme la 1300 ?",
                "Oui, les deux modèles sont pris en charge localement via SH1FT-W/jbl-bar.",
            ),
            (
                "Puis-je réduire encore les basses si ma pièce résonne ?",
                "Oui, l'éditeur de courbes dans Home Assistant descend jusqu'à -12,0 dB par bande.",
            ),
            (
                "Le mode Cinéma revient-il tout seul pour les films Atmos ?",
                "Oui, avec remise à 0,0 dB des bandes avant réactivation du Smart Mode.",
            ),
        ],
    ),
)

MODELS_BY_SLUG: dict[str, ModelContent] = {m.slug: m for m in MODELS}
