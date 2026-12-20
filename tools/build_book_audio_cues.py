"""Build word-start timings for book-page audio highlighting.

Each language file maps a story stem to the start time, in seconds, of every
spoken word: title, then the story paragraphs, then the moral. Trailing author
credits are omitted because the recordings do not speak them.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = Path(
    r"C:\Users\BSira\.cache\huggingface\hub\models--Systran--faster-whisper-medium"
    r"\snapshots\08e178d48790749d25932bbc082711ddcfdfbc4f"
)
MORAL_RE = re.compile(
    r"^(ibrət|ibret|nəticə|moral|lesson|(?:die\s+)?lehre|мораль|урок|үлгү|сабак)\s*:",
    re.I,
)
SOURCE_RE = re.compile(
    r"(internet\s+sources|internet\s+mənb|mənbə\s*:|source\s*:|kaynak\s*:|источник\s*:)",
    re.I,
)
LANGS = ("az", "de")


def fold(text: str) -> str:
    return (
        str(text or "")
        .replace("İ", "i")
        .replace("I", "ı")
        .casefold()
    )


def words_of(text: str) -> list[str]:
    return [part for part in re.split(r"\s+", str(text or "").strip()) if part]


def is_moral(text: str) -> bool:
    return bool(MORAL_RE.search(fold(text).strip()))


def is_credit(text: str, last: bool) -> bool:
    raw = str(text or "").strip()
    if not raw or SOURCE_RE.search(fold(raw)):
        return True
    if not last:
        return False
    if re.search(r"[.!?…:]$", raw):
        return False
    return 1 <= len(words_of(raw)) <= 4


def spoken_words(story: dict) -> list[str]:
    spoken = words_of(story.get("title") or "")
    paragraphs = [str(item or "").strip() for item in story.get("paragraphs") or [] if str(item or "").strip()]
    last = len(paragraphs) - 1
    for index, paragraph in enumerate(paragraphs):
        if is_credit(paragraph, index == last):
            continue
        spoken.extend(words_of(paragraph))
    return spoken


def norm_word(word: str) -> str:
    folded = fold(word)
    return re.sub(r"[^\wəğıöüşç]+", "", folded, flags=re.I)


def load_catalog(lang: str) -> list[dict]:
    raw = (ROOT / lang / "assets" / "stories-data.js").read_text(encoding="utf-8")
    data = json.loads(raw.split("=", 1)[1].strip().rstrip(";"))
    stories = []
    for category in data.get("categories") or []:
        stories.extend(category.get("stories") or [])
    return stories


def wav_samples(mp3: Path) -> np.ndarray:
    with tempfile.TemporaryDirectory(prefix="book_cues_") as folder:
        wav = Path(folder) / "story.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(mp3), "-ac", "1", "-ar", "16000", str(wav)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        with wave.open(str(wav), "rb") as handle:
            frames = handle.readframes(handle.getnframes())
    return np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0


def align_starts(expected: list[str], heard: list[tuple[float, str]], duration: float) -> list[float]:
    if not expected:
        return []
    if not heard:
        return estimate_starts(expected, duration)

    left = [norm_word(word) for word in expected]
    right = [norm_word(word) for _start, word in heard]
    rows, cols = len(left), len(right)
    score = [[0] * (cols + 1) for _ in range(rows + 1)]
    for i in range(1, rows + 1):
        score[i][0] = -i
    for j in range(1, cols + 1):
        score[0][j] = -j
    for i in range(1, rows + 1):
        for j in range(1, cols + 1):
            match = 2 if left[i - 1] and left[i - 1] == right[j - 1] else -1
            score[i][j] = max(
                score[i - 1][j - 1] + match,
                score[i - 1][j] - 1,
                score[i][j - 1] - 1,
            )

    paired: dict[int, float] = {}
    i, j = rows, cols
    while i > 0 and j > 0:
        match = 2 if left[i - 1] and left[i - 1] == right[j - 1] else -1
        if score[i][j] == score[i - 1][j - 1] + match:
            if match > 0:
                paired[i - 1] = float(heard[j - 1][0])
            i -= 1
            j -= 1
        elif score[i][j] == score[i - 1][j] - 1:
            i -= 1
        else:
            j -= 1

    starts = [paired.get(index) for index in range(rows)]
    known = [index for index, value in enumerate(starts) if value is not None]
    if not known:
        return estimate_starts(expected, duration)
    for index in range(rows):
        if starts[index] is not None:
            continue
        prev = max((item for item in known if item < index), default=None)
        nxt = min((item for item in known if item > index), default=None)
        if prev is None:
            starts[index] = max(0.0, float(starts[nxt]) - 0.28 * (nxt - index))
        elif nxt is None:
            starts[index] = min(duration, float(starts[prev]) + 0.28 * (index - prev))
        else:
            span = float(starts[nxt]) - float(starts[prev])
            starts[index] = float(starts[prev]) + span * ((index - prev) / (nxt - prev))
    cleaned = []
    last = 0.0
    for value in starts:
        current = max(last, min(duration, float(value)))
        cleaned.append(round(current, 2))
        last = current
    return cleaned


def estimate_starts(words: list[str], duration: float) -> list[float]:
    weights = [max(1, len(norm_word(word))) for word in words]
    total = sum(weights) or 1
    starts = []
    cursor = 0
    for weight in weights:
        starts.append(round(duration * (cursor / total), 2))
        cursor += weight
    return starts


def transcribe(model, samples: np.ndarray, lang: str) -> list[tuple[float, str]]:
    segments, _info = model.transcribe(
        samples,
        language=lang,
        word_timestamps=True,
        beam_size=1,
        vad_filter=False,
    )
    heard = []
    for segment in segments:
        for word in segment.words or []:
            token = str(word.word or "").strip()
            if token:
                heard.append((float(word.start), token))
    return heard


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lang", choices=LANGS, action="append")
    parser.add_argument("--stem", action="append")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    langs = tuple(args.lang) if args.lang else LANGS

    from faster_whisper import WhisperModel

    model = WhisperModel(str(MODEL_DIR), device="cpu", compute_type="int8")
    for lang in langs:
        out = ROOT / lang / "assets" / "book-audio-cues.json"
        cues = {}
        if out.exists():
            cues = json.loads(out.read_text(encoding="utf-8"))
        done = 0
        for story in load_catalog(lang):
            stem = story.get("stem") or ""
            if args.stem and stem not in args.stem:
                continue
            mp3 = ROOT / lang / "wisdom-stories" / "audio" / f"{stem}.mp3"
            if not stem or not mp3.exists():
                continue
            expected = spoken_words(story)
            if stem in cues and len(cues[stem]) == len(expected) and not args.stem:
                continue
            samples = wav_samples(mp3)
            duration = len(samples) / 16000.0
            heard = transcribe(model, samples, lang)
            if len(heard) < max(4, int(len(expected) * 0.55)):
                print(f"{lang} {stem}: skipped weak transcript, heard {len(heard)} of {len(expected)}", flush=True)
                continue
            starts = align_starts(expected, heard, duration)
            cues[stem] = starts
            out.write_text(json.dumps(cues, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            done += 1
            print(f"{lang} {stem}: {len(starts)} words, heard {len(heard)}, {duration:.1f}s", flush=True)
            if args.limit and done >= args.limit:
                break
        print(f"{lang}: wrote {out} ({len(cues)} stories)", flush=True)


if __name__ == "__main__":
    main()
