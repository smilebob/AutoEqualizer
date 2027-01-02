"""Zero-dependency static SEO site generator for AutoEqualizer (GitHub Pages).

Loads acoustic profiles directly from custom_components/auto_equalizer/profiles.py
via importlib so the site stays strictly synchronized with the integration code
without requiring Home Assistant to be installed.
"""

from __future__ import annotations

import argparse
import html
import importlib.util
import json
import os
import shutil
import sys
import types
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SITE_DIR = ROOT / "site"
STATIC_DIR = SITE_DIR / "static"
BRAND_ICON = ROOT / "custom_components" / "auto_equalizer" / "brand" / "icon.png"

if str(SITE_DIR) not in sys.path:
    sys.path.insert(0, str(SITE_DIR))

from content.guides import GUIDES, GuidePage  # noqa: E402
from content.i18n import (  # noqa: E402
    DEFAULT_BASE_URL,
    HACS_BADGE_URL,
    HACS_REDIRECT_URL,
    JBL_BAR_REPO_URL,
    PROFILE_DESCRIPTIONS,
    PROFILE_LABELS,
    REPO_URL,
    TIER_LABELS,
    UI,
)
from content.models import MODELS, MODELS_BY_SLUG, ModelContent  # noqa: E402

BAND_LABELS: tuple[str, ...] = (
    "125 Hz",
    "250 Hz",
    "500 Hz",
    "1 kHz",
    "2 kHz",
    "4 kHz",
    "8 kHz",
)
XS: tuple[int, ...] = (65, 165, 265, 365, 465, 565, 665)
MIN_DB = -5.0
MAX_DB = 3.0
TOP = 28
BOTTOM = 188


def _load_profiles_module() -> tuple[Any, Any]:
    """Load const.py and profiles.py without executing custom_components __init__.py."""
    pkg_name = "_ae_seo_pkg"
    if pkg_name not in sys.modules:
        pkg = types.ModuleType(pkg_name)
        pkg.__path__ = [str(ROOT / "custom_components" / "auto_equalizer")]
        sys.modules[pkg_name] = pkg

    const_spec = importlib.util.spec_from_file_location(
        f"{pkg_name}.const",
        ROOT / "custom_components" / "auto_equalizer" / "const.py",
    )
    assert const_spec and const_spec.loader
    const_mod = importlib.util.module_from_spec(const_spec)
    sys.modules[f"{pkg_name}.const"] = const_mod
    const_spec.loader.exec_module(const_mod)

    profiles_spec = importlib.util.spec_from_file_location(
        f"{pkg_name}.profiles",
        ROOT / "custom_components" / "auto_equalizer" / "profiles.py",
    )
    assert profiles_spec and profiles_spec.loader
    profiles_mod = importlib.util.module_from_spec(profiles_spec)
    sys.modules[f"{pkg_name}.profiles"] = profiles_mod
    profiles_spec.loader.exec_module(profiles_mod)
    return const_mod, profiles_mod


CONST_MOD, PROFILES_MOD = _load_profiles_module()
EQ_BANDS: tuple[int, ...] = tuple(CONST_MOD.EQ_BANDS)
TIER_MAPS: dict[str, dict[str, dict[str, Any]]] = {}
for _tier_name, _mapping in (
    ("subwoofer", PROFILES_MOD.DEFAULT_PROFILES),
    ("flagship", PROFILES_MOD.FLAGSHIP_PROFILES),
    ("compact", PROFILES_MOD.COMPACT_PROFILES),
):
    TIER_MAPS[_tier_name] = {
        pid.value: {
            "smart_mode": bool(prof.smart_mode),
            "gains": [float(prof.bands_db[hz]) for hz in EQ_BANDS],
        }
        for pid, prof in _mapping.items()
    }


def _fmt_db(value: float) -> str:
    return f"+{value:.1f}" if value > 0 else f"{value:.1f}"


def _y_for_db(db: float) -> float:
    clamped = max(MIN_DB, min(MAX_DB, db))
    ratio = (MAX_DB - clamped) / (MAX_DB - MIN_DB)
    return TOP + ratio * (BOTTOM - TOP)


def _abs_url(base_url: str, path: str) -> str:
    return f"{base_url.rstrip('/')}{path}"


def _prefix_path(base_path: str, path: str) -> str:
    return f"{base_path.rstrip('/')}{path}"


def _json_ld_script(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return f'<script type="application/ld+json">{raw}</script>'


def _breadcrumb_ld(base_url: str, items: list[tuple[str, str]]) -> dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx,
                "name": name,
                "item": _abs_url(base_url, path),
            }
            for idx, (name, path) in enumerate(items, start=1)
        ],
    }


def _faq_ld(
    faqs: list[tuple[str, str]] | tuple[tuple[str, str], ...],
) -> dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in faqs
        ],
    }


