"""Write per-language illustration crop maps for the book page."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
LANGS = ("az", "en", "ru", "ky", "de")
SAMPLE_W = 768


def lum_sat(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    sat = rgb.max(axis=2).astype(np.int16) - rgb.min(axis=2).astype(np.int16)
    return lum, sat


def detect_crop(path: Path) -> dict | None:
    image = Image.open(path).convert("RGB")
    natural_w, natural_h = image.size
    sample_w = min(SAMPLE_W, natural_w)
    sample_h = max(1, round(natural_h * sample_w / natural_w))
    if (sample_w, sample_h) != image.size:
        image = image.resize((sample_w, sample_h), Image.Resampling.BILINEAR)
    rgb = np.asarray(image)
    lum, sat = lum_sat(rgb[:, int(sample_w * 0.05) : int(np.ceil(sample_w * 0.95))])
    gold = (sat.mean(axis=1) >= 48) & (lum.std(axis=1) <= 16)
    top_hits = np.flatnonzero(gold[4 : int(sample_h * 0.28)]) + 4
    bot_hits = np.flatnonzero(gold[int(sample_h * 0.70) : sample_h - 3]) + int(sample_h * 0.70)
    if top_hits.size == 0 or bot_hits.size == 0:
        return None
    gold_top = int(top_hits.max())
    gold_bottom = int(bot_hits.min())
    if gold_bottom - gold_top < sample_h * 0.4:
        return None
    band_top = max(0, gold_top - 2)
    band_bottom = min(sample_h, gold_bottom + 3)
    full_lum = lum_sat(rgb)[0]
    window = full_lum[band_top:band_bottom]
    art_rows = np.flatnonzero(window.std(axis=1) >= 18)
    vertical = {
        "w": natural_w,
        "h": natural_h,
        "left": 0,
        "right": 0,
        "top": gold_top / sample_h,
        "bottom": (sample_h - gold_bottom) / sample_h,
    }
    if art_rows.size < window.shape[0] * 0.35:
        return vertical
    art_top = int(art_rows[0])
    art_bottom = int(art_rows[-1])
    art_cols = np.flatnonzero(window[art_top : art_bottom + 1].std(axis=0) >= 18)
    if art_cols.size < sample_w * 0.45:
        return vertical
    art_left = int(art_cols[0])
    art_right = int(art_cols[-1])
    return {
        "w": natural_w,
        "h": natural_h,
        "left": art_left / sample_w,
        "right": (sample_w - 1 - art_right) / sample_w,
        "top": (band_top + art_top) / sample_h,
        "bottom": (sample_h - 1 - (band_top + art_bottom)) / sample_h,
    }


def write_lang(lang: str) -> None:
    folder = ROOT / lang / "wisdom-stories" / "illustrations"
    manifest = json.loads((ROOT / "tools/story-build-manifest.json").read_text(encoding="utf-8"))
    full_frames = {s.get("imageStem") or s["stem"] for category in manifest[lang]["categories"]
                   for s in category["stories"] if s.get("fullFrame")}
    crops = {}
    missing = []
    for path in sorted(folder.glob("*.webp")):
        if path.stem in full_frames:
            with Image.open(path) as image:
                w, h = image.size
            crop = {"w": w, "h": h, "left": 0, "right": 0, "top": 0, "bottom": 0}
        else:
            crop = detect_crop(path)
        if not crop:
            missing.append(path.stem)
            continue
        crops[path.stem] = {
            "w": crop["w"],
            "h": crop["h"],
            "left": round(crop["left"], 6),
            "right": round(crop["right"], 6),
            "top": round(crop["top"], 6),
            "bottom": round(crop["bottom"], 6),
        }
    out = ROOT / lang / "assets" / "book-crops.json"
    out.write_text(json.dumps(crops, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{lang}: {len(crops)} crops, {len(missing)} fallback", flush=True)
    for stem in missing[:8]:
        print(f"  {stem}", flush=True)


def main() -> None:
    for lang in LANGS:
        write_lang(lang)


if __name__ == "__main__":
    main()
