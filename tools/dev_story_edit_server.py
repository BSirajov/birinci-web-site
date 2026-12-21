# -*- coding: utf-8 -*-
"""Local-only page edit API: stories + category/about/discovery/figure saves.

Run:  python tools/dev_story_edit_server.py
API:  http://127.0.0.1:8768/api/dev/ping
      http://127.0.0.1:8768/api/dev/save-story  (POST JSON)
      http://127.0.0.1:8768/api/dev/save-category-meta
      http://127.0.0.1:8768/api/dev/save-about-body
      http://127.0.0.1:8768/api/dev/save-discovery
      http://127.0.0.1:8768/api/dev/save-figure

Only binds to 127.0.0.1. Intended for development, never production.
"""
from __future__ import annotations

import html
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from docx import Document
from story_note_markup import MORAL as MORAL_RE, strip_moral_label
from story_source_policy import APHORISM_STEMS, is_generic_story_notice, visible_story_paragraphs

ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1"
PORT = 8768
LANGS = frozenset({"az", "en", "ru", "ky"})
STEM_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SOURCE_RE = re.compile(
    r"(stories collected from the internet|hekayələr internetdən|geschichten aus dem internet|internet\s+sources|internet\s+mənb|открыт\w*\s+источник|интернет|"
    r"(?:source|mənbə|kaynak|источник|булак|булагы)\s*:|"
    r"hekayə\s+açıq|окуя\s+ачык|история\s+взята|story\s+was\s+obtained|"
    r"hekayələr\s+açıq|рассказы\s+взяты|stories\s+are\s+taken|"
    r"stories\s+are\s+drawn|publicly available online sources|"
    r"аңгемелер\s+ачык)",
    re.I,
)
SITE_SOURCE = {
    "en": "The stories were sourced from the internet and edited with the help of AI.\nAll illustrations are AI-generated.",
    "az": "Hekayələr internet mənbələrindən götürülüb və süni intellektin köməyi ilə redaktə edilib.\nBütün illüstrasiyalar süni intellektlə yaradılıb.",
    "ru": "Истории взяты из интернет-источников и отредактированы с помощью ИИ.\nВсе иллюстрации созданы ИИ.",
    "de": "Die Geschichten stammen aus Internetquellen und wurden mithilfe von KI redigiert.\nAlle Illustrationen wurden mit KI erstellt.",
    "ky": "Аңгемелер интернет булактарынан алынып, жасалма интеллекттин жардамы менен редакцияланган.\nБардык сүрөттөр жасалма интеллект аркылуу түзүлгөн.",
}


def _source_paragraph_html(source_text: str) -> str:
    if is_generic_story_notice(source_text):
        return ""
    lines = [ln.strip() for ln in str(source_text or "").splitlines() if ln.strip()]
    if not lines and str(source_text or "").strip():
        lines = [str(source_text).strip()]
    inner = "".join(
        f'<span class="story__source-line">{html.escape(ln)}</span>' for ln in lines
    )
    return f'<p class="story__source">{inner}</p>'


def _set_paragraph_text(paragraph, text: str) -> None:
    runs = paragraph.runs
    if runs:
        runs[0].text = text
        for run in runs[1:]:
            run.text = ""
    else:
        paragraph.add_run(text)


def _visible_paragraphs(doc: Document) -> list:
    return [p for p in doc.paragraphs if (p.text or "").strip()]


