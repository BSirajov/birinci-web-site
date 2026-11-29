# -*- coding: utf-8 -*-
"""Generate MP3 narration for stories via Microsoft Azure AI Speech neural voices.

Uses the Microsoft neural TTS stack (edge-tts gateway to the same Azure AI Speech
voices configured in languages.json). AZ pair is az-AZ-BabekNeural (male) and
az-AZ-BanuNeural (female). Project convention keeps Babek as the primary
narrator on every story; Banu is the female dialogue voice.

Prosody: paragraphs are classified (title / narrative / dialogue /
    question / exclaim / moral). Source lines are omitted. Dual voice (narrator +
    dialogue) comes from languages.json. AZ uses Azure SSML <prosody> plus
    restrained <emphasis> on title/moral. Rate/pitch/volume also apply as
    Communicate() fallback. Pauses are silent MP3 clips between segments
    (ffmpeg loudnorm when available; the public edge-tts gateway rejects <break>).

Examples:
  python tools/generate_story_audio.py --all
  python tools/generate_story_audio.py friend-of-god
  python tools/generate_story_audio.py --all --force
  python tools/generate_story_audio.py --lang az --all
  python tools/generate_story_audio.py value-of-your-family --force
  python tools/generate_story_audio.py friend-of-god --voice az-AZ-BanuNeural --force
  python tools/generate_story_audio.py --pilot
  python tools/generate_story_audio.py --pilot --lang az
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import html
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

# Prefer IPv4 for Edge TTS — IPv6 often fails with WinError 64 on some networks.
_orig_getaddrinfo = socket.getaddrinfo


def _getaddrinfo_ipv4_first(*args, **kwargs):  # type: ignore[no-untyped-def]
    responses = _orig_getaddrinfo(*args, **kwargs)
    ipv4 = [r for r in responses if r[0] == socket.AF_INET]
    return ipv4 or responses


socket.getaddrinfo = _getaddrinfo_ipv4_first  # type: ignore[assignment]

# edge-tts is only needed for MP3 synthesis. link_story_audio / --link-only must
# import this module in CI without that optional dependency installed.
edge_tts = None  # type: ignore[assignment]

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from i18n_config import (  # noqa: E402
    SUPPORTED_LANGS,
    TTS_DIALOGUE_VOICES,
    TTS_VOICES,
    story_audio_dir,
)
from stories_catalog import load_stories_catalog, stories_data_path  # noqa: E402

_STORIES_PREFIX = "window.__BIRINCI_STORIES__ = "
_STORY_ARTICLE_RE = re.compile(
    r'<article\b(?=[^>]*\bclass="[^"]*\bstory\b)[^>]*>',
    re.I,
)

DATA_JS = stories_data_path("az")
AUDIO_DIR = story_audio_dir("az")
MANIFEST_JSON = AUDIO_DIR / "manifest.json"

VOICE_FEMALE = "az-AZ-BanuNeural"
VOICE_MALE = "az-AZ-BabekNeural"
DEFAULT_VOICE = VOICE_MALE
DEFAULT_DIALOGUE_VOICE = VOICE_FEMALE
KNOWN_VOICES = tuple(
    dict.fromkeys(
        [
            VOICE_FEMALE,
            VOICE_MALE,
            *[voice for voice in TTS_VOICES.values() if voice],
            *[voice for voice in TTS_DIALOGUE_VOICES.values() if voice],
        ]
    )
)
LANG = "az"

# Listening-test set. --pilot with no stems uses these.
PILOT_STEMS = (
    "friend-of-allah",
    "elephant-and-the-rope",
    "mothers-love",
    "baklava",
    "gossip",
    "hold-my-hand",
    "silent-corridor",
    "weeds",
    "everyone-has-work-to-do",
    "glass-of-milk",
)
PILOT_LANGS = ("az", "en", "ru")


def configure_lang(lang: str, *, require_voice: bool = True) -> None:
    global LANG, DATA_JS, AUDIO_DIR, MANIFEST_JSON, ASSIGNMENTS_JSON
    global DEFAULT_VOICE, DEFAULT_DIALOGUE_VOICE, PROSODY_VERSION, AUDIO_CACHE_TAG
    if lang not in SUPPORTED_LANGS:
        raise SystemExit(f"Unsupported lang {lang}")
    LANG = lang
    DATA_JS = stories_data_path(lang)
    AUDIO_DIR = story_audio_dir(lang)
    MANIFEST_JSON = AUDIO_DIR / "manifest.json"
    ASSIGNMENTS_JSON = AUDIO_DIR / "voice-assignments.json"
    voice = TTS_VOICES.get(lang)
    if not voice and require_voice:
        raise SystemExit(
            f"No Edge/Azure neural voice is configured for {lang}. "
            "Story audio for this locale stays pending until a voice is available."
        )
    DEFAULT_VOICE = voice or ""
    DEFAULT_DIALOGUE_VOICE = TTS_DIALOGUE_VOICES.get(lang) or ""
    PROSODY_VERSION = _PROSODY_VERSIONS.get(lang, "v5-az-ssml")
    # Locale-agnostic cache-bust so EN/AZ/RU/KY share one query-string scheme.
    AUDIO_CACHE_TAG = "audio3"


MAX_CONCURRENCY = 2
MAX_RETRIES = 12
RETRY_BASE_DELAY = 2.0
RETRY_MAX_DELAY = 20.0
CHUNK_TIMEOUT = 90.0
PROSODY_VERSION = "v5-az-ssml"
_PROSODY_VERSIONS = {
    "az": "v5-az-ssml",
    "en": "v4-en-dual",
    "ru": "v4-az-regen",
    "ky": "v4-az-regen",
}
AUDIO_CACHE_TAG = "audio3"
ASSIGNMENTS_JSON = None

_AZURE_KEY_NAMES = ("AZURE_SPEECH_KEY", "SPEECH_KEY")
_AZURE_REGION_NAMES = ("AZURE_SPEECH_REGION", "SPEECH_REGION")
_AZURE_ENDPOINT_NAMES = ("AZURE_SPEECH_ENDPOINT", "SPEECH_ENDPOINT")


def _load_dotenv_files() -> None:
    """Load KEY=value from repo .env files without printing values."""
    for path in (ROOT / ".env", ROOT / "api" / ".env", ROOT / "tools" / ".env"):
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        for line in text.splitlines():
            raw = line.strip()
            if not raw or raw.startswith("#") or "=" not in raw:
                continue
            key, val = raw.split("=", 1)
            key = key.strip()
            val = val.strip().strip("'").strip('"')
            if key and val and key not in os.environ:
                os.environ[key] = val


def azure_speech_credentials() -> tuple[str, str, str]:
    """Return (key, region, endpoint) from env. Values are never printed."""
    _load_dotenv_files()
    key = ""
    region = ""
    endpoint = ""
    for name in _AZURE_KEY_NAMES:
        if os.environ.get(name, "").strip():
            key = os.environ[name].strip()
            break
    for name in _AZURE_REGION_NAMES:
        if os.environ.get(name, "").strip():
            region = os.environ[name].strip()
            break
    for name in _AZURE_ENDPOINT_NAMES:
        if os.environ.get(name, "").strip():
            endpoint = os.environ[name].strip()
            break
    return key, region, endpoint


def azure_speech_ready() -> bool:
    key, region, endpoint = azure_speech_credentials()
    return bool(key and (region or endpoint))


def synthesize_via_azure_rest(ssml: str, out_path: Path) -> None:
    """Official Azure AI Speech REST TTS. Raises on missing creds or HTTP errors."""
    key, region, endpoint = azure_speech_credentials()
    if not key:
        raise RuntimeError(
            "Azure Speech key missing. Set AZURE_SPEECH_KEY or SPEECH_KEY."
        )
    if endpoint:
        url = endpoint.rstrip("/") + "/cognitiveservices/v1"
    elif region:
        url = f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1"
    else:
        raise RuntimeError(
            "Azure Speech region/endpoint missing. Set AZURE_SPEECH_REGION or SPEECH_REGION."
        )
    req = urllib.request.Request(url, data=ssml.encode("utf-8"), method="POST")
    req.add_header("Ocp-Apim-Subscription-Key", key)
    req.add_header("Content-Type", "application/ssml+xml")
    req.add_header("X-Microsoft-OutputFormat", "audio-24khz-48kbitrate-mono-mp3")
    req.add_header("User-Agent", "birinci-web-site-story-audio")
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = resp.read()
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Azure Speech HTTP {exc.code}") from exc
    if not data or len(data) < 64:
        raise RuntimeError("Azure Speech returned empty audio")
    out_path.write_bytes(data)

# Role contrast via rate/pitch/volume. Azure REST may wrap these in SSML;
# edge-tts always gets the same values as Communicate() kwargs, never SSML.
PROSODY = {
    "title": {"rate": "-10%", "pitch": "-1Hz", "volume": "+0%"},
    "narrative": {"rate": "-5%", "pitch": "+0Hz", "volume": "+0%"},
    "reflective": {"rate": "-12%", "pitch": "-2Hz", "volume": "+0%"},
    "dialogue": {"rate": "+8%", "pitch": "+5Hz", "volume": "+0%"},
    "question": {"rate": "+2%", "pitch": "+8Hz", "volume": "+0%"},
    "exclaim": {"rate": "+7%", "pitch": "+5Hz", "volume": "+0%"},
    "moral": {"rate": "-18%", "pitch": "-4Hz", "volume": "+0%"},
}

# Extra same-gender speakers (3rd+) keep the two neural voices but shift delivery.
EXTRA_DELIVERY = {"rate": "+3%", "pitch": "-3Hz", "volume": "+0%"}

# Optional per-story role overrides (merged on top of PROSODY).
STORY_PROSODY_OVERRIDES: dict[str, dict[str, dict[str, str]]] = {}

# Real pauses (ms). Public edge-tts rejects <break> SSML (NoAudioReceived),
# so gaps are silent MP3 frames (or ffmpeg anullsrc) between segments.
PAUSE_MS = {
    "none": 0,
    "short": 400,
    "medium": 400,
    "long": 800,
}
_MORAL_RE = re.compile(r"^(ibrət|ibret|moral|мораль|үлгү|сабак)\s*:", re.I)
_SOURCE_RE = re.compile(
    r"(internet\s+sources|internet\s+mənb|internet\s+kaynak|"
    r"открыт\w*\s+источник|интернет|"
    r"(?:source|mənbə|kaynak|источник|булак|булагы)\s*:)",
    re.I,
)
_AUTHOR_SOURCE_STEMS = {
    "everyone-has-work-to-do",
    "weeds",
    "silent-corridor",
}

# MPEG-2 Layer III, 24 kHz, 48 kbps, mono — matches edge-tts outputFormat.
_MP3_SILENCE_FRAME = bytes.fromhex("fff364c4") + bytes(140)


def fold_az_i(text: str) -> str:
    """Map dotted/dotless I so AZ/TR İ matches ASCII i (same as the site builder)."""
    return (text or "").replace("İ", "i").replace("I", "i").replace("ı", "i")


def find_ffmpeg() -> str | None:
    return shutil.which("ffmpeg")


def synthetic_silence_mp3(ms: int) -> bytes:
    """Last-resort silent MP3 (~24 ms/frame) when ffmpeg and SSML-only breaks fail."""
    frames = max(1, int(round(max(ms, 1) / 24.0)))
    return _MP3_SILENCE_FRAME * frames


def prosody_for(stem: str, role: str, delivery: str = "primary") -> dict[str, str]:
    """Resolve rate/pitch/volume for a role, with optional per-story overrides."""
    base = dict(PROSODY.get(role) or PROSODY["narrative"])
    story_over = STORY_PROSODY_OVERRIDES.get(stem) or {}
    role_over = story_over.get(role) or story_over.get("*") or {}
    base.update(role_over)
    if delivery == "extra":
        base.update(EXTRA_DELIVERY)
    return base


def load_manifest(path: Path | None = None) -> dict[str, dict]:
    manifest_path = path or MANIFEST_JSON
    if not manifest_path.is_file():
        return {}
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def existing_audio_stems(lang: str | None = None) -> set[str]:
    audio_dir = story_audio_dir(lang or LANG)
    if not audio_dir.is_dir():
        return set()
    return {path.stem for path in audio_dir.glob("*.mp3") if path.is_file()}


def _asset_version() -> str:
    try:
        from chrome_restore import SITE_ASSET_VERSION

        base = str(SITE_ASSET_VERSION)
    except Exception:
        base = "20260823o"
    return f"{base}-{AUDIO_CACHE_TAG}"


def _inject_article_audio(html: str, rel_prefix: str, version: str, stems: set[str]) -> str:
    def repl(match: re.Match[str]) -> str:
        tag = match.group(0)
        stem_m = re.search(r'\bdata-stem="([^"]+)"', tag)
        if not stem_m:
            return tag
        stem = stem_m.group(1)
        if stem not in stems:
            return re.sub(r'\s+data-audio="[^"]*"', "", tag)
        attr = f' data-audio="{rel_prefix}{stem}.mp3?v={version}"'
        if "data-audio=" in tag:
            return re.sub(r'\s+data-audio="[^"]*"', attr, tag)
        return tag[:-1] + attr + ">"

    return _STORY_ARTICLE_RE.sub(repl, html)


def _write_text(path: Path, text: str) -> None:
    try:
        from chrome_restore import write_text_resilient

        write_text_resilient(path, text, encoding="utf-8", newline="\n")
    except Exception:
        path.write_text(text, encoding="utf-8")


def link_story_audio(lang: str | None = None) -> tuple[int, int]:
    """Mark hasAudio and attach data-audio for generated MP3s."""
    lang = lang or LANG
    stems = existing_audio_stems(lang)
    data_path = stories_data_path(lang)
    marked = 0
    if data_path.is_file():
        text = data_path.read_text(encoding="utf-8")
        start = text.find(_STORIES_PREFIX)
        if start >= 0:
            payload_start = start + len(_STORIES_PREFIX)
            blob, end = json.JSONDecoder().raw_decode(text, payload_start)
            for cat in blob.get("categories") or []:
                for story in cat.get("stories") or []:
                    stem = story.get("stem")
                    story["hasAudio"] = bool(stem and stem in stems)
                    if story["hasAudio"]:
                        marked += 1
            suffix = text[end:]
            if not suffix.startswith(";"):
                suffix = ";" + suffix.lstrip()
            _write_text(
                data_path,
                text[:start]
                + _STORIES_PREFIX
                + json.dumps(blob, ensure_ascii=False, separators=(", ", ": "))
                + suffix,
            )

    version = _asset_version()
    pages = 0
    cat_dir = ROOT / lang / "categories"
    if cat_dir.is_dir():
        for path in sorted(cat_dir.glob("*.html")):
            raw = path.read_text(encoding="utf-8")
            new = _inject_article_audio(raw, "../wisdom-stories/audio/", version, stems)
            if new != raw:
                _write_text(path, new)
                pages += 1
    home = ROOT / lang / "index.html"
    if home.is_file():
        raw = home.read_text(encoding="utf-8")
        new = re.sub(
            r'\bdata-audio-version="[^"]*"',
            f'data-audio-version="{version}"',
            raw,
            count=1,
        )
        if 'data-audio-version="' not in raw and 'data-asset-version="' in raw:
            new = re.sub(
                r'(\bdata-asset-version="[^"]*")',
                rf'\1\n         data-audio-version="{version}"',
                raw,
                count=1,
            )
        if new != raw:
            _write_text(home, new)
            pages += 1
    return marked, pages


def stems_with_voice(voice: str) -> set[str]:
    return {
        stem
        for stem, meta in load_manifest().items()
        if isinstance(meta, dict) and meta.get("voice") == voice
    }


def load_categories() -> list[dict]:
    data = load_stories_catalog(LANG)
    return list(data.get("categories", []))


def clean_speech_chunk(text: str) -> str:
    """Normalize text for TTS while keeping pause-friendly punctuation."""
    t = re.sub(r"\s+", " ", (text or "")).strip()
    t = t.replace("\u00ad", "")
    t = (
        t.replace("«", "")
        .replace("»", "")
        .replace("„", "")
        .replace("“", "")
        .replace("”", "")
        .replace("‘", "")
        .replace("’", "")
    )
    t = re.sub(r"[—–]+\s*", ", ", t)
    t = re.sub(r"(,\s*){2,}", ", ", t)
    t = re.sub(r"\s+", " ", t).strip(" ,")
    return t


def is_non_speech_paragraph(text: str) -> bool:
    """Skip decorative separators that Edge TTS cannot synthesize."""
    raw = (text or "").strip()
    if not raw:
        return True
    if re.fullmatch(r"[\s\*•·\-–—._=~]+", raw):
        return True
    cleaned = clean_speech_chunk(raw)
    if not cleaned:
        return True
    if not re.search(r"[\wÀ-öø-ÿĞğİıŞşÇçÖöÜüƏə]", cleaned, re.UNICODE):
        return True
    return False


def is_moral_paragraph(text: str) -> bool:
    return bool(_MORAL_RE.match(fold_az_i((text or "").strip())))


def is_source_paragraph(text: str) -> bool:
    return bool(_SOURCE_RE.search(fold_az_i((text or "").strip().strip("«»\"“”"))))


def is_dialogue(text: str) -> bool:
    s = text.strip()
    if not s:
        return False
    # Only line-initial markers. Mid-sentence em-dashes are narrative (e.g. mothers-love).
    if s.startswith(("—", "–", "«", "\"", "“", "„")):
        return True
    if re.match(r"^-\s+\S", s):
        return True
    return False


_FEMALE_CUE_RE = re.compile(
    r"\b("
    r"ana|anas[iı]|ana[nm]|nənə|nənəsi|bacı|bacıs[iı]|q[iı]z|q[iı]z[iı]|qad[iı]n|"
    r"xan[iı]m|qadın|arvad|gəlin|mələk|şahzadə\s*qız|mistress|mother|woman|girl|daughter|"
    r"wife|sister|grandmother|lady|queen|widow|aunt|niece|bride|princess|mum|mom|grandma|"
    r"мама|мать|матери|дочь|девочка|девушка|женщина|жена|сестра|бабушка|госпожа|царица|"
    r"принцесса|королева|невеста|тетя|тётя"
    r")\b",
    re.I,
)
_MALE_CUE_RE = re.compile(
    r"\b("
    r"ata|atas[iı]|ata[nm]|baba|babas[iı]|o[gğ]ul|o[gğ]lu|ki[sş]i|cənab|bəy|"
    r"pad[sş]ah|sultan|o[gğ]lan|dərvi[sş]|imam|molla|h[əe]kim|müəllim|"
    r"father|man|boy|son|brother|grandfather|king|mister|mr\b|husband|"
    r"uncle|nephew|groom|prince|dad|grandpa|"
    r"папа|отец|отца|сын|мальчик|мужчина|муж|брат|дедушка|господин|царь|"
    r"король|принц|дядя|старик|юноша"
    r")\b",
    re.I,
)


def _gender_cue(text: str) -> str | None:
    """Return 'female', 'male', or None from AZ/EN/RU cues."""
    folded = fold_az_i(text or "")
    female = bool(_FEMALE_CUE_RE.search(folded))
    male = bool(_MALE_CUE_RE.search(folded))
    if female and not male:
        return "female"
    if male and not female:
        return "male"
    return None


def classify_paragraph(text: str) -> tuple[str, str]:
    """Return (prosody_role, voice_role). Moral is prefix-only, never last-para fallback."""
    raw = (text or "").strip()
    cleaned = clean_speech_chunk(raw)
    if not cleaned:
        return "narrative", "narrator"
    if is_moral_paragraph(raw):
        return "moral", "narrator"
    dialogue = is_dialogue(raw)
    if cleaned.endswith("?"):
        return "question", "dialogue" if dialogue else "narrator"
    if cleaned.endswith("!"):
        return "exclaim", "dialogue" if dialogue else "narrator"
    if dialogue:
        return "dialogue", "dialogue"
    return "narrative", "narrator"


def _is_short_turn(text: str) -> bool:
    return len((text or "").split()) <= 18


def _primary_speaker_for_gender(speaker_gender: dict[int, str], gender: str) -> int | None:
    for sid, g in speaker_gender.items():
        if g == gender and sid < 2:
            return sid
    return None


def _allocate_speaker(
    speaker_gender: dict[int, str],
    gender: str,
    *,
    extra: bool = False,
    next_extra: list[int],
) -> int:
    if not extra:
        preferred = 0 if gender == "female" else 1
        if preferred not in speaker_gender or speaker_gender[preferred] == gender:
            speaker_gender[preferred] = gender
            return preferred
        existing = _primary_speaker_for_gender(speaker_gender, gender)
        if existing is not None:
            return existing
    sid = next_extra[0]
    next_extra[0] += 1
    speaker_gender[sid] = gender
    return sid


def assign_dialogue_voices(segments: list[dict], body_paras: list[str]) -> None:
    """Assign dialogue_female / dialogue_male consistently within each story.

    Narrator stays on the configured neural narrator (AZ: Babek). Dialogue
    speakers map to the male/female pair using gender cues when available,
    otherwise a stable structural assignment (first unknown → female, second
    → male). Extra speakers reuse those two voices with a delivery variant.
    Consecutive lines from the same speaker keep that voice; no random flips.
    """
    narrative_hint: str | None = None
    last_hint_for_gender: dict[str, str | None] = {"female": None, "male": None}
    speaker_gender: dict[int, str] = {}
    next_structural = "female"
    next_extra = [2]
    current_speaker: int | None = None
    para_idx = 0
    prev_dialogue_text = ""

    for seg in segments:
        if seg.get("voice_role") != "dialogue":
            cue = _gender_cue(seg.get("text") or "")
            if cue:
                narrative_hint = cue
            current_speaker = None
            prev_dialogue_text = ""
            continue

        raw_ctx = ""
        while para_idx < len(body_paras):
            cleaned = clean_speech_chunk(body_paras[para_idx])
            para_idx += 1
            if cleaned == seg.get("text"):
                raw_ctx = body_paras[para_idx - 1]
                break

        line_cue = _gender_cue(seg.get("text") or "") or _gender_cue(raw_ctx) or narrative_hint

        if current_speaker is None:
            if line_cue:
                existing = _primary_speaker_for_gender(speaker_gender, line_cue)
                new_character = bool(
                    existing is not None
                    and last_hint_for_gender.get(line_cue)
                    and narrative_hint
                    and last_hint_for_gender[line_cue] != narrative_hint
                )
                current_speaker = _allocate_speaker(
                    speaker_gender,
                    line_cue,
                    extra=new_character,
                    next_extra=next_extra,
                )
                last_hint_for_gender[line_cue] = narrative_hint or last_hint_for_gender[line_cue]
            elif 0 not in speaker_gender:
                speaker_gender[0] = next_structural
                next_structural = "male" if next_structural == "female" else "female"
                current_speaker = 0
            elif 1 not in speaker_gender:
                speaker_gender[1] = next_structural
                next_structural = "male" if next_structural == "female" else "female"
                current_speaker = 1
            else:
                current_speaker = 0
        else:
            other = 1 - current_speaker if current_speaker in (0, 1) else (
                0 if speaker_gender.get(current_speaker) == "male" else 1
            )
            cur_g = speaker_gender.get(current_speaker)
            if line_cue and cur_g and line_cue != cur_g:
                current_speaker = _allocate_speaker(
                    speaker_gender, line_cue, extra=False, next_extra=next_extra
                )
            elif line_cue and current_speaker not in speaker_gender:
                speaker_gender[current_speaker] = line_cue
            elif line_cue and line_cue == cur_g:
                pass
            elif (
                not line_cue
                and _is_short_turn(prev_dialogue_text)
                and _is_short_turn(seg.get("text") or "")
            ):
                if other not in speaker_gender:
                    speaker_gender[other] = (
                        "male"
                        if cur_g == "female"
                        else "female"
                        if cur_g == "male"
                        else next_structural
                    )
                    if speaker_gender[other] == next_structural:
                        next_structural = "male" if next_structural == "female" else "female"
                current_speaker = other

        gender = speaker_gender.get(current_speaker) or "female"
        if line_cue and current_speaker not in speaker_gender:
            speaker_gender[current_speaker] = line_cue
            gender = line_cue
        elif current_speaker in speaker_gender:
            gender = speaker_gender[current_speaker]

        seg["voice_role"] = "dialogue_female" if gender == "female" else "dialogue_male"
        seg["speaker"] = current_speaker
        seg["speaker_gender"] = gender
        seg["delivery"] = "extra" if (current_speaker or 0) >= 2 else "primary"
        prev_dialogue_text = seg.get("text") or ""


def speech_segments(story: dict) -> list[dict]:
    """Build ordered TTS segments with role-based prosody. Source lines are omitted."""
    title = clean_speech_chunk(story.get("title") or "")
    stem = str(story.get("stem") or "")
    paras = [p for p in story.get("paragraphs", []) if p and str(p).strip()]
    segments: list[dict] = []

    body_paras = []
    for i, p in enumerate(paras):
        if is_non_speech_paragraph(p):
            continue
        if is_source_paragraph(p):
            continue
        if stem in _AUTHOR_SOURCE_STEMS and i == len(paras) - 1 and not is_moral_paragraph(p):
            continue
        cleaned = clean_speech_chunk(p)
        if not cleaned:
            continue
        if title and cleaned.casefold() == title.casefold():
            continue
        body_paras.append(p)

    if title:
        segments.append(
            {
                "role": "title",
                "voice_role": "narrator",
                "text": title,
                "pause_after": "long",
                "pause_ms": PAUSE_MS["long"],
            }
        )

    for raw in body_paras:
        role, voice_role = classify_paragraph(raw)
        text = clean_speech_chunk(raw)
        if not text:
            continue
        pause = "long" if role == "moral" else "medium" if role == "dialogue" else "short"
        segments.append(
            {
                "role": role,
                "voice_role": voice_role,
                "text": text,
                "pause_after": pause,
                "pause_ms": PAUSE_MS[pause],
            }
        )

    assign_dialogue_voices(segments, body_paras)

    if segments:
        # Longer breath before the moral; no trailing pause after the last line.
        for i, seg in enumerate(segments):
            if seg["role"] == "moral" and i > 0:
                segments[i - 1]["pause_after"] = "long"
                segments[i - 1]["pause_ms"] = PAUSE_MS["long"]
        segments[-1]["pause_after"] = "none"
        segments[-1]["pause_ms"] = 0

    if not segments and title:
        segments.append(
            {
                "role": "narrative",
                "voice_role": "narrator",
                "text": title,
                "pause_after": "none",
                "pause_ms": 0,
            }
        )
    return segments


def speech_text(story: dict) -> str:
    """Flat preview text (debug / fallback)."""
    return " ".join(seg["text"] for seg in speech_segments(story))


def text_fingerprint(job: dict) -> str:
    """Hash of narrated story text + prosody version (ignores dialogue-voice plan)."""
    raw = f"{PROSODY_VERSION}\n{job.get('text') or ''}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def content_fingerprint(job: dict) -> str:
    """Stable hash of narrated text + full voice plan. Skip regen when unchanged."""
    payload = {
        "dialogue_voice": job.get("dialogue_voice") or "",
        "prosody": PROSODY_VERSION,
        "roles": [seg.get("role") for seg in job.get("segments") or []],
        "voice_roles": [seg.get("voice_role") for seg in job.get("segments") or []],
        "deliveries": [seg.get("delivery") or "primary" for seg in job.get("segments") or []],
        "text": job.get("text") or "",
        "voice": job.get("voice") or "",
    }
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def planned_jobs(stem_filter: set[str] | None) -> list[dict]:
    jobs: list[dict] = []
    for cat in load_categories():
        cat_slug = cat.get("slug") or ""
        for index, story in enumerate(cat.get("stories", [])):
            stem = story.get("stem")
            if not stem:
                continue
            if stem_filter is not None and stem not in stem_filter:
                continue
            segments = speech_segments(story)
            jobs.append(
                {
                    "stem": stem,
                    "title": story.get("title") or stem,
                    "category": cat_slug,
                    "index": index,
                    "voice": DEFAULT_VOICE,
                    "dialogue_voice": DEFAULT_DIALOGUE_VOICE,
                    "segments": segments,
                    "text": " ".join(s["text"] for s in segments),
                }
            )
    return jobs


def write_assignment_log(jobs: list[dict], path: Path | None = None) -> Path:
    """Write narrator/dialogue voice plan for every job (human-readable log)."""
    dest = path or ASSIGNMENTS_JSON or (AUDIO_DIR / "voice-assignments.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    stories = {}
    dialogue_count = 0
    extra_count = 0
    for job in jobs:
        speakers: dict[int, dict] = {}
        for seg in job.get("segments") or []:
            role = seg.get("voice_role") or "narrator"
            if not str(role).startswith("dialogue"):
                continue
            sid = int(seg.get("speaker") or 0)
            if sid not in speakers:
                gender = seg.get("speaker_gender") or (
                    "female" if role == "dialogue_female" else "male"
                )
                voice = (
                    job.get("dialogue_voice")
                    if gender == "female"
                    else job.get("voice")
                )
                speakers[sid] = {
                    "id": sid,
                    "gender": gender,
                    "voice": voice,
                    "delivery": seg.get("delivery") or "primary",
                    "sample": (seg.get("text") or "")[:160],
                }
        if speakers:
            dialogue_count += 1
        if any(s.get("delivery") == "extra" for s in speakers.values()):
            extra_count += 1
        stories[job["stem"]] = {
            "title": job.get("title"),
            "category": job.get("category"),
            "narrator": job.get("voice"),
            "dialogue": bool(speakers),
            "speakers": [speakers[k] for k in sorted(speakers)],
        }
    payload = {
        "lang": LANG,
        "prosody": PROSODY_VERSION,
        "narrator_voice": DEFAULT_VOICE,
        "female_voice": DEFAULT_DIALOGUE_VOICE or VOICE_FEMALE,
        "male_voice": DEFAULT_VOICE or VOICE_MALE,
        "story_count": len(jobs),
        "dialogue_story_count": dialogue_count,
        "extra_speaker_story_count": extra_count,
        "stories": stories,
    }
    dest.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"voice assignments: stories={len(jobs)} dialogue={dialogue_count} "
        f"extra_speakers={extra_count} log={dest}",
        flush=True,
    )
    return dest


def segment_voice(seg: dict, narrator: str, dialogue: str, single_voice: bool) -> str:
    if single_voice or not dialogue:
        return narrator
    role = seg.get("voice_role") or "narrator"
    if role in ("dialogue", "dialogue_female"):
        return dialogue
    if role == "dialogue_male":
        # Male character lines use the male neural voice with dialogue prosody.
        return narrator
    return narrator


_EN_VOICE_STYLES = {
    "en-US-GuyNeural": {
        "title": "narration-professional",
        "narrative": "narration-professional",
        "dialogue": "friendly",
        "question": "friendly",
        "exclaim": "friendly",
    },
    "en-US-JennyNeural": {
        "dialogue": "friendly",
        "question": "friendly",
        "exclaim": "friendly",
    },
}


def _en_chunk_ssml(text: str, voice: str, rate: str, pitch: str, volume: str, role: str) -> str:
    """Azure SSML for English: prosody plus a restrained neural style when supported."""
    body = html.escape(text)
    inner = f'<prosody rate="{rate}" pitch="{pitch}" volume="{volume}">{body}</prosody>'
    style = (_EN_VOICE_STYLES.get(voice) or {}).get(role)
    if style:
        inner = f'<mstts:express-as style="{style}">{inner}</mstts:express-as>'
    xml_lang = "en-GB" if voice.startswith("en-GB") else "en-US"
    return (
        f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
        f'xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="{xml_lang}">'
        f'<voice name="{voice}">{inner}</voice></speak>'
    )


_SSML_LANG = {
    "az": "az-AZ",
    "en": "en-US",
    "ru": "ru-RU",
    "ky": "kk-KZ",
}


def _chunk_ssml(text: str, voice: str, rate: str, pitch: str, volume: str, role: str) -> str:
    """Azure SSML for rate/pitch/volume. No <break> — public edge-tts rejects it."""
    if LANG == "en":
        return _en_chunk_ssml(text, voice, rate, pitch, volume, role)
    body = html.escape(text)
    if role == "title":
        body = f'<emphasis level="moderate">{body}</emphasis>'
    elif role == "moral":
        body = f'<emphasis level="reduced">{body}</emphasis>'
    inner = f'<prosody rate="{rate}" pitch="{pitch}" volume="{volume}">{body}</prosody>'
    xml_lang = _SSML_LANG.get(LANG, "az-AZ")
    return (
        f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
        f'xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="{xml_lang}">'
        f'<voice name="{voice}">{inner}</voice></speak>'
    )


async def synthesize_chunk(
    text: str,
    out_path: Path,
    voice: str,
    *,
    rate: str,
    pitch: str,
    volume: str,
    role: str = "narrative",
) -> None:
    """Synthesize one speech chunk.

    Azure REST is the only path that may receive SSML. Public edge-tts
    escapes markup and would speak xmlns / speak version if given SSML, so
    Communicate() always gets plain text plus rate/pitch/volume.
    """
    last_err: Exception | None = None
    if azure_speech_ready():
        ssml = _chunk_ssml(text, voice, rate, pitch, volume, role)
        try:
            await asyncio.to_thread(synthesize_via_azure_rest, ssml, out_path)
            if out_path.is_file() and out_path.stat().st_size >= 64:
                return
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            if out_path.exists():
                out_path.unlink(missing_ok=True)
    global edge_tts
    if edge_tts is None:
        try:
            import edge_tts as _edge_tts
        except ImportError as exc:  # pragma: no cover
            raise SystemExit("Install edge-tts first: pip install edge-tts") from exc
        edge_tts = _edge_tts

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            communicate = edge_tts.Communicate(
                text,
                voice,
                rate=rate,
                pitch=pitch,
                volume=volume,
            )
            await asyncio.wait_for(communicate.save(str(out_path)), timeout=CHUNK_TIMEOUT)
            if not out_path.is_file() or out_path.stat().st_size < 64:
                raise RuntimeError("TTS produced empty or tiny audio chunk")
            return
        except Exception as exc:  # noqa: BLE001 - retry network/TTS blips
            if isinstance(exc, asyncio.TimeoutError):
                last_err = TimeoutError(f"TTS chunk timed out after {CHUNK_TIMEOUT:.0f}s")
            else:
                last_err = exc
            if out_path.exists():
                out_path.unlink(missing_ok=True)
            if attempt < MAX_RETRIES:
                delay = min(RETRY_MAX_DELAY, RETRY_BASE_DELAY * (2 ** (attempt - 1)))
                print(
                    f"  retry {attempt}/{MAX_RETRIES} chunk: {last_err} (sleep {delay:.1f}s)",
                    flush=True,
                )
                await asyncio.sleep(delay)
    raise RuntimeError(f"Failed after {MAX_RETRIES} tries: {last_err}")


def write_silence_file(path: Path, ms: int) -> None:
    path.write_bytes(synthetic_silence_mp3(ms))


def ffmpeg_make_silence(ffmpeg: str, dest: Path, ms: int) -> bool:
    sec = max(ms, 1) / 1000.0
    gap = subprocess.run(
        [
            ffmpeg,
            "-y",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=48000:cl=mono",
            "-t",
            f"{sec:.3f}",
            "-c:a",
            "libmp3lame",
            "-ar",
            "48000",
            "-ac",
            "1",
            "-b:a",
            "48k",
            str(dest),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    return gap.returncode == 0 and dest.is_file()


def ffmpeg_concat_and_normalize(parts: list[Path], out_path: Path, ffmpeg: str) -> bool:
    """Concat already-gapped parts and loudnorm. Returns False if ffmpeg fails."""
    try:
        with tempfile.TemporaryDirectory(prefix="birinci-ff-") as tmp:
            tmp_dir = Path(tmp)
            lst = tmp_dir / "concat.txt"
            lines = [f"file '{part.resolve().as_posix()}'" for part in parts]
            lst.write_text("\n".join(lines) + "\n", encoding="utf-8")
            mixed = tmp_dir / "mixed.mp3"
            result = subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-f",
                    "concat",
                    "-safe",
                    "0",
                    "-i",
                    str(lst),
                    "-af",
                    "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-ar",
                    "48000",
                    "-ac",
                    "1",
                    "-c:a",
                    "libmp3lame",
                    "-b:a",
                    "48k",
                    str(mixed),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0 or not mixed.is_file() or mixed.stat().st_size < 256:
                return False
            shutil.copyfile(mixed, out_path)
            return True
    except OSError:
        return False


async def synthesize_story(
    segments: list[dict],
    out_path: Path,
    voice: str,
    *,
    stem: str = "",
    dialogue_voice: str = "",
    single_voice: bool = False,
) -> str:
    """Synthesize each segment with role prosody and concatenate with pauses.

    Returns a short note about how audio was joined (ffmpeg vs raw concat).
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if not segments:
        raise RuntimeError("No speech segments to synthesize")

    ffmpeg = find_ffmpeg()
    join_note = "raw-concat"
    with tempfile.TemporaryDirectory(prefix="birinci-tts-") as tmp:
        tmp_dir = Path(tmp)
        parts: list[Path] = []
        for i, seg in enumerate(segments):
            role = seg.get("role") or "narrative"
            prosody = prosody_for(stem, role, seg.get("delivery") or "primary")
            pause_ms = int(seg.get("pause_ms") or 0)
            if i == len(segments) - 1:
                pause_ms = 0
            chunk_path = tmp_dir / f"seg-{i:03d}-{role}.mp3"
            print(
                f"  seg {i + 1}/{len(segments)} {role} chars={len(seg.get('text') or '')}",
                flush=True,
            )
            await synthesize_chunk(
                seg["text"],
                chunk_path,
                segment_voice(seg, voice, dialogue_voice, single_voice),
                rate=prosody["rate"],
                pitch=prosody["pitch"],
                volume=prosody["volume"],
                role=role,
            )
            parts.append(chunk_path)
            if pause_ms:
                gap_path = tmp_dir / f"gap-{i:03d}-{pause_ms}.mp3"
                if ffmpeg and ffmpeg_make_silence(ffmpeg, gap_path, pause_ms):
                    parts.append(gap_path)
                else:
                    write_silence_file(gap_path, pause_ms)
                    parts.append(gap_path)

        final_tmp = out_path.with_suffix(".partial.mp3")
        if ffmpeg and ffmpeg_concat_and_normalize(parts, final_tmp, ffmpeg):
            join_note = "ffmpeg+loudnorm"
        else:
            if ffmpeg:
                join_note = "raw-concat (ffmpeg failed; loudnorm skipped)"
            else:
                join_note = "raw-concat (ffmpeg missing; loudnorm skipped)"
            with final_tmp.open("wb") as sink:
                for part in parts:
                    sink.write(part.read_bytes())
        if final_tmp.stat().st_size < 256:
            final_tmp.unlink(missing_ok=True)
            raise RuntimeError("TTS produced empty or tiny audio file")
        final_tmp.replace(out_path)
    return join_note


