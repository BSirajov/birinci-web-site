# -*- coding: utf-8 -*-
"""Build the human-readable sitemap page for each live locale."""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = Path(__file__).resolve().parent

if str(TOOLS) not in __import__("sys").path:
    __import__("sys").path.insert(0, str(TOOLS))

from build_html_manuals import LABELS as MANUAL_LABELS
from stories_catalog import load_stories_catalog  # noqa: E402
from legal_copy import page_for  # noqa: E402
from legal_meta import (  # noqa: E402
    FOOTER_LEGAL_ITEMS,
    FOOTER_LEGAL_LABEL_FALLBACKS,
    render_breadcrumbs_nav,
)

HELP_NAV_LABELS = {
    "az": "Bələdçi",
    "de": "Hilfe",
    "en": "Help",
    "ky": "Жардам",
    "ru": "Помощь",
}

LIVE_LANGS = ("az", "en", "ru", "ky")

_INV_BLOCK_RE = re.compile(
    r'<section class="inventions-category"[^>]*\bid="([^"]+)"[^>]*>'
    r'\s*<h2 class="inventions-category-head">([^<]+)</h2>'
    r"([\s\S]*?)(?=<section class=\"inventions-category\"|\Z)",
    re.I,
)
_INV_ENTRY_RE = re.compile(
    r'<article class="inventions-entry" id="([^"]+)"[\s\S]*?'
    r'<span class="inventions-entry-name">([^<]+)</span>',
    re.I,
)
_TITLE_RE = re.compile(r"<title>.*?</title>", re.I | re.S)
_META_DESC_RE = re.compile(
    r'<meta\s+name="description"\s+content="[^"]*"\s*/?>',
    re.I,
)
_BODY_RE = re.compile(r"<body\b([^>]*)>", re.I)
_BREADCRUMBS_RE = re.compile(
    r"[ \t]*<nav class=\"breadcrumbs\"[\s\S]*?</nav>\s*",
    re.I,
)
_PAGE_TOOLBAR_RE = re.compile(
    r"[ \t]*<div class=\"page-toolbar\"[^>]*>[\s\S]*?</div>\s*(?=<main\b)",
    re.I,
)
_HOME_CONTENT_RE = re.compile(
    r"<div class=\"page-home__content\">[\s\S]*?</div>\s*(?=</main>)",
    re.I,
)
_LANG_OPTION_HREF_RE = re.compile(
    r'(<a class="lang-switcher__option"[^>]*href="(?:\.\./(?:az|de|en|ru|ky)/)?)index\.html"',
    re.I,
)
_LANG_OPTION_TARGET_RE = re.compile(
    r'(<a class="lang-switcher__option"[^>]*data-lang-target="(?:\.\./(?:az|de|en|ru|ky)/)?)index\.html"',
    re.I,
)
_OG_TITLE_RE = re.compile(r'(<meta\s+property="og:title"\s+content=")[^"]*(")', re.I)
_OG_DESC_RE = re.compile(r'(<meta\s+property="og:description"\s+content=")[^"]*(")', re.I)
_OG_URL_RE = re.compile(r'(<meta\s+property="og:url"\s+content=")[^"]*(")', re.I)
_TW_TITLE_RE = re.compile(r'(<meta\s+name="twitter:title"\s+content=")[^"]*(")', re.I)
_TW_DESC_RE = re.compile(r'(<meta\s+name="twitter:description"\s+content=")[^"]*(")', re.I)
_INDEX_PUBLIC_URL_RE = re.compile(
    r"(https://birinci\.cloud/(?:az|de|en|ru|ky)/)index\.html",
    re.I,
)
_LOOSE_ALTERNATE_RE = re.compile(
    r'(?:<link\s+rel="(?:canonical|alternate)"[^>]*>)+(?=<style>)',
    re.I,
)


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _locale(lang: str) -> dict:
    return _load_json(TOOLS / "locales" / f"{lang}.json")