def _render_eq_svg(gains: list[float]) -> str:
    grid_lines = []
    for db_tick in (3, 2, 1, 0, -1, -2, -3, -4, -5):
        y = _y_for_db(db_tick)
        stroke = "#64748b" if db_tick == 0 else "rgba(148,163,184,0.22)"
        width = "1.6" if db_tick == 0 else "1"
        grid_lines.append(
            f'<line x1="40" y1="{y:.1f}" x2="690" y2="{y:.1f}" stroke="{stroke}" stroke-width="{width}" />'
            f'<text x="34" y="{y + 4:.1f}" text-anchor="end" font-size="10" fill="currentColor" opacity="0.68">'
            f"{db_tick:+d}</text>"
        )
    freq_labels = "".join(
        f'<text x="{x}" y="212" text-anchor="middle" font-size="11" fill="currentColor" opacity="0.82">'
        f"{label}</text>"
        for x, label in zip(XS, BAND_LABELS, strict=True)
    )
    coords = list(zip(XS, (_y_for_db(g) for g in gains), strict=True))
    line_d = " ".join(
        f"{'M' if i == 0 else 'L'}{x},{y:.1f}" for i, (x, y) in enumerate(coords)
    )
    zero_y = _y_for_db(0)
    area_d = f"{line_d} L{XS[-1]},{zero_y:.1f} L{XS[0]},{zero_y:.1f} Z"
    points = "".join(
        f'<circle cx="{x}" cy="{y:.1f}" r="5" fill="#ff6b2c"></circle>'
        f'<text x="{x}" y="{(y - 10 if g >= 0 else y + 16):.1f}" text-anchor="middle" '
        f'font-size="11" fill="currentColor" font-weight="600">{_fmt_db(g)}</text>'
        for (x, y), g in zip(coords, gains, strict=True)
    )
    return (
        '<svg class="eq-svg" viewBox="0 0 720 228" role="img" '
        'aria-label="7-band equalizer frequency response curve (125 Hz to 8 kHz)">'
        f"{''.join(grid_lines)}"
        f'<path data-eq-area d="{area_d}" fill="rgba(255,107,44,0.16)"></path>'
        f'<path data-eq-line d="{line_d}" fill="none" stroke="#ff6b2c" stroke-width="3" '
        'stroke-linejoin="round" stroke-linecap="round"></path>'
        f"<g data-eq-points>{points}</g>"
        f"{freq_labels}</svg>"
    )


def _render_eq_section(
    lang: str,
    default_tier: str,
    *,
    show_tier_tabs: bool = False,
    default_profile: str = "classical_orchestral",
) -> str:
    strings = UI[lang]
    labels = PROFILE_LABELS[lang]
    descs = PROFILE_DESCRIPTIONS[lang]
    profile_keys = list(TIER_MAPS[default_tier].keys())
    initial = TIER_MAPS[default_tier][default_profile]

    tier_tabs = ""
    if show_tier_tabs:
        tier_buttons = "".join(
            f'<button type="button" class="tier-btn{" is-active" if t == default_tier else ""}" '
            f'data-tier-btn="{t}">{html.escape(t.capitalize())}</button>'
            for t in ("subwoofer", "flagship", "compact")
        )
        tier_tabs = f'<div class="tier-tabs">{tier_buttons}</div>'

    buttons = "".join(
        f'<button type="button" class="eq-btn{" is-active" if pid == default_profile else ""}" '
        f'data-profile-btn="{pid}">{html.escape(labels[pid])}</button>'
        for pid in profile_keys
    )
    payload = {
        "defaultTier": default_tier,
        "defaultProfile": default_profile,
        "tiers": TIER_MAPS
        if show_tier_tabs
        else {default_tier: TIER_MAPS[default_tier]},
        "profiles": {
            pid: {"label": labels[pid], "desc": descs[pid]} for pid in profile_keys
        },
    }
    json_blob = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))

    rows = []
    for pid in profile_keys:
        data = TIER_MAPS[default_tier][pid]
        smart_txt = "ON" if data["smart_mode"] else "OFF"
        cells = "".join(
            f'<td class="num {"pos" if g > 0 else ("neg" if g < 0 else "")}">{_fmt_db(g)}</td>'
            for g in data["gains"]
        )
        active = " active-row" if pid == default_profile else ""
        rows.append(
            f'<tr data-profile-row="{pid}" class="{active.strip()}">'
            f"<td><strong>{html.escape(labels[pid])}</strong><br><code>{pid}</code></td>"
            f'<td class="num">{smart_txt}</td>{cells}</tr>'
        )

    band_ths = "".join(f'<th class="num">{b}</th>' for b in BAND_LABELS)
    return (
        f'<div class="eq-viz" data-eq-viz>'
        f"<h3>{html.escape(strings['eq_viz_title'])}</h3>"
        f"<p>{html.escape(strings['eq_viz_hint'])}</p>"
        f"{tier_tabs}"
        f'<div class="eq-controls">{buttons}</div>'
        f"{_render_eq_svg(initial['gains'])}"
        f'<p class="eq-caption" data-eq-caption>'
        f"<strong>{html.escape(labels[default_profile])}</strong> — {html.escape(descs[default_profile])}</p>"
        f'<script type="application/json" data-eq-json>{json_blob}</script>'
        f"</div>"
        f'<div class="table-wrap"><table><thead><tr>'
        f"<th>{html.escape(strings['eq_table_profile'])}</th>"
        f'<th class="num">{html.escape(strings["eq_table_smart"])}</th>'
        f"{band_ths}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
    )