async def run(
    jobs: list[dict],
    force: bool,
    *,
    pilot: bool = False,
    single_voice: bool = False,
) -> None:
    out_dir = AUDIO_DIR / "pilot" if pilot else AUDIO_DIR
    manifest_path = out_dir / "manifest.json" if pilot else MANIFEST_JSON
    out_dir.mkdir(parents=True, exist_ok=True)
    if not pilot:
        write_assignment_log(jobs, ASSIGNMENTS_JSON)
    sem = asyncio.Semaphore(2 if LANG == "en" else MAX_CONCURRENCY)
    manifest = load_manifest(manifest_path)

    total = len(jobs)
    done = 0
    skipped = 0
    failed: list[str] = []
    lock = asyncio.Lock()
    ffmpeg = find_ffmpeg()

    async def one(job: dict) -> None:
        nonlocal done, skipped
        stem = job["stem"]
        out = out_dir / f"{stem}.mp3"
        voice = job["voice"]
        dialogue_voice = "" if single_voice else (job.get("dialogue_voice") or "")

        if out.is_file() and not force and out.stat().st_size >= 256:
            existing = manifest.get(stem) or {}
            fp = content_fingerprint(job)
            fp_text = text_fingerprint(job)
            stored = existing.get("content")
            stored_text = existing.get("text")
            same_voice = existing.get("voice") == voice
            same_dialogue = existing.get("dialogue_voice") == (dialogue_voice or None)
            same_prosody = existing.get("prosody") == PROSODY_VERSION
            # Keep valid MP3s when story text is unchanged. Do not rewrite solely
            # because the dual-voice plan differs from an older single-voice file.
            text_unchanged = stored_text == fp_text or (
                stored_text is None and (stored == fp or (same_voice and same_prosody))
            )
            if stored == fp or (text_unchanged and same_voice and same_prosody):
                async with lock:
                    meta = dict(existing) if isinstance(existing, dict) else {}
                    meta.update(
                        {
                            "title": job["title"],
                            "category": job["category"],
                            "index": job["index"],
                            "voice": meta.get("voice") or voice,
                            "dialogue_voice": meta.get("dialogue_voice")
                            if "dialogue_voice" in meta
                            else (dialogue_voice or None),
                            "prosody": PROSODY_VERSION,
                            "text": fp_text,
                            "content": stored or fp,
                            "file": f"pilot/{out.name}" if pilot else out.name,
                            "bytes": out.stat().st_size,
                        }
                    )
                    manifest[stem] = meta
                    manifest_path.write_text(
                        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8",
                    )
                    skipped += 1
                    done += 1
                    print(f"[{done}/{total}] skip {stem} ({voice})", flush=True)
                return
            # Story text or narrator/prosody mismatch: regenerate.

        async with sem:
            roles = ",".join(seg["role"] for seg in job["segments"])
            voices = voice if not dialogue_voice else f"{voice}+{dialogue_voice}"
            print(
                f"-> {stem} [{job['category']} #{job['index']+1}] {voices} "
                f"prosody={PROSODY_VERSION} roles={roles}",
                flush=True,
            )
            try:
                join_note = await synthesize_story(
                    job["segments"],
                    out,
                    voice,
                    stem=stem,
                    dialogue_voice=dialogue_voice,
                    single_voice=single_voice,
                )
            except Exception as exc:  # noqa: BLE001
                async with lock:
                    failed.append(stem)
                    done += 1
                    print(f"[{done}/{total}] FAIL {stem}: {exc}", flush=True)
                await asyncio.sleep(2.0)
                return

        size_kb = out.stat().st_size / 1024
        async with lock:
            speakers = sorted(
                {
                    int(seg.get("speaker") or 0)
                    for seg in job["segments"]
                    if str(seg.get("voice_role") or "").startswith("dialogue")
                }
            )
            manifest[stem] = {
                "title": job["title"],
                "category": job["category"],
                "index": job["index"],
                "voice": voice,
                "dialogue_voice": dialogue_voice or None,
                "speakers": speakers,
                "prosody": PROSODY_VERSION,
                "text": text_fingerprint(job),
                "content": content_fingerprint(job),
                "roles": [seg["role"] for seg in job["segments"]],
                "file": f"pilot/{out.name}" if pilot else out.name,
                "bytes": out.stat().st_size,
                "join": join_note,
            }
            manifest_path.write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            done += 1
            print(
                f"[{done}/{total}] wrote {out} ({size_kb:.1f} KB) {voices} {join_note}",
                flush=True,
            )
        await asyncio.sleep(0.35)

    await asyncio.gather(*(one(job) for job in jobs))

    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        f"Done. generated_or_updated={total - skipped - len(failed)} "
        f"skipped={skipped} failed={len(failed)} manifest={manifest_path} "
        f"ffmpeg={'yes' if ffmpeg else 'no'}",
        flush=True,
    )
    if not pilot:
        marked, pages = link_story_audio(LANG)
        print(f"linked hasAudio={marked} category_pages={pages}", flush=True)
    if failed:
        raise SystemExit("Failed stems: " + ", ".join(failed))


