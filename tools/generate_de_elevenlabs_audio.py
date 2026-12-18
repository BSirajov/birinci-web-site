#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Batch-generate DE wisdom-story MP3s with dialogue-aware casting.

Output: {repo}/de/wisdom-stories/audio/{stem}.mp3
Title pause: TITLE_PAUSE_SECONDS (1.8s) after spoken title.
Dual/multi voice only when German dialogue quotes („…“) are present.

Voices (AZ ↔ DE):
  Otto         — narration + main male      ↔ Tural
  Martin Jung  — secondary male             ↔ Arif
  Lana Weiss   — main / younger female      ↔ Amalya
  Lisa         — elderly / secondary female ↔ Jamila

Model: eleven_v4, language_code=de

Examples:
  python tools/generate_de_elevenlabs_audio.py --dry-run
  python tools/generate_de_elevenlabs_audio.py --stem being-human --force
  python tools/generate_de_elevenlabs_audio.py --limit 20
  python tools/generate_de_elevenlabs_audio.py --all
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

from docx import Document

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from generate_az_elevenlabs_audio import (  # noqa: E402
    TITLE_PAUSE_SECONDS,
    concat_mp3_files,
    load_dotenv,
    split_title_body,
    tts_request,
    write_silence_mp3,
)

MODEL = "eleven_v4"
FMT = "mp3_44100_128"
CHUNK = 2200
LANG = "de"

VOICE_OTTO = "FTNCalFNG5bRnkkaP5Ug"  # ↔ Tural
VOICE_MARTIN = "0hXkJOH6Cggw6YuRvaXL"  # ↔ Arif
VOICE_LANA = "rAmra0SCIYOxYmRNDSm3"  # ↔ Amalya (younger female)
VOICE_LISA = "p2Wol3C7j3rHbfOrbL18"  # ↔ Jamila (elderly female)

VOICE_LABELS = {
    VOICE_OTTO: "Otto",
    VOICE_MARTIN: "Martin Jung",
    VOICE_LANA: "Lana Weiss",
    VOICE_LISA: "Lisa",
}

SKIP_RE = re.compile(
    r"^(Moral:|Geschichten aus dem Internet|Alle Illustrationen)",
    re.I,
)
QUOTE_RE = re.compile(r"[„\"]([^„\"“]+)[“\"]")

FEMALE_CUES = (
    "frau",
    "frauen",
    "mutter",
    "großmutter",
    "grossmutter",
    "oma",
    "tochter",
    "schwester",
    "mädchen",
    "maedchen",
    "dame",
    "wirtin",
    "königin",
    "koenigin",
    "prinzessin",
    "lehrerin",
    "ältere frau",
    "aeltere frau",
    "alte frau",
)
MALE_CUES = (
    "mann",
    "männer",
    "maenner",
    "vater",
    "großvater",
    "grossvater",
    "opa",
    "sohn",
    "bruder",
    "könig",
    "koenig",
    "wesir",
    "diener",
    "herrscher",
    "händler",
    "haendler",
    "fischhändler",
    "fischhaendler",
    "lehrer",
    "derwisch",
    "bauer",
    "freund",
    "junge",
    "knabe",
)
ELDERLY_FEMALE_CUES = (
    "ältere frau",
    "aeltere frau",
    "alte frau",
    "großmutter",
    "grossmutter",
    "oma",
    "greisin",
    "alte dame",
)
YOUNG_FEMALE_CUES = (
    "tochter",
    "mädchen",
    "maedchen",
    "junge frau",
    "prinzessin",
    "schülerin",
    "schuelerin",
)


def fold_de(s: str) -> str:
    return (s or "").casefold()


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
            out[-1] = (voice, f"{out[-1][1]}\n{text}".strip())
        else:
            out.append((voice, text))
    return out


def has_dialogue(text: str) -> bool:
    return bool(QUOTE_RE.search(text or ""))


def split_quotes(paragraph: str) -> list[tuple[str, str]]:
    """Split into (role, text) where role is narr|quote."""
    parts: list[tuple[str, str]] = []
    last = 0
    for m in QUOTE_RE.finditer(paragraph):
        before = paragraph[last : m.start()].strip()
        if before:
            parts.append(("narr", before))
        quoted = m.group(1).strip()
        if quoted:
            parts.append(("quote", f"„{quoted}“"))
        last = m.end()
    tail = paragraph[last:].strip()
    if tail:
        parts.append(("narr", tail))
    if not parts:
        parts.append(("narr", paragraph.strip()))
    return parts