def _render_faqs(
    lang: str, faqs: list[tuple[str, str]] | tuple[tuple[str, str], ...]
) -> str:
    items = "".join(
        f"<details><summary>{html.escape(q)}</summary><p>{html.escape(a)}</p></details>"
        for q, a in faqs
    )
    return f'<section><h2>{html.escape(UI[lang]["faq_title"])}</h2><div class="faq-list">{items}</div></section>'


def _render_page(
    *,
    base_url: str,
    base_path: str,
    lang: str,
    canonical_path: str,
    alt_en_path: str,
    alt_fr_path: str,
    title: str,
    description: str,
    body_html: str,
    json_ld_items: list[dict[str, Any]],
    gsc_token: str = "",
) -> str:
    strings = UI[lang]
    canonical_url = _abs_url(base_url, canonical_path)
    og_image = _abs_url(base_url, "/assets/og-default.png")
    og_locale = "en_US" if lang == "en" else "fr_FR"
    alt_path = alt_fr_path if lang == "en" else alt_en_path

    nav_links = "".join(
        f'<a href="{_prefix_path(base_path, href)}"'
        f"{' aria-current="page"' if href == canonical_path else ''}>{html.escape(label)}</a>"
        for label, href in strings["nav"]
    )
    gsc_meta = (
        f'<meta name="google-site-verification" content="{html.escape(gsc_token)}">'
        if gsc_token
        else ""
    )
    ld_scripts = "\n  ".join(_json_ld_script(item) for item in json_ld_items)

    model_links = "".join(
        f'<li><a href="{_prefix_path(base_path, m.en_path if lang == "en" else m.fr_path)}">'
        f"{html.escape(m.display_name)}</a></li>"
        for m in MODELS
    )
    guide_links = "".join(
        f'<li><a href="{_prefix_path(base_path, g.en_path if lang == "en" else g.fr_path)}">'
        f"{html.escape(g.en_nav_label if lang == 'en' else g.fr_nav_label)}</a></li>"
        for g in GUIDES
    )
    profiles_href = _prefix_path(
        base_path, "/en/profiles/" if lang == "en" else "/fr/profils/"
    )
    home_href = _prefix_path(base_path, "/en/" if lang == "en" else "/fr/")

    return f"""<!doctype html>
<html lang="{lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}">
  <meta name="robots" content="index,follow,max-image-preview:large">
  {gsc_meta}
  <link rel="canonical" href="{canonical_url}">
  <link rel="alternate" hreflang="en" href="{_abs_url(base_url, alt_en_path)}">
  <link rel="alternate" hreflang="fr" href="{_abs_url(base_url, alt_fr_path)}">
  <link rel="alternate" hreflang="x-default" href="{_abs_url(base_url, alt_en_path)}">
  <link rel="icon" type="image/png" href="{_prefix_path(base_path, "/assets/icon.png")}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="AutoEqualizer for Home Assistant">
  <meta property="og:locale" content="{og_locale}">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(description)}">
  <meta property="og:url" content="{canonical_url}">
  <meta property="og:image" content="{og_image}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(title)}">
  <meta name="twitter:description" content="{html.escape(description)}">
  <meta name="twitter:image" content="{og_image}">
  <link rel="stylesheet" href="{_prefix_path(base_path, "/assets/style.css")}">
  {ld_scripts}
</head>
<body>
  <header class="site-header">
    <div class="container header-inner">
      <a class="brand" href="{home_href}">
        <img src="{_prefix_path(base_path, "/assets/icon.png")}" alt="AutoEqualizer icon" width="32" height="32">
        <span>{html.escape(strings["brand_short"])}</span>
      </a>
      <nav class="site-nav" aria-label="Main navigation">
        {nav_links}
        <a class="lang-switch" href="{_prefix_path(base_path, alt_path)}" hreflang="{strings["other_lang"]}">{html.escape(strings["other_lang_label"])}</a>
      </nav>
    </div>
  </header>
  <main class="container">
    {body_html}
  </main>
  <footer class="site-footer">
    <div class="container">
      <div class="footer-grid">
        <div>
          <strong>{html.escape(strings["brand_short"])}</strong>
          <p>{html.escape(strings["footer_note"])}</p>
          <p><a href="{REPO_URL}">GitHub</a> · <a href="{JBL_BAR_REPO_URL}">SH1FT-W/jbl-bar</a> · <a href="{_prefix_path(base_path, "/llms.txt")}">llms.txt</a></p>
        </div>
        <div>
          <strong>{html.escape(strings["footer_models_title"])}</strong>
          <ul>{model_links}</ul>
        </div>
        <div>
          <strong>{html.escape(strings["footer_guides_title"])}</strong>
          <ul>
            <li><a href="{profiles_href}">{html.escape(strings["cta_profiles"])}</a></li>
            {guide_links}
          </ul>
        </div>
      </div>
    </div>
  </footer>
  <script src="{_prefix_path(base_path, "/assets/eq-visualizer.js")}" defer></script>
</body>
</html>
"""