def _safe_print(text: str) -> None:
    try:
        print(text)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "ascii"
        print(text.encode(enc, "replace").decode(enc, "replace"))


def print_segment_plan(jobs: list[dict], single_voice: bool) -> None:
    for job in jobs:
        _safe_print(f"\n# {job['stem']} ({job['title']})")
        for seg in job["segments"]:
            sample = seg["text"][:120].encode("ascii", "replace").decode("ascii")
            voice = segment_voice(
                seg, job["voice"], job.get("dialogue_voice") or "", single_voice
            )
            _safe_print(
                f"  [{seg['role']}/{seg.get('voice_role', 'narrator')}"
                f" {voice} pause={seg.get('pause_ms', 0)}ms] {sample}"
            )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stems", nargs="*", help="Story stem(s), e.g. friend-of-god")
    parser.add_argument("--all", action="store_true", help="Generate audio for every story")
    parser.add_argument(
        "--lang",
        choices=SUPPORTED_LANGS,
        default=None,
        help=f"Locale tree ({'/'.join(SUPPORTED_LANGS)}). Default az, or az/en/ru with --pilot.",
    )
    parser.add_argument(
        "--stems-from-voice",
        metavar="VOICE",
        help="Select stems whose manifest voice matches VOICE (e.g. az-AZ-BanuNeural)",
    )
    parser.add_argument(
        "--voice",
        metavar="VOICE",
        choices=KNOWN_VOICES,
        help="Override voice (single-voice mode). Default is narrator+dialogue from languages.json.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Regenerate even if an MP3 already exists for that stem/voice",
    )
    parser.add_argument(
        "--print-segments",
        action="store_true",
        help="Print prosody segment plan for selected stems and exit",
    )
    parser.add_argument(
        "--pilot",
        action="store_true",
        help=(
            "Write {lang}/wisdom-stories/audio/pilot/{stem}.mp3 (does not overwrite production). "
            "With no stems, uses the 10-story listening set across az/en/ru."
        ),
    )
    parser.add_argument(
        "--link-only",
        action="store_true",
        help=(
            "Only mark hasAudio / data-audio from existing MP3s (no TTS). "
            "Default langs: az/en/ru. Use after build_website.py rebuilds catalogs."
        ),
    )
    args = parser.parse_args(argv)

    selectors = sum(
        [
            bool(args.all),
            bool(args.stems),
            bool(args.stems_from_voice),
            bool(args.link_only),
            bool(args.pilot and not args.all and not args.stems and not args.stems_from_voice and not args.link_only),
        ]
    )
    if selectors != 1:
        parser.error(
            "Provide exactly one of: story stem(s), --all, --stems-from-voice, --link-only, or --pilot"
        )
    return args


