#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Batch-generate AZ wisdom-story MP3s with dialogue-aware casting.

Output: {repo}/az/wisdom-stories/audio/{stem}.mp3
Title pause: TITLE_PAUSE_SECONDS (1.8s) after spoken title.
Dual/multi voice only when dialogue (—) is present.

Voices:
  Tural   — narration + main male
  Arif    — secondary male
  Amalya  — main / younger female
  Jamila  — elderly / secondary female (replaces English Sarah for AZ)
  Mahluga — PVC clone id kept for later; not fine-tuned yet (do not use in production)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from generate_az_elevenlabs_audio import (  # noqa: E402
    TITLE_PAUSE_SECONDS,
    concat_mp3_files,
    extract_payloads,
    load_dotenv,
    split_title_body,
    tts_request,
    write_silence_mp3,
)

MODEL = "eleven_v4"
FMT = "mp3_44100_128"
CHUNK = 2200

VOICE_TURAL = "cRLl2R4P8bz5mqReHveQ"
VOICE_ARIF = "ZQJv3hwvRAIC7fvWZ1Qr"
VOICE_AMALYA = "DZaip8UahF0Qri1FxU8M"
VOICE_JAMILA = "YF0YbuRbdIqByDxQbGd8"  # elderly / secondary AZ female (production)
VOICE_MAHLUGA = "ZNqrD1jGN4j28Xe6hbdW"  # PVC not fine-tuned yet — do not use for TTS
# Production elderly/secondary female slot (Jamila). Older scripts imported VOICE_SARAH.
VOICE_SARAH = VOICE_JAMILA

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def fold_az(s: str) -> str:
    return (s or "").replace("\u0130", "I").replace("ı", "i").casefold()


FEMALE_CUES = tuple(
    fold_az(x)
    for x in (
        "anam",
        "anasının",
        "anasına",
        " ana ",
        "ana dedi",
        "ana cavab",
        "qadın",
        "qadının",
        "qızı",
        "qızın",
        " qız ",
        "bacı",
        "bacısı",
        "nənə",
        "nənəsi",
        "xanım",
        "arvad",
        "gəlin",
        "qarı",
        "qadın dedi",
        "qız dedi",
        "ana mənə",
        "anam mənə",
    )
)
MALE_CUES = tuple(
    fold_az(x)
    for x in (
        "atam",
        "atası",
        " ata ",
        "ata dedi",
        "ata cavab",
        "kişi",
        "kişinin",
        "oğul",
        "oğlu",
        "oğlan",
        "qardaş",
        "baba",
        "babası",
        "dədə",
        "mehtər",
        "mühazirəçi",
        "usta ",
        "çoban",
        "padşah",
        "hökmdar",
        "dərviş",
        "derviş",
        "qurd",
        "kişi dedi",
        "oğlan dedi",
        "ata qurd",
    )
)


def split_chunks(text: str, limit: int = CHUNK) -> list[str]:
    text = (text or "").strip()
    if len(text) <= limit:
        return [text] if text else []
    parts: list[str] = []
    cur = ""
    for sent in re.split(r"(?<=[.!?…])\s+", text):
        if not sent:
            continue
        if len(cur) + len(sent) + 1 <= limit:
            cur = f"{cur} {sent}".strip()
        else:
            if cur:
                parts.append(cur)
            while len(sent) > limit:
                parts.append(sent[:limit])
                sent = sent[limit:]
            cur = sent
    if cur:
        parts.append(cur)
    return parts


def merge_same_voice(segs: list[tuple[str, str]]) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for voice, text in segs:
        text = text.strip()
        if not text:
            continue
        if out and out[-1][0] == voice:
            out[-1] = (voice, f"{out[-1][1]} {text}".strip())
        else:
            out.append((voice, text))
    return out


def split_inline_dialogue(para: str) -> list[tuple[str, str]]:
    parts: list[tuple[str, str]] = []
    for tok in re.split(r"([—–]\s*[^—–]+)", para):
        t = tok.strip()
        if not t:
            continue
        parts.append(("dlg" if t.startswith(("—", "–")) else "narr", t))
    return parts or [("narr", para)]


