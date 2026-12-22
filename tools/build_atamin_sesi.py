"""Build the Azerbaijani Atamın səsi book catalog and front cover."""

from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import pymupdf
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(r"C:\dev\Atamın səsi")
DOCX = SOURCE / "Atamın səsi.docx"
INTERIOR = SOURCE / "Atamın səsi - Lulu Interior 450.pdf"
COVER = SOURCE / "Atamın səsi - Lulu Cover 450.pdf"
OUT_DIR = ROOT / "az" / "atamin-sesi"
CATALOG = ROOT / "az" / "assets" / "atamin-sesi-data.js"

CHAPTERS = [
    (1, "Zəng", "zeng", "qayidis"),
    (2, "Üzü evə", "uzu-eve", "qayidis"),
    (3, "Bankda bir saat", "bankda-bir-saat", "qayidis"),
    (4, "Yırğalanan stul", "yirgalanan-stul", "qayidis"),
    (5, "Məftil", "meftil", "qayidis"),
    (6, "Bir saatın neçəyədi?", "bir-saatin-neceyedi", "qayidis"),
    (7, "Sakit ol, Arif", "sakit-ol-arif", "qarsimiza-cixan-adamlar"),
    (8, "Gözüyumulu", "gozuyumulu", "qarsimiza-cixan-adamlar"),
    (9, "İftara üç yumurta", "iftara-uc-yumurta", "qarsimiza-cixan-adamlar"),
    (10, "Bazar gününün qiyməti", "bazar-gununun-qiymeti", "qarsimiza-cixan-adamlar"),
    (11, "Akasiya", "akasiya", "qarsimiza-cixan-adamlar"),
    (12, "Cəmi altı nəfər", "cemi-alti-nefer", "qarsimiza-cixan-adamlar"),
    (13, "Çobanı çağır", "cobani-cagir", "gormediklerimiz"),
    (14, "Ən balaca paxlava", "en-balaca-paxlava", "gormediklerimiz"),
    (15, "Yorğanın astarı", "yorganin-astari", "gormediklerimiz"),
    (16, "Körpüdəki əl", "korpudeki-el", "gormediklerimiz"),
    (17, "Qəbul olundu", "qebul-olundu", "gormediklerimiz"),
    (18, "Küçənin o üzündə", "kucenin-o-uzunde", "gormediklerimiz"),
    (19, "Bir masa uzunluğunda", "bir-masa-uzunlugunda", "dasidigimiz-yuk"),
    (20, "Mismar yerləri", "mismar-yerleri", "dasidigimiz-yuk"),
    (21, "Şir oyaqdı", "sir-oyaqdi", "dasidigimiz-yuk"),
    (22, "Yeddi gün gec", "yeddi-gun-gec", "dasidigimiz-yuk"),
    (23, "Pozan qırıntıları", "pozan-qirintilari", "dasidigimiz-yuk"),
    (24, "Mikrofonun qabağındakı adam", "mikrofonun-qabagindaki-adam", "dasidigimiz-yuk"),
    (25, "Səni yad eləyən var", "seni-yad-eleyen-var", "bize-ne-qalir"),
    (26, "Pilləkən başında", "pilleken-basinda", "bize-ne-qalir"),
    (27, "Uzun qaşıqlar", "uzun-qasiqlar", "bize-ne-qalir"),
    (28, "Bir beş dəqiqə də", "bir-bes-deqiqe-de", "bize-ne-qalir"),
    (29, "Qapının ağzındakı daş", "qapinin-agzindaki-das", "bize-ne-qalir"),
    (30, "Mürəkkəb qurumamış", "murekkeb-qurumamis", "bize-ne-qalir"),
    (31, "Oğlumun əhvalatı", "oglumun-ehvalati", "yazilmamis-ehvalat"),
    (32, "Otağın səsi", "otagin-sesi", "yazilmamis-ehvalat"),
    (33, "Axırıncı çay", "axirinci-cay", "yazilmamis-ehvalat"),
    (34, "Küçənin bu üzü", "kucenin-bu-uzu", "yazilmamis-ehvalat"),
    (35, "Pulunu qabaqcadan vermişdim", "pulunu-qabaqcadan-vermisdim", "yazilmamis-ehvalat"),
    (36, "Bir də gəl", "bir-de-gel", "yazilmamis-ehvalat"),
]