def update_docx(
    path: Path,
    title: str,
    body: list[str],
    moral: str,
    source: str | None = None,
) -> None:
    if not path.is_file():
        raise FileNotFoundError(f"missing docx: {path}")
    doc = Document(str(path))
    visible = _visible_paragraphs(doc)
    if len(visible) < 2:
        raise ValueError("docx has too few paragraphs")

    last = visible[-1].text.strip()
    explicit = (source or "").strip()
    if explicit:
        keep_source = True
        source_text = explicit
    else:
        keep_source = bool(SOURCE_RE.search(last)) and not MORAL_RE.match(last)
        source_text = last if keep_source else None

    target = [title, *[p for p in body if p.strip()]]
    if moral:
        target.append(moral)
    if keep_source and source_text:
        target.append(source_text)

    # Rewrite existing visible paragraphs; blank extras; append if needed.
    for idx, para in enumerate(visible):
        if idx < len(target):
            _set_paragraph_text(para, target[idx])
        else:
            _set_paragraph_text(para, "")

    if len(visible) < len(target):
        # Append after the last document paragraph.
        for text in target[len(visible) :]:
            doc.add_paragraph(text)

    doc.save(str(path))


def _load_json_assignment(path: Path, prefix: str) -> tuple[str, Any, str]:
    raw = path.read_text(encoding="utf-8")
    m = re.match(rf"({re.escape(prefix)}\s*=\s*)(\{{.*\}}|\[.*\])(\s*;?\s*)$", raw, re.S)
    if not m:
        raise ValueError(f"cannot parse {path.name}")
    return m.group(1), json.loads(m.group(2)), m.group(3) or ";\n"


def update_stories_data(
    lang: str,
    stem: str,
    title: str,
    body: list[str],
    moral: str,
    source: str | None = None,
) -> str | None:
    path = ROOT / lang / "assets" / "stories-data.js"
    prefix, data, suffix = _load_json_assignment(path, "window.__BIRINCI_STORIES__")
    category_slug = None
    found = False
    source = (source or "").strip() or SITE_SOURCE[lang]
    paragraphs = visible_story_paragraphs(list(body) + ([moral] if moral else []) + [source])
    for cat in data.get("categories") or []:
        for story in cat.get("stories") or []:
            if story.get("stem") != stem:
                continue
            story["title"] = title
            story["paragraphs"] = paragraphs
            category_slug = cat.get("slug")
            found = True
            break
        if found:
            break
    if not found:
        raise ValueError(f"stem {stem!r} not in {lang} stories-data")
    path.write_text(
        prefix + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + suffix,
        encoding="utf-8",
        newline="\n",
    )
    return category_slug


def update_search_index(
    lang: str,
    stem: str,
    title: str,
    body: list[str],
    moral: str,
    category: str | None,
    source: str | None = None,
) -> None:
    path = ROOT / lang / "assets" / "search-index.js"
    prefix, entries, suffix = _load_json_assignment(path, "window.__BIRINCI_SEARCH__")
    source = (source or "").strip() or SITE_SOURCE[lang]
    hay = " ".join(
        p for p in [title, category or "", *body, strip_moral_label(moral), source] if p
    ).lower()
    found = False
    for entry in entries:
        if entry.get("stem") != stem:
            continue
        entry["title"] = title
        entry["hay"] = hay
        if category:
            entry["category"] = category
        found = True
        break
    if not found:
        raise ValueError(f"stem {stem!r} not in {lang} search-index")
    path.write_text(
        prefix + json.dumps(entries, ensure_ascii=False, separators=(",", ":")) + suffix,
        encoding="utf-8",
        newline="\n",
    )


def _story_body_html(body: list[str], moral: str, lang: str, source: str | None = None) -> str:
    source_text = (source or "").strip() or SITE_SOURCE[lang]
    parts = [f"<p>{html.escape(p)}</p>" for p in body]
    if moral:
        parts.append(f'<p class="story__moral">{html.escape(strip_moral_label(moral))}</p>')
    parts.append(_source_paragraph_html(source_text))
    return "".join(parts)


