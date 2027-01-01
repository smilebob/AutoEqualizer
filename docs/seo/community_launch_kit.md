# Community Launch Kit (EN & FR) — AutoEqualizer

Ready-to-post announcements tailored to each community's culture and moderation rules.

---

## 1. Home Assistant Community (`community.home-assistant.io` — *Share your Projects!*)

**Title:** `AutoEqualizer — Automatic 7-band AI equalizer for JBL Bar soundbars (using native ai_task / Ollama)`

**Body:**
Hi everyone,

I built **AutoEqualizer** (HACS custom integration, GPLv3) because I got tired of manually tweaking Bass/Mid/Treble in the JBL One app—and forgetting Smart Mode ON while listening to stereo music—on my JBL Bar soundbar.

**What it does:**
- Works locally with **JBL Bar 300, 500, 700, 800, 1000, 1300 & 1300X (MK1 & MK2)** via `SH1FT-W/jbl-bar`.
- Classifies playing music, podcasts, and live radio using Home Assistant's native **`ai_task.generate_data`** (100% local **Ollama**, or OpenAI / Gemini / Anthropic / OpenRouter — zero API keys stored in the integration).
- Never lets the LLM invent raw dB numbers: it picks from a closed catalog of 11 semantic profiles mapped locally to 3 calibrated hardware tiers (`compact`, `subwoofer` 10", `flagship` 12"/dual-8"), plus manual `night_music`, `neutral`, and fixed `cinema`.
- Caches album classifications persistently in `.storage` (1 LLM call per album).
- Writes only the minimal EQ band differential, respects manual overrides (`manual_override` after a `22 s` settle window), and automatically zeros all 7 bands before re-enabling Smart Mode for movies/TV.
- Defaults to `dry_run: on` on first install so you can inspect decisions safely.

**Links:**
- GitHub: https://github.com/smilebob/AutoEqualizer
- Interactive 7-band EQ visualizer & model guides: https://smilebob.github.io/AutoEqualizer/en/profiles/
- `ai_task` & Ollama architecture guide: https://smilebob.github.io/AutoEqualizer/en/home-assistant-ai-task-ollama-eq/

Feedback from Bar 300 / 500 / 700 / 800 / 1300 / 1300X owners is very welcome!

---

## 2. Reddit `r/homeassistant`

**Title:** `I automated my JBL Bar's 7-band EQ per music genre using Home Assistant's native ai_task (Ollama/cloud) — and it restores Cinema mode automatically for movies`

**Angle:** Short problem → architecture → screenshot/link to interactive visualizer → `dry_run` safety → GitHub & Pages link.

---

## 3. Reddit `r/Soundbars` & `r/JBL` *(Pure Value Acoustic Guide)*

**Title:** `JBL Bar 300 / 500 / 700 / 800 / 1000 / 1300 / 1300X — Calibrated 7-Band EQ Settings for Music, Podcasts, Night & Movies (+ Interactive Curve Viewer)`

**Body:**
Most guides only mention the stock 3-band sliders in the JBL One app. If you want tighter bass on classical/jazz/podcasts without ruining Dolby Atmos movies, here are the 7-band curves (`125 Hz – 8 kHz`) across three hardware classes (compact Bar 300, 10" subwoofer Bar 500–1000/1300 MK1, and flagship 12"/dual-8" Bar 1300 MK2/1300X):

- **Interactive visualizer (no login, free):** https://smilebob.github.io/AutoEqualizer/en/profiles/
- **Bar 1000 guide:** https://smilebob.github.io/AutoEqualizer/en/jbl-bar-1000-eq-settings/
- **Smart Mode music vs movie tips:** https://smilebob.github.io/AutoEqualizer/en/jbl-bar-smart-mode-music-vs-movie/

If you also run Home Assistant, I open-sourced an integration that switches these automatically.

---

## 4. Reddit `r/LocalLLaMA` / `r/selfhosted`

**Title:** `Deterministic LLM pattern in Home Assistant: why I restricted Ollama to 11 semantic labels instead of letting it output raw equalizer dB values`

**Link:** https://smilebob.github.io/AutoEqualizer/en/home-assistant-ai-task-ollama-eq/

---

## 5. Forum HACF (`forum.hacf.fr`) — Français

**Titre:** `[Partage] AutoEqualizer : égaliseur 7 bandes automatique piloté par IA (ai_task / Ollama) pour barres JBL Bar`

**Corps:**
Bonjour à tous,

Je partage mon intégration HACS open source **AutoEqualizer** (GPLv3), qui automatise l'égaliseur 7 bandes et le `smart_mode` des barres de son **JBL Bar (300, 500, 700, 800, 1000, 1300, 1300X MK1 & MK2)** pilotées localement via `SH1FT-W/jbl-bar`.

Points clés :
- Utilise **`ai_task.generate_data`** (Ollama local 100 % gratuit, ou OpenAI / Gemini / Anthropic).
- **Catalogue fermé de 14 profils** (11 actifs + `night_music`, `neutral`, `cinema`) calibrés sur 3 classes matérielles (`compact`, `subwoofer`, `flagship`).
- **Cache `.storage`** (un seul appel LLM par album).
- **Retour Cinéma propre** : remet les 7 bandes à `0,0 dB` avant de réactiver le Smart Mode sur TV/HDMI.
- Mode **`dry_run` activé par défaut** à l'installation, UI complète en français et anglais.

- Dépôt GitHub : https://github.com/smilebob/AutoEqualizer
- Guides EQ & visualiseur interactif en français : https://smilebob.github.io/AutoEqualizer/fr/

---

## 6. Outreach Blogs Domotiques FR (Domo-Blog, Maison & Domotique, Les Alexiens, Blog Domadoo)

**Objet :** `Nouvelle intégration Home Assistant open source : AutoEqualizer (EQ IA 7 bandes pour JBL Bar)`

**Message court :**
Bonjour,

Je me permets de vous signaler la sortie d'**AutoEqualizer**, une intégration HACS open source (FR/EN, GPLv3) que j'ai développée pour automatiser l'égaliseur 7 bandes des barres de son JBL Bar (300 à 1300X) sous Home Assistant grâce à l'API native `ai_task` (compatible Ollama local, sans clé API stockée).

Le projet dispose d'une documentation complète et d'un visualiseur interactif des 14 courbes en français :
- https://smilebob.github.io/AutoEqualizer/fr/
- https://github.com/smilebob/AutoEqualizer

Si le sujet intéresse vos lecteurs Home Assistant / home-cinéma, je reste disponible pour répondre à vos questions ou vous fournir des captures.

Bonne journée !

---

## 7. Syndicated Technical Article Draft (Dev.to / Hashnode)

**Frontmatter (CRITICAL for SEO — prevents duplicate content):**
```yaml
---
title: "Deterministic AI in Home Assistant: Building a Local 7-Band Equalizer with ai_task and Ollama"
published: true
tags: homeassistant, ollama, ai, opensource
canonical_url: https://smilebob.github.io/AutoEqualizer/en/home-assistant-ai-task-ollama-eq/
---
```
*(Republish the English architecture guide sections verbatim with a link back to the interactive visualizer and GitHub repository.)*