PARTS = [
    ("qayidis", "I · Qayıdış"),
    ("qarsimiza-cixan-adamlar", "II · Qarşımıza çıxan adamlar"),
    ("gormediklerimiz", "III · Görmədiklərimiz"),
    ("dasidigimiz-yuk", "IV · Daşıdığımız yük"),
    ("bize-ne-qalir", "V · Bizə nə qalır"),
    ("yazilmamis-ehvalat", "VI · Yazılmamış əhvalat"),
]

START_PAGES = {
    "on-soz": 4,
    "zeng": 5,
    "uzu-eve": 15,
    "bankda-bir-saat": 30,
    "yirgalanan-stul": 46,
    "meftil": 64,
    "bir-saatin-neceyedi": 82,
    "sakit-ol-arif": 99,
    "gozuyumulu": 120,
    "iftara-uc-yumurta": 141,
    "bazar-gununun-qiymeti": 162,
    "akasiya": 183,
    "cemi-alti-nefer": 205,
    "cobani-cagir": 214,
    "en-balaca-paxlava": 224,
    "yorganin-astari": 235,
    "korpudeki-el": 246,
    "qebul-olundu": 257,
    "kucenin-o-uzunde": 267,
    "bir-masa-uzunlugunda": 278,
    "mismar-yerleri": 288,
    "sir-oyaqdi": 299,
    "yeddi-gun-gec": 309,
    "pozan-qirintilari": 320,
    "mikrofonun-qabagindaki-adam": 329,
    "seni-yad-eleyen-var": 337,
    "pilleken-basinda": 346,
    "uzun-qasiqlar": 355,
    "bir-bes-deqiqe-de": 364,
    "qapinin-agzindaki-das": 374,
    "murekkeb-qurumamis": 383,
    "oglumun-ehvalati": 392,
    "otagin-sesi": 400,
    "axirinci-cay": 409,
    "kucenin-bu-uzu": 419,
    "pulunu-qabaqcadan-vermisdim": 428,
    "bir-de-gel": 437,
    "son-soz": 450,
}


def is_running_header(text: str) -> bool:
    key = re.sub(r"\s+", "", text or "").casefold().replace("\u0307", "").replace("ı", "i")
    return key == "ataminsəsi"


def docx_paragraphs(path: Path) -> list[str]:
    root = ET.fromstring(zipfile.ZipFile(path).read("word/document.xml"))
    paragraphs = []
    for para in root.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"):
        line = "".join(
            node.text or ""
            for node in para.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t")
        ).strip()
        if line:
            paragraphs.append(line)
    return paragraphs


def story(stem: str, title: str, paragraphs: list[str], **extra) -> dict:
    item = {
        "stem": stem,
        "title": title,
        "paragraphs": paragraphs,
        "hasAudio": False,
        "authorKey": "bakhtiyar",
    }
    item.update(extra)
    return item


