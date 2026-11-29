#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate Azerbaijani story MP3s via ElevenLabs TTS API (ready-to-run).

Plan/docs live in the Project store:
  docs/elevenlabs-az-character-count.md
Mirror of the store script; does not enable site Dinlə by itself.

Requires:
  - ELEVENLABS_API_KEY in the environment (never commit the key)
  - Network egress to api.elevenlabs.io
  - This repo's AZ category HTML (same extraction as count_az_story_chars.py)

Recommended model for AZ: eleven_v4 (1 credit/char via API) or
eleven_v4_turbo (0.5 credit/char via API). Multilingual v2 / Flash v2.5 do
NOT list Azerbaijani — do not use them for this corpus.

Examples:
  set ELEVENLABS_API_KEY=...
  python generate_az_elevenlabs_audio.py --repo c:/dev/birinci-web-site --dry-run
  python generate_az_elevenlabs_audio.py --repo c:/dev/birinci-web-site --pilot
  python generate_az_elevenlabs_audio.py --repo c:/dev/birinci-web-site --stem friend-of-allah
  python generate_az_elevenlabs_audio.py --repo c:/dev/birinci-web-site --all --force

Output default: {repo}/az/wisdom-stories/audio/{stem}.mp3
  (matches story stem; site player loads wisdom-stories/audio/{stem}.mp3)
Manifest:       {out_dir}/manifest.json
Title pause:    TITLE_PAUSE_SECONDS (default 1.8s silence after spoken title)

This script does NOT wire the site player or enable audio buttons — plan only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# Reuse extraction from sibling count script
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))
from count_az_story_chars import (  # noqa: E402
    MODEL_LIMITS,
    parse_article,
)

API_BASE = "https://api.elevenlabs.io/v1"
DEFAULT_MODEL = "eleven_v4"
DEFAULT_OUTPUT_FORMAT = "mp3_44100_128"  # Pro unlocks 192 kbps if desired
DEFAULT_VOICE_ID = os.environ.get("ELEVENLABS_VOICE_ID", "").strip()
# Fixed silence after the spoken title so listeners can separate title from body.
# User default (29 Nov 2026 Asia/Baku): keep until explicitly changed.
TITLE_PAUSE_SECONDS = 1.8
# Placeholder — replace after Voice Library browse (language=az, model eleven_v4).
# Do not ship a hard-coded voice without a listening QC pass.
PILOT_STEMS = (
    "friend-of-allah",
    "elephant-and-the-rope",
    "mothers-love",
    "baklava",
    "hold-my-hand",
)


def split_title_body(text: str) -> tuple[str, str]:
    """First line = title; remainder = body (may be empty)."""
    raw = (text or "").strip()
    if not raw:
        return "", ""
    if "\n" not in raw:
        return raw, ""
    title, body = raw.split("\n", 1)
    return title.strip(), body.strip()


def write_silence_mp3(path: Path, seconds: float = TITLE_PAUSE_SECONDS) -> Path:
    """Write mono 44.1 kHz 128 kbps MP3 silence of the given length."""
    seconds = max(0.0, float(seconds))
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        "anullsrc=r=44100:cl=mono",
        "-t",
        f"{seconds:.3f}",
        "-c:a",
        "libmp3lame",
        "-b:a",
        "128k",
        str(path),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return path


def concat_mp3_files(parts: list[Path], dest: Path) -> None:
    if not parts:
        raise ValueError("no mp3 parts to concat")
    if len(parts) == 1:
        dest.write_bytes(parts[0].read_bytes())
        return
    lst = dest.with_suffix(".concat.txt")
    lines = []
    for p in parts:
        esc = str(p).replace("\\", "/").replace("'", r"'\''")
        lines.append(f"file '{esc}'")
    lst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(lst),
                "-c",
                "copy",
                str(dest),
            ],
            check=True,
            capture_output=True,
        )
    finally:
        lst.unlink(missing_ok=True)