def _sitemap_copy(lang: str) -> dict:
    loc = _locale(lang)
    ui = loc.get("ui") or {}
    pack = dict(ui.get("sitemap") or {})
    defaults = {
        "nav_item": "Sitemap",
        "page_title": "Sitemap",
        "page_description": "",
        "lead": "",
        "jump_label": "On this page",
        "search_label": "Search this page",
        "search_placeholder": "Search sections…",
        "search_no_match": "No matching items on this page.",
        "overview_title": "Main sections",
        "home_title": loc.get("home_crumb", "Home"),
        "home_desc": "",
        "stories_all_desc": "",
        "discoveries_all_desc": "",
        "about_desc": "",
        "stories_section": loc.get("nav_stories_label", ""),
        "discoveries_section": (ui.get("inventions") or {}).get("page_title", ""),
        "about_section": (ui.get("about") or {}).get("kicker", ""),
        "authors_section": ui.get("all_authors") or loc.get("all_authors", "Authors"),
        "authors_desc": "",
        "authors_all_desc": "",
        "feedback_section": ui.get("footer_feedback") or "Feedback",
        "feedback_desc": "",
        "help_section": HELP_NAV_LABELS.get(lang, "Help"),
        "help_desc": "",
        "help_title": (MANUAL_LABELS.get(lang) or MANUAL_LABELS["en"])[0],
        "tools_section": "Tools",
        "tools_lead": "",
        "stories_compare_title": "Compare stories",
        "stories_book_title": ui.get("view_book") or "Book",
        "discoveries_compare_title": "Compare discoveries",
        "stories_list_label": ui.get("view_list") or "List",
        "stories_cards_label": ui.get("view_cards") or "Cards",
        "languages_section": ui.get("lang_switcher_label", "Language"),
        "languages_lead": "",
        "legal_section": "Legal",
        "legal_lead": "",
        "stories_count": "{n}",
        "articles_count": "{n}",
        "authors_count": "{n}",
        "browse_chapter": "",
    }
    for key, value in defaults.items():
        pack.setdefault(key, value)
    return pack


_NUM_PREFIX_RE = re.compile(r"^(?:§\s*)?\d+(?:\.\d+)*\.?\s+")


def _esc(text: str) -> str:
    return html.escape(str(text or ""), quote=False)


def _visible_label(text: str) -> str:
    return _NUM_PREFIX_RE.sub("", str(text or "")).strip()


def _count_label(template: str, n: int) -> str:
    return template.replace("{n}", str(n))


_SITEMAP_ICONS = {
    "home": '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 10v10h14V10"/>',
    "stories": '<path d="M12 7v14"/><path d="M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z"/>',
    "discoveries": '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6"/><path d="M10 22h4"/>',
    "about": '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
    "authors": '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
    "feedback": '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>',
    "help": '<circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 0 1 5 0c0 2-2.5 2-2.5 4M12 16h.01"/>',
    "tools": '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>',
    "legal": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M16 13H8"/><path d="M16 17H8"/><path d="M10 9H8"/>',
}


def _orb_icon(kind: str, size: int = 22) -> str:
    paths = _SITEMAP_ICONS.get(kind, _SITEMAP_ICONS["home"])
    return (
        f'<span class="sitemap-orb sitemap-orb--{kind}" aria-hidden="true">'
        f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" fill="none" '
        f'stroke="#fff" stroke-width="2.15" stroke-linecap="round" stroke-linejoin="round">'
        f"{paths}</svg></span>"
    )


def _title_html(title: str) -> str:
    parts = str(title or "").rsplit(" ", 1)
    if len(parts) == 2:
        return f"{_esc(parts[0])} <span>{_esc(parts[1])}</span>"
    if title:
        return f"<span>{_esc(title)}</span>"
    return ""


def _page_exists(lang: str, rel_path: str) -> bool:
    path = rel_path.split("#", 1)[0].split("?", 1)[0]
    return (ROOT / lang / path).is_file()


def _local_href(lang: str, rel_path: str) -> str:
    """Keep local links when the page exists; German falls back to English."""
    if lang != "de" or _page_exists(lang, rel_path):
        return rel_path
    path, frag = rel_path.split("#", 1) if "#" in rel_path else (rel_path, "")
    file_part, query = path.split("?", 1) if "?" in path else (path, "")
    suffix = (f"?{query}" if query else "") + (f"#{frag}" if frag else "")
    return f"../en/{file_part}{suffix}"


def _fallback_label(lang: str, href: str, title: str) -> str:
    if lang == "de" and href.startswith("../en/") and "(Englisch)" not in title:
        return f"{title} (Englisch)"
    return title