def extract_sections(paragraphs: list[str]) -> dict[str, list[str]]:
    starts = {}
    for index, line in enumerate(paragraphs):
        if line == "Ön söz" and "on-soz" not in starts:
            starts["on-soz"] = index
        elif line == "Son söz":
            starts["son-soz"] = index
        elif line.endswith("FƏSİL"):
            title = paragraphs[index + 1]
            match = next((item for item in CHAPTERS if item[1] == title), None)
            if not match:
                raise SystemExit(f"Unknown chapter title after {line}: {title}")
            starts[match[2]] = index + 1
    expected = ["on-soz", *[item[2] for item in CHAPTERS], "son-soz"]
    missing = [stem for stem in expected if stem not in starts]
    if missing:
        raise SystemExit(f"Missing sections: {missing}")

    order = expected
    sections: dict[str, list[str]] = {}
    for index, stem in enumerate(order):
        start = starts[stem] + 1
        end = starts[order[index + 1]] - (0 if order[index + 1] == "son-soz" else 1) if index + 1 < len(order) else len(paragraphs)
        # Chapter marker sits one line before the next title, except Son söz.
        if index + 1 < len(order) and order[index + 1] != "son-soz":
            end = starts[order[index + 1]] - 1
        elif index + 1 < len(order):
            end = starts["son-soz"]
        body = []
        for line in paragraphs[start:end]:
            if is_running_header(line) or line.endswith("FƏSİL"):
                continue
            body.append(line)
        if not body:
            raise SystemExit(f"Empty section: {stem}")
        sections[stem] = body
    return sections


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def pdf_section_text(doc: pymupdf.Document, start_page: int, end_page: int, drop: set[str]) -> str:
    lines = []
    for page_number in range(start_page, end_page + 1):
        for raw in doc[page_number - 1].get_text().splitlines():
            line = raw.strip()
            if not line or line.isdigit() or is_running_header(line) or line in drop:
                continue
            lines.append(line)
    return normalize(" ".join(lines))


def verify_against_pdf(sections: dict[str, list[str]]) -> None:
    doc = pymupdf.open(INTERIOR)
    ordered = ["on-soz", *[item[2] for item in CHAPTERS], "son-soz"]
    titles = {"on-soz": "Ön söz", "son-soz": "Son söz", **{item[2]: item[1] for item in CHAPTERS}}
    for index, stem in enumerate(ordered):
        start = START_PAGES[stem]
        end = START_PAGES[ordered[index + 1]] - 1 if index + 1 < len(ordered) else 450
        drop = {titles[stem]}
        if stem not in {"on-soz", "son-soz"}:
            drop.add(next(f"{name} FƏSİL" for name in (
                "BİRİNCİ", "İKİNCİ", "ÜÇÜNCÜ", "DÖRDÜNCÜ", "BEŞİNCİ", "ALTINCI",
                "YEDDİNCİ", "SƏKKİZİNCİ", "DOQQUZUNCU", "ONUNCU", "ON BİRİNCİ",
                "ON İKİNCİ", "ON ÜÇÜNCÜ", "ON DÖRDÜNCÜ", "ON BEŞİNCİ", "ON ALTINCI",
                "ON YEDDİNCİ", "ON SƏKKİZİNCİ", "ON DOQQUZUNCU", "İYİRMİNCİ",
                "İYİRMİ BİRİNCİ", "İYİRMİ İKİNCİ", "İYİRMİ ÜÇÜNCÜ", "İYİRMİ DÖRDÜNCÜ",
                "İYİRMİ BEŞİNCİ", "İYİRMİ ALTINCI", "İYİRMİ YEDDİNCİ", "İYİRMİ SƏKKİZİNCİ",
                "İYİRMİ DOQQUZUNCU", "OTUZUNCU", "OTUZ BİRİNCİ", "OTUZ İKİNCİ",
                "OTUZ ÜÇÜNCÜ", "OTUZ DÖRDÜNCÜ", "OTUZ BEŞİNCİ", "OTUZ ALTINCI",
            ) if True))
            # Keep only the heading that belongs to this chapter.
            chapter_no = next(item[0] for item in CHAPTERS if item[2] == stem)
            ordinals = [
                "BİRİNCİ", "İKİNCİ", "ÜÇÜNCÜ", "DÖRDÜNCÜ", "BEŞİNCİ", "ALTINCI",
                "YEDDİNCİ", "SƏKKİZİNCİ", "DOQQUZUNCU", "ONUNCU", "ON BİRİNCİ",
                "ON İKİNCİ", "ON ÜÇÜNCÜ", "ON DÖRDÜNCÜ", "ON BEŞİNCİ", "ON ALTINCI",
                "ON YEDDİNCİ", "ON SƏKKİZİNCİ", "ON DOQQUZUNCU", "İYİRMİNCİ",
                "İYİRMİ BİRİNCİ", "İYİRMİ İKİNCİ", "İYİRMİ ÜÇÜNCÜ", "İYİRMİ DÖRDÜNCÜ",
                "İYİRMİ BEŞİNCİ", "İYİRMİ ALTINCI", "İYİRMİ YEDDİNCİ", "İYİRMİ SƏKKİZİNCİ",
                "İYİRMİ DOQQUZUNCU", "OTUZUNCU", "OTUZ BİRİNCİ", "OTUZ İKİNCİ",
                "OTUZ ÜÇÜNCÜ", "OTUZ DÖRDÜNCÜ", "OTUZ BEŞİNCİ", "OTUZ ALTINCI",
            ]
            drop = {titles[stem], f"{ordinals[chapter_no - 1]} FƏSİL"}
        pdf_text = re.sub(r"\s+", "", pdf_section_text(doc, start, end, drop))
        docx_text = re.sub(r"\s+", "", "".join(sections[stem]))
        if pdf_text != docx_text:
            raise SystemExit(
                f"PDF/DOCX mismatch in {stem}: pdf {len(pdf_text)} chars, docx {len(docx_text)} chars"
            )