def _build_home(lang: str, base_url: str, base_path: str, gsc_token: str) -> str:
    s = UI[lang]
    en_path, fr_path = "/en/", "/fr/"
    path = en_path if lang == "en" else fr_path
    badges = "".join(
        f'<span class="badge">{html.escape(b)}</span>' for b in s["home_badges"]
    )
    comp_rows = "".join(
        f"<tr><td><strong>{html.escape(a)}</strong></td><td>{html.escape(b)}</td><td>{html.escape(c)}</td></tr>"
        for a, b, c in s["compare_rows"]
    )
    model_cards = "".join(
        f'<a class="card" href="{_prefix_path(base_path, m.en_path if lang == "en" else m.fr_path)}">'
        f'<span class="meta-pill">{html.escape(m.channels)}</span>'
        f"<h3>{html.escape(m.display_name)}</h3>"
        f"<p>{html.escape(m.subwoofer_spec)} · tier <code>{m.hardware_tier}</code></p></a>"
        for m in MODELS
    )
    guide_cards = "".join(
        f'<a class="card" href="{_prefix_path(base_path, g.en_path if lang == "en" else g.fr_path)}">'
        f"<h3>{html.escape(g.en_nav_label if lang == 'en' else g.fr_nav_label)}</h3>"
        f"<p>{html.escape(g.en_description if lang == 'en' else g.fr_description)}</p></a>"
        for g in GUIDES
    )
    entity_rows = "".join(
        f"<tr><td><code>{html.escape(eid)}</code></td><td>{html.escape(desc)}</td></tr>"
        for eid, desc in s["entities_items"]
    )
    profiles_href = _prefix_path(
        base_path, "/en/profiles/" if lang == "en" else "/fr/profils/"
    )

    body = f"""
    <div class="hero">
      <div class="badge-row">{badges}</div>
      <h1>{html.escape(s["home_h1"])}</h1>
      <p class="lead">{html.escape(s["home_lead"])}</p>
      <div class="cta-row">
        <a class="btn btn-primary" href="{HACS_REDIRECT_URL}">{html.escape(s["cta_hacs"])}</a>
        <a class="btn btn-secondary" href="{REPO_URL}">{html.escape(s["cta_github"])}</a>
        <a class="btn btn-secondary" href="{profiles_href}">{html.escape(s["cta_profiles"])}</a>
      </div>
      <p style="margin-top:1rem;"><a href="{HACS_REDIRECT_URL}"><img src="{HACS_BADGE_URL}" alt="Open AutoEqualizer in My Home Assistant HACS" loading="lazy"></a></p>
    </div>

    <section>
      <h2>{html.escape(s["compare_title"])}</h2>
      <div class="table-wrap">
        <table>
          <thead><tr><th>{html.escape(s["compare_headers"][0])}</th><th>{html.escape(s["compare_headers"][1])}</th><th>{html.escape(s["compare_headers"][2])}</th></tr></thead>
          <tbody>{comp_rows}</tbody>
        </table>
      </div>
    </section>

    <section>
      <h2>{html.escape(s["models_section_title"])}</h2>
      <p>{html.escape(s["models_section_lead"])}</p>
      <div class="grid">{model_cards}</div>
    </section>

    <section>
      <h2>{html.escape(s["guides_section_title"])}</h2>
      <div class="grid">{guide_cards}</div>
    </section>

    <section>
      <h2>{html.escape(s["entities_title"])}</h2>
      <div class="table-wrap"><table><tbody>{entity_rows}</tbody></table></div>
    </section>

    {_render_faqs(lang, s["home_faqs"])}
    """

    ld_items: list[dict[str, Any]] = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": "AutoEqualizer for Home Assistant",
            "url": _abs_url(base_url, path),
            "inLanguage": lang,
        },
        {
            "@context": "https://schema.org",
            "@type": "SoftwareApplication",
            "name": "AutoEqualizer for Home Assistant",
            "applicationCategory": "HomeAutomationApplication",
            "operatingSystem": "Home Assistant >= 2025.8.0 (HACS)",
            "softwareVersion": str(
                json.loads(
                    (
                        ROOT / "custom_components" / "auto_equalizer" / "manifest.json"
                    ).read_text(encoding="utf-8")
                )["version"]
            ),
            "license": "https://www.gnu.org/licenses/gpl-3.0.html",
            "url": _abs_url(base_url, path),
            "downloadUrl": REPO_URL,
            "codeRepository": REPO_URL,
            "description": s["home_description"],
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        },
        _faq_ld(s["home_faqs"]),
    ]
    return _render_page(
        base_url=base_url,
        base_path=base_path,
        lang=lang,
        canonical_path=path,
        alt_en_path=en_path,
        alt_fr_path=fr_path,
        title=s["home_title"],
        description=s["home_description"],
        body_html=body,
        json_ld_items=ld_items,
        gsc_token=gsc_token,
    )