def _author_pages(lang: str) -> list[dict]:
    """Locale-specific author directory pages (currently DE wisdom only)."""
    folder = ROOT / lang / "authors"
    if not folder.is_dir():
        return []
    loc = _locale(lang)
    ui = loc.get("ui") or {}
    rows: list[dict] = []
    index = folder / "index.html"
    if index.is_file():
        rows.append(
            {
                "href": "authors/index.html",
                "title": ui.get("all_authors") or loc.get("all_authors", "Authors"),
                "is_index": True,
            }
        )
    for path in sorted(folder.glob("*.html")):
        if path.name == "index.html":
            continue
        key = path.stem
        title = (
            ui.get(f"author_{key}")
            or loc.get(f"author_{key}")
            or key.replace("-", " ").title()
        )
        rows.append({"href": f"authors/{path.name}", "title": title, "is_index": False})
    return rows


def _invention_chapters(lang: str) -> list[dict]:
    path = TOOLS / "inventions" / f"{lang}-body.html"
    if not path.is_file():
        path = ROOT / lang / "discoveries" / "discoveries-and-inventions.html"
    if not path.is_file() and lang == "de":
        path = TOOLS / "inventions" / "en-body.html"
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    chapters = []
    for match in _INV_BLOCK_RE.finditer(text):
        entries = [
            {"id": entry.group(1), "title": html.unescape(entry.group(2).strip())}
            for entry in _INV_ENTRY_RE.finditer(match.group(3))
        ]
        chapters.append(
            {
                "id": match.group(1),
                "title": html.unescape(match.group(2).strip()),
                "entries": entries,
            }
        )
    return chapters


def _story_categories(lang: str) -> list[dict]:
    loc = _locale(lang)
    catalog = load_stories_catalog(lang)
    by_slug = {cat.get("slug"): cat for cat in (catalog.get("categories") or [])}
    rows = []
    for slug, meta in (loc.get("categories") or {}).items():
        blob = by_slug.get(slug) or {}
        stories = [
            {"stem": story.get("stem"), "title": story.get("title")}
            for story in (blob.get("stories") or [])
            if story.get("stem") and story.get("title")
        ]
        rows.append(
            {
                "slug": slug,
                "title": meta.get("title") or blob.get("title") or slug,
                "blurb": meta.get("blurb") or blob.get("blurb") or "",
                "stories": stories,
            }
        )
    return rows


def _languages(lang: str | None = None) -> list[dict]:
    data = _load_json(ROOT / "languages.json")
    # Sort by Latin language labels, retaining native names on the buttons.
    return sorted(
        (item for item in (data.get("languages") or [])
         if item.get("enabled") and item.get("implemented")),
        key=lambda item: item.get("label", item["code"]).casefold(),
    )