def _replace_story_text_in_html(text: str, stem: str, body_html: str) -> str:
    """Replace .story__text for a stem.

    Category pages often use id=\"text-{stem}\", but many older articles use a
    prefixed id such as text-the-{stem} / text-a-{stem}. Match by article first.
    """
    exact = re.compile(
        rf'(<div class="story__text card-text" id="text-{re.escape(stem)}">)([\s\S]*?)(</div>)'
    )

    def _inject(m: re.Match[str]) -> str:
        return f"{m.group(1)}\n          {body_html}\n        {m.group(3)}"

    text2, n = exact.subn(_inject, text, count=1)
    if n == 1:
        return text2

    art = re.search(
        rf'<article class="story news-card[^"]*" id="{re.escape(stem)}"[^>]*>[\s\S]*?</article>',
        text,
    )
    if not art:
        raise ValueError(f"story article not found for {stem}")
    article = art.group(0)
    article2, n = re.subn(
        r'(<div class="story__text card-text" id="text-[^"]+">)([\s\S]*?)(</div>)',
        _inject,
        article,
        count=1,
    )
    if n != 1:
        raise ValueError(f"story text block not found for {stem}")
    return text[: art.start()] + article2 + text[art.end() :]


def update_category_html(
    lang: str,
    slug: str,
    stem: str,
    title: str,
    body: list[str],
    moral: str,
    old_title: str | None,
    source: str | None = None,
) -> None:
    path = ROOT / lang / "categories" / f"{slug}.html"
    if not path.is_file():
        raise FileNotFoundError(f"missing category page: {path}")
    text = path.read_text(encoding="utf-8")
    blurb = body[0] if body else title
    body_html = _story_body_html(body, moral, lang, source=source)

    # Replace leftover title mentions before injecting the new body so a
    # word that appears in both the old title and the new body is kept.
    if old_title and old_title != title:
        text = text.replace(old_title, title)

    text = _replace_story_text_in_html(text, stem, body_html)

    title_attr = html.escape(title, quote=True)
    title_html = html.escape(title)
    blurb_attr = html.escape(blurb, quote=True)
    blurb_html = html.escape(blurb)

    text = re.sub(
        rf'(data-stem="{re.escape(stem)}" data-title=")([^"]*)(")',
        lambda m: f"{m.group(1)}{title_attr}{m.group(3)}",
        text,
    )
    text = re.sub(
        rf'(id="{re.escape(stem)}"[^>]*data-title=")([^"]*)(")',
        lambda m: f"{m.group(1)}{title_attr}{m.group(3)}",
        text,
    )
    text = re.sub(
        rf'(<li data-stem="{re.escape(stem)}"[^>]*>\s*<a href="#{re.escape(stem)}">)([^<]*)(</a>)',
        lambda m: f"{m.group(1)}{title_html}{m.group(3)}",
        text,
    )
    text = re.sub(
        rf'(href="#{re.escape(stem)}"[^>]*data-blurb=")([^"]*)(")',
        lambda m: f"{m.group(1)}{blurb_attr}{m.group(3)}",
        text,
    )
    text, n = re.subn(
        rf'(<a class="cat-card page-card" href="#{re.escape(stem)}"[\s\S]*?<h2 class="card-title">)([^<]*)(</h2>\s*<div class="card-desc">)([^<]*)(</div>)',
        lambda m: f"{m.group(1)}{title_html}{m.group(3)}{blurb_html}{m.group(5)}",
        text,
        count=1,
    )
    text, n2 = re.subn(
        rf'(<article class="story news-card[^"]*" id="{re.escape(stem)}"[\s\S]*?<h2 class="card-title story__title">)([^<]*)(</h2>)',
        lambda m: f"{m.group(1)}{title_html}{m.group(3)}",
        text,
        count=1,
    )
    if n2 != 1:
        raise ValueError(f"article title not found for {stem}")

    _atomic_write_text(path, text)


def _atomic_write_text(path: Path, text: str, *, attempts: int = 8) -> None:
    """Write via temp+replace with retries — Windows AV/indexers often lock HTML briefly."""
    import time

    tmp = path.with_suffix(path.suffix + ".tmp")
    last_err: Exception | None = None
    for i in range(attempts):
        try:
            tmp.write_text(text, encoding="utf-8", newline="\n")
            tmp.replace(path)
            return
        except OSError as exc:
            last_err = exc
            time.sleep(0.05 * (i + 1))
    assert last_err is not None
    raise last_err