def build_story_mp3_with_title_pause(
    *,
    api_key: str,
    voice_id: str,
    text: str,
    model_id: str,
    output_format: str,
    dest: Path,
    title_pause_seconds: float = TITLE_PAUSE_SECONDS,
) -> bytes:
    """TTS title, insert fixed silence, TTS body; write dest and return bytes."""
    title, body = split_title_body(text)
    if not title:
        raise ValueError("story text has no title line")
    with tempfile.TemporaryDirectory(prefix="el_title_pause_") as td:
        work = Path(td)
        parts: list[Path] = []
        title_path = work / "title.mp3"
        title_path.write_bytes(
            tts_request(
                api_key=api_key,
                voice_id=voice_id,
                text=title,
                model_id=model_id,
                output_format=output_format,
            )
        )
        parts.append(title_path)
        if body:
            silence_path = work / "silence.mp3"
            write_silence_mp3(silence_path, title_pause_seconds)
            parts.append(silence_path)
            body_path = work / "body.mp3"
            body_path.write_bytes(
                tts_request(
                    api_key=api_key,
                    voice_id=voice_id,
                    text=body,
                    model_id=model_id,
                    output_format=output_format,
                )
            )
            parts.append(body_path)
        concat_mp3_files(parts, dest)
    return dest.read_bytes()


def load_dotenv(repo: Path) -> None:
    for path in (repo / ".env", repo / "tools" / ".env", _HERE / ".env"):
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            raw = line.strip()
            if not raw or raw.startswith("#") or "=" not in raw:
                continue
            k, v = raw.split("=", 1)
            k, v = k.strip(), v.strip().strip("'").strip('"')
            if k and v and k not in os.environ:
                os.environ[k] = v


def story_payload_from_row(row) -> str:
    """Rebuild NFC payload identical to the character-count script."""
    # Re-parse is already done; regenerate from HTML for exact bytes.
    return None  # filled by extract_payloads


def extract_payloads(repo: Path) -> list[dict]:
    """Return jobs with exact TTS text (same rules as count script)."""
    cat_dir = repo / "az" / "categories"
    jobs: list[dict] = []
    for path in sorted(cat_dir.glob("*.html")):
        raw = path.read_text(encoding="utf-8")
        for m in re.finditer(
            r'(<article\b(?=[^>]*\bclass="[^"]*\bstory\b)[^>]*>.*?</article>)',
            raw,
            re.I | re.S,
        ):
            row = parse_article(m.group(1), path.name)
            if not row or "empty" in row.flags:
                continue
            # Reconstruct payload the same way parse_article did
            # (row does not store full payload — re-extract)
            from count_az_story_chars import (
                TEXT_BLOCK_RE,
                TITLE_RE,
                P_RE,
                IBRAt_RE,
                fold_az_i,
                norm_para,
                is_decorative,
                is_source_credit,
            )

            article = m.group(1)
            title_m = TITLE_RE.search(article)
            title = norm_para(title_m.group(1)) if title_m else row.title
            text_m = TEXT_BLOCK_RE.search(article)
            block = text_m.group(1) if text_m else ""
            parts: list[str] = []
            if title:
                parts.append(title)
            for attrs_s, inner in P_RE.findall(block):
                classes = ""
                cm = re.search(r'\bclass="([^"]*)"', attrs_s or "", re.I)
                if cm:
                    classes = cm.group(1).lower()
                if "story__source" in classes:
                    continue
                para = norm_para(inner)
                if is_decorative(para) or is_source_credit(para):
                    continue
                if "story__moral" in classes and not IBRAt_RE.match(fold_az_i(para)):
                    para = f"İbrət: {para}"
                if title and para.casefold() == title.casefold():
                    continue
                parts.append(para)
            text = unicodedata.normalize("NFC", "\n".join(parts).strip())
            jobs.append(
                {
                    "stem": row.stem,
                    "title": row.title,
                    "category": row.category_slug,
                    "text": text,
                    "chars": len(text),
                    "fingerprint": hashlib.sha256(text.encode("utf-8")).hexdigest()[:24],
                }
            )
    return jobs