def gender_from_context(ctx: str) -> str | None:
    f = f" {fold_de(ctx)} "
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
    tail = f" {fold_de(narr_ctx or '')[-200:]} "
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


# Agentive speaker labels (longest first). Possessive mentions are stripped first.
SPEAKER_CUES: tuple[tuple[str, str, str], ...] = (
    ("ältere frau", "F", "elderly_woman"),
    ("aeltere frau", "F", "elderly_woman"),
    ("alte frau", "F", "elderly_woman"),
    ("alte dame", "F", "elderly_woman"),
    ("großmutter", "F", "elderly_woman"),
    ("grossmutter", "F", "elderly_woman"),
    ("fischhändler", "M", "fishmonger"),
    ("fischhaendler", "M", "fishmonger"),
    ("meine mutter", "F", "mother"),
    ("mein vater", "M", "father"),
    ("der diener", "M", "servant"),
    ("der wesir", "M", "vizier"),
    ("der könig", "M", "king"),
    ("der koenig", "M", "king"),
    ("der mann", "M", "man"),
    ("ein mann", "M", "man"),
    ("die frau", "F", "woman"),
    ("eine frau", "F", "woman"),
    ("mutter", "F", "mother"),
    ("vater", "M", "father"),
    ("lehrerin", "F", "teacher_f"),
    ("lehrer", "M", "teacher_m"),
    ("händler", "M", "merchant"),
    ("haendler", "M", "merchant"),
    ("könig", "M", "king"),
    ("koenig", "M", "king"),
    ("wesir", "M", "vizier"),
    ("diener", "M", "servant"),
    ("dame", "F", "woman"),
    ("frau", "F", "woman"),
    ("mann", "M", "man"),
)

# Strip third-person "seine Frau / seinen Wesir" when they are only mentioned,
# but KEEP mutter/vater/frau — those are often the speaking character
# ("Seine Mutter sah ihn an." → mother speaks next).
POSSESSIVE_NOUN_RE = re.compile(
    r"\b(seine[nmr]?|ihrer?|ihre|ihr|dessen|deren)\s+"
    r"(tochter|sohn|bruder|schwester|freund|freundin|eltern|"
    r"wesir|diener|könig|koenig|nachbar|nachbarin|lehrer|händler|haendler)\b",
    re.I,
)

PRONOUN_SPEAKER = re.compile(
    r"\b(sagte|fragte|antwortete|rief|erwiderte|bemerkte|fuhr\s+fort)\s+"
    r"(er|sie)\b|"
    r"\b(er|sie)\s+(sagte|fragte|antwortete|rief)\b|"
    r"\bwandte\s+(er|sie)\s+sich\b|"
    r"\banschließend\s+fragte\s+(er|sie)\b|"
    r"\bohne\s+zu\s+zögern,?\s+wandte\s+(er|sie)\b",
    re.I,
)

ATTRIB_COLON = re.compile(
    r"\b(sagte|fragte|antwortete|rief|erwiderte|lächelte|meinte)\s*:?\s*$",
    re.I,
)


def strip_possessives(ctx: str) -> str:
    return POSSESSIVE_NOUN_RE.sub(" ", ctx or "")


def nearest_speaker_cue(ctx: str) -> tuple[str, str] | None:
    """Return (gender, role_key) for the cue closest to the end of ctx."""
    f = fold_de(strip_possessives(ctx))
    best_i = -1
    best: tuple[str, str] | None = None
    for cue, gender, role in SPEAKER_CUES:
        i = f.rfind(cue)
        if i > best_i:
            best_i = i
            best = (gender, role)
    return best


def pronoun_gender(bit: str) -> str | None:
    m = PRONOUN_SPEAKER.search(bit or "")
    if not m:
        return None
    for g in m.groups():
        if g and g.casefold() in ("er", "sie"):
            return "M" if g.casefold() == "er" else "F"
    return None


TRAILING_ATTRIB_RE = re.compile(
    r"^\s*[,.]?\s*"
    r"(?:so\s+)?"
    r"(sagte|fragte|antwortete|rief|erwiderte|bemerkte|meinte|fuhr\s+fort)\s+"
    r"(er|sie|ich)"
    r"(?:\s+\w+){0,4}"
    r"\s*[.!]?\s*",
    re.I,
)