def build_sitemap_inner_html(lang: str) -> str:
    loc = _locale(lang)
    ui = loc.get("ui") or {}
    about = ui.get("about") or {}
    inv = ui.get("inventions") or {}
    copy = _sitemap_copy(lang)
    stories = _story_categories(lang)
    chapters = _invention_chapters(lang)
    authors = _author_pages(lang)
    story_total = sum(len(cat["stories"]) for cat in stories)
    article_total = sum(len(ch["entries"]) for ch in chapters)
    author_total = max(0, len(authors) - (1 if any(a.get("is_index") for a in authors) else 0))
    disc_href = _local_href(lang, "discoveries/discoveries-and-inventions.html")
    about_href = _local_href(lang, "about/mission-vision-values.html")
    editorial_href = _local_href(lang, "about/editorial-board.html")
    from editorial_board_copy import ui_for as editorial_ui_for  # noqa: WPS433

    editorial = editorial_ui_for(lang)
    authors_index_href = "authors/index.html" if authors else ""

    def links(items: list[dict], href_for) -> str:
        rows = []
        for item in items:
            rows.append(
                f'<li><a href="{html.escape(href_for(item), quote=True)}">'
                f"<span>{_esc(item['title'])}</span></a></li>"
            )
        return f'<ul class="sitemap-links">\n{" ".join(rows)}\n</ul>'

    def section_head(
        title_id: str,
        title: str,
        more_href: str = "",
        more_label: str = "",
        more_links: list[tuple[str, str]] | None = None,
    ) -> str:
        links_more = list(more_links or [])
        if more_href:
            links_more.insert(0, (more_href, more_label))
        more = "".join(
            f'<a class="sitemap-section__more" href="{html.escape(href, quote=True)}">'
            f"<span>{_esc(label)}</span></a>"
            for href, label in links_more
            if href and label
        )
        return (
            '<div class="sitemap-section__head">'
            '<div class="sitemap-section__title">'
            f'<h2 id="{html.escape(title_id, quote=True)}">{_esc(title)}</h2>'
            "</div>"
            f"{more}</div>"
        )

    try:
        feedback_page = page_for(lang, "feedback")
    except (KeyError, TypeError):
        feedback_page = {}
    feedback_title = str(
        feedback_page.get("title") or copy["feedback_section"] or ui.get("footer_feedback") or "Feedback"
    )
    feedback_desc = str(
        copy.get("feedback_desc")
        or feedback_page.get("lead")
        or feedback_page.get("description")
        or ""
    )
    help_title = copy["help_title"]
    help_desc = str(copy.get("help_desc") or help_title)

    overview = [
        {
            "tone": "home",
            "href": "../index.html",
            "kicker": loc.get("site_name", "Birİnci"),
            "title": copy["home_title"],
            "desc": copy["home_desc"],
            "meta": "",
        },
        {
            "tone": "stories",
            "href": "index.html?view=list",
            "kicker": copy["stories_section"],
            "title": loc.get("nav_stories_label", copy["stories_section"]),
            "desc": copy["stories_all_desc"],
            "meta": _count_label(copy["stories_count"], story_total),
        },
        {
            "tone": "discoveries",
            "href": disc_href,
            "kicker": copy["discoveries_section"],
            "title": _fallback_label(
                lang, disc_href, inv.get("page_title", copy["discoveries_section"])
            ),
            "desc": copy["discoveries_all_desc"] or inv.get("card_description", ""),
            "meta": _count_label(copy["articles_count"], article_total),
        },
        {
            "tone": "about",
            "href": about_href,
            "kicker": copy["about_section"],
            "title": _fallback_label(
                lang, about_href, about.get("page_title", copy["about_section"])
            ),
            "desc": copy["about_desc"] or about.get("page_description", ""),
            "meta": "",
        },
        {
            "tone": "feedback",
            "href": _local_href(lang, "feedback.html"),
            "kicker": copy["feedback_section"],
            "title": feedback_title,
            "desc": feedback_desc,
            "meta": "",
        },
        {
            "tone": "help",
            "href": _local_href(lang, "user-manual.html"),
            "kicker": copy["help_section"],
            "title": help_title,
            "desc": help_desc,
            "meta": "",
        },
    ]
    if authors and authors_index_href:
        overview.insert(
            2,
            {
                "tone": "authors",
                "href": authors_index_href,
                "kicker": copy["authors_section"],
                "title": copy["authors_section"],
                "desc": copy.get("authors_all_desc") or copy.get("authors_desc") or "",
                "meta": _count_label(copy["authors_count"], author_total),
            },
        )
    overview_html = []
    for card in overview:
        meta_html = (
            f'<p class="sitemap-card__meta">{_esc(card["meta"])}</p>' if card["meta"] else ""
        )
        overview_html.append(
            f'<a class="sitemap-card sitemap-card--{card["tone"]}" '
            f'href="{html.escape(card["href"], quote=True)}">'
            f"{_orb_icon(card['tone'], 24)}"
            f'<p class="sitemap-card__kicker">{_esc(card["kicker"])}</p>'
            f"<h3>{_esc(card['title'])}</h3>"
            f'<p class="sitemap-card__desc">{_esc(card["desc"])}</p>'
            f"{meta_html}</a>"
        )

    story_blocks = []
    for cat in stories:
        n = len(cat["stories"])
        href = f"categories/{cat['slug']}.html"
        story_blocks.append(
            '<article class="sitemap-block sitemap-block--stories">'
            '<div class="sitemap-block__top">'
            f"{_orb_icon('stories', 18)}"
            '<div class="sitemap-block__heading">'
            f"<h3><a href=\"{html.escape(href, quote=True)}\">{_esc(cat['title'])}</a></h3>"
            "</div>"
            f'<span class="sitemap-block__count">{_esc(_count_label(copy["stories_count"], n))}</span>'
            "</div>"
            f'<p class="sitemap-block__blurb">{_esc(cat["blurb"])}</p>'
            + links(cat["stories"], lambda item, slug=cat["slug"]: f"categories/{slug}.html#{item['stem']}")
            + "</article>"
        )

    disc_blocks = []
    for chapter in chapters:
        n = len(chapter["entries"])
        href = f"{disc_href}#{chapter['id']}"
        disc_blocks.append(
            '<article class="sitemap-block sitemap-block--discoveries">'
            '<div class="sitemap-block__top">'
            f"{_orb_icon('discoveries', 18)}"
            '<div class="sitemap-block__heading">'
            f"<h3><a href=\"{html.escape(href, quote=True)}\">{_esc(_visible_label(chapter['title']))}</a></h3>"
            "</div>"
            f'<span class="sitemap-block__count">{_esc(_count_label(copy["articles_count"], n))}</span>'
            "</div>"
            + links(
                chapter["entries"],
                lambda item: f"{disc_href}#{item['id']}",
            )
            + "</article>"
        )

    lang_cards = []
    for item in _languages(lang):
        code = item["code"]
        flag = f"../{item.get('flag', f'flags/{code}.svg')}"
        current = ' aria-current="page"' if code == lang else ""
        current_class = " is-current" if code == lang else ""
        lang_cards.append(
            f'<a class="sitemap-lang{current_class}" href="../{code}/sitemap.html" hreflang="{code}"{current}>'
            f'<img src="{html.escape(flag, quote=True)}" alt="" width="22" height="16" decoding="async" />'
            f'<span class="sitemap-lang__copy"><strong>{_esc(item.get("label", code.upper()))}</strong>'
            f"<span>{_esc(item.get('name', code))}</span></span></a>"
        )

    ui_labels = loc.get("ui") or {}
    fallbacks = FOOTER_LEGAL_LABEL_FALLBACKS.get(lang) or FOOTER_LEGAL_LABEL_FALLBACKS["en"]
    legal_links = []
    for filename, key in FOOTER_LEGAL_ITEMS:
        # Feedback and Sitemap are top-level destinations, not legal docs.
        if filename in {"sitemap.html", "feedback.html"}:
            continue
        href = _local_href(lang, filename)
        title = _fallback_label(
            lang, href, str(ui_labels.get(key) or fallbacks.get(key) or filename)
        )
        legal_links.append(
            f'<li><a href="{html.escape(href, quote=True)}"><span>{_esc(title)}</span></a></li>'
        )

    tool_items: list[dict] = []
    stories_book = "stories/book.html"
    if _page_exists(lang, stories_book):
        href = _local_href(lang, stories_book)
        tool_items.append(
            {
                "href": href,
                "title": _fallback_label(lang, href, copy.get("stories_book_title") or "Book"),
            }
        )
    novel_page = "atamin-sesi/index.html"
    if lang == "az" and _page_exists(lang, novel_page):
        href = _local_href(lang, novel_page)
        tool_items.append(
            {
                "href": href,
                "title": _fallback_label(lang, href, "Atamın səsi"),
            }
        )
    stories_compare = "stories/compare.html"
    if _page_exists(lang, stories_compare) or lang == "de":
        href = _local_href(lang, stories_compare)
        tool_items.append(
            {
                "href": href,
                "title": _fallback_label(lang, href, copy["stories_compare_title"]),
            }
        )
    discoveries_compare = "discoveries/compare.html"
    if _page_exists(lang, discoveries_compare) or (
        lang == "de" and _page_exists("en", discoveries_compare)
    ):
        href = _local_href(lang, discoveries_compare)
        tool_items.append(
            {
                "href": href,
                "title": _fallback_label(lang, href, copy["discoveries_compare_title"]),
            }
        )
    tools_section = ""
    if tool_items:
        tool_links = "".join(
            f'<li><a href="{html.escape(item["href"], quote=True)}">'
            f'<span>{_esc(item["title"])}</span></a></li>'
            for item in tool_items
        )
        tools_section = (
            f'    <section class="sitemap-section sitemap-section--tools" id="sitemap-tools" aria-labelledby="sitemap-tools-title">\n'
            f'      {section_head("sitemap-tools-title", copy["tools_section"])}\n'
            f'      <p class="sitemap-langs__lead">{_esc(copy.get("tools_lead") or "")}</p>\n'
            '      <article class="sitemap-block sitemap-block--tools">\n'
            f'        {_orb_icon("tools", 18)}\n'
            f'        <ul class="sitemap-links">\n{tool_links}\n        </ul>\n'
            "      </article>\n"
            "    </section>\n"
        )

    jump_items = [
        ("overview", "#sitemap-overview", copy["overview_title"]),
        ("stories", "#sitemap-stories", copy["stories_section"]),
    ]
    if authors:
        jump_items.append(("authors", "#sitemap-authors", copy["authors_section"]))
    jump_items.extend(
        [
            ("discoveries", "#sitemap-discoveries", copy["discoveries_section"]),
            ("about", "#sitemap-about", copy["about_section"]),
            ("feedback", "feedback.html", copy["feedback_section"]),
            ("help", "user-manual.html", copy["help_title"]),
        ]
    )
    if tool_items:
        jump_items.append(("tools", "#sitemap-tools", copy["tools_section"]))
    jump_items.extend(
        [
            ("legal", "#sitemap-legal", copy["legal_section"]),
            ("languages", "#sitemap-languages", copy["languages_section"]),
        ]
    )
    jump_chips = "".join(
        f'<a class="sitemap-jump__chip sitemap-jump__chip--{tone}" '
        f'href="{html.escape(href, quote=True)}">{_esc(label)}</a>'
        for tone, href, label in jump_items
    )
    jump = (
        f'<nav class="sitemap-jump" aria-label="{_esc(copy["jump_label"])}">'
        f'<div class="sitemap-jump__inner">'
        f'<div class="sitemap-jump__chips">{jump_chips}</div>'
        "</div></nav>"
    )
    # Same tools-bar pattern as stories/discoveries — JS lifts it under breadcrumbs.
    search = (
        f'<div class="tools-bar tools-bar--dense" '
        f'data-tools="sitemap" role="search" '
        f'aria-label="{html.escape(copy["search_label"], quote=True)}">'
        f'<div class="tools-bar__search">'
        f'<label class="tools-bar__search-field">'
        f'<span class="visually-hidden">{_esc(copy["search_label"])}</span>'
        f'<input type="search" id="sitemap-search-input" data-tools-search '
        f'placeholder="{html.escape(copy["search_placeholder"], quote=True)}" '
        f'autocomplete="off" />'
        f"</label>"
        f'<p class="sitemap-search__status" id="sitemap-search-status" '
        f'data-empty="{html.escape(copy["search_no_match"], quote=True)}" '
        f'aria-live="polite" hidden></p>'
        f"</div></div>"
    )

    title = copy["page_title"]
    title_alt = html.escape(title, quote=True)
    authors_section = ""
    if authors:
        author_links = "".join(
            f'<li><a href="{html.escape(item["href"], quote=True)}">'
            f'<span>{_esc(item["title"])}</span></a></li>'
            for item in authors
        )
        authors_section = (
            f'    <section class="sitemap-section sitemap-section--authors" id="sitemap-authors" aria-labelledby="sitemap-authors-title">\n'
            f'      {section_head("sitemap-authors-title", copy["authors_section"], authors_index_href, copy["authors_section"])}\n'
            f'      <p class="sitemap-langs__lead">{_esc(copy.get("authors_desc") or "")}</p>\n'
            '      <article class="sitemap-block sitemap-block--authors">\n'
            f'        {_orb_icon("authors", 18)}\n'
            f'        <ul class="sitemap-links">\n{author_links}\n        </ul>\n'
            "      </article>\n"
            "    </section>\n"
        )
    return (
        '<div class="sitemap-page">\n'
        f"  {search}\n"
        '  <section class="intro">\n'
        '    <div class="intro__atmosphere" aria-hidden="true"></div>\n'
        '    <div class="intro__content">\n'
        '      <div class="intro__copy">\n'
        f'        <h1 class="intro__brand" id="about-hero-title">{_title_html(title)}</h1>\n'
        f'        <p class="intro__lead">{_esc(copy.get("lead", ""))}</p>\n'
        "      </div>\n"
        '      <div class="intro__visual">\n'
        '        <img src="../assets/Sitemap.webp?v=20260901a" '
        f'alt="{title_alt}" width="1536" height="1024" decoding="async" />\n'
        "      </div>\n"
        "    </div>\n"
        "  </section>\n"
        f'  <div class="sitemap-sticky-chrome">\n'
        f"    {jump}\n"
        f"  </div>\n"
        '  <div class="sitemap-main">\n'
        f'    <section class="sitemap-section sitemap-section--overview" id="sitemap-overview" aria-labelledby="sitemap-overview-title">\n'
        f'      {section_head("sitemap-overview-title", copy["overview_title"])}\n'
        f'      <div class="sitemap-overview">\n{" ".join(overview_html)}\n      </div>\n'
        "    </section>\n"
        f'    <section class="sitemap-section sitemap-section--stories" id="sitemap-stories" aria-labelledby="sitemap-stories-title">\n'
        f'      {section_head("sitemap-stories-title", copy["stories_section"], more_links=[("index.html?view=list", copy["stories_list_label"]), ("index.html?view=cards", copy["stories_cards_label"])])}\n'
        f'      <div class="sitemap-grid">\n{" ".join(story_blocks)}\n      </div>\n'
        "    </section>\n"
        f"{authors_section}"
        f'    <section class="sitemap-section sitemap-section--discoveries" id="sitemap-discoveries" aria-labelledby="sitemap-discoveries-title">\n'
        f'      {section_head("sitemap-discoveries-title", copy["discoveries_section"], disc_href, copy["browse_chapter"])}\n'
        f'      <div class="sitemap-grid">\n{" ".join(disc_blocks)}\n      </div>\n'
        "    </section>\n"
        f'    <section class="sitemap-section sitemap-section--about" id="sitemap-about" aria-labelledby="sitemap-about-title">\n'
        f'      {section_head("sitemap-about-title", copy["about_section"])}\n'
        '      <div class="sitemap-overview">\n'
        f'        <a class="sitemap-card sitemap-card--about" href="{html.escape(about_href, quote=True)}">'
        f'{_orb_icon("about", 24)}'
        f'<p class="sitemap-card__kicker">{_esc(about.get("kicker", ""))}</p>'
        f'<h3>{_esc(_fallback_label(lang, about_href, about.get("page_title", copy["about_section"])))}</h3>'
        f'<p class="sitemap-card__desc">{_esc(about.get("page_description", copy["about_desc"]))}</p>'
        "</a>\n"
        f'        <a class="sitemap-card sitemap-card--about" href="{html.escape(editorial_href, quote=True)}">'
        f'{_orb_icon("about", 24)}'
        f'<p class="sitemap-card__kicker">{_esc(about.get("kicker", ""))}</p>'
        f'<h3>{_esc(editorial.get("page_title", ""))}</h3>'
        f'<p class="sitemap-card__desc">{_esc(editorial.get("page_description", ""))}</p>'
        "</a>\n"
        "      </div>\n"
        "    </section>\n"
        f"{tools_section}"
        f'    <section class="sitemap-section sitemap-section--legal" id="sitemap-legal" aria-labelledby="sitemap-legal-title">\n'
        f'      {section_head("sitemap-legal-title", copy["legal_section"])}\n'
        f'      <p class="sitemap-langs__lead">{_esc(copy.get("legal_lead") or "")}</p>\n'
        '      <article class="sitemap-block sitemap-block--about">\n'
        f'        {_orb_icon("legal", 18)}\n'
        f'        <ul class="sitemap-links">\n{" ".join(legal_links)}\n        </ul>\n'
        "      </article>\n"
        "    </section>\n"
        f'    <section class="sitemap-section sitemap-section--languages" id="sitemap-languages" aria-labelledby="sitemap-languages-title">\n'
        f'      {section_head("sitemap-languages-title", copy["languages_section"])}\n'
        f'      <p class="sitemap-langs__lead">{_esc(copy["languages_lead"])}</p>\n'
        f'      <div class="sitemap-langs">\n{" ".join(lang_cards)}\n      </div>\n'
        "    </section>\n"
        "  </div>\n"
        "</div>\n"
    )