def tts_request(
    *,
    api_key: str,
    voice_id: str,
    text: str,
    model_id: str,
    output_format: str,
    language_code: str = "az",
) -> bytes:
    url = (
        f"{API_BASE}/text-to-speech/{urllib.parse.quote(voice_id)}"
        f"?output_format={urllib.parse.quote(output_format)}"
    )
    body = {
        "text": text,
        "model_id": model_id,
        "language_code": language_code,
    }
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("xi-api-key", api_key)
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "audio/mpeg")
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            return resp.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"ElevenLabs HTTP {exc.code}: {detail}") from exc


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, default=Path(r"c:\dev\birinci-web-site"))
    ap.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Default: {repo}/az/wisdom-stories/audio (stem.mp3 per story)",
    )
    ap.add_argument("--model", default=DEFAULT_MODEL, choices=sorted(MODEL_LIMITS) + ["eleven_v4_turbo"])
    ap.add_argument("--voice-id", default=DEFAULT_VOICE_ID, help="ElevenLabs voice_id")
    ap.add_argument("--output-format", default=DEFAULT_OUTPUT_FORMAT)
    ap.add_argument("--stem", action="append", default=[], help="Limit to stem(s)")
    ap.add_argument("--pilot", action="store_true", help="Generate PILOT_STEMS only")
    ap.add_argument("--all", action="store_true", help="Generate every AZ story")
    ap.add_argument("--force", action="store_true", help="Regenerate even if fingerprint matches")
    ap.add_argument("--dry-run", action="store_true", help="Print plan; no API calls")
    ap.add_argument("--sleep", type=float, default=0.35, help="Pause between requests (seconds)")
    args = ap.parse_args(argv)

    repo = args.repo.resolve()
    load_dotenv(repo)
    api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    out_dir = args.out_dir or (repo / "az" / "wisdom-stories" / "audio")
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "manifest.json"
    manifest: dict = {}
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            manifest = {}

    jobs = extract_payloads(repo)
    stem_filter: set[str] | None = None
    if args.pilot:
        stem_filter = set(PILOT_STEMS)
    elif args.stem:
        stem_filter = set(args.stem)
    elif not args.all and not args.dry_run:
        raise SystemExit("Pass --pilot, --stem STEM, --all, or --dry-run")

    if stem_filter is not None:
        jobs = [j for j in jobs if j["stem"] in stem_filter]

    limit = MODEL_LIMITS.get(args.model)
    if args.model == "eleven_v4_turbo":
        limit = MODEL_LIMITS.get("eleven_v4", 100_000)  # same family; confirm in docs if unsure
    over = [j for j in jobs if limit and j["chars"] > limit]
    if over:
        print(f"WARNING: {len(over)} job(s) exceed {args.model} limit {limit}")

    total_chars = sum(j["chars"] for j in jobs)
    print(f"Jobs: {len(jobs)}  chars: {total_chars:,}  model: {args.model}")
    if args.dry_run:
        for j in jobs[:20]:
            print(f"  {j['stem']}: {j['chars']}  {j['title']}")
        if len(jobs) > 20:
            print(f"  … +{len(jobs) - 20} more")
        return 0

    if not api_key:
        raise SystemExit("Set ELEVENLABS_API_KEY")
    if not args.voice_id:
        raise SystemExit(
            "Pass --voice-id or set ELEVENLABS_VOICE_ID after Voice Library QC "
            "(GET /v1/shared-voices?language=az)."
        )

    done = 0
    skipped = 0
    for j in jobs:
        prev = manifest.get(j["stem"]) or {}
        out_path = out_dir / f"{j['stem']}.mp3"
        if (
            not args.force
            and out_path.is_file()
            and prev.get("fingerprint") == j["fingerprint"]
            and prev.get("model") == args.model
            and prev.get("voice_id") == args.voice_id
        ):
            skipped += 1
            continue
        print(
            f"Generating {j['stem']} ({j['chars']} chars, "
            f"title_pause={TITLE_PAUSE_SECONDS}s)…"
        )
        audio = build_story_mp3_with_title_pause(
            api_key=api_key,
            voice_id=args.voice_id,
            text=j["text"],
            model_id=args.model,
            output_format=args.output_format,
            dest=out_path,
            title_pause_seconds=TITLE_PAUSE_SECONDS,
        )
        if not audio or len(audio) < 64:
            raise RuntimeError(f"Empty audio for {j['stem']}")
        manifest[j["stem"]] = {
            "stem": j["stem"],
            "title": j["title"],
            "category": j["category"],
            "chars": j["chars"],
            "fingerprint": j["fingerprint"],
            "model": args.model,
            "voice_id": args.voice_id,
            "output_format": args.output_format,
            "title_pause_seconds": TITLE_PAUSE_SECONDS,
            "bytes": len(audio),
            "file": out_path.name,
        }
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        done += 1
        time.sleep(max(0.0, args.sleep))

    print(f"Done. generated={done} skipped={skipped} out={out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
