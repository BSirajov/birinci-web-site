#!/usr/bin/env python3
"""Build a local publish tree in deployment/ (gitignored)."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_info import write_build_info  # noqa: E402
from unpublished_stories import UNPUBLISHED_STEMS  # noqa: E402
from i18n_config import SUPPORTED_LANGS  # noqa: E402
from legal_visibility import (  # noqa: E402
    LEGAL_PAGE_FILES,
    find_legal_leaks,
    hide_legal,
    legal_htaccess_rules,
)
from publish_policy import (  # noqa: E402
    AUTHORING_JUNK_IGNORE_PATTERNS,
    OMIT_AUDIO_FROM_PUBLISH,
    PUBLISH_DISCOVERIES_ENV,
    SHOW_LEGAL_ENV,
    publish_discoveries_enabled,
    show_legal_enabled,
)

DEPLOY = ROOT / "deployment"
LANGS = SUPPORTED_LANGS
COPY_DIRS = ("assets", "categories")
CONTENT_DIRS = ("wisdom-stories", "discovery-articles")
OPTIONAL_PAGE_DIRS = ("about", "discoveries", "stories", "authors", "atamin-sesi")
OPTIONAL_DIRS = ("data",)
COPY_FILES = (
    "index.html",
    "user-manual.html",
    "sitemap.html",
    "feedback.html",
    "privacy-notice.html",
    "terms-of-use.html",
    "cookie-policy.html",
    "legal-notice.html",
    "mail-feedback.php",
)

# Discoveries is authored but not public yet: the publish tree leaves it out
# unless asked for it. The locale trees themselves always keep the section, so
# development keeps serving it from az/, en/, ru/, ky/ as usual.
DISCOVERY_LOCALE_DIRS = ("discoveries", "discovery-articles")
DISCOVERY_ONLY_ASSETS = (
    "assets/discovery-compare.js",
)

# Word/PDF sources are local authoring inputs — never publish them.
# Comparison reports, dated Stories_25.08* folders, zips, and desktop.ini are
# authoring junk (see AUTHORING_JUNK_IGNORE_PATTERNS in publish_policy).
# Audio media (MP3s and audio/ trees under wisdom-stories / discovery-articles)
# stays in locale trees for local work but is omitted from deployment/ while
# OMIT_AUDIO_FROM_PUBLISH is True (listen UI gated off until copy is ready).
_IGNORE_PUBLISH_PATTERNS = [
    # Retained locally for possible restoration, never published.
    *(stem + ".*" for stem in sorted(UNPUBLISHED_STEMS)),
    "story-sources.js",
    "*.tmp", "*.TMP", "*.bak", "*.BAK", "*.orig", "*.swp",
    "*.pdf",
    "*.PDF",
    "*.docx",
    "*.DOCX",
    "*.md",
    "*.MD",
    "Age10-14*",
    *AUTHORING_JUNK_IGNORE_PATTERNS,
]
if OMIT_AUDIO_FROM_PUBLISH:
    _IGNORE_PUBLISH_PATTERNS.extend(
        (
            "tts-proxy.js",
            "audio",
            "*.mp3",
            "*.MP3",
            "*.ogg",
            "*.OGG",
            "*.wav",
            "*.WAV",
            "*.m4a",
            "*.M4A",
            "*.aac",
            "*.AAC",
            "*.flac",
            "*.FLAC",
        )
    )
IGNORE_PUBLISH = shutil.ignore_patterns(*_IGNORE_PUBLISH_PATTERNS)
AUDIO_MEDIA_SUFFIXES = frozenset(
    {".mp3", ".ogg", ".wav", ".m4a", ".aac", ".flac"}
)
# Production story video. Authoring leftovers in the same folder stay local.
STORY_VIDEO_NAME = "stay-calm-arif.mp4"


def ignore_publish(directory: str, names: list[str]) -> set[str]:
    """Skip authoring junk, Archive clips, and non-production story-video files."""
    ignored = set(IGNORE_PUBLISH(directory, names))
    ignored.update(name for name in names if name.lower() in {"archive"})
    ignored.update(name for name in names if Path(name).suffix.lower() == ".xlsx")
    folder = Path(directory)
    if folder.name.lower() == "video" and folder.parent.name == "wisdom-stories":
        ignored.update(
            name
            for name in names
            if name not in ignored and name != STORY_VIDEO_NAME
        )
    return ignored


def copy_private() -> None:
    """Publish the abuse list. Copy a Turnstile config only when one exists locally."""
    src = ROOT / "private"
    if not (src / "abuse-terms.json").is_file():
        raise SystemExit("Missing private/abuse-terms.json")
    dst = DEPLOY / "private"
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src / "abuse-terms.json", dst / "abuse-terms.json")
    secret = src / "turnstile.json"
    if secret.is_file():
        shutil.copy2(secret, dst / "turnstile.json")


def copy_locale(lang: str, *, publish_discoveries: bool, publish_legal: bool) -> None:
    src_root = ROOT / lang
    if not (src_root / "index.html").is_file():
        raise SystemExit(f"Missing {lang}/index.html — run tools/build_website.py first.")
    dst = DEPLOY / lang
    dst.mkdir(parents=True)
    for name in COPY_FILES:
        if not publish_legal and name in LEGAL_PAGE_FILES:
            continue
        src = src_root / name
        if src.is_file():
            shutil.copy2(src, dst / name)
    for name in COPY_DIRS:
        src = src_root / name
        if not src.is_dir():
            raise SystemExit(f"Missing required folder: {src}")
        shutil.copytree(src, dst / name, ignore=ignore_publish)
    for group in (CONTENT_DIRS, OPTIONAL_PAGE_DIRS, OPTIONAL_DIRS):
        for name in group:
            if not publish_discoveries and name in DISCOVERY_LOCALE_DIRS:
                continue
            src = src_root / name
            if src.is_dir():
                shutil.copytree(src, dst / name, ignore=ignore_publish)


_NAV_LINK_RE = re.compile(
    r'[ \t]*<a class="primary-nav__link[^"]*" href="[^"]*discoveries-and-inventions\.html"'
    r"[^>]*>.*?</a>\n?",
    re.S,
)
_ROOT_CARD_RE = re.compile(
    r'[ \t]*<a class="cat-card page-card root-entry-card" data-root-entry="discoveries"'
    r"[^>]*>.*?</a>\n?",
    re.S,
)
_SITEMAP_CARD_RE = re.compile(
    r'\s*<a class="sitemap-card[^"]*sitemap-card--discoveries[^"]*"[^>]*>.*?</a>',
    re.S,
)
_SITEMAP_CHIP_RE = re.compile(
    r'\s*<a class="sitemap-jump__chip[^"]*sitemap-jump__chip--discoveries[^"]*"[^>]*>.*?</a>',
    re.S,
)
_SITEMAP_SECTION_RE = re.compile(
    r'[ \t]*<section class="sitemap-section[^"]*sitemap-section--discoveries[^"]*"'
    r".*?</section>\n?",
    re.S,
)
_SITEMAP_TOOLS_CHIP_RE = re.compile(
    r'\s*<a class="sitemap-jump__chip[^"]*sitemap-jump__chip--tools[^"]*"[^>]*>.*?</a>',
    re.S,
)
_SITEMAP_COMPARE_DISC_LI_RE = re.compile(
    r'\s*<li><a href="[^"]*discoveries/compare\.html"[^>]*>.*?</a></li>',
    re.S,
)
_SITEMAP_TOOLS_SECTION_RE = re.compile(
    r'[ \t]*<section class="sitemap-section[^"]*sitemap-section--tools[^"]*"'
    r".*?</section>\n?",
    re.S,
)
_ROOT_ENTRY_I18N_RE = re.compile(
    r'(<script type="application/json" id="root-entry-i18n">)(.*?)(</script>)',
    re.S,
)
_SITEMAP_URL_RE = re.compile(r"\s*<url>.*?</url>", re.S)

# The publish tree must not link to, list, or contain the section. Class names
# under assets/inventions/ are shared page furniture (the catalogue toolbar and
# sidebar are used by the home, category and sitemap pages), so only routes and
# content folders count as a leak.
DISCOVERY_LEAK_MARKERS = (
    "discoveries/discoveries-and-inventions",
    "discoveries-and-inventions.html",
    "discoveries/compare",
    "discovery-articles/",
)
TEXT_SUFFIXES = frozenset({".html", ".htm", ".xml", ".txt", ".js", ".json", ".css"})

_DEV_EDIT_FLAG_RE = re.compile(
    r"(const\s+DEV_STORY_EDIT_BUILD_FLAG\s*=\s*)true(\s*;)",
    re.M,
)


def scrub_dev_story_edit(site_js: Path) -> None:
    """Force the in-page story editor off in the publish copy of site.js."""
    if not site_js.is_file():
        return
    text = site_js.read_text(encoding="utf-8")
    updated, n = _DEV_EDIT_FLAG_RE.subn(r"\1false\2", text, count=1)
    if n:
        site_js.write_text(updated, encoding="utf-8", newline="\n")
        print("dev-edit: disabled DEV_STORY_EDIT_BUILD_FLAG in deployment/assets/site.js")
    else:
        print("dev-edit: warning — DEV_STORY_EDIT_BUILD_FLAG not found to scrub")


def strip_root_entry_i18n(html: str) -> str:
    """Drop the Discoveries card and nav labels from the root language payload."""

    def _repl(match: re.Match[str]) -> str:
        data = json.loads(match.group(2))
        for entry in data.values():
            entry.pop("discoveries_label", None)
            entry.pop("discoveries_href", None)
            entry.get("cards", {}).pop("discoveries", None)
        payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        return f"{match.group(1)}{payload}{match.group(3)}"

    return _ROOT_ENTRY_I18N_RE.sub(_repl, html, count=1)


def hide_discoveries_html(html: str) -> str:
    html = _NAV_LINK_RE.sub("", html, count=1)
    html = _ROOT_CARD_RE.sub("", html, count=1)
    html = _SITEMAP_CHIP_RE.sub("", html, count=1)
    html = _SITEMAP_CARD_RE.sub("", html, count=1)
    html = _SITEMAP_SECTION_RE.sub("", html, count=1)
    html = _SITEMAP_COMPARE_DISC_LI_RE.sub("", html)
    # Drop the Tools jump chip / section when only discoveries-compare remained.
    if "discoveries/compare" not in html and "stories/compare.html" not in html:
        html = _SITEMAP_TOOLS_CHIP_RE.sub("", html, count=1)
        html = _SITEMAP_TOOLS_SECTION_RE.sub("", html, count=1)
    elif "discoveries/compare" not in html and 'sitemap-jump__chip--tools' in html:
        # Stories compare may remain; keep the Tools section, drop nothing else.
        pass
    if 'id="root-entry-i18n"' in html:
        html = strip_root_entry_i18n(html)
    # After Discoveries is removed, center the remaining Wisdom + About cards.
    if (
        'data-root-entry="discoveries"' not in html
        and 'class="cat-grid root-entry__grid"' in html
        and "root-entry__grid--centered-pair" not in html
    ):
        html = html.replace(
            'class="cat-grid root-entry__grid"',
            'class="cat-grid root-entry__grid root-entry__grid--centered-pair"',
            1,
        )
    return html


def hide_discoveries_sitemap(xml: str) -> str:
    return _SITEMAP_URL_RE.sub(
        lambda m: "" if "/discoveries/" in m.group(0) else m.group(0),
        xml,
    )


def hide_discoveries_i18n(js: str) -> str:
    """Drop Discoveries hrefs from locale i18n payloads in the publish tree."""
    prefix = "window.__BIRINCI_I18N__ = "
    if not js.startswith(prefix):
        return js
    raw = js[len(prefix) :].strip()
    if raw.endswith(";"):
        raw = raw[:-1]
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return js
    changed = False
    top_nav = data.get("top_nav")
    if isinstance(top_nav, list):
        filtered = [
            item
            for item in top_nav
            if not (
                isinstance(item, dict)
                and any(
                    marker in str(item.get("href") or "")
                    for marker in DISCOVERY_LEAK_MARKERS
                )
            )
        ]
        if len(filtered) != len(top_nav):
            data["top_nav"] = filtered
            changed = True
    for entry in (data.get("root_entries") or {}).values() if isinstance(data.get("root_entries"), dict) else ():
        if not isinstance(entry, dict):
            continue
        for key in ("discoveries_label", "discoveries_href"):
            if key in entry:
                entry.pop(key, None)
                changed = True
        cards = entry.get("cards")
        if isinstance(cards, dict) and "discoveries" in cards:
            cards.pop("discoveries", None)
            changed = True
    if not changed:
        # Still rewrite if any leak marker remains (defensive string scrub).
        payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        if not any(marker in payload for marker in DISCOVERY_LEAK_MARKERS):
            return js
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    for marker in DISCOVERY_LEAK_MARKERS:
        if marker in payload:
            payload = payload.replace(marker, "#")
    return f"{prefix}{payload};\n"


def hide_discoveries_site_js(js: str) -> str:
    """Neutralize Discoveries compare route literals in the publish copy of site.js."""
    if "discoveries/compare" not in js:
        return js
    # Discovery compare pages are not shipped; keep JS syntactically valid.
    return js.replace("discoveries/compare.html", "#").replace(
        "discoveries/compare", "#"
    )


def hide_discoveries(tree: Path) -> int:
    """Remove every public entry point to Discoveries from a publish tree."""
    edited = 0
    for rel in DISCOVERY_ONLY_ASSETS:
        path = tree / rel
        if path.is_file():
            path.unlink()
            edited += 1
    for path in sorted(tree.rglob("*.html")):
        text = path.read_text(encoding="utf-8")
        updated = hide_discoveries_html(text)
        if updated != text:
            path.write_text(updated, encoding="utf-8")
            edited += 1
    for path in sorted(tree.rglob("i18n.js")):
        text = path.read_text(encoding="utf-8")
        updated = hide_discoveries_i18n(text)
        if updated != text:
            path.write_text(updated, encoding="utf-8", newline="\n")
            edited += 1
    site_js = tree / "assets" / "site.js"
    if site_js.is_file():
        text = site_js.read_text(encoding="utf-8")
        updated = hide_discoveries_site_js(text)
        if updated != text:
            site_js.write_text(updated, encoding="utf-8", newline="\n")
            edited += 1
    sitemap = tree / "sitemap.xml"
    if sitemap.is_file():
        text = sitemap.read_text(encoding="utf-8")
        updated = hide_discoveries_sitemap(text)
        if updated != text:
            sitemap.write_text(updated, encoding="utf-8")
            edited += 1
    return edited


def find_discovery_leaks(tree: Path) -> list[tuple[str, str]]:
    leaks: list[tuple[str, str]] = []
    for path in sorted(tree.rglob("*")):
        rel = path.relative_to(tree).as_posix()
        if path.is_dir():
            if path.name in DISCOVERY_LOCALE_DIRS:
                leaks.append((rel, "published folder"))
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for marker in DISCOVERY_LEAK_MARKERS:
            if marker in text:
                leaks.append((rel, marker))
                break
    return leaks


# HTML stays fresh. Versioned static assets can be reused between page visits.
PRODUCTION_HTACCESS = """\
# Written by tools/build_deployment.py; runtime only.
# Missing addresses use the site page, not the host default.
ErrorDocument 404 /404.html
<IfModule mod_headers.c>
  Header always set X-Content-Type-Options "nosniff"
  Header always set Referrer-Policy "strict-origin-when-cross-origin"
  Header always set X-Frame-Options "SAMEORIGIN"
  Header always set Strict-Transport-Security "max-age=86400"
  Header always set Content-Security-Policy "default-src 'self'; base-uri 'self'; object-src 'none'; frame-ancestors 'self'; form-action 'self'; script-src 'self' 'unsafe-inline' https://challenges.cloudflare.com; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com data:; img-src 'self' data: blob:; connect-src 'self' https://challenges.cloudflare.com; frame-src 'self' https://challenges.cloudflare.com; worker-src 'self' blob:; upgrade-insecure-requests"
  <FilesMatch "\\.(html|htm)$">
    Header set Cache-Control "no-cache, no-store, must-revalidate"
    Header set Pragma "no-cache"
    Header set Expires "0"
  </FilesMatch>
  <FilesMatch "\\.(css|js|mjs|png|jpe?g|gif|webp|svg|ico|avif|woff2?|mp3)$">
    Header set Cache-Control "public, max-age=3600"
    Header set Cache-Control "public, max-age=31536000, immutable" "expr=%{QUERY_STRING} =~ m#(^|&)v=[A-Za-z0-9_-]+(&|$)#"
  </FilesMatch>