def _build_model(
    model: ModelContent, lang: str, base_url: str, base_path: str, gsc_token: str
) -> str:
    s = UI[lang]
    path = model.en_path if lang == "en" else model.fr_path
    home_path = "/en/" if lang == "en" else "/fr/"
    title = model.en_title if lang == "en" else model.fr_title
    desc = model.en_description if lang == "en" else model.fr_description
    h1 = model.en_h1 if lang == "en" else model.fr_h1
    intro = model.en_intro if lang == "en" else model.fr_intro
    notes = model.en_acoustic_notes if lang == "en" else model.fr_acoustic_notes
    faqs = model.en_faqs if lang == "en" else model.fr_faqs

    notes_html = "".join(f"<li>{html.escape(n)}</li>" for n in notes)
    sibling_cards = "".join(
        f'<a class="card" href="{_prefix_path(base_path, MODELS_BY_SLUG[sib].en_path if lang == "en" else MODELS_BY_SLUG[sib].fr_path)}">'
        f"<h3>{html.escape(MODELS_BY_SLUG[sib].display_name)}</h3>"
        f"<p>{html.escape(MODELS_BY_SLUG[sib].channels)} · <code>{MODELS_BY_SLUG[sib].hardware_tier}</code></p></a>"
        for sib in model.siblings
    )
    tier_note = ""
    if model.secondary_tier:
        msg = (
            f"MK2 uses the <code>{model.hardware_tier}</code> tier (shown below). "
            f'MK1 (10" sub) owners should select <code>{model.secondary_tier}</code> in Options.'
            if lang == "en"
            else f"La MK2 utilise la classe <code>{model.hardware_tier}</code> (affichée ci-dessous). "
            f'La MK1 (caisson 10") doit sélectionner <code>{model.secondary_tier}</code> dans les options.'
        )
        tier_note = f'<div class="note-box">{msg}</div>'

    howto_title = (
        f"How to Automate {model.display_name} EQ in Home Assistant"
        if lang == "en"
        else f"Comment automatiser l'EQ de la {model.display_name} sous Home Assistant"
    )
    howto_steps = (
        [
            "Install SH1FT-W/jbl-bar via HACS and pair your soundbar locally.",
            "Install AutoEqualizer via HACS and restart Home Assistant.",
            f"Select your JBL Bar, source media players, ai_task entity, and hardware profile '{model.hardware_tier}'.",
            "Keep dry_run ON while verifying decisions, then switch dry_run OFF for live 7-band EQ updates.",
        ]
        if lang == "en"
        else [
            "Installez SH1FT-W/jbl-bar via HACS et associez votre barre en local.",
            "Installez AutoEqualizer via HACS puis redémarrez Home Assistant.",
            f"Sélectionnez votre barre JBL, vos media_player, l'entité ai_task et le profil '{model.hardware_tier}'.",
            "Vérifiez les décisions en dry_run puis désactivez-le pour piloter l'EQ en direct.",
        ]
    )
    steps_html = "".join(f"<li>{html.escape(step)}</li>" for step in howto_steps)

    body = f"""
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="{_prefix_path(base_path, home_path)}">Home Assistant</a> / {html.escape(model.display_name)}
    </nav>
    <div class="hero">
      <div class="badge-row">
        <span class="badge">{html.escape(model.channels)}</span>
        <span class="badge">{html.escape(model.subwoofer_spec)}</span>
        <span class="badge">tier: {model.hardware_tier}</span>
      </div>
      <h1>{html.escape(h1)}</h1>
      <p class="lead">{html.escape(intro)}</p>
      <div class="cta-row">
        <a class="btn btn-primary" href="{HACS_REDIRECT_URL}">{html.escape(s["cta_hacs"])}</a>
        <a class="btn btn-secondary" href="{_prefix_path(base_path, "/en/profiles/" if lang == "en" else "/fr/profils/")}">{html.escape(s["cta_profiles"])}</a>
      </div>
    </div>

    {tier_note}

    <section>
      <h2>{html.escape(TIER_LABELS[lang][model.hardware_tier])}</h2>
      {_render_eq_section(lang, model.hardware_tier, show_tier_tabs=bool(model.secondary_tier))}
    </section>

    <section>
      <h2>{"Acoustic Tuning Notes" if lang == "en" else "Notes d’optimisation acoustique"}</h2>
      <ul>{notes_html}</ul>
    </section>

    <section>
      <h2>{html.escape(howto_title)}</h2>
      <ol>{steps_html}</ol>
    </section>

    {_render_faqs(lang, faqs)}

    <section>
      <h2>{"Compare Other JBL Bar Models" if lang == "en" else "Comparer avec les autres modèles JBL Bar"}</h2>
      <div class="grid">{sibling_cards}</div>
    </section>
    """

    ld_items: list[dict[str, Any]] = [
        _breadcrumb_ld(
            base_url, [("AutoEqualizer", home_path), (model.display_name, path)]
        ),
        {
            "@context": "https://schema.org",
            "@type": "HowTo",
            "name": howto_title,
            "description": desc,
            "step": [
                {"@type": "HowToStep", "position": idx, "name": step, "text": step}
                for idx, step in enumerate(howto_steps, start=1)
            ],
        },
        _faq_ld(faqs),
    ]
    return _render_page(
        base_url=base_url,
        base_path=base_path,
        lang=lang,
        canonical_path=path,
        alt_en_path=model.en_path,
        alt_fr_path=model.fr_path,
        title=title,
        description=desc,
        body_html=body,
        json_ld_items=ld_items,
        gsc_token=gsc_token,
    )