# Named speaker after the quote: „…“, sagte die Mutter / die alte Frau / der Vater
TRAILING_NAMED_RE = re.compile(
    r"^\s*[,.]?\s*"
    r"(?:so\s+)?"
    r"(sagte|fragte|antwortete|rief|erwiderte|meinte)\s+"
    r"(?:die\s+|der\s+|eine?\s+|meine\s+|mein\s+)?"
    r"(?:alte[nr]?\s+|ältere[nr]?\s+|aeltere[nr]?\s+|junge\s+|kleine\s+)?"
    r"(mutter|frau|tochter|dame|lehrerin|großmutter|grossmutter|oma|"
    r"vater|mann|könig|koenig|diener|wesir|lehrer|nachbar|freund|"
    r"junge|sohn|arzt|doktor)",
    re.I,
)


def is_proverbial_only(text: str) -> bool:
    """True when quotes are sayings, not character dialogue."""
    if not has_dialogue(text):
        return True
    if PRONOUN_SPEAKER.search(text):
        return False
    if TRAILING_ATTRIB_RE.search(text) or TRAILING_NAMED_RE.search(text):
        return False
    f = fold_de(text)
    markers = (
        " sagte",
        " fragte",
        " antwortete",
        " rief",
        " erwiderte",
        "sprach ",
        " meinte",
        " erzählte",
        "mutter",
        "frau antwortete",
        "ältere frau",
    )
    if any(m in f for m in markers) and QUOTE_RE.search(text):
        # Character speech present — not proverb-only
        proverb_frames = (
            "heißt es",
            "heisst es",
            "sagt man",
            "wie es heißt",
            "wie es heisst",
        )
        quotes = list(QUOTE_RE.finditer(text))
        if quotes and all(
            any(p in fold_de(text[m.end() : m.end() + 40]) for p in proverb_frames)
            for m in quotes
        ):
            return True
        # If any quote has character attribution, keep dual-cast path
        if any(
            TRAILING_ATTRIB_RE.match(text[m.end() : m.end() + 80])
            or TRAILING_NAMED_RE.match(text[m.end() : m.end() + 80])
            for m in quotes
        ):
            return False
        if any(
            x in f
            for x in (
                "mutter sagte",
                "frau sagte",
                "sagte sie",
                "fragte sie",
                "antwortete sie",
                "erzählte:",
                "mutter erzählte",
                "antwortete die",
                "fragte er",
                "sagte er",
            )
        ):
            return False
        # Mother↔child dialogue that uses vocatives instead of sagte
        if any(
            "„" in q and re.search(r"\b(mutter|mama|mein sohn|mein junge)\b", fold_de(q))
            for q in (m.group(0) for m in quotes)
        ):
            return False
        # Quotes without any speaker cues → treat as narration colour
        if not any(m in f for m in (" sagte", " fragte", " antwortete", " rief", " erzählte")):
            return True
        return False
    proverb_frames = (
        "heißt es",
        "heisst es",
        "sagt man",
        "wie es heißt",
        "wie es heisst",
    )
    quotes = list(QUOTE_RE.finditer(text))
    if not quotes:
        return True
    framed = 0
    for m in quotes:
        window = fold_de(text[m.end() : m.end() + 40])
        if any(p in window for p in proverb_frames):
            framed += 1
    return framed == len(quotes)


def female_voice(elderly_seen: bool, bit: str = "") -> str:
    if elderly_seen or prefer_elderly_female(bit):
        return VOICE_LISA
    return VOICE_LANA


def voice_from_trailing(trail: str, *, elderly_seen: bool) -> tuple[str | None, bool]:
    """Parse „…“, sagte sie / sagte die Mutter → (voice, elderly_seen)."""
    if not trail:
        return None, elderly_seen
    m = TRAILING_ATTRIB_RE.match(trail)
    if m:
        who = m.group(2).casefold()
        if who == "er":
            return VOICE_OTTO, elderly_seen
        if who == "sie":
            return female_voice(elderly_seen, trail), (
                True if elderly_seen or prefer_elderly_female(trail) else elderly_seen
            )
        if who == "ich":
            return VOICE_OTTO, elderly_seen
    m2 = TRAILING_NAMED_RE.match(trail)
    if m2:
        name = m2.group(2).casefold()
        if name in (
            "mutter",
            "frau",
            "tochter",
            "dame",
            "lehrerin",
            "großmutter",
            "grossmutter",
            "oma",
        ):
            eld = (
                elderly_seen
                or name in ("großmutter", "grossmutter", "oma")
                or prefer_elderly_female(trail)
                or bool(re.search(r"\balte|\bälter|\baelter", fold_de(trail[:50])))
            )
            return (VOICE_LISA if eld else VOICE_LANA), True if eld else elderly_seen
        if name in (
            "vater",
            "mann",
            "könig",
            "koenig",
            "lehrer",
            "arzt",
            "doktor",
            "freund",
            "sohn",
        ):
            return VOICE_OTTO, elderly_seen
        if name in ("diener", "wesir", "nachbar", "junge"):
            return VOICE_MARTIN, elderly_seen
    return None, elderly_seen


