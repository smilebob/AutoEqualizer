"""Automated SEO verification tests for the generated static site."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

import pytest

from custom_components.auto_equalizer.const import EQ_BANDS, ProfileId
from custom_components.auto_equalizer.profiles import (
    COMPACT_PROFILES,
    DEFAULT_PROFILES,
    FLAGSHIP_PROFILES,
)

_SITE_DIR = Path(__file__).resolve().parent.parent / "site"
if str(_SITE_DIR) not in sys.path:
    sys.path.insert(0, str(_SITE_DIR))

_BUILD_SPEC = importlib.util.spec_from_file_location(
    "_ae_site_build", _SITE_DIR / "build.py"
)
assert _BUILD_SPEC and _BUILD_SPEC.loader
_BUILD_MOD = importlib.util.module_from_spec(_BUILD_SPEC)
_BUILD_SPEC.loader.exec_module(_BUILD_MOD)

DEFAULT_BASE_URL = _BUILD_MOD.DEFAULT_BASE_URL
build_site = _BUILD_MOD.build_site
GUIDES = _BUILD_MOD.GUIDES
MODELS = _BUILD_MOD.MODELS

TITLE_RE = re.compile(r"<title>(.*?)</title>", re.DOTALL)
DESC_RE = re.compile(r'<meta name="description" content="([^"]*)"')
CANONICAL_RE = re.compile(r'<link rel="canonical" href="([^"]+)"')
HREFLANG_RE = re.compile(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"')
JSON_LD_RE = re.compile(
    r'<script type="application/ld\+json">(.*?)</script>', re.DOTALL
)
HREF_RE = re.compile(r'href="([^"]+)"')


@pytest.fixture(scope="module")
def built_site(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out_dir = tmp_path_factory.mktemp("site_dist")
    build_site(out_dir, base_url=DEFAULT_BASE_URL)
    return out_dir


def _expected_bilingual_pages() -> list[tuple[str, str]]:
    pairs = [("/en/", "/fr/"), ("/en/profiles/", "/fr/profils/")]
    pairs.extend((m.en_path, m.fr_path) for m in MODELS)
    pairs.extend((g.en_path, g.fr_path) for g in GUIDES)
    return pairs


def test_core_artifacts_exist(built_site: Path) -> None:
    assert (built_site / "index.html").is_file()
    assert (built_site / "sitemap.xml").is_file()
    assert (built_site / "robots.txt").is_file()
    assert (built_site / "llms.txt").is_file()
    assert (built_site / "llms-full.txt").is_file()
    assert (built_site / ".nojekyll").is_file()
    assert (built_site / "assets" / "style.css").is_file()
    assert (built_site / "assets" / "eq-visualizer.js").is_file()
    assert (built_site / "assets" / "icon.png").is_file()
    assert (built_site / "assets" / "og-default.png").is_file()

    robots = (built_site / "robots.txt").read_text(encoding="utf-8")
    assert f"Sitemap: {DEFAULT_BASE_URL}/sitemap.xml" in robots
    assert "OAI-SearchBot" in robots
    assert "PerplexityBot" in robots


def test_titles_descriptions_canonicals_hreflang_and_json_ld(built_site: Path) -> None:
    seen_titles: set[str] = set()
    seen_descriptions: set[str] = set()
    base_path = urlparse(DEFAULT_BASE_URL).path.rstrip("/")

    for en_path, fr_path in _expected_bilingual_pages():
        for lang, path in (("en", en_path), ("fr", fr_path)):
            html_file = built_site / path.lstrip("/") / "index.html"
            assert html_file.is_file(), f"Missing page: {html_file}"
            content = html_file.read_text(encoding="utf-8")

            title_match = TITLE_RE.search(content)
            assert title_match, f"Missing title in {path}"
            title = title_match.group(1).strip()
            assert 25 <= len(title) <= 70, (
                f"Bad title len ({len(title)}) in {path}: {title}"
            )
            assert title not in seen_titles, f"Duplicate title: {title}"
            seen_titles.add(title)

            desc_match = DESC_RE.search(content)
            assert desc_match, f"Missing meta description in {path}"
            desc = desc_match.group(1).strip()
            assert 90 <= len(desc) <= 170, (
                f"Bad desc len ({len(desc)}) in {path}: {desc}"
            )
            assert desc not in seen_descriptions, f"Duplicate description: {desc}"
            seen_descriptions.add(desc)

            can_match = CANONICAL_RE.search(content)
            assert can_match, f"Missing canonical in {path}"
            assert can_match.group(1) == f"{DEFAULT_BASE_URL}{path}"

            alts = dict(HREFLANG_RE.findall(content))
            assert alts.get("en") == f"{DEFAULT_BASE_URL}{en_path}"
            assert alts.get("fr") == f"{DEFAULT_BASE_URL}{fr_path}"
            assert alts.get("x-default") == f"{DEFAULT_BASE_URL}{en_path}"
            assert f'lang="{lang}"' in content

            ld_blocks = JSON_LD_RE.findall(content)
            assert ld_blocks, f"Missing JSON-LD in {path}"
            for raw_ld in ld_blocks:
                parsed = json.loads(raw_ld)
                assert parsed.get("@context") == "https://schema.org"
                assert parsed.get("@type")

            for href in HREF_RE.findall(content):
                if href.startswith(f"{base_path}/"):
                    rel = href.removeprefix(f"{base_path}/")
                    target = built_site / rel
                    if href.endswith("/"):
                        target = target / "index.html"
                    assert target.is_file(), f"Broken internal link {href} in {path}"


def test_sitemap_contains_all_bilingual_urls(built_site: Path) -> None:
    xml_text = (built_site / "sitemap.xml").read_text(encoding="utf-8")
    root = ET.fromstring(xml_text)
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = {el.text for el in root.findall("sm:url/sm:loc", ns)}
    expected = {
        f"{DEFAULT_BASE_URL}{p}" for pair in _expected_bilingual_pages() for p in pair
    }
    assert locs == expected


def test_model_pages_match_profiles_py(built_site: Path) -> None:
    tier_lookup = {
        "subwoofer": DEFAULT_PROFILES,
        "flagship": FLAGSHIP_PROFILES,
        "compact": COMPACT_PROFILES,
    }
    for model in MODELS:
        profiles = tier_lookup[model.hardware_tier]
        classical = profiles[ProfileId.CLASSICAL_ORCHESTRAL]
        expected_125 = f"{classical.bands_db[EQ_BANDS[0]]:+.1f}"
        en_html = (built_site / model.en_path.lstrip("/") / "index.html").read_text(
            encoding="utf-8"
        )
        assert expected_125 in en_html, (
            f"Model {model.slug} missing 125 Hz gain {expected_125} from profiles.py"
        )