def _build_guide(
    guide: GuidePage, lang: str, base_url: str, base_path: str, gsc_token: str
) -> str:
    s = UI[lang]
    path = guide.en_path if lang == "en" else guide.fr_path
    home_path = "/en/" if lang == "en" else "/fr/"
    title = guide.en_title if lang == "en" else guide.fr_title
    desc = guide.en_description if lang == "en" else guide.fr_description
    h1 = guide.en_h1 if lang == "en" else guide.fr_h1
    lead = guide.en_lead if lang == "en" else guide.fr_lead
    sections = guide.en_sections if lang == "en" else guide.fr_sections
    faqs = guide.en_faqs if lang == "en" else guide.fr_faqs

    sec_html = []
    for sec in sections:
        paras = "".join(f"<p>{html.escape(p)}</p>" for p in sec.paragraphs)
        bullets = (
            f"<ul>{''.join(f'<li>{html.escape(b)}</li>' for b in sec.bullets)}</ul>"
            if sec.bullets
            else ""
        )
        code = (
            f'<pre><code class="lang-{sec.code_lang}">{html.escape(sec.code_block)}</code></pre>'
            if sec.code_block
            else ""
        )
        sec_html.append(
            f"<section><h2>{html.escape(sec.heading)}</h2>{paras}{bullets}{code}</section>"
        )

    body = f"""
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="{_prefix_path(base_path, home_path)}">AutoEqualizer</a> / {html.escape(guide.en_nav_label if lang == "en" else guide.fr_nav_label)}
    </nav>
    <div class="hero">
      <h1>{html.escape(h1)}</h1>
      <p class="lead">{html.escape(lead)}</p>
      <div class="cta-row">
        <a class="btn btn-primary" href="{HACS_REDIRECT_URL}">{html.escape(s["cta_hacs"])}</a>
        <a class="btn btn-secondary" href="{REPO_URL}">{html.escape(s["cta_github"])}</a>
      </div>
    </div>
    {"".join(sec_html)}
    {_render_faqs(lang, faqs) if faqs else ""}
    """

    ld_items: list[dict[str, Any]] = [
        _breadcrumb_ld(
            base_url,
            [
                ("AutoEqualizer", home_path),
                (guide.en_nav_label if lang == "en" else guide.fr_nav_label, path),
            ],
        ),
        {
            "@context": "https://schema.org",
            "@type": guide.schema_type,
            "headline" if guide.schema_type == "TechArticle" else "name": h1,
            "description": desc,
            "url": _abs_url(base_url, path),
            "inLanguage": lang,
        },
    ]
    if faqs:
        ld_items.append(_faq_ld(faqs))

    return _render_page(
        base_url=base_url,
        base_path=base_path,
        lang=lang,
        canonical_path=path,
        alt_en_path=guide.en_path,
        alt_fr_path=guide.fr_path,
        title=title,
        description=desc,
        body_html=body,
        json_ld_items=ld_items,
        gsc_token=gsc_token,
    )