ELDERLY_FEMALE_CUES = tuple(
    fold_az(x)
    for x in (
        "nənə",
        "nənəsi",
        "nənəyə",
        "yaşlı qadın",
        "yaşlı ana",
        "yaşlı anası",
        "qarı",
        "qarının",
        "ihtiyar qadın",
        "qoca qadın",
    )
)
YOUNG_FEMALE_CUES = tuple(
    fold_az(x)
    for x in (
        " qız ",
        "qız ",
        "qızı",
        "qızın",
        "qıza",
        "gəlin",
        "gəlini",
        "uşaq",
        "bala",
        "qızcığaz",
    )
)


def gender_from_context(ctx: str) -> str | None:
    f = fold_az(ctx)
    # Prefer the cue closest to the end of context (nearest to dialogue)
    best: tuple[int, str] | None = None
    for cue in FEMALE_CUES:
        i = f.rfind(cue)
        if i >= 0 and (best is None or i > best[0]):
            best = (i, "F")
    for cue in MALE_CUES:
        i = f.rfind(cue)
        if i >= 0 and (best is None or i > best[0]):
            best = (i, "M")
    return best[1] if best else None


def prefer_elderly_female(narr_ctx: str) -> bool:
    """True when the nearest female role cue in recent narration is elderly."""
    tail = f" {fold_az(narr_ctx or "")[-160:]} "
    best_i = -1
    elderly = False
    for cue in ELDERLY_FEMALE_CUES:
        i = tail.rfind(cue)
        if i > best_i:
            best_i = i
            elderly = True
    for cue in YOUNG_FEMALE_CUES:
        i = tail.rfind(cue)
        if i > best_i:
            best_i = i
            elderly = False
    return elderly if best_i >= 0 else False


def has_dialogue(text: str) -> bool:
    return any(
        p.strip().startswith(("—", "–")) or "—" in p or "–" in p
        for p in text.split("\n")
    )


def cast_story(text: str) -> tuple[str, list[tuple[str, str]], str]:
    """Return (mode, segments, note)."""
    if not has_dialogue(text):
        return "single", [(VOICE_TURAL, text)], "Tural (narration only — no dialogue)"

    # Amalya = younger/main female; Jamila = elderly / secondary female
    female_voices = [VOICE_AMALYA, VOICE_JAMILA]
    male_voices = [VOICE_TURAL, VOICE_ARIF]
    female_i = 0
    male_i = 0
    # Map rough speaker signature -> voice
    assigned: dict[str, str] = {}
    segs: list[tuple[str, str]] = []
    recent_narr = ""

    def voice_for_dlg(bit: str, narr_ctx: str) -> str:
        nonlocal female_i, male_i
        g = gender_from_context(narr_ctx) or gender_from_context(bit)
        # Attribution inside dash line: "— … — dedi qadın"
        if g is None:
            g = gender_from_context(bit)
        if g is None:
            # default ungendered dialogue to male pool
            g = "M"
        key_prefix = g
        # Stabilize by first ~40 folded chars of spoken text
        spoken = fold_az(re.sub(r"^[—–]\s*", "", bit))[:40]
        key = f"{key_prefix}:{spoken}"
        # Also group by gender turn order if similar speaker unknown
        if key not in assigned:
            if g == "F":
                # Prefer Jamila when the nearest narration cue is elderly (nənə…).
                if prefer_elderly_female(narr_ctx):
                    voice = VOICE_JAMILA
                else:
                    voice = female_voices[min(female_i, len(female_voices) - 1)]
                    female_i += 1
            else:
                voice = male_voices[min(male_i, len(male_voices) - 1)]
                male_i += 1
            assigned[key] = voice
        return assigned[key]

    for para in text.split("\n"):
        para = para.strip()
        if not para:
            continue
        if "—" not in para and "–" not in para:
            segs.append((VOICE_TURAL, para))
            recent_narr = (recent_narr + " " + para)[-400:]
            continue
        for role, bit in split_inline_dialogue(para):
            if role == "narr":
                segs.append((VOICE_TURAL, bit))
                recent_narr = (recent_narr + " " + bit)[-400:]
            else:
                # skip pure attribution fragments as dialogue voice
                fb = fold_az(bit)
                if any(
                    fold_az(w) in fb
                    for w in ("dedi", "cavab verir", "soruşdu", "səslədi", "buyurdu")
                ) and len(bit) < 80 and not re.search(r"[.!?…]$", bit.strip()):
                    segs.append((VOICE_TURAL, bit))
                    recent_narr = (recent_narr + " " + bit)[-400:]
                    continue
                segs.append((voice_for_dlg(bit, recent_narr), bit))

    segs = merge_same_voice(segs)
    voices_used = {v for v, _ in segs}
    if len(voices_used) == 1:
        mode = "single"
    elif VOICE_AMALYA in voices_used or VOICE_JAMILA in voices_used:
        mode = "multi" if len(voices_used) > 2 else "dual"
    else:
        mode = "dual" if len(voices_used) > 1 else "single"

    labels = {
        VOICE_TURAL: "Tural",
        VOICE_ARIF: "Arif",
        VOICE_AMALYA: "Amalya",
        VOICE_JAMILA: "Jamila",
    }
    note = " + ".join(sorted({labels[v] for v, _ in segs}))
    return mode, segs, note


