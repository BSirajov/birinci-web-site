# -*- coding: utf-8 -*-
"""Fail if stories-data.js hasAudio flags disagree with on-disk MP3s.

Site QA rebuilds catalogs via build_website.py; without re-linking, hasAudio is
dropped and Listen falls back to browser TTS (Turkish-sounding on iOS).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from generate_story_audio import existing_audio_stems  # noqa: E402
from i18n_config import story_audio_dir  # noqa: E402
from stories_catalog import stories_data_path  # noqa: E402

CHECK_LANGS = ("az", "de", "en", "ru")


def _load_flags(lang: str) -> tuple[set[str], set[str]]:
    path = stories_data_path(lang)
    if not path.is_file():
        raise SystemExit(f"missing {path}")
    text = path.read_text(encoding="utf-8")
    blob = json.loads(text[text.find("{") : text.rfind("}") + 1])
    true_stems: set[str] = set()
    false_stems: set[str] = set()
    for cat in blob.get("categories") or []:
        for story in cat.get("stories") or []:
            stem = story.get("stem")
            if not stem:
                continue
            if story.get("hasAudio"):
                true_stems.add(stem)
            else:
                false_stems.add(stem)
    return true_stems, false_stems


def main() -> int:
    problems: list[str] = []
    for lang in CHECK_LANGS:
        audio_dir = story_audio_dir(lang)
        if not audio_dir.is_dir():
            continue
        mp3s = existing_audio_stems(lang)
        if not mp3s:
            continue
        true_stems, false_stems = _load_flags(lang)
        catalog = true_stems | false_stems
        # MP3 on disk for a catalog stem must be flagged hasAudio:true.
        missing_flag = sorted((mp3s & catalog) - true_stems)
        bogus_flag = sorted(true_stems - mp3s)
        if missing_flag:
            problems.append(
                f"{lang}: MP3 present but hasAudio not true ({len(missing_flag)}): "
                f"{', '.join(missing_flag[:8])}"
            )
        if bogus_flag:
            problems.append(
                f"{lang}: hasAudio true but MP3 missing ({len(bogus_flag)}): "
                f"{', '.join(bogus_flag[:8])}"
            )
        else:
            print(f"{lang}: hasAudio ok ({len(true_stems)} flagged, {len(mp3s)} mp3)")
    if problems:
        print("FAIL:\n  " + "\n  ".join(problems), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
