# HACS & High-Authority Directories Submission Playbook

Turnkey checklist to earn high-authority backlinks (DA 70–95) for **AutoEqualizer** (`https://github.com/smilebob/AutoEqualizer` & `https://smilebob.github.io/AutoEqualizer/`).

> **Note:** No external PR or submission has been opened automatically. Review and submit each item below.

---

## 1. Priority #1 — Submit to `hacs/default` (Unlocks HACS, HA Marketplace & Aggregators)

### Pre-flight checklist
- [x] Public GitHub repository with description + 20 topics + homepage URL
- [x] `hacs.json` at repo root
- [x] `custom_components/auto_equalizer/manifest.json` with `categories: ["media_entertainment", "ai_voice"]` and `documentation` URL
- [x] Brand icon present (`custom_components/auto_equalizer/brand/icon.png` and `icon@2x.png`)
- [x] Passing `.github/workflows/validate.yml` (`hassfest` + `hacs/action`)
- [x] Formal GitHub Release published (`v0.4.1`)

### Exact PR steps
1. Fork `https://github.com/hacs/default`.
2. Create a new branch from `master`:
   ```bash
   git checkout -b add-autoequalizer
   ```
3. Edit `./integration` and insert `"smilebob/AutoEqualizer"` in strict **alphabetical order** (case-insensitive, among `"smile..."` entries).
4. Open a PR against `hacs/default:master` with title:
   `Adds smilebob/AutoEqualizer`
5. Summary for PR description:
   > Adds **AutoEqualizer**, a Home Assistant custom integration that automatically adapts the 7-band EQ and `smart_mode` of JBL Bar (JBL One series) soundbars controlled locally via `SH1FT-W/jbl-bar`, using Home Assistant's native `ai_task.generate_data` action.

---

## 2. Priority #2 — `frenck/awesome-home-assistant`

1. Fork `https://github.com/frenck/awesome-home-assistant`.
2. In `README.md`, locate **Custom Components** → **Media** (or alphabetical section depending on current structure).
3. Add entry:
   ```markdown
   - [AutoEqualizer](https://github.com/smilebob/AutoEqualizer) - AI-powered 7-band automatic equalizer for JBL Bar (JBL One) soundbars using native `ai_task` (Ollama/OpenAI/Gemini).
   ```
4. Check formatting with their PR checklist before submitting.

---

## 3. Priority #3 — Companion Mention on `SH1FT-W/jbl-bar`

- Follow up on existing issue `https://github.com/SH1FT-W/jbl-bar/issues/16`.
- Propose a lightweight PR adding a 2-line **Companion Integrations** section at the bottom of `SH1FT-W/jbl-bar`'s README pointing to:
  - Repository: `https://github.com/smilebob/AutoEqualizer`
  - Interactive 7-band EQ guide: `https://smilebob.github.io/AutoEqualizer/`

---

## 4. Secondary Directories & GEO Citations

| Platform | Target Angle | Link to Submit |
| :--- | :--- | :--- |
| **AlternativeTo** | Free, local, open-source automated 7-band EQ alternative to manual JBL One 3-band EQ | `https://smilebob.github.io/AutoEqualizer/en/` |
| **Awesome Ollama / Local AI lists** | Deterministic `ai_task` classification pattern using local Ollama (no raw numeric hallucinations) | `https://smilebob.github.io/AutoEqualizer/en/home-assistant-ai-task-ollama-eq/` |
| **GitHub Discussions** | Seed 2 indexable threads: (1) *Share your custom 7-band EQ curves*, (2) *MK1/MK2 hardware feedback* | `https://github.com/smilebob/AutoEqualizer/discussions` |