def update_sitemap(lang: str, stem: str, slug: str, title: str) -> None:
    path = ROOT / lang / "sitemap.html"
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    title_html = html.escape(title)
    text2, n = re.subn(
        rf'(href="categories/{re.escape(slug)}\.html#{re.escape(stem)}"><span>)([^<]*)(</span>)',
        lambda m: f"{m.group(1)}{title_html}{m.group(3)}",
        text,
        count=1,
    )
    if n:
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(text2, encoding="utf-8", newline="\n")
        tmp.replace(path)


def category_title_for_slug(lang: str, slug: str) -> str | None:
    path = ROOT / lang / "assets" / "stories-data.js"
    _, data, _ = _load_json_assignment(path, "window.__BIRINCI_STORIES__")
    for cat in data.get("categories") or []:
        if cat.get("slug") == slug:
            return cat.get("title")
    return None


def find_story_meta(lang: str, stem: str) -> tuple[str, str]:
    """Return (category_slug, current_title)."""
    path = ROOT / lang / "assets" / "stories-data.js"
    _, data, _ = _load_json_assignment(path, "window.__BIRINCI_STORIES__")
    for cat in data.get("categories") or []:
        for story in cat.get("stories") or []:
            if story.get("stem") == stem:
                return str(cat.get("slug") or ""), str(story.get("title") or "")
    raise ValueError(f"stem {stem!r} not found in {lang}")


def save_story(payload: dict[str, Any]) -> dict[str, Any]:
    lang = str(payload.get("lang") or "").strip().lower()
    stem = str(payload.get("stem") or "").strip().lower()
    title = " ".join(str(payload.get("title") or "").split()).strip()
    moral = " ".join(str(payload.get("moral") or "").split()).strip()
    raw_body = payload.get("body") or []
    if not isinstance(raw_body, list):
        raise ValueError("body must be a list of strings")
    body = [" ".join(str(p).split()).strip() for p in raw_body]
    body = [p for p in body if p]

    if lang not in LANGS:
        raise ValueError("invalid lang")
    if not STEM_RE.match(stem):
        raise ValueError("invalid stem")
    if not title:
        raise ValueError("title required")
    if not body:
        raise ValueError("body required")
    if not moral and stem not in APHORISM_STEMS:
        raise ValueError("moral required")
    source = " ".join(str(payload.get("source") or "").split()).strip()

    slug, old_title = find_story_meta(lang, stem)
    if not slug:
        raise ValueError("category slug missing")

    # Capture prior catalog text for the client-side diff / undo UI.
    before = {"title": old_title, "body": [], "moral": "", "source": ""}
    try:
        _, catalog, _ = _load_json_assignment(
            ROOT / lang / "assets" / "stories-data.js", "window.__BIRINCI_STORIES__"
        )
        for cat in catalog.get("categories") or []:
            for story in cat.get("stories") or []:
                if story.get("stem") != stem:
                    continue
                paras = [str(p) for p in (story.get("paragraphs") or []) if str(p).strip()]
                if paras and MORAL_RE.match(paras[-1].strip()):
                    before["moral"] = paras[-1].strip()
                    before["body"] = paras[:-1]
                elif len(paras) >= 2 and SOURCE_RE.search(paras[-1]):
                    before["source"] = paras[-1].strip()
                    if len(paras) >= 2 and MORAL_RE.match(paras[-2].strip()):
                        before["moral"] = paras[-2].strip()
                        before["body"] = paras[:-2]
                    else:
                        before["body"] = paras[:-1]
                else:
                    before["body"] = paras
                before["title"] = str(story.get("title") or old_title)
                break
    except Exception:  # noqa: BLE001 — diff is best-effort
        pass

    from story_filename_map import source_path
    docx_path = source_path(lang, stem)
    if moral and not MORAL_RE.match(moral):
        moral = {"az": "İbrət: ", "en": "Moral: ", "ru": "Мораль: ", "ky": "Сабак: "}[lang] + moral
    update_docx(docx_path, title, body, moral, source=source or None)
    update_stories_data(lang, stem, title, body, moral, source=source or None)
    cat_title = category_title_for_slug(lang, slug)
    update_search_index(lang, stem, title, body, moral, cat_title, source=source or None)
    update_category_html(lang, slug, stem, title, body, moral, old_title, source=source or None)
    update_sitemap(lang, stem, slug, title)

    rel_docx = str(docx_path.relative_to(ROOT)).replace("\\", "/")
    paths = [
        rel_docx,
        f"{lang}/categories/{slug}.html",
        f"{lang}/assets/stories-data.js",
        f"{lang}/assets/search-index.js",
        f"{lang}/sitemap.html",
    ]
    return {
        "ok": True,
        "lang": lang,
        "stem": stem,
        "title": title,
        "slug": slug,
        "docx": rel_docx,
        "paths": paths,
        "body_paragraphs": len(body),
        "before": before,
        "after": {
            "title": title,
            "body": body,
            "moral": moral,
            "source": source or SITE_SOURCE.get(lang, ""),
        },
    }