def pending_from_narr(bit: str, *, default: str, elderly_seen: bool) -> tuple[str, bool]:
    """Update sticky dialogue voice from a narration fragment.

    Returns (voice_id, elderly_seen). Otto is the default main male.
    """
    f = fold_de(strip_possessives(bit))
    # First-person narrator speaking ("schrie ich … an:") → Otto
    if re.search(
        r"\b(schrie|sagte|fragte|rief|antwortete)\s+ich\b|"
        r"\bich\s+(schrie|sagte|fragte|rief)\b",
        f,
    ):
        return VOICE_OTTO, elderly_seen

    # Shopkeeper / seller as speaker
    if re.search(r"\b(der|ein)\s+verkäufer\b|\bverkäufer\s+(merkte|sagte|fragte|nahm|lachte)\b", f):
        return VOICE_MARTIN, elderly_seen

    # Elderly woman entrance (incl. declined forms älteren/älterer)
    if any(
        x in f
        for x in (
            "ältere frau",
            "älteren frau",
            "älterer frau",
            "aeltere frau",
            "aelteren frau",
            "alte frau",
            "alten frau",
            "alte dame",
            "großmutter",
            "grossmutter",
        )
    ):
        return VOICE_LISA, True

    # Accompaniment "mit seiner Mutter" must not set female pending
    if re.search(r"\bmit (seiner|ihrer|der) mutter\b", f) and not any(
        x in f for x in ("sagte", "fragte", "antwortete", "erzählte")
    ):
        # fall through to later male/default cues
        f_for_mother = ""
    else:
        f_for_mother = f
    if f_for_mother and (
        any(
            x in f_for_mother
            for x in (
                "mutter erzählte",
                "mutter sagte",
                "mutter antwortete",
                "mutter rief",
                "mutter sagte leise",
                "mutter sah",
                "mutter hörte",
                "mutter reichte",
                "mutter umarmte",
                "mutter antwortete nicht",
                "frau antwortete",
                "frau sagte",
                "frau anerkennend",
                "sagte die frau",
                "fragte die frau",
                "sagte leise",
                "sie reichte",
                "sie umarmte",
                "sie hörte",
                "sie antwortete",
            )
        )
        or re.search(
            r"\bdie mutter\b|\bseine mutter\b|\bmeine mutter\b|\bsie sagte\b",
            f_for_mother,
        )
    ):
        eld = elderly_seen
        return female_voice(eld, bit), eld

    # Male counselor / wise man / doctor / father subject
    if any(
        x in f
        for x in (
            "weise mann",
            "weisen mann",
            "gütigen",
            "der arzt",
            "ein arzt",
            "doktor",
            "der vater",
            "sein vater",
            "mein vater",
            "dem vater",
            "vater kamen",
            "vater war",
            "vater lächelte",
            "vater nickte",
            "vater rief",
            "fragte er",
            "sagte er",
            "wandte er",
            "rief er",
            "antwortete er",
        )
    ) or re.search(
        r"\ber\s+(zog|fügte|reichte|schwieg|senkte|lächelte|antwortete|blickte)\b",
        f,
    ):
        return VOICE_OTTO, elderly_seen

    if re.search(
        r"(?:^|[.!?]\s*)(der könig|der koenig|der mann|ein mann|mein vater)\b",
        f,
    ) or any(
        x in f
        for x in (
            "könig war",
            "koenig war",
            "könig ließ",
            "könig fragte",
            "könig sagte",
            "mann nahm",
            "mann bedankte",
            "mann lächelte",
        )
    ):
        if not any(
            x in f
            for x in (
                "diener sagte",
                "diener lächelte",
                "fischhändler lächelte",
                "wesir antwortete",
                "ältere frau",
                "alte frau",
            )
        ):
            return VOICE_OTTO, elderly_seen

    # Do NOT treat "junge Frau" as secondary male — require word-boundary boy
    secondary_male = (
        "diener",
        "fischhändler",
        "fischhaendler",
        "händler",
        "haendler",
        "nachbar",
        "lehrer",
        "bauer",
        "wesir",
        "mitschüler",
        "mitschueler",
        "ein junge",
        "der junge",
        "knabe",
        "verkäufer",
        "verkaufer",
        "händler",
        "haendler",
    )
    attrib_verbs = (
        "sagte",
        "fragte",
        "antwortete",
        "rief",
        "lächelte",
        "erwiderte",
        "meinte",
        "erzählte",
    )
    if any(v in f for v in attrib_verbs) or f.rstrip().endswith(":"):
        if re.search(
            r"\b(befahl|wandte)\b.*\b(dem|an den)\b|\ban\s+den\b|\bzu\s+sich\b",
            f,
        ):
            if pronoun_gender(bit) == "M" or any(
                x in f for x in ("könig", "koenig", " der mann", "ein mann", "vater")
            ):
                return VOICE_OTTO, elderly_seen
        # Young woman / daughter before secondary-male names
        if re.search(r"\bjunge\s+frau\b|\btochter\b|\bmädchen\b|\bmaedchen\b", f):
            return VOICE_LANA, elderly_seen
        if any(
            x in f
            for x in (
                "diener sagte",
                "diener lächelte",
                "diener antwortete",
                "fischhändler lächelte",
                "fischhändler sagte",
                "wesir antwortete",
                "wesir sagte",
            )
        ):
            return VOICE_MARTIN, elderly_seen
        for name in secondary_male:
            if name in f:
                return VOICE_MARTIN, elderly_seen
        f_attr = re.sub(r"\bmit (seiner|ihrer|der) mutter\b", " ", f)
        if any(
            x in f_attr
            for x in (
                "mutter",
                "frau",
                "dame",
                "lehrerin",
                "schwester",
            )
        ):
            return female_voice(elderly_seen or prefer_elderly_female(bit), bit), (
                True
                if elderly_seen or prefer_elderly_female(bit)
                else elderly_seen
            )
        if any(x in f for x in ("könig", "koenig", "mann", "vater", "freund")):
            return VOICE_OTTO, elderly_seen

    pg = pronoun_gender(bit)
    if pg == "M":
        return VOICE_OTTO, elderly_seen
    if pg == "F":
        v = female_voice(elderly_seen, bit)
        return v, (True if v == VOICE_LISA else elderly_seen)

    if re.search(r"\b(eine|die)\s+frau\b", f) and any(
        x in f
        for x in (
            "trat",
            "kam",
            "näher",
            "antwortete",
            "holte",
            "dankte",
            "schüttelte",
            "zeigte",
            "saß",
        )
    ):
        v = female_voice(elderly_seen, bit)
        return v, (True if elderly_seen or prefer_elderly_female(bit) else elderly_seen)

    # "Er …" / son reactions often continue male speaker
    if (
        re.match(r"^\s*er\b", f)
        or re.match(r"^\s*sein\b", f)
        or any(
            x in f
            for x in (
                "der sohn",
                "sein gesicht",
                "er blickte",
                "er eilte",
                "er erstarrte",
                "er erkundigte",
                "er grinste",
            )
        )
    ) and not re.search(r"\bsie\b", f[:50]):
        return VOICE_OTTO, elderly_seen

    return default, elderly_seen


