#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Count plain-text characters of Azerbaijani wisdom stories for ElevenLabs TTS.

Full plan + measured report: Project store ``docs/elevenlabs-az-character-count.md``.

Source of truth: published HTML articles in ``{repo}/az/categories/*.html``
(``article.story``). Optional cross-check against ``az/assets/stories-data.js``.

Extraction rules (what would be sent to ElevenLabs as one story body):

INCLUDED
  - Story title (from ``h2.story__title`` / ``data-title``), spoken once at start
  - Body paragraphs inside ``.story__text`` (dialogue em-dashes kept)
  - Moral paragraph (``.story__moral``). If the HTML moral omits the ``İbrət:``
    prefix, it is prepended so the spoken convention matches the catalog

EXCLUDED
  - ``.story__source`` author bylines (e.g. Bəxtiyar Siracov / Etibar Siracsoy)
  - Internet/AI source-credit paragraphs (regex, same idea as generate_story_audio)
  - Figure captions, image alt text, UI chrome, HTML comments, scripts/styles
  - Decorative separator-only paragraphs
  - Duplicate title if it appears as the first body paragraph

NORMALIZATION
  - Unicode NFC on the final payload
  - Within each paragraph: collapse whitespace to single spaces; strip ends
  - Join title + body paragraphs with a single newline (``\\n`` counts as 1 char)
  - Dialogue dashes (—, –, leading ``- ``) are kept (not rewritten)
  - Curly quotes are kept (not stripped) — differs from Azure ``clean_speech_chunk``

Word count: Unicode whitespace split on the NFC payload.

Per-request limit flags (API docs, checked 2026-11-28 Asia/Baku):
  - eleven_v4: 100_000
  - eleven_v3: 5_000
  - eleven_multilingual_v2: 10_000 (AZ not supported — flagged for awareness only)
  - eleven_flash_v2_5: 40_000 (AZ not supported — flagged for awareness only)

Usage:
  python count_az_story_chars.py --repo c:/dev/birinci-web-site
  python count_az_story_chars.py --repo c:/dev/birinci-web-site --json out.json --md out.md
"""
from __future__ import annotations

import argparse
import html as html_lib
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ARTICLE_RE = re.compile(
    r'<article\b(?=[^>]*\bclass="[^"]*\bstory\b)[^>]*>(.*?)</article>',
    re.I | re.S,
)
ATTR_RE = re.compile(r'\b(data-stem|data-title|id)="([^"]*)"', re.I)
TITLE_RE = re.compile(
    r'<h2\b[^>]*\bclass="[^"]*\bstory__title\b[^"]*"[^>]*>(.*?)</h2>',
    re.I | re.S,
)
TEXT_BLOCK_RE = re.compile(
    r'<div\b[^>]*\bclass="[^"]*\bstory__text\b[^"]*"[^>]*>(.*?)</div>',
    re.I | re.S,
)
P_RE = re.compile(r"<p\b([^>]*)>(.*?)</p>", re.I | re.S)
TAG_RE = re.compile(r"<[^>]+>")
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
SCRIPT_STYLE_RE = re.compile(r"<(script|style)\b[^>]*>.*?</\1>", re.I | re.S)

SOURCE_CREDIT_RE = re.compile(
    r"(internet\s+sources|internet\s+mənb|internet\s+kaynak|"
    r"открыт\w*\s+источник|"
    r"süni\s+intellekt|"
    r"illustrations?\s+.*(?:AI|süni)|"
    r"(?:source|mənbə|kaynak|источник|булак|булагы)\s*:)",
    re.I,
)
IBRAt_RE = re.compile(r"^(ibrət|ibret)\s*:", re.I)

# Model limits from https://elevenlabs.io/docs/overview/models (2026-11-28)
MODEL_LIMITS = {
    "eleven_v4": 100_000,
    "eleven_v3": 5_000,
    "eleven_multilingual_v2": 10_000,
    "eleven_flash_v2_5": 40_000,
}
AZ_SUPPORTED_MODELS = ("eleven_v4", "eleven_v3")  # + turbo variants; not v2/flash


@dataclass
class StoryRow:
    stem: str
    title: str
    category_file: str
    category_slug: str
    chars_with_spaces: int
    chars_without_spaces: int
    words: int
    paragraphs_body: int
    has_moral: bool
    flags: list[str] = field(default_factory=list)
    payload_preview: str = ""


def strip_tags(fragment: str) -> str:
    text = SCRIPT_STYLE_RE.sub(" ", fragment or "")
    text = COMMENT_RE.sub(" ", text)
    text = TAG_RE.sub(" ", text)
    text = html_lib.unescape(text)
    return text


def norm_para(text: str) -> str:
    t = strip_tags(text)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def fold_az_i(text: str) -> str:
    return (text or "").replace("İ", "i").replace("I", "i").replace("ı", "i")


def is_source_credit(text: str) -> bool:
    return bool(SOURCE_CREDIT_RE.search(fold_az_i(text.strip().strip("«»\"“”"))))


def is_decorative(text: str) -> bool:
    raw = (text or "").strip()
    if not raw:
        return True
    if re.fullmatch(r"[\s\*•·\-–—._=~]+", raw):
        return True
    if not re.search(r"[\wÀ-öø-ÿĞğİıŞşÇçÖöÜüƏə]", raw, re.UNICODE):
        return True
    return False


def parse_article(article_html: str, category_file: str) -> StoryRow | None:
    head = article_html[:800]
    attrs = {k.lower(): v for k, v in ATTR_RE.findall(head)}
    stem = attrs.get("data-stem") or attrs.get("id") or ""
    title_attr = attrs.get("data-title") or ""

    title_m = TITLE_RE.search(article_html)
    title = norm_para(title_m.group(1)) if title_m else norm_para(title_attr)
    if not stem:
        return None

    text_m = TEXT_BLOCK_RE.search(article_html)
    block = text_m.group(1) if text_m else ""
    body_parts: list[str] = []
    has_moral = False
    flags: list[str] = []

    for attrs_s, inner in P_RE.findall(block):
        classes = ""
        cm = re.search(r'\bclass="([^"]*)"', attrs_s or "", re.I)
        if cm:
            classes = cm.group(1).lower()
        if "story__source" in classes:
            continue  # author byline — not read aloud
        para = norm_para(inner)
        if is_decorative(para):
            continue
        if is_source_credit(para):
            continue
        if "story__moral" in classes:
            has_moral = True
            if not IBRAt_RE.match(fold_az_i(para)):
                para = f"İbrət: {para}"
        # Skip duplicate title as first/any body para
        if title and para.casefold() == title.casefold():
            continue
        body_parts.append(para)

    if not body_parts and not title:
        flags.append("empty")

    segments = []
    if title:
        segments.append(title)
    segments.extend(body_parts)
    payload = unicodedata.normalize("NFC", "\n".join(segments).strip())

    if not payload:
        flags.append("empty")
    chars_ws = len(payload)
    chars_ns = len(re.sub(r"\s+", "", payload, flags=re.UNICODE))
    words = len(payload.split()) if payload else 0

    for model, limit in MODEL_LIMITS.items():
        if chars_ws > limit:
            flags.append(f"over_{model}_{limit}")

    if not has_moral:
        flags.append("no_moral")

    slug = Path(category_file).stem
    return StoryRow(
        stem=stem,
        title=title or stem,
        category_file=category_file,
        category_slug=slug,
        chars_with_spaces=chars_ws,
        chars_without_spaces=chars_ns,
        words=words,
        paragraphs_body=len(body_parts),
        has_moral=has_moral,
        flags=flags,
        payload_preview=payload[:180].replace("\n", " / "),
    )


def inventory_html(repo: Path) -> list[StoryRow]:
    cat_dir = repo / "az" / "categories"
    if not cat_dir.is_dir():
        raise SystemExit(f"Missing category dir: {cat_dir}")
    rows: list[StoryRow] = []
    for path in sorted(cat_dir.glob("*.html")):
        raw = path.read_text(encoding="utf-8")
        for m in ARTICLE_RE.finditer(raw):
            # ARTICLE_RE captures inner only; rebuild with outer attrs from match
            # Re-scan with full tag for attrs:
            pass
        # Better: find full articles including opening tag
        for m in re.finditer(
            r'(<article\b(?=[^>]*\bclass="[^"]*\bstory\b)[^>]*>.*?</article>)',
            raw,
            re.I | re.S,
        ):
            row = parse_article(m.group(1), path.name)
            if row:
                rows.append(row)
    return rows


def flag_duplicates(rows: list[StoryRow]) -> None:
    by_stem: dict[str, list[StoryRow]] = defaultdict(list)
    by_payload: dict[str, list[StoryRow]] = defaultdict(list)
    for r in rows:
        by_stem[r.stem].append(r)
        # fingerprint without title-only variance: full payload
        key = unicodedata.normalize("NFC", f"{r.title}\n{r.chars_with_spaces}:{r.words}")
        # Use preview+counts as weak fingerprint; also full title+stem collision
        by_payload[(r.title.casefold(), r.chars_with_spaces, r.words)].append(r)
    for stem, group in by_stem.items():
        if len(group) > 1:
            for r in group:
                r.flags.append("duplicate_stem")
    for _key, group in by_payload.items():
        stems = {r.stem for r in group}
        if len(group) > 1 and len(stems) > 1:
            for r in group:
                if "duplicate_content_suspect" not in r.flags:
                    r.flags.append("duplicate_content_suspect")


def summarize(rows: list[StoryRow]) -> dict:
    total_ws = sum(r.chars_with_spaces for r in rows)
    total_ns = sum(r.chars_without_spaces for r in rows)
    total_words = sum(r.words for r in rows)
    n = len(rows) or 1
    by_cat: dict[str, dict] = {}
    for r in rows:
        bucket = by_cat.setdefault(
            r.category_slug,
            {"stories": 0, "chars_with_spaces": 0, "chars_without_spaces": 0, "words": 0},
        )
        bucket["stories"] += 1
        bucket["chars_with_spaces"] += r.chars_with_spaces
        bucket["chars_without_spaces"] += r.chars_without_spaces
        bucket["words"] += r.words

    nonempty = [r for r in rows if r.chars_with_spaces > 0]
    shortest = min(nonempty, key=lambda r: r.chars_with_spaces) if nonempty else None
    longest = max(nonempty, key=lambda r: r.chars_with_spaces) if nonempty else None

    over: dict[str, int] = {}
    for model, limit in MODEL_LIMITS.items():
        over[model] = sum(1 for r in rows if r.chars_with_spaces > limit)

    flag_counts = Counter()
    for r in rows:
        for f in r.flags:
            flag_counts[f] += 1

    return {
        "story_count": len(rows),
        "total_chars_with_spaces": total_ws,
        "total_chars_without_spaces": total_ns,
        "total_words": total_words,
        "average_chars_with_spaces": round(total_ws / n, 1),
        "average_chars_without_spaces": round(total_ns / n, 1),
        "average_words": round(total_words / n, 1),
        "shortest": asdict(shortest) if shortest else None,
        "longest": asdict(longest) if longest else None,
        "by_category": by_cat,
        "over_model_limits": over,
        "flag_counts": dict(flag_counts),
        "empty_or_unreadable": [asdict(r) for r in rows if "empty" in r.flags],
        "duplicates": [asdict(r) for r in rows if "duplicate_stem" in r.flags],
    }


def render_md(rows: list[StoryRow], summary: dict, repo: Path, checked_at: str) -> str:
    lines: list[str] = []
    lines.append("# Azerbaijani story character count (ElevenLabs TTS payload)")
    lines.append("")
    lines.append(f"- Checked: **{checked_at}** (Asia/Baku)")
    lines.append(f"- Repo: `{repo}`")
    lines.append(f"- Source: `az/categories/*.html` → `article.story`")
    lines.append(f"- Stories inventoried: **{summary['story_count']}** (user estimate was ~245)")
    lines.append("")
    lines.append("## Extraction rules")
    lines.append("")
    lines.append("See script docstring in `docs/scripts/count_az_story_chars.py`.")
    lines.append("")
    lines.append("## Collection totals")
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("| --- | ---: |")
    lines.append(f"| Stories | {summary['story_count']} |")
    lines.append(f"| Characters (with spaces) | {summary['total_chars_with_spaces']:,} |")
    lines.append(f"| Characters (without spaces) | {summary['total_chars_without_spaces']:,} |")
    lines.append(f"| Words | {summary['total_words']:,} |")
    lines.append(f"| Average chars (with spaces) | {summary['average_chars_with_spaces']:,} |")
    lines.append(f"| Average words | {summary['average_words']:,} |")
    if summary["shortest"]:
        s = summary["shortest"]
        lines.append(
            f"| Shortest | {s['chars_with_spaces']:,} — `{s['stem']}` ({s['title']}) |"
        )
    if summary["longest"]:
        s = summary["longest"]
        lines.append(
            f"| Longest | {s['chars_with_spaces']:,} — `{s['stem']}` ({s['title']}) |"
        )
    lines.append("")
    lines.append("## Totals by category")
    lines.append("")
    lines.append("| Category | Stories | Chars (spaces) | Chars (no spaces) | Words |")
    lines.append("| --- | ---: | ---: | ---: | ---: |")
    for slug, b in sorted(summary["by_category"].items(), key=lambda kv: (-kv[1]["stories"], kv[0])):
        lines.append(
            f"| `{slug}` | {b['stories']} | {b['chars_with_spaces']:,} | "
            f"{b['chars_without_spaces']:,} | {b['words']:,} |"
        )
    lines.append("")
    lines.append("## Per-request limit flags")
    lines.append("")
    lines.append("| Model | Limit | Stories over limit | AZ supported? |")
    lines.append("| --- | ---: | ---: | --- |")
    for model, limit in MODEL_LIMITS.items():
        az = "yes" if model in AZ_SUPPORTED_MODELS else "no (listed for awareness)"
        lines.append(f"| `{model}` | {limit:,} | {summary['over_model_limits'][model]} | {az} |")
    lines.append("")
    lines.append("## Flags")
    lines.append("")
    if summary["flag_counts"]:
        for k, v in sorted(summary["flag_counts"].items()):
            lines.append(f"- `{k}`: {v}")
    else:
        lines.append("- none")
    lines.append("")
    lines.append("## Per-story table")
    lines.append("")
    lines.append("| # | Category | Stem | Title | Chars | No-spaces | Words | Flags |")
    lines.append("| ---: | --- | --- | --- | ---: | ---: | ---: | --- |")
    for i, r in enumerate(sorted(rows, key=lambda x: (x.category_slug, x.stem)), 1):
        flags = ", ".join(r.flags) if r.flags else ""
        title = r.title.replace("|", "\\|")
        lines.append(
            f"| {i} | `{r.category_slug}` | `{r.stem}` | {title} | "
            f"{r.chars_with_spaces:,} | {r.chars_without_spaces:,} | {r.words:,} | {flags} |"
        )
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--repo",
        type=Path,
        default=Path(r"c:\dev\birinci-web-site"),
        help="Path to birinci-web-site repo root",
    )
    ap.add_argument("--json", type=Path, help="Write machine-readable JSON report")
    ap.add_argument("--md", type=Path, help="Write Markdown tables")
    ap.add_argument("--csv", type=Path, help="Write CSV of per-story rows")
    args = ap.parse_args(argv)

    repo = args.repo.resolve()
    rows = inventory_html(repo)
    flag_duplicates(rows)
    summary = summarize(rows)

    baku = ZoneInfo("Asia/Baku")
    checked_at = datetime.now(baku).strftime("%Y-%m-%d %H:%M %Z")

    print(f"AZ stories: {summary['story_count']}")
    print(f"Chars with spaces: {summary['total_chars_with_spaces']:,}")
    print(f"Chars without spaces: {summary['total_chars_without_spaces']:,}")
    print(f"Words: {summary['total_words']:,}")
    print(f"Average chars: {summary['average_chars_with_spaces']}")
    if summary["shortest"]:
        s = summary["shortest"]
        print(f"Shortest: {s['chars_with_spaces']} — {s['stem']}")
    if summary["longest"]:
        s = summary["longest"]
        print(f"Longest: {s['chars_with_spaces']} — {s['stem']}")
    print("Over limits:", summary["over_model_limits"])
    print("Flags:", summary["flag_counts"])

    payload = {
        "checked_at_asia_baku": checked_at,
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "repo": str(repo),
        "extraction": {
            "include": [
                "title",
                "body paragraphs",
                "moral (İbrət: prepended if missing)",
                "dialogue dashes",
            ],
            "exclude": [
                "story__source bylines",
                "internet/AI source credits",
                "captions/alt/UI/comments",
                "decorative separators",
                "duplicate title paragraph",
            ],
            "normalization": "Unicode NFC; para whitespace collapsed; paragraphs joined with \\n",
        },
        "model_limits": MODEL_LIMITS,
        "summary": summary,
        "stories": [asdict(r) for r in sorted(rows, key=lambda x: (x.category_slug, x.stem))],
    }

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Wrote {args.json}")
    if args.md:
        args.md.parent.mkdir(parents=True, exist_ok=True)
        args.md.write_text(render_md(rows, summary, repo, checked_at), encoding="utf-8")
        print(f"Wrote {args.md}")
    if args.csv:
        import csv

        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(
                [
                    "category",
                    "stem",
                    "title",
                    "chars_with_spaces",
                    "chars_without_spaces",
                    "words",
                    "paragraphs_body",
                    "has_moral",
                    "flags",
                ]
            )
            for r in sorted(rows, key=lambda x: (x.category_slug, x.stem)):
                w.writerow(
                    [
                        r.category_slug,
                        r.stem,
                        r.title,
                        r.chars_with_spaces,
                        r.chars_without_spaces,
                        r.words,
                        r.paragraphs_body,
                        r.has_moral,
                        ";".join(r.flags),
                    ]
                )
        print(f"Wrote {args.csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
