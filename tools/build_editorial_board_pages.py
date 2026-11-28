# -*- coding: utf-8 -*-
"""Build {lang}/about/editorial-board.html from mission chrome + localized copy."""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from chrome_restore import (  # noqa: E402
    LIVE_LANGS,
    ensure_lang_switcher_dropdown,
    ensure_seo_head,
    patch_emitted_html,
)
from editorial_board_copy import (  # noqa: E402
    EDITORIAL_BOARD_PAGE,
    editors_for,
    ui_for,
)

_TITLE_RE = re.compile(r"<title>.*?</title>", re.I | re.S)
_META_DESC_RE = re.compile(
    r'<meta\s+name="description"\s+content="[^"]*"\s*/?>',
    re.I,
)
_BODY_RE = re.compile(r"<body\b([^>]*)>", re.I)
_MAIN_RE = re.compile(r"<main\b[^>]*>[\s\S]*?</main>", re.I)
_OG_TITLE_RE = re.compile(
    r'<meta\s+property="og:title"\s+content="[^"]*"\s*/?>',
    re.I,
)
_OG_DESC_RE = re.compile(
    r'<meta\s+property="og:description"\s+content="[^"]*"\s*/?>',
    re.I,
)
_TW_TITLE_RE = re.compile(
    r'<meta\s+name="twitter:title"\s+content="[^"]*"\s*/?>',
    re.I,
)
_TW_DESC_RE = re.compile(
    r'<meta\s+name="twitter:description"\s+content="[^"]*"\s*/?>',
    re.I,
)


def _e(text: str) -> str:
    return html.escape(str(text or ""), quote=False)


def _eq(text: str) -> str:
    return html.escape(str(text or ""), quote=True)


def _title_html(title: str) -> str:
    """Highlight the last word of the page title, matching About heroes."""
    parts = title.rsplit(" ", 1)
    if len(parts) == 2 and parts[0] and parts[1]:
        return f"{_e(parts[0])} <span>{_e(parts[1])}</span>"
    return _e(title)


def build_main(lang: str) -> str:
    ui = ui_for(lang)
    title = ui["page_title"]
    lead = ui["lead"]
    panel_title = ui["panel_title"]
    panel_body = ui["panel_body"]
    rows = "".join(
        "<li class=\"editorial-board__item\">"
        f'<span class="editorial-board__lang">{_e(row["language"])}</span>'
        f'<span class="editorial-board__name">{_e(row["name"])}</span>'
        "</li>"
        for row in editors_for(lang)
    )
    # Same legal-hero structure as Feedback (legal-page.css / .page-legal).
    return f"""
<div class="inventions-page-body stories-page-body"><div class="page-home__content">
<div class="legal-page">
  <header class="hero legal-hero">
    <div class="hero-wrap">
      <section>
        <h1 id="page-title">{_title_html(title)}</h1>
        <p class="page-hero-subtitle" id="page-hero-subtitle" role="doc-subtitle">{_e(lead)}</p>
      </section>
      <aside class="hero-panel" aria-label="{_eq(panel_title)}">
        <div class="panel-card">
          <h2 class="panel-title">{_e(panel_title)}</h2>
          <div class="panel-copy"><p>{_e(panel_body)}</p></div>
        </div>
      </aside>
    </div>
  </header>
  <section class="editorial-board" aria-labelledby="page-title">
    <div class="editorial-board__table" role="table" aria-label="{_eq(title)}">
      <div class="editorial-board__head" role="row">
        <span class="editorial-board__lang" role="columnheader">{_e(ui["lang_column"])}</span>
        <span class="editorial-board__name" role="columnheader">{_e(ui["editor_column"])}</span>
      </div>
      <ul class="editorial-board__list" role="rowgroup">
        {rows}
      </ul>
    </div>
  </section>
</div>
</div></div>
"""


def _set_body_attrs(markup: str, lang: str) -> str:
    def repl(match: re.Match[str]) -> str:
        attrs = match.group(1)
        attrs = re.sub(r'\sclass="[^"]*"', "", attrs, count=1, flags=re.I)
        attrs = re.sub(r'\sid="[^"]*"', "", attrs, count=1, flags=re.I)
        attrs = re.sub(r'\sdata-lang="[^"]*"', "", attrs, count=1, flags=re.I)
        attrs = re.sub(r'\sdata-lang-page="[^"]*"', "", attrs, count=1, flags=re.I)
        # page-legal unlocks Feedback/legal-hero CSS; page-home matches Feedback gutter.
        return (
            f'<body class="page-home page-legal page-about page-editorial-board" id="top" '
            f'data-lang="{lang}" data-lang-page="{EDITORIAL_BOARD_PAGE}"{attrs}>'
        )

    return _BODY_RE.sub(repl, markup, count=1)


def build_page(lang: str) -> str:
    template_path = ROOT / lang / "about" / "mission-vision-values.html"
    if not template_path.is_file():
        raise FileNotFoundError(template_path)
    ui = ui_for(lang)
    title = f'{ui["page_title"]} · Birİnci'
    desc = ui["page_description"]
    markup = template_path.read_text(encoding="utf-8")
    markup = _TITLE_RE.sub(f"<title>{_e(title)}</title>", markup, count=1)
    if _META_DESC_RE.search(markup):
        markup = _META_DESC_RE.sub(
            f'<meta name="description" content="{_eq(desc)}" />',
            markup,
            count=1,
        )
    else:
        markup = markup.replace(
            "</title>",
            f'</title>\n  <meta name="description" content="{_eq(desc)}" />',
            1,
        )
    markup = _OG_TITLE_RE.sub(
        f'<meta property="og:title" content="{_eq(title)}" />', markup, count=1
    )
    markup = _OG_DESC_RE.sub(
        f'<meta property="og:description" content="{_eq(desc)}" />', markup, count=1
    )
    markup = _TW_TITLE_RE.sub(
        f'<meta name="twitter:title" content="{_eq(title)}" />', markup, count=1
    )
    markup = _TW_DESC_RE.sub(
        f'<meta name="twitter:description" content="{_eq(desc)}" />', markup, count=1
    )
    markup = _set_body_attrs(markup, lang)
    main = f'<main id="main">\n{build_main(lang)}\n</main>'
    if not _MAIN_RE.search(markup):
        raise RuntimeError(f"No <main> in {template_path}")
    markup = _MAIN_RE.sub(main, markup, count=1)
    rel = f"{lang}/{EDITORIAL_BOARD_PAGE}"
    markup = patch_emitted_html(markup, lang, rel_path=rel)
    markup = ensure_lang_switcher_dropdown(markup, lang, rel)
    markup = ensure_seo_head(markup, lang, rel_path=rel)
    return markup


def write_all() -> list[Path]:
    written: list[Path] = []
    # Two passes so lang-switcher / hreflang see every locale sibling on disk.
    for _pass in (1, 2):
        written = []
        for lang in LIVE_LANGS:
            dest = ROOT / lang / "about" / "editorial-board.html"
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(build_page(lang), encoding="utf-8", newline="\n")
            written.append(dest)
    return written


if __name__ == "__main__":
    paths = write_all()
    for path in paths:
        print(path.relative_to(ROOT).as_posix())
    print(f"build_editorial_board_pages: wrote {len(paths)} pages")