def cast_story(text: str) -> tuple[str, list[tuple[str, str]], str]:
    """Return (mode, segments, note).

    Narration is always Otto. Quote voices come from:
      1) trailing „…“, sagte er/sie / sagte die Mutter (same paragraph)
      2) else sticky pending from preceding narration cues
    Multi-line „…“ spanning paragraphs stay on the active quote voice.
    """
    if not has_dialogue(text) or is_proverbial_only(text):
        return "single", [(VOICE_OTTO, text)], "Otto (narration only — no dialogue)"

    segs: list[tuple[str, str]] = []
    pending = VOICE_OTTO
    elderly_seen = False
    in_quote = False
    quote_voice = VOICE_OTTO
    # Vocative mother↔son casting only for bare dialogues (no sagte/fragte tags),
    # e.g. im-tired-mom. Stories with explicit attribution use those instead.
    folded_all = fold_de(text)
    mother_son_dialog = bool(
        re.search(r"\b(mutter|mama)\b", folded_all)
        and re.search(r"\bmein sohn\b|\bmein junge\b", folded_all)
        and not re.search(
            r"\b(sagte|fragte|antwortete|rief|erwiderte)\s+(er|sie|die|der)\b",
            folded_all,
        )
    )

    for para in text.split("\n"):
        para = para.strip()
        if not para:
            continue

        # Continuation of a multi-line quote opened earlier
        if in_quote:
            if "“" in para or '"' in para:
                # closes on this line — may also have trailing attrib after close
                close_i = max(para.rfind("“"), para.rfind('"'))
                spoken = para[: close_i + 1].strip()
                trail = para[close_i + 1 :].strip()
                if spoken:
                    segs.append((quote_voice, spoken if spoken.startswith("„") or spoken.startswith('"') else f"„{spoken.strip('„“\"')}“"))
                if trail:
                    tv, elderly_seen = voice_from_trailing(trail, elderly_seen=elderly_seen)
                    if tv:
                        pending = tv
                    else:
                        pending, elderly_seen = pending_from_narr(
                            trail, default=pending, elderly_seen=elderly_seen
                        )
                    segs.append((VOICE_OTTO, trail))
                in_quote = False
            else:
                segs.append((quote_voice, para))
            continue

        opens = para.count("„") + para.count('"')
        closes = para.count("“") + (para.count('"') if "„" not in para else 0)
        # Heuristic: line starts a quote that does not close
        if (para.startswith("„") or para.startswith('"')) and "“" not in para and para.count('"') < 2:
            quote_voice = pending
            segs.append((quote_voice, para if para.startswith("„") else f"„{para.strip('\"')}"))
            in_quote = True
            continue

        if not QUOTE_RE.search(para):
            pending, elderly_seen = pending_from_narr(
                para, default=pending, elderly_seen=elderly_seen
            )
            segs.append((VOICE_OTTO, para))
            continue

        chunks = split_quotes(para)
        for i, (role, bit) in enumerate(chunks):
            if role == "narr":
                pending, elderly_seen = pending_from_narr(
                    bit, default=pending, elderly_seen=elderly_seen
                )
                segs.append((VOICE_OTTO, bit))
                continue

            voice = pending
            if i + 1 < len(chunks) and chunks[i + 1][0] == "narr":
                trail_voice, elderly_seen = voice_from_trailing(
                    chunks[i + 1][1], elderly_seen=elderly_seen
                )
                if trail_voice:
                    voice = trail_voice
                    pending = trail_voice
            elif mother_son_dialog:
                qf = fold_de(bit)
                if re.search(r"\bmein sohn\b|\bmein junge\b", qf):
                    voice = female_voice(elderly_seen, bit)
                elif re.search(r"(?<!\w)(mutter|mama)\s*([,.…!?]|$)", qf):
                    voice = VOICE_OTTO
                else:
                    # Alternate bare turns (son continues without vocative)
                    voice = (
                        VOICE_OTTO
                        if pending in (VOICE_LANA, VOICE_LISA)
                        else female_voice(elderly_seen, bit)
                    )
                pending = voice
            segs.append((voice, bit))

    segs = merge_same_voice(segs)
    voices_used = {v for v, _ in segs}
    if len(voices_used) == 1:
        mode = "single"
    elif len(voices_used) > 2:
        mode = "multi"
    else:
        mode = "dual"
    note = " + ".join(sorted({VOICE_LABELS[v] for v, _ in segs}))
    if mode == "single" and note == "Otto":
        note = "Otto (narration only — no dialogue)"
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
    return [(VOICE_OTTO, title)] + rest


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
                    language_code=LANG,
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
                    language_code=LANG,
                )
            )
            files.append(out)
            idx += 1
            time.sleep(0.3)
    return files