</IfModule>
<IfModule mod_expires.c>
  ExpiresActive Off
</IfModule>
# Feedback secrets and the abuse list are not pages.
<IfModule mod_authz_core.c>
  <Files "abuse-terms.json">
    Require all denied
  </Files>
  <Files "turnstile.json">
    Require all denied
  </Files>
</IfModule>
<IfModule mod_rewrite.c>
  RewriteEngine On
  RewriteRule (^|/)private(?:/|$) - [F]
</IfModule>
<Files "mail-feedback.php">
  LimitRequestBody 6291456
</Files>
<IfModule LiteSpeed>
  CacheDisable public /
  <Files "mail-feedback.php">
    LimitRequestBody 6291456
    php_value upload_max_filesize 5M
    php_value post_max_size 6M
    php_flag display_errors Off
  </Files>
</IfModule>
"""

_TEXT_STAMP_SUFFIXES = {".html", ".css", ".js"}


def fresh_cache_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")


def apply_deploy_cache_stamp(tree: Path, stamp: str) -> int:
    """Give this publish its own asset addresses so earlier copies are not reused."""
    import chrome_restore

    previous = chrome_restore.SITE_ASSET_VERSION
    previous_chrome = chrome_restore.SITE_CHROME_ASSET_VERSION
    chrome_restore.SITE_ASSET_VERSION = stamp
    chrome_restore.SITE_CHROME_ASSET_VERSION = stamp
    changed = 0
    try:
        for path in tree.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in _TEXT_STAMP_SUFFIXES:
                continue
            text = path.read_text(encoding="utf-8")
            updated = chrome_restore.pin_asset_versions(text)
            if path.suffix.lower() == ".css":
                updated = chrome_restore.stamp_css_image_urls(updated)
            if updated != text:
                path.write_text(updated, encoding="utf-8", newline="\n")
                changed += 1
    finally:
        chrome_restore.SITE_ASSET_VERSION = previous
        chrome_restore.SITE_CHROME_ASSET_VERSION = previous_chrome
    htaccess = PRODUCTION_HTACCESS
    if not show_legal_enabled():
        htaccess = PRODUCTION_HTACCESS.rstrip() + "\n" + legal_htaccess_rules()
    (tree / ".htaccess").write_text(htaccess, encoding="utf-8", newline="\n")
    return changed


def reset_deploy_dir(path: Path) -> None:
    """Remove a prior publish tree; on Windows keep the folder if it is locked open."""
    if not path.exists():
        path.mkdir(parents=True, exist_ok=True)
        return
    try:
        shutil.rmtree(path)
    except OSError:
        for child in path.iterdir():
            if child.is_dir():
                shutil.rmtree(child, ignore_errors=True)
            else:
                try:
                    child.unlink()
                except OSError:
                    pass
    path.mkdir(parents=True, exist_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--with-discoveries",
        action="store_true",
        help=(
            "publish the Discoveries and Inventions section "
            f"(also enabled by {PUBLISH_DISCOVERIES_ENV}=1)"
        ),
    )
    args = parser.parse_args()
    # CLI --with-discoveries forces on; otherwise honor BIRINCI_PUBLISH_DISCOVERIES.
    publish_discoveries = publish_discoveries_enabled(
        flag=True if args.with_discoveries else None
    )
    # Missing/unreadable BIRINCI_SHOW_LEGAL keeps legal pages out of production.
    publish_legal = show_legal_enabled()

    reset_deploy_dir(DEPLOY)

    for name in ("index.html", "robots.txt", "sitemap.xml", "404.html"):
        src = ROOT / name
        if src.is_file():
            shutil.copy2(src, DEPLOY / name)
    languages_json = ROOT / "languages.json"
    if languages_json.is_file():
        shutil.copy2(languages_json, DEPLOY / "languages.json")
    flags_dir = ROOT / "flags"
    if flags_dir.is_dir():
        shutil.copytree(flags_dir, DEPLOY / "flags")
    shared_assets = ROOT / "assets"
    if shared_assets.is_dir():
        shutil.copytree(shared_assets, DEPLOY / "assets", ignore=ignore_publish)
    scrub_dev_story_edit(DEPLOY / "assets" / "site.js")
    copy_private()

    for lang in LANGS:
        if not (ROOT / lang / "index.html").is_file():
            print(f"skip {lang}: missing {lang}/index.html")
            continue
        copy_locale(
            lang,
            publish_discoveries=publish_discoveries,
            publish_legal=publish_legal,
        )

    if publish_discoveries:
        print("discoveries: published")
    else:
        edited = hide_discoveries(DEPLOY)
        print(f"discoveries: hidden (pages dropped, {edited} files rewritten)")
        print(f"            publish with --with-discoveries or {PUBLISH_DISCOVERIES_ENV}=1")
        leaks = find_discovery_leaks(DEPLOY)
        if leaks:
            raise SystemExit(
                "Publish tree still reaches Discoveries:\n  "
                + "\n  ".join(f"{path}: {marker}" for path, marker in leaks[:10])
            )

    if publish_legal:
        print(f"legal: published ({SHOW_LEGAL_ENV}=1)")
    else:
        edited = hide_legal(DEPLOY)
        print(f"legal: hidden (pages dropped, {edited} files rewritten)")
        print(f"            publish with {SHOW_LEGAL_ENV}=1")
        leaks = find_legal_leaks(DEPLOY)
        if leaks:
            raise SystemExit(
                "Publish tree still reaches legal pages:\n  "
                + "\n  ".join(f"{path}: {marker}" for path, marker in leaks[:20])
            )

    from build_story_previews import build as build_previews
    build_previews(DEPLOY)
    stamp = fresh_cache_stamp()
    stamped = apply_deploy_cache_stamp(DEPLOY, stamp)
    print(f"cache: publish stamp {stamp} on {stamped} files; HTML stays fresh, versioned assets are cacheable")

    public_stamp = write_build_info(ROOT / "assets")
    deploy_assets = DEPLOY / "assets"
    if deploy_assets.is_dir():
        shutil.copy2(public_stamp, deploy_assets / public_stamp.name)
    print(f"build-info: {public_stamp.name} written for local trees and deployment/")

    files = sum(1 for p in DEPLOY.rglob("*") if p.is_file())
    size_mb = sum(p.stat().st_size for p in DEPLOY.rglob("*") if p.is_file()) / (1024 * 1024)
    blocked = (
        list(DEPLOY.rglob("*.pdf"))
        + list(DEPLOY.rglob("*.PDF"))
        + list(DEPLOY.rglob("*.docx"))
        + list(DEPLOY.rglob("*.DOCX"))
    )
    if OMIT_AUDIO_FROM_PUBLISH:
        print("audio: omitted from publish tree (MP3s / audio/ folders)")
        audio_dirs = [p for p in DEPLOY.rglob("audio") if p.is_dir()]
        audio_media = [
            p
            for p in DEPLOY.rglob("*")
            if p.is_file() and p.suffix.lower() in AUDIO_MEDIA_SUFFIXES
        ]
        if audio_dirs or audio_media:
            sample = (audio_dirs + audio_media)[:5]
            raise SystemExit(
                "Publish tree unexpectedly contains audio media: "
                + ", ".join(str(p.relative_to(DEPLOY)) for p in sample)
            )
    print(f"deployment: {DEPLOY} (local publish copy, not committed)")
    print(f"files={files} size_mb={size_mb:.1f}")
    if blocked:
        raise SystemExit(f"Publish tree unexpectedly contains authoring files: {blocked[:5]}")


if __name__ == "__main__":
    main()