def main() -> None:
    args = parse_args()
    langs: tuple[str, ...]
    if args.lang:
        langs = (args.lang,)
    elif args.link_only or args.pilot:
        langs = PILOT_LANGS
    else:
        langs = ("az",)

    if args.link_only:
        # link_story_audio only needs on-disk MP3s + stories-data.js (no TTS voice).
        for lang in langs:
            marked, pages = link_story_audio(lang)
            print(f"{lang}: linked hasAudio={marked} category_pages={pages}", flush=True)
        return

    if args.all:
        stem_filter: set[str] | None = None
    elif args.stems_from_voice:
        stem_filter = None  # resolved per lang after configure_lang
    elif args.stems:
        stem_filter = set(args.stems)
    else:
        stem_filter = set(PILOT_STEMS)

    single_voice = bool(args.voice)
    any_jobs = False
    failures: list[str] = []

    for lang in langs:
        configure_lang(lang)
        AUDIO_DIR.mkdir(parents=True, exist_ok=True)

        lang_filter = stem_filter
        if args.stems_from_voice:
            lang_filter = stems_with_voice(args.stems_from_voice)
            if not lang_filter:
                print(
                    f"No stems in {MANIFEST_JSON} with voice={args.stems_from_voice}",
                    flush=True,
                )
                continue

        if not DATA_JS.is_file():
            print(f"skip {lang}: missing {DATA_JS}", flush=True)
            continue

        jobs = planned_jobs(lang_filter)
        if lang_filter is not None:
            found = {j["stem"] for j in jobs}
            missing = sorted(lang_filter - found)
            if missing:
                if args.pilot:
                    print(f"skip missing stems for {lang}: {', '.join(missing)}", flush=True)
                else:
                    raise SystemExit(f"Unknown story stem(s): {', '.join(missing)}")
        if not jobs:
            print(f"skip {lang}: no matching stories", flush=True)
            continue

        if args.voice:
            for job in jobs:
                job["voice"] = args.voice
                job["dialogue_voice"] = ""
            voice_msg = args.voice
        else:
            extra = f"+{DEFAULT_DIALOGUE_VOICE}" if DEFAULT_DIALOGUE_VOICE else ""
            voice_msg = f"{DEFAULT_VOICE}{extra} (narrator+dialogue)"

        any_jobs = True
        if args.print_segments:
            print(f"\n== {lang} ==")
            print_segment_plan(jobs, single_voice)
            continue

        dest = "pilot" if args.pilot else "production"
        print(
            f"Jobs: {len(jobs)}  lang: {lang}  voice: {voice_msg}  "
            f"prosody: {PROSODY_VERSION}  dest: {dest}",
            flush=True,
        )
        try:
            asyncio.run(
                run(
                    jobs,
                    force=args.force,
                    pilot=args.pilot,
                    single_voice=single_voice,
                )
            )
        except SystemExit as exc:
            failures.append(f"{lang}: {exc}")

    if args.print_segments:
        return
    if not any_jobs:
        raise SystemExit("No stories to generate.")
    if failures:
        raise SystemExit("Failed: " + " | ".join(failures))


if __name__ == "__main__":
    main()