def public_stem_for_source(repo: Path, path: Path) -> str:
    """Use the stable site stem when the DOCX filename differs (e.g. changing-fortunes → pawn-and-the-king)."""
    manifest_path = repo / "tools" / "story-build-manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return path.stem
    resolved = path.resolve()
    for category in (manifest.get("de") or {}).get("categories") or []:
        for story in category.get("stories") or []:
            source = story.get("source") or story.get("path")
            if not source:
                continue
            if (repo / source).resolve() == resolved and story.get("stem"):
                return str(story["stem"])
    return path.stem


def docx_payload(repo: Path, path: Path) -> dict | None:
    paras: list[str] = []
    for p in Document(str(path)).paragraphs:
        line = (p.text or "").strip()
        if not line or SKIP_RE.match(line):
            continue
        paras.append(line)
    if not paras:
        return None
    text = "\n".join(paras).strip()
    return {
        "stem": public_stem_for_source(repo, path),
        "title": paras[0],
        "text": text,
        "chars": len(text),
        "source": str(path.relative_to(repo)).replace("\\", "/"),
    }


def collect_jobs(repo: Path) -> list[dict]:
    root = repo / "de" / "wisdom-stories"
    by: dict[str, dict] = {}
    for path in sorted(root.rglob("*.docx")):
        if "Franz Gruber" in path.parts or path.name.startswith("~$"):
            continue
        job = docx_payload(repo, path)
        if not job:
            continue
        # Prefer shorter path / first seen; keep unique stems
        if job["stem"] not in by:
            by[job["stem"]] = job
    return [by[s] for s in sorted(by, key=str.casefold)]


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
    if not key:
        raise SystemExit("Set ELEVENLABS_API_KEY in .env.local")
    return key