def write_cover() -> None:
    doc = pymupdf.open(COVER)
    page = doc[0]
    scale = 2.4
    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False, colorspace=pymupdf.csRGB)
    image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    # Measured on a 1.5× preview: back panel, spine, then front panel.
    back_right = round(665 / 1439 * image.width)
    front_left = round(777 / 1439 * image.width)
    back = image.crop((0, 0, back_right, image.height))
    front = image.crop((front_left, 0, image.width, image.height))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    front.save(OUT_DIR / "cover.webp", "WEBP", quality=86, method=6)
    back.save(OUT_DIR / "back-cover.webp", "WEBP", quality=86, method=6)


def write_catalog(sections: dict[str, list[str]]) -> None:
    categories = [
        {
            "slug": "uz-qabigi",
            "title": "Üz qabığı",
            "stories": [
                story(
                    "cover",
                    "Üz qabığı",
                    [],
                    hasImage=True,
                    image="atamin-sesi/cover.webp",
                    crop=False,
                    cover=True,
                )
            ],
        },
        {
            "slug": "on-soz",
            "title": "Ön söz",
            "stories": [story("on-soz", "Ön söz", sections["on-soz"])],
        },
    ]
    by_part: dict[str, list] = {slug: [] for slug, _title in PARTS}
    for number, title, stem, part in CHAPTERS:
        by_part[part].append(story(stem, title, sections[stem]))
    for slug, title in PARTS:
        categories.append({"slug": slug, "title": title, "stories": by_part[slug]})
    categories.append(
        {
            "slug": "son-soz",
            "title": "Son söz",
            "stories": [story("son-soz", "Son söz", sections["son-soz"])],
        }
    )
    categories.append(
        {
            "slug": "arxa-qapaq",
            "title": "Arxa qapaq",
            "stories": [
                story(
                    "back-cover",
                    "Arxa qapaq",
                    [],
                    hasImage=True,
                    image="atamin-sesi/back-cover.webp",
                    crop=False,
                    cover=True,
                )
            ],
        }
    )
    payload = {"categories": categories}
    CATALOG.write_text(
        "window.__ATAMIN_SESI__ = " + json.dumps(payload, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )


def main() -> None:
    sections = extract_sections(docx_paragraphs(DOCX))
    verify_against_pdf(sections)
    write_cover()
    write_catalog(sections)
    stories = 3 + len(CHAPTERS) + 1
    chars = sum(len(paragraph) for body in sections.values() for paragraph in body)
    print(f"Wrote {stories} sections, {chars} characters, covers and catalog")


if __name__ == "__main__":
    main()