def _build_profiles(lang: str, base_url: str, base_path: str, gsc_token: str) -> str:
    s = UI[lang]
    en_path, fr_path = "/en/profiles/", "/fr/profils/"
    path = en_path if lang == "en" else fr_path
    home_path = "/en/" if lang == "en" else "/fr/"
    title = (
        "All 14 JBL Bar 7-Band EQ Profiles — AutoEqualizer Reference"
        if lang == "en"
        else "Les 14 profils EQ 7 bandes JBL Bar — Référence AutoEqualizer"
    )
    desc = (
        "Browse all 14 calibrated 7-band EQ curves across subwoofer, flagship, and compact "
        "JBL Bar tiers: classical, jazz, rock, hip-hop, podcast, night, and cinema."
        if lang == "en"
        else "Explorez les 14 courbes EQ 7 bandes calibrées pour JBL Bar (subwoofer, flagship, "
        "compact) : classique, jazz, rock, hip-hop, podcast, nuit et cinéma."
    )
    h1 = (
        "Complete 14-Profile 7-Band EQ Catalog for JBL Bar Soundbars"
        if lang == "en"
        else "Catalogue complet des 14 profils EQ 7 bandes pour JBL Bar"
    )
    lead = (
        "Every curve below is loaded directly from AutoEqualizer's source code (profiles.py) "
        'and tailored for three JBL One hardware tiers: Subwoofer (10"), Flagship (12" / dual-8"), '
        "and Compact (Bar 300)."
        if lang == "en"
        else "Chaque courbe ci-dessous est générée directement depuis le code source d'AutoEqualizer "
        '(profiles.py) pour les 3 classes matérielles JBL One : Subwoofer (10"), Flagship (12" / dual-8") '
        "et Compact (Bar 300)."
    )

    body = f"""
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="{_prefix_path(base_path, home_path)}">AutoEqualizer</a> / {html.escape("Profiles" if lang == "en" else "Profils")}
    </nav>
    <div class="hero">
      <h1>{html.escape(h1)}</h1>
      <p class="lead">{html.escape(lead)}</p>
      <div class="cta-row">
        <a class="btn btn-primary" href="{HACS_REDIRECT_URL}">{html.escape(s["cta_hacs"])}</a>
      </div>
    </div>
    <section>
      <h2>{"Compare Hardware Tiers Interactively" if lang == "en" else "Comparateur interactif par classe matérielle"}</h2>
      {_render_eq_section(lang, "subwoofer", show_tier_tabs=True)}
    </section>
    <section>
      <h2>{html.escape(TIER_LABELS[lang]["flagship"])}</h2>
      {_render_eq_section(lang, "flagship", default_profile="jazz_acoustic")}
    </section>
    <section>
      <h2>{html.escape(TIER_LABELS[lang]["compact"])}</h2>
      {_render_eq_section(lang, "compact", default_profile="pop_vocal")}
    </section>
    """

    ld_items: list[dict[str, Any]] = [
        _breadcrumb_ld(base_url, [("AutoEqualizer", home_path), ("Profiles", path)]),
        {
            "@context": "https://schema.org",
            "@type": "Dataset",
            "name": h1,
            "description": desc,
            "url": _abs_url(base_url, path),
            "license": "https://www.gnu.org/licenses/gpl-3.0.html",
            "inLanguage": lang,
        },
    ]
    return _render_page(
        base_url=base_url,
        base_path=base_path,
        lang=lang,
        canonical_path=path,
        alt_en_path=en_path,
        alt_fr_path=fr_path,
        title=title,
        description=desc,
        body_html=body,
        json_ld_items=ld_items,
        gsc_token=gsc_token,
    )