def isolate_title(full_text: str, segs: list[tuple[str, str]]) -> list[tuple[str, str]]:
    title, body = split_title_body(full_text)
    if not title or not body:
        return segs
    rest: list[tuple[str, str]] = []
    for i, (voice, text) in enumerate(segs):
        t = text.strip()
        if i == 0:
            if t == title:
                continue
            if t.startswith(title):
                rem = t[len(title) :].lstrip(" \n")
                if rem:
                    rest.append((voice, rem))
                continue
        rest.append((voice, t))
    return [(VOICE_TURAL, title)] + rest


def synthesize_segments(
    api_key: str, segments: list[tuple[str, str]], work: Path
) -> list[Path]:
    files: list[Path] = []
    idx = 0
    for si, (voice_id, text) in enumerate(segments):
        if si == 0 and len(segments) > 1 and "\n" not in text.strip():
            out = work / f"seg_{idx:03d}.mp3"
            out.write_bytes(
                tts_request(
                    api_key=api_key,
                    voice_id=voice_id,
                    text=text.strip(),
                    model_id=MODEL,
                    output_format=FMT,
                    language_code="az",
                )
            )
            files.append(out)
            idx += 1
            time.sleep(0.3)
            sil = work / f"seg_{idx:03d}_silence.mp3"
            write_silence_mp3(sil, TITLE_PAUSE_SECONDS)
            files.append(sil)
            idx += 1
            continue
        for piece in split_chunks(text):
            out = work / f"seg_{idx:03d}.mp3"
            out.write_bytes(
                tts_request(
                    api_key=api_key,
                    voice_id=voice_id,
                    text=piece,
                    model_id=MODEL,
                    output_format=FMT,
                    language_code="az",
                )
            )
            files.append(out)
            idx += 1
            time.sleep(0.3)
    return files


def docx_payload(repo: Path, stem: str) -> dict | None:
    path = repo / "az" / "wisdom-stories" / f"{stem}.docx"
    if not path.is_file():
        return None
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    paras: list[str] = []
    for para in root.iter(f"{W_NS}p"):
        line = "".join((t.text or "") for t in para.iter(f"{W_NS}t")).strip()
        if not line:
            continue
        f = fold_az(line)
        if "hekayələr internetdən" in f or "süni intellekt" in f:
            continue
        paras.append(line)
    if not paras:
        return None
    text = "\n".join(paras).strip()
    return {
        "stem": stem,
        "title": paras[0],
        "text": text,
        "chars": len(text),
        "category": "docx-only",
    }


def load_api_key(repo: Path) -> str:
    load_dotenv(repo)
    for env_path in (repo / ".env.local", repo / ".env"):
        if not env_path.is_file():
            continue
        for line in env_path.read_text(encoding="utf-8").splitlines():
            raw = line.strip()
            if not raw or raw.startswith("#") or "=" not in raw:
                continue
            k, v = raw.split("=", 1)
            k, v = k.strip(), v.strip().strip("'").strip('"')
            if k == "ELEVENLABS_API_KEY" and v:
                os.environ[k] = v
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not key.startswith("sk_"):
        raise SystemExit("Set ELEVENLABS_API_KEY in .env.local")
    return key