SAVE_ROUTES = {
    "/api/dev/save-story": save_story,
    "/save-story": save_story,
}


def _load_page_saves():
    """Lazy import so story-only saves still work if page helpers fail to import."""
    from dev_page_edit_saves import (  # noqa: WPS433 — tools/ on path
        save_about_body,
        save_category_meta,
        save_discovery,
        save_figure,
    )

    return {
        "/api/dev/save-category-meta": save_category_meta,
        "/save-category-meta": save_category_meta,
        "/api/dev/save-about-body": save_about_body,
        "/save-about-body": save_about_body,
        "/api/dev/save-discovery": save_discovery,
        "/save-discovery": save_discovery,
        "/api/dev/save-figure": save_figure,
        "/save-figure": save_figure,
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A003
        sys.stderr.write("%s - %s\n" % (self.address_string(), format % args))

    def _cors(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _json(self, code: int, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path in {"/api/dev/ping", "/ping"}:
            self._json(200, {"ok": True, "service": "dev-story-edit", "port": PORT})
            return
        self._json(404, {"ok": False, "error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        routes = dict(SAVE_ROUTES)
        try:
            routes.update(_load_page_saves())
        except Exception as exc:  # noqa: BLE001
            if path not in SAVE_ROUTES:
                self._json(500, {"ok": False, "error": f"page save helpers unavailable: {exc}"})
                return
        handler = routes.get(path)
        if handler is None:
            self._json(404, {"ok": False, "error": "not found"})
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > 2_000_000:
            self._json(400, {"ok": False, "error": "bad content-length"})
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("JSON object required")
            result = handler(payload)
            self._json(200, result)
        except Exception as exc:  # noqa: BLE001 — return to browser
            self._json(400, {"ok": False, "error": str(exc)})


def main() -> None:
    # Refuse non-loopback bind by construction.
    try:
        server = ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError as exc:
        print(
            f"ERROR: could not bind http://{HOST}:{PORT} ({exc}).\n"
            "Another process is already using that port — stop old "
            "dev_story_edit_server.py instances and try again.",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc
    print(f"dev page edit API on http://{HOST}:{PORT}")
    print("  GET  /api/dev/ping")
    print("  POST /api/dev/save-story")
    print("  POST /api/dev/save-category-meta")
    print("  POST /api/dev/save-about-body")
    print("  POST /api/dev/save-discovery")
    print("  POST /api/dev/save-figure")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")


if __name__ == "__main__":
    main()
