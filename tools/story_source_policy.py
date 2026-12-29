"""Distinguish compiled Word collections from individual story sources."""
import re
import json
from pathlib import Path
from functools import lru_cache


APHORISM_STEMS = frozenset({"do-not-covet", "help-you-receive-in-times-of-need"})


def _notice_key(text):
    # HTML spans and Word paragraphs may join the two sentences without a space.
    return re.sub(r"\s+", "", str(text)).strip("*").casefold()


@lru_cache(maxsize=1)
def _generic_notices():
    locales = Path(__file__).resolve().parent / "locales"
    return {_notice_key(json.loads((locales / f"{lang}.json").read_text(encoding="utf-8"))["ui"]["story_source"])
            for lang in ("az", "en", "ru", "ky", "de")}


def is_generic_story_notice(text):
    """Match only the complete standard internet/AI notice, not specific credits."""
    return _notice_key(text) in _generic_notices()


def visible_story_paragraphs(paragraphs):
    return [p for p in paragraphs if not is_generic_story_notice(p)]


NON_STORY_SOURCE_PARTS = frozenset({"backup", "_backups", "_reviews", "archive", "video"})


def is_non_story_source_path(path):
    """Skip backups, archives, and video-script folders under wisdom-stories."""
    return any(part.lower() in NON_STORY_SOURCE_PARTS for part in Path(path).parts)


def is_story_collection(path):
    stem = re.sub(r"[ _-]+", "-", path.stem.casefold())
    return "combined" in stem or stem.endswith("-stories-collection")


def is_german_editorial_review(path):
    """Franz Gruber review packs under de/wisdom-stories/Franz Gruber/ are not stories."""
    parts = Path(path).parts
    try:
        idx = parts.index("Franz Gruber")
    except ValueError:
        return False
    return idx >= 2 and parts[idx - 2 : idx] == ("de", "wisdom-stories")
