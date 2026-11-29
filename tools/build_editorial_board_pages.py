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
from i18n_config import LANG_LABELS, language_by_code  # noqa: E402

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

# Same order as ensure_lang_switcher_dropdown: for other in sorted(LIVE_LANGS)
SELECTOR_LANG_ORDER = tuple(sorted(LIVE_LANGS))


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


def _switcher_label(code: str) -> str:
    """Short code shown in the navbar language selector (AZ, DE, …)."""
    return str(LANG_LABELS.get(code) or code.upper())


def _switcher_title(code: str) -> str:
    """Native name used as the selector option title attribute."""
    row = language_by_code(code) or {}
    return str(row.get("name") or _switcher_label(code))


def _sort_header(label: str, key: str, *, aria_sort: str = "none") -> str:
    if aria_sort == "ascending":
        arrow = "▲"
    elif aria_sort == "descending":
        arrow = "▼"
    else:
        arrow = "◇"
    return (
        f'<th scope="col" class="editorial-board__col editorial-board__col--{key}" '
        f'data-sort-key="{key}" aria-sort="{aria_sort}">'
        f'<button type="button" class="editorial-board__sort" data-sort-key="{key}">'
        f'<span class="editorial-board__sort-label">{_e(label)}</span>'
        f'<span class="editorial-board__sort-arrow" aria-hidden="true">{arrow}</span>'
        f"</button></th>"
    )


def _code_cell(code: str, flag_src: str) -> str:
    short = _switcher_label(code)
    title = _switcher_title(code)
    return (
        f'<td class="editorial-board__col editorial-board__col--code" '
        f'data-sort-value="{_eq(code)}" data-lang="{_eq(code)}">'
        f'<span class="editorial-board__code" title="{_eq(title)}">'
        f'<img class="lang-switcher__flag" src="{_eq(flag_src)}" '
        f'alt="" width="20" height="14" decoding="async" />'
        f"<span>{_e(short)}</span>"
        f"</span></td>"
    )


def _board_script(lang: str) -> str:
    order_json = ",".join(SELECTOR_LANG_ORDER)
    # Minimal page-scoped sort: code column uses selector order; others use Intl.Collator.
    return f"""
<script>
(function () {{
  var table = document.getElementById("editorial-board-table");
  if (!table) return;
  var tbody = table.tBodies[0];
  if (!tbody) return;
  var order = (table.getAttribute("data-lang-order") || "{order_json}").split(",");
  var collator = new Intl.Collator("{_eq(lang)}" || document.documentElement.lang || "en", {{
    sensitivity: "base",
    numeric: true
  }});
  var headers = table.querySelectorAll("thead th[data-sort-key]");

  function cellValue(row, key) {{
    var cell = row.querySelector('[data-sort-key="' + key + '"], .editorial-board__col--' + key);
    if (!cell) return "";
    return cell.getAttribute("data-sort-value") || cell.textContent.trim();
  }}

  function compare(a, b, key, dir) {{
    var av = cellValue(a, key);
    var bv = cellValue(b, key);
    var result = 0;
    if (key === "code") {{
      var ai = order.indexOf(av);
      var bi = order.indexOf(bv);
      if (ai < 0) ai = order.length;
      if (bi < 0) bi = order.length;
      result = ai - bi;
    }} else {{
      result = collator.compare(av, bv);
    }}
    return dir === "descending" ? -result : result;
  }}

  function setArrow(th, state) {{
    var arrow = th.querySelector(".editorial-board__sort-arrow");
    if (!arrow) return;
    arrow.textContent = state === "ascending" ? "▲" : state === "descending" ? "▼" : "◇";
  }}

  function sortBy(key, dir) {{
    var rows = Array.prototype.slice.call(tbody.rows);
    rows.sort(function (a, b) {{ return compare(a, b, key, dir); }});
    rows.forEach(function (row) {{ tbody.appendChild(row); }});
    headers.forEach(function (th) {{
      var thKey = th.getAttribute("data-sort-key");
      var state = thKey === key ? dir : "none";
      th.setAttribute("aria-sort", state);
      setArrow(th, state);
    }});
  }}

  headers.forEach(function (th) {{
    var btn = th.querySelector(".editorial-board__sort");
    if (!btn) return;
    btn.addEventListener("click", function () {{
      var key = th.getAttribute("data-sort-key");
      var current = th.getAttribute("aria-sort");
      var next = current === "ascending" ? "descending" : "ascending";
      sortBy(key, next);
    }});
  }});
}})();
</script>
"""


def build_main(lang: str) -> str:
    ui = ui_for(lang)
    title = ui["page_title"]
    lead = ui["lead"]
    panel_title = ui["panel_title"]
    panel_body = ui["panel_body"]
    # about/editorial-board.html → depth 2, same prefix as the page lang switcher.
    flag_prefix = "../../flags/"
    order_attr = ",".join(SELECTOR_LANG_ORDER)
    rows_html = []
    for row in editors_for(lang, order=SELECTOR_LANG_ORDER):
        code = row["code"]
        rows_html.append(
            "<tr>"
            + _code_cell(code, f"{flag_prefix}{code}.svg")
            + (
                f'<td class="editorial-board__col editorial-board__col--language" '
                f'data-sort-value="{_eq(row["language"])}">'
                f'<span class="editorial-board__lang">{_e(row["language"])}</span></td>'
            )
            + (
                f'<td class="editorial-board__col editorial-board__col--name" '
                f'data-sort-value="{_eq(row["name"])}">'
                f'<span class="editorial-board__name">{_e(row["name"])}</span></td>'
            )
            + "</tr>"
        )
    rows = "\n        ".join(rows_html)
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
    <div class="editorial-board__scroll">
      <table class="editorial-board__table" id="editorial-board-table"
        aria-label="{_eq(title)}" data-lang-order="{_eq(order_attr)}">
        <thead>
          <tr>
            {_sort_header(ui["code_column"], "code", aria_sort="ascending")}
            {_sort_header(ui["lang_column"], "language")}
            {_sort_header(ui["editor_column"], "name")}
          </tr>
        </thead>
        <tbody>
        {rows}
        </tbody>
      </table>
    </div>
  </section>
</div>
</div></div>
{_board_script(lang)}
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