def build_sitemap_page_html(index_html: str, lang: str) -> str:
    loc = _locale(lang)
    copy = _sitemap_copy(lang)
    site = loc.get("site_name", "Birİnci")
    title = f"{copy['page_title']} · {site}"
    desc = copy["page_description"]
    home = loc.get("home_crumb", "Home")
    markup = index_html
    markup = _TITLE_RE.sub(f"<title>{html.escape(title)}</title>", markup, count=1)
    meta = (
        f'<meta name="description" content="{html.escape(desc, quote=True)}" />'
    )
    if _META_DESC_RE.search(markup):
        markup = _META_DESC_RE.sub(meta, markup, count=1)
    else:
        markup = markup.replace("</title>", f"</title>\n  {meta}", 1)

    def _body(match: re.Match[str]) -> str:
        attrs = match.group(1)
        attrs = re.sub(r'\sclass="[^"]*"', "", attrs)
        attrs = re.sub(r'\sdata-lang-page="[^"]*"', "", attrs)
        if lang == "de" and "data-wisdom-static-breadcrumbs" not in attrs:
            attrs += ' data-wisdom-static-breadcrumbs="true"'
        return f'<body class="page-home page-sitemap" data-lang-page="sitemap.html"{attrs}>'

    markup = _BODY_RE.sub(_body, markup, count=1)
    # Sitemap is not a story browser — drop the home tools / search bar.
    markup = _PAGE_TOOLBAR_RE.sub("", markup)
    # Sitemap is a top-level primary-nav item, not under About us.
    # Home crumb targets the site-root chooser (same as brand logo), not the
    # locale stories index. DE pages skip patch_emitted_html, so this must be
    # correct here — bare index.html fails Site QA breadcrumbs.
    home_href = "../index.html" if "../assets/" in markup else "index.html"
    if "../../assets/" in markup:
        home_href = "../../index.html"
    crumbs = render_breadcrumbs_nav(
        [
            (home_href, home, False),
            (None, copy["page_title"], True),
        ],
        lang,
    )
    if _BREADCRUMBS_RE.search(markup):
        markup = _BREADCRUMBS_RE.sub(crumbs, markup, count=1)
    markup = _HOME_CONTENT_RE.sub(
        '<div class="page-home__content">\n' + build_sitemap_inner_html(lang) + "</div>\n",
        markup,
        count=1,
    )
    # Keep href and data-lang-target in lockstep. Updating only href left the
    # German sitemap pointing data-lang-target at index.html, and site.js then
    # treated that stale target as a home fallback.
    markup = _LANG_OPTION_HREF_RE.sub(r'\1sitemap.html"', markup)
    markup = _LANG_OPTION_TARGET_RE.sub(r'\1sitemap.html"', markup)
    markup = _INDEX_PUBLIC_URL_RE.sub(r"\1sitemap.html", markup)
    markup = _OG_TITLE_RE.sub(lambda m: f"{m.group(1)}{html.escape(title, quote=True)}{m.group(2)}", markup)
    markup = _OG_DESC_RE.sub(lambda m: f"{m.group(1)}{html.escape(desc, quote=True)}{m.group(2)}", markup)
    markup = _OG_URL_RE.sub(
        lambda m: f"{m.group(1)}{html.escape(f'https://birinci.cloud/{lang}/sitemap.html', quote=True)}{m.group(2)}",
        markup,
    )
    markup = _TW_TITLE_RE.sub(lambda m: f"{m.group(1)}{html.escape(title, quote=True)}{m.group(2)}", markup)
    markup = _TW_DESC_RE.sub(lambda m: f"{m.group(1)}{html.escape(desc, quote=True)}{m.group(2)}", markup)
    return markup


def write_html_sitemaps(patch_html, langs=None) -> int:
    n = 0
    for lang in langs or LIVE_LANGS:
        src = ROOT / lang / "index.html"
        if not src.is_file():
            continue
        markup = build_sitemap_page_html(src.read_text(encoding="utf-8"), lang)
        if lang == "de":
            from chrome_restore import ensure_seo_head  # noqa: WPS433

            markup = ensure_seo_head(markup, lang, rel_path=f"{lang}/sitemap.html")
            markup = _LOOSE_ALTERNATE_RE.sub("", markup, count=1)
        markup = patch_html(markup, lang, rel_path=f"{lang}/sitemap.html")
        from legal_visibility import ensure_dev_legal_markers  # noqa: WPS433

        markup = ensure_dev_legal_markers(markup)
        dest = ROOT / lang / "sitemap.html"
        tmp = dest.with_suffix(".html.tmp")
        tmp.write_text(markup, encoding="utf-8", newline="\n")
        tmp.replace(dest)
        n += 1
    return n