def classify_summary(jobs: list[dict]) -> dict:
    modes = {"single": 0, "dual": 0, "multi": 0}
    for j in jobs:
        mode, _, _ = cast_story(j["text"])
        modes[mode] = modes.get(mode, 0) + 1
    return modes


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, default=Path(r"c:\dev\birinci-web-site"))
    ap.add_argument("--limit", type=int, default=0, help="Max stories this run (0=all remaining)")
    ap.add_argument("--offset", type=int, default=0, help="Skip first N remaining")
    ap.add_argument("--stem", action="append", default=[], help="Only these stems")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument(
        "--classify",
        action="store_true",
        help="Print cast classification counts and exit",
    )
    ap.add_argument(
        "--log",
        type=Path,
        default=None,
        help="JSONL progress log path",
    )
    args = ap.parse_args(argv)

    repo = args.repo.resolve()
    out_dir = repo / "de" / "wisdom-stories" / "audio"
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = args.log or (repo / "tools" / ".cache" / "de_cast_audio_batch.jsonl")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "manifest.json"
    manifest: dict = {}
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            manifest = {}

    jobs = collect_jobs(repo)
    if args.stem:
        want = set(args.stem)
        jobs = [j for j in jobs if j["stem"] in want]

    if args.classify:
        modes = classify_summary(jobs)
        print(f"stories={len(jobs)} cast={modes}")
        for j in jobs[:25]:
            mode, segs, note = cast_story(j["text"])
            print(f"  {j['stem']}: chars={j['chars']} mode={mode} segs={len(segs)} {note}")
        if len(jobs) > 25:
            print(f"  … +{len(jobs) - 25} more")
        return 0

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
        f"model={MODEL} out={out_dir}"
    )
    if args.dry_run:
        for j in remaining[:40]:
            mode, segs, note = cast_story(j["text"])
            print(
                f"  {j['stem']}: {j['chars']} chars mode={mode} "
                f"segs={len(segs)} {note}"
            )
        if len(remaining) > 40:
            print(f"  … +{len(remaining) - 40} more")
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
            f"segs={len(segs)} :: {note}",
            flush=True,
        )
        try:
            with tempfile.TemporaryDirectory(prefix=f"de_{stem}_") as td:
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
                "model": MODEL,
                "title_pause": TITLE_PAUSE_SECONDS,
                "voices": sorted({VOICE_LABELS[v] for v, _ in segs}),
            }
            with log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            manifest[stem] = rec
            manifest_path.write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            print(f"  wrote {dest.name} bytes={size}", flush=True)
            done_stems.append(stem)
        except Exception as exc:
            err = f"{stem}: {exc}"
            print("  ERROR", err, flush=True)
            errors.append(err)
            with log_path.open("a", encoding="utf-8") as fh:
                fh.write(
                    json.dumps({"stem": stem, "error": str(exc)}, ensure_ascii=False) + "\n"
                )
            time.sleep(2.0)

    print(f"Done. ok={len(done_stems)} err={len(errors)} log={log_path}")
    if errors:
        print("Errors:")
        for e in errors[:20]:
            print(" ", e)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