def collect_jobs(repo: Path) -> list[dict]:
    by = {j["stem"]: j for j in extract_payloads(repo)}
    docx_stems = {p.stem for p in (repo / "az" / "wisdom-stories").glob("*.docx")}
    for stem in sorted(docx_stems):
        if stem not in by:
            job = docx_payload(repo, stem)
            if job:
                by[stem] = job
    return [by[s] for s in sorted(by, key=str.casefold)]


def update_manifest_flags(repo: Path, stems: list[str]) -> None:
    path = repo / "docs" / "i18n" / "translation_manifest.json"
    if not path.is_file():
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    changed = 0
    for stem in stems:
        entry = (data.get("stems") or {}).get(stem)
        if not entry:
            continue
        if entry.get("audio_az") != "done":
            entry["audio_az"] = "done"
            changed += 1
    if changed:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"manifest audio_az updated={changed}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, default=Path(r"c:\dev\birinci-web-site"))
    ap.add_argument("--limit", type=int, default=0, help="Max stories this run (0=all remaining)")
    ap.add_argument("--offset", type=int, default=0, help="Skip first N remaining")
    ap.add_argument("--stem", action="append", default=[], help="Only these stems")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument(
        "--log",
        type=Path,
        default=None,
        help="JSONL progress log path",
    )
    args = ap.parse_args(argv)

    repo = args.repo.resolve()
    out_dir = repo / "az" / "wisdom-stories" / "audio"
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = args.log or (repo / "tools" / ".cache" / "az_cast_audio_batch.jsonl")
    log_path.parent.mkdir(parents=True, exist_ok=True)

    jobs = collect_jobs(repo)
    if args.stem:
        want = set(args.stem)
        jobs = [j for j in jobs if j["stem"] in want]
    remaining = []
    for j in jobs:
        dest = out_dir / f"{j['stem']}.mp3"
        if dest.is_file() and not args.force:
            continue
        remaining.append(j)
    remaining = remaining[args.offset :]
    if args.limit and args.limit > 0:
        remaining = remaining[: args.limit]

    print(
        f"remaining_this_run={len(remaining)} title_pause={TITLE_PAUSE_SECONDS}s "
        f"out={out_dir}"
    )
    if args.dry_run:
        for j in remaining[:30]:
            mode, segs, note = cast_story(j["text"])
            print(f"  {j['stem']}: {j['chars']} chars mode={mode} segs={len(segs)} {note}")
        if len(remaining) > 30:
            print(f"  … +{len(remaining) - 30} more")
        return 0

    api_key = load_api_key(repo)
    done_stems: list[str] = []
    errors: list[str] = []

    for n, j in enumerate(remaining, 1):
        stem = j["stem"]
        dest = out_dir / f"{stem}.mp3"
        mode, segs, note = cast_story(j["text"])
        segs = isolate_title(j["text"], segs)
        print(
            f"[{n}/{len(remaining)}] {stem} chars={j['chars']} mode={mode} "
            f"segs={len(segs)} :: {note}"
        )
        try:
            with tempfile.TemporaryDirectory(prefix=f"el_{stem}_") as td:
                files = synthesize_segments(api_key, segs, Path(td))
                concat_mp3_files(files, dest)
            size = dest.stat().st_size
            rec = {
                "stem": stem,
                "title": j.get("title"),
                "mode": mode,
                "note": note,
                "chars": j["chars"],
                "bytes": size,
                "title_pause": TITLE_PAUSE_SECONDS,
            }
            with log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(f"  wrote {dest.name} bytes={size}")
            done_stems.append(stem)
        except Exception as exc:
            err = f"{stem}: {exc}"
            print("  ERROR", err)
            errors.append(err)
            with log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({"stem": stem, "error": str(exc)}, ensure_ascii=False) + "\n")
            # brief backoff on API errors
            time.sleep(2.0)

    if done_stems:
        update_manifest_flags(repo, done_stems)
    print(f"Done. ok={len(done_stems)} err={len(errors)} log={log_path}")
    if errors:
        print("Errors:")
        for e in errors[:20]:
            print(" ", e)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