def _build_root_index(base_url: str, base_path: str, gsc_token: str = "") -> str:
    en_href = _prefix_path(base_path, "/en/")
    fr_href = _prefix_path(base_path, "/fr/")
    gsc_meta = (
        f'\n  <meta name="google-site-verification" content="{html.escape(gsc_token)}">'
        if gsc_token
        else ""
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>AutoEqualizer for Home Assistant — AI 7-Band EQ for JBL Bar</title>
  <meta name="description" content="Official AutoEqualizer documentation, 7-band EQ guides for JBL Bar 300/500/700/800/1000/1300/1300X, and HACS setup in English and French.">{gsc_meta}
  <link rel="canonical" href="{_abs_url(base_url, "/en/")}">
  <link rel="alternate" hreflang="en" href="{_abs_url(base_url, "/en/")}">
  <link rel="alternate" hreflang="fr" href="{_abs_url(base_url, "/fr/")}">
  <link rel="alternate" hreflang="x-default" href="{_abs_url(base_url, "/en/")}">
  <link rel="icon" type="image/png" href="{_prefix_path(base_path, "/assets/icon.png")}">
  <meta http-equiv="refresh" content="0; url={en_href}">
  <link rel="stylesheet" href="{_prefix_path(base_path, "/assets/style.css")}">
</head>
<body class="lang-landing">
  <main class="card">
    <img src="{_prefix_path(base_path, "/assets/icon.png")}" alt="AutoEqualizer" width="64" height="64">
    <h1>AutoEqualizer for Home Assistant</h1>
    <p>AI 7-band automatic equalizer for JBL Bar (JBL One series) soundbars.</p>
    <div class="cta-row" style="justify-content:center; margin-top:1rem;">
      <a class="btn btn-primary" href="{en_href}">English</a>
      <a class="btn btn-secondary" href="{fr_href}">Français</a>
    </div>
  </main>
</body>
</html>
"""


def _build_sitemap(base_url: str, pairs: list[tuple[str, str]]) -> str:
    today = date.today().isoformat()
    urls = []
    for en_p, fr_p in pairs:
        en_abs = _abs_url(base_url, en_p)
        fr_abs = _abs_url(base_url, fr_p)
        for loc in (en_abs, fr_abs):
            urls.append(
                f"  <url>\n"
                f"    <loc>{loc}</loc>\n"
                f"    <lastmod>{today}</lastmod>\n"
                f'    <xhtml:link rel="alternate" hreflang="en" href="{en_abs}"/>\n'
                f'    <xhtml:link rel="alternate" hreflang="fr" href="{fr_abs}"/>\n'
                f'    <xhtml:link rel="alternate" hreflang="x-default" href="{en_abs}"/>\n'
                f"  </url>"
            )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )


def _build_robots(base_url: str) -> str:
    return (
        "User-agent: *\nAllow: /\n\n"
        "User-agent: Googlebot\nAllow: /\n\n"
        "User-agent: Bingbot\nAllow: /\n\n"
        "User-agent: OAI-SearchBot\nAllow: /\n\n"
        "User-agent: PerplexityBot\nAllow: /\n\n"
        "User-agent: ClaudeBot\nAllow: /\n\n"
        f"Sitemap: {_abs_url(base_url, '/sitemap.xml')}\n"
    )


def _build_llms_txt(base_url: str, *, full: bool = False) -> str:
    lines = [
        "# AutoEqualizer for Home Assistant",
        "",
        "> Open-source (GPL-3.0-or-later) Home Assistant custom integration (HACS) that automatically",
        "> adapts the 7-band equalizer of JBL Bar (JBL One series: 300, 500, 700, 800, 1000, 1300,",
        "> 1300X MK1 & MK2) soundbars via SH1FT-W/jbl-bar using Home Assistant's native",
        "> ai_task.generate_data action (local Ollama or cloud LLMs).",
        "",
        f"- Repository: {REPO_URL}",
        f"- Documentation: {_abs_url(base_url, '/en/')}",
        f"- Dependency: {JBL_BAR_REPO_URL}",
        f"- One-click HACS install: {HACS_REDIRECT_URL}",
        "",
        "## Core Links",
        f"- [English Home]({_abs_url(base_url, '/en/')})",
        f"- [French Home]({_abs_url(base_url, '/fr/')})",
        f"- [All 14 EQ Profiles]({_abs_url(base_url, '/en/profiles/')})",
        f"- [ai_task & Ollama Guide]({_abs_url(base_url, '/en/home-assistant-ai-task-ollama-eq/')})",
        f"- [Smart Mode Music vs Movie]({_abs_url(base_url, '/en/jbl-bar-smart-mode-music-vs-movie/')})",
        f"- [Spotify, AirPlay & Chromecast Setup]({_abs_url(base_url, '/en/spotify-airplay-chromecast-jbl-bar/')})",
        "",
        "## JBL Bar Model EQ Guides",
    ]
    for m in MODELS:
        lines.append(
            f"- [{m.display_name} EQ Settings]({_abs_url(base_url, m.en_path)}) (tier: {m.hardware_tier})"
        )

    if full:
        lines.append("")
        lines.append(
            "## Exact 7-Band EQ Profiles (125 / 250 / 500 / 1000 / 2000 / 4000 / 8000 Hz, dB)"
        )
        for tier_name, tier_profiles in TIER_MAPS.items():
            lines.append("")
            lines.append(f"### Tier: {tier_name}")
            for pid, data in tier_profiles.items():
                vals = ", ".join(_fmt_db(g) for g in data["gains"])
                lines.append(f"- `{pid}` (smart_mode={data['smart_mode']}): [{vals}]")
    return "\n".join(lines) + "\n"


def build_site(
    output_dir: Path, base_url: str = DEFAULT_BASE_URL, gsc_token: str = ""
) -> None:
    """Generate the complete bilingual static SEO site."""
    base_url = base_url.rstrip("/")
    from urllib.parse import urlparse

    base_path = urlparse(base_url).path.rstrip("/")

    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    assets_dir = output_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    for src in STATIC_DIR.iterdir():
        if src.is_file():
            shutil.copy2(src, assets_dir / src.name)
    if BRAND_ICON.exists():
        shutil.copy2(BRAND_ICON, assets_dir / "icon.png")

    def _write(rel_path: str, content: str) -> None:
        target = output_dir / rel_path.lstrip("/")
        if rel_path.endswith("/"):
            target = target / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    hreflang_pairs: list[tuple[str, str]] = [
        ("/en/", "/fr/"),
        ("/en/profiles/", "/fr/profils/"),
    ]

    _write("/", _build_root_index(base_url, base_path, gsc_token))
    _write("/en/", _build_home("en", base_url, base_path, gsc_token))
    _write("/fr/", _build_home("fr", base_url, base_path, gsc_token))
    _write("/en/profiles/", _build_profiles("en", base_url, base_path, gsc_token))
    _write("/fr/profils/", _build_profiles("fr", base_url, base_path, gsc_token))

    for model in MODELS:
        hreflang_pairs.append((model.en_path, model.fr_path))
        _write(model.en_path, _build_model(model, "en", base_url, base_path, gsc_token))
        _write(model.fr_path, _build_model(model, "fr", base_url, base_path, gsc_token))

    for guide in GUIDES:
        hreflang_pairs.append((guide.en_path, guide.fr_path))
        _write(guide.en_path, _build_guide(guide, "en", base_url, base_path, gsc_token))
        _write(guide.fr_path, _build_guide(guide, "fr", base_url, base_path, gsc_token))

    _write("/sitemap.xml", _build_sitemap(base_url, hreflang_pairs))
    _write("/robots.txt", _build_robots(base_url))
    _write("/llms.txt", _build_llms_txt(base_url, full=False))
    _write("/llms-full.txt", _build_llms_txt(base_url, full=True))
    _write("/.nojekyll", "")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build AutoEqualizer static SEO site.")
    parser.add_argument("--output", type=Path, default=ROOT / "site_dist")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    args = parser.parse_args()
    gsc_token = os.environ.get("GSC_VERIFICATION_TOKEN", "").strip()
    build_site(args.output, base_url=args.base_url, gsc_token=gsc_token)
    print(f"Built SEO site in {args.output} ({args.base_url})")


if __name__ == "__main__":
    main()
