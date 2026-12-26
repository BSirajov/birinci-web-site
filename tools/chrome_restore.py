# -*- coding: utf-8 -*-
"""Durable chrome restores wiped by bytecode rebuilds of site.css / site.js / HTML."""
from __future__ import annotations

import html
import hashlib
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = Path(__file__).resolve().parent

# Import brand-one helper from same package dir
import sys

if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
from brand_one_mark import ensure_brand_one_mark  # noqa: E402
from html_sitemap import write_html_sitemaps  # noqa: E402
from legal_meta import (  # noqa: E402
    ABOUT_LEGAL_AND,
    ABOUT_LEGAL_GROUP_TITLE,
    ABOUT_LEGAL_NESTED_FILES,
    FOOTER_LEGAL_ITEMS,
    FOOTER_LEGAL_LABEL_FALLBACKS,
    LEGAL_HTML_FILES,
    render_breadcrumbs_nav,
)
from i18n_config import (  # noqa: E402
    dehydrate_story_illustrations,
    implemented_languages,
    rewrite_content_media_paths,
    story_audio_dir,
    story_illustrations_dir,
)
from publish_policy import (  # noqa: E402
    OMIT_AUDIO_FROM_PUBLISH,
    locale_shows_legal,
    publish_discoveries_enabled,
)


def write_text_resilient(
    path: Path | str,
    text: str,
    *,
    encoding: str = "utf-8",
    newline: str | None = None,
    attempts: int = 6,
) -> int:
    """Write text with retries for transient Windows OSError (errno 22 / locks)."""
    target = Path(path)
    data = text if isinstance(text, str) else str(text)
    raw = data.encode(encoding)
    last: BaseException | None = None
    for attempt in range(max(1, attempts)):
        try:
            open_kw: dict = {"mode": "w", "encoding": encoding}
            if newline is not None:
                open_kw["newline"] = newline
            with target.open(**open_kw) as handle:
                handle.write(data)
            return len(data)
        except OSError as exc:
            last = exc
        try:
            with target.open("wb") as handle:
                handle.write(raw)
            return len(data)
        except OSError as exc:
            last = exc
        time.sleep(min(0.05 * (2**attempt), 1.0))
    raise OSError(
        f"Failed writing {target} after {attempts} attempts: {last}"
    ) from last


def install_resilient_path_writes() -> None:
    """Patch Path.write_text so bytecode builds survive transient Windows locks."""
    current = Path.write_text
    if getattr(current, "_birinci_resilient", False):
        return

    def resilient(
        self: Path,
        data: str,
        encoding: str = "utf-8",
        errors: str = "strict",
        newline: str | None = None,
    ) -> int:
        if errors != "strict":
            # Rare path — still retry around the original implementation.
            last: BaseException | None = None
            for attempt in range(6):
                try:
                    return current(self, data, encoding=encoding, errors=errors, newline=newline)
                except OSError as exc:
                    last = exc
                    time.sleep(min(0.05 * (2**attempt), 1.0))
            raise OSError(f"Failed writing {self} after retries: {last}") from last
        return write_text_resilient(self, data, encoding=encoding, newline=newline)

    resilient._birinci_resilient = True  # type: ignore[attr-defined]
    Path.write_text = resilient  # type: ignore[method-assign]


# Discovery videos are off. chrome_restore still strips leftover Ocaq markup
# if a bytecode rebuild re-emits it.
DISABLE_DISCOVERY_VIDEOS = True

# Keep in sync with tools/build_website.py SITE_ASSET_VERSION
SITE_ASSET_VERSION = "20261216denav"
# Help guide script and stylesheet. Bumped when the guide's language switch must reload.
USER_MANUAL_ASSET_VERSION = "20261220help"
# Full-screen story book stylesheet and script.
BOOK_ASSET_VERSION = "20261226phonereader"
# All active story illustration text panels synchronized with their Word sources.
ILLUSTRATION_ASSET_VERSION = "20261109panels1530"
# Newer story illustration / preview files keep their own cache stamps on rebuild.
PRESERVED_STORY_IMAGE_STAMPS = frozenset(
    {
        "20261220newstories",
        "20261221ownworth",
        "20261221pencileraser",
        ILLUSTRATION_ASSET_VERSION,
    }
)
# Root gateway script. Independent of SITE_ASSET_VERSION so a chrome pin cannot roll it back.
ROOT_HOME_JS_ASSET_VERSION = "20261224rootlang"
# Shared site.css / site.js (phone illustration-control chrome).
SITE_CHROME_ASSET_VERSION = "20261225caption1"
INVENTIONS_BRIDGE_ASSET_VERSION = "20260924bg"
# Discoveries catalog JS (view=list URL cache-bust). Independent of site chrome.
KT_INVENTIONS_JS_VERSION = "20261004qa1"
STORY_COMPARE_CSS_VERSION = "20261223cmpcss"
STORY_COMPARE_JS_VERSION = "20261224cmpjs"
# Story MP4 cache-bust. Independent of SITE_ASSET_VERSION so deploy restamping
# cannot rewrite the query string inside site.js / book.js / story-compare.js.
STORY_VIDEO_ASSET_VERSION = "20261223video"
# EN/DE/RU/KY i18n.js carries the updated Audio button labels.
I18N_JS_VERSION = "20261219audiolabel"
FEEDBACK_FORM_JS_VERSION = "20261216toofast"
COMPARE_WINDOW_JS_VERSION = "20261223cmpwin"
DISCOVERY_COMPARE_ASSET_VERSION = "20261006noaud"
ILLUSTRATION_STAMPS = frozenset(
    {
        "20260924kyill",
        "20260925azill",
        "20260927ill2",
        "20260927frame",
        "20260927dishes",
        "20260927ruside",
        "20260928enside",
        "20260927kyframe",
        "20260928kystyle",
        "20260928kyhead",
        "20260928kytitle",
        "20260928kyen",
        "20260929kyfit",
        "20261001kywebp",
        "20260927marry",
        "20260929azcap",
        "20260929azcap2",
        "20260929azundo",
        "20260929azcut",
        "20260930azes",
        "20260930rues",
        "20260930enes",
        "20260930kysrc",
        "20260930rusrc",
        "20260930ensrc",
        "20260930azsrc",
        "20261002illust",
        "20261019illust",
    }
)
def story_routes_asset_version() -> str:
    # Git checkouts use different line endings on Windows and Linux. Hash the
    # normalized text so generated pages keep the same version in CI.
    payload = ((ROOT / "tools/story-build-manifest.json").read_text(encoding="utf-8")
               + (ROOT / "tools/poem-translations.json").read_text(encoding="utf-8")).encode("utf-8")
    return SITE_CHROME_ASSET_VERSION + hashlib.sha256(payload).hexdigest()[:12]


KNOWN_ASSET_STAMPS = frozenset(
    {
        SITE_ASSET_VERSION,
        SITE_CHROME_ASSET_VERSION,
        story_routes_asset_version(),
        INVENTIONS_BRIDGE_ASSET_VERSION,
        KT_INVENTIONS_JS_VERSION,
        STORY_COMPARE_CSS_VERSION,
        STORY_COMPARE_JS_VERSION,
        I18N_JS_VERSION,
        FEEDBACK_FORM_JS_VERSION,
        "20261021de",  # German feedback form translations.
        COMPARE_WINDOW_JS_VERSION,
        DISCOVERY_COMPARE_ASSET_VERSION,
        USER_MANUAL_ASSET_VERSION,
        BOOK_ASSET_VERSION,
        ROOT_HOME_JS_ASSET_VERSION,
        ILLUSTRATION_ASSET_VERSION,
    }
) | ILLUSTRATION_STAMPS | PRESERVED_STORY_IMAGE_STAMPS
# Keep in sync with assets/site.js AUDIO_CONTROLS_ENABLED.
# False = bake Listen/Stop as visible + disabled until suitable voices are ready.
AUDIO_CONTROLS_ENABLED = True
SITE_PUBLIC_ORIGIN = "https://birinci.cloud"
_LANGUAGE_META = {str(row["code"]): row for row in implemented_languages()}
LIVE_LANGS = tuple(_LANGUAGE_META)
OG_IMAGE_URL = f"{SITE_PUBLIC_ORIGIN}/assets/pearl-hero.webp"
OG_LOCALE = {
    "az": "az_AZ",
    "en": "en",
    "ru": "ru_RU",
    "ky": "ky_KG",
    "de": "de_DE",
}
_NOT_FOUND_HTML = """\
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <meta name="robots" content="noindex" />
  <title>Birİnci — Page not found</title>
  <link rel="icon" href="/assets/favicon-32.png" type="image/png" sizes="32x32" />
  <link rel="stylesheet" href="/assets/site.css?v=SITE_CHROME_ASSET_VERSION" />
</head>
<body class="page-home" id="top">
  <main class="intro" id="main" style="padding:4rem 1.5rem">
    <div class="intro__content">
      <div class="intro__copy">
        <h1 class="intro__brand">Bir<span>İnci</span></h1>
        <p class="intro__tagline">This page could not be found.</p>
        <p class="intro__lead">The address may have changed, or the page is not available in this language.</p>
        <p>
          <a href="/">Home</a> ·
          <a href="/az/index.html" hreflang="az">AZ</a> ·
          <a href="/en/index.html" hreflang="en">EN</a> ·
          <a href="/ru/index.html" hreflang="ru">RU</a> ·
          <a href="/ky/index.html" hreflang="ky">KY</a>
        </p>
      </div>
    </div>
  </main>
</body>
</html>
""".replace("SITE_CHROME_ASSET_VERSION", SITE_CHROME_ASSET_VERSION)

DEAD_INVENTION_VIDEO_KEYS = ("watch_video", "video_series", "close_video", "video_note")
STORY_I18N_UI_KEYS = (
    "enlarge_image",
    "illustration_alt",
    "lightbox_illustration",
    "lightbox_text",
    "close",
    "sign_in",
    "sign_up",
    "sign_out",
    "auth_email",
    "auth_first_name",
    "auth_last_name",
    "auth_password",
    "auth_display_name",
    "auth_lead_login",
    "auth_lead_register",
    "auth_close",
    "auth_forgot",
    "auth_have_account",
    "auth_need_account",
    "auth_account",
    "auth_no_account",
    "auth_create_account",
    "auth_bad_password",
    "auth_need_signin",
    "auth_photo",
    "auth_photo_hint",
    "settings",
    "settings_lead",
    "settings_save",
    "settings_saved",
    "settings_delete",
    "settings_delete_lead",
    "settings_delete_confirm",
    "settings_delete_forever",
    "settings_delete_cancel",
    "pref_view_stories",
    "pref_view_category",
    "pref_view_discoveries",
    "pref_view_list",
    "pref_view_cards",
    "pref_hide_images",
    "pref_hide_texts",
    "pref_verified",
    "pref_unverified",
    "pref_locale",
    "expand_all",
    "collapse_all",
    "expand_all_aria",
    "collapse_all_aria",
    "stories_summary_title",
    "stories_summary_p1",
    "stories_summary_p2",
)

# Top navbar stubs with no content yet — remove until sections are ready.
# Re-enable by setting False (or removing specific keys) then rebuilding.
HIDE_TOP_NAV = {
    "science": True,  # Biliklər / Knowledge
    "arts": True,  # İncəsənət / Arts
    "figures": True,  # Tanınmış şəxsiyyətlər / Notable figures
    "support": True,  # Bizi dəstəkləyin / Support us
}

PAGE_JUMP_NAV = {
    "az": "Səhifə naviqasiyası",
    "en": "Page navigation",
    "ru": "Навигация по странице",
    "ky": "Барак навигациясы",
    "de": "Seitennavigation",
}

GO_TO_BOTTOM = {
    "az": "Səhifənin aşağısına get",
    "en": "Go to bottom of page",
    "ru": "Вниз страницы",
    "ky": "Барактын аягына өтүү",
    "de": "Zum Seitenende",
}

BACK_TO_TOP = {
    "az": "Səhifənin yuxarısına qayıt",
    "en": "Back to top",
    "ru": "Наверх",
    "ky": "Барактын башына кайтуу",
    "de": "Nach oben",
}

SIDEBAR_EXPAND_ALL = {
    "az": "Hamısını aç",
    "en": "Expand All",
    "ru": "Развернуть все",
    "ky": "Бардыгын ачуу",
}
SIDEBAR_COLLAPSE_ALL = {
    "az": "Hamısını yığ",
    "en": "Collapse All",
    "ru": "Свернуть все",
    "ky": "Бардыгын жыйноо",
}
SIDEBAR_EXPAND_ALL_ARIA = {
    "az": "Bütün kateqoriyaları aç",
    "en": "Expand all categories",
    "ru": "Развернуть все категории",
    "ky": "Бардык категорияларды жайып көрсөтүү",
}
SIDEBAR_COLLAPSE_ALL_ARIA = {
    "az": "Bütün kateqoriyaları yığ",
    "en": "Collapse all categories",
    "ru": "Свернуть все категории",
    "ky": "Бардык категорияларды жыйноо",
}
SIDEBAR_ACTIONS_ARIA = {
    "az": "Bölmə idarəsi",
    "en": "Section controls",
    "ru": "Управление разделами",
    "ky": "Бөлүм башкаруусу",
}

NAV_STORIES_ALL = {
    "az": "Hamısı",
    "en": "All",
    "ru": "Все",
    "ky": "Баары",
    "de": "Alle",
}

NAV_STORIES_BY_CATEGORY = {
    "az": "Kateqoriya üzrə",
    "en": "By Category",
    "ru": "По категориям",
    "ky": "Категория боюнча",
    "de": "Nach Kategorie",
}

# Former Literature top-nav labels → stories-section name in each language.
OLD_NAV_LITERATURE = {
    "az": "Ədəbiyyat",
    "en": "Literature",
    "ru": "Литература",
    "ky": "Адабият",
}
NAV_LITERATURE_LABEL = {
    "az": "Ədəbiyyat və incəsənət",
    "en": "Wisdom stories",
    "ru": "Нравоучительные рассказы",
    "ky": "Үлгүлүү аңгемелер",
    "de": "Weisheitsgeschichten",
}
# AZ literature dropdown. Other languages keep a direct stories link until they
# have a novels destination of their own.
NAV_STORIES_ITEM_LABEL = {
    "az": "Hekayələr",
}
NAV_NOVELS_ITEM_LABEL = {
    "az": "Romanlar",
}
NAV_MUSICIANS_ITEM_LABEL = {
    "az": "Musiqi dünyası",
}
NOVEL_LANDING_REL = "atamin-sesi/index.html"
MUSICIANS_HREF = "https://mircavad.birinci.cloud/"
# Local Mircavad preview: python -m http.server 8879 in C:\dev\Mircavad-web-site.
# Runtime JS uses this only on localhost / 127.0.0.1; published HTML keeps MUSICIANS_HREF.
MUSICIANS_DEV_HREF = "http://127.0.0.1:8879/"
_LIT_NAV_SPAN_RE = re.compile(
    r'(<details class="nav-dropdown nav-dropdown--literature">[\s\S]*?'
    r'<summary class="nav-dropdown__summary">[\s\S]*?</svg></span>\s*<span>)'
    r'([^<]*)'
    r'(</span>)',
    re.I,
)
_LIT_CRUMB_DUP_RE = re.compile(
    r'(<li class="breadcrumbs__item"><a href="[^"]*#kateqoriyalar">)'
    r'([^<]+)'
    r'(</a></li>)'
    r'(<li class="breadcrumbs__item"><a href="[^"]*#kateqoriyalar">)'
    r'([^<]+)'
    r'(</a></li>)',
    re.I,
)

_NESTED_STORIES_OPEN_RE = re.compile(
    r'(<div class="nav-dropdown--nested nav-dropdown--has-mega[^"]*" '
    r'data-nav-branch="stories">)'
)
_TOGGLE_COPY_RE = re.compile(
    r'(<span class="nav-dropdown-toggle__copy">\s*'
    r'<span class="nav-dropdown-link-title">)([^<]*)(</span>\s*)'
    r'(?:<span class="nav-dropdown-link-desc">[\s\S]*?</span>\s*)?',
)
_ALL_LINK_RE = re.compile(
    r'(<a class="nav-dropdown-link" href=")([^"]*)(" data-nav-stories-all>'
    r'[\s\S]*?<span class="nav-dropdown-link-title">)([^<]*)(</span>)',
)
_LIT_PANEL_LINK_CSS = """
.nav-dropdown--literature > .nav-dropdown-panel > .nav-dropdown-link {
  align-items: center;
  width: 100%;
  box-sizing: border-box;
  padding: 8px;
}
.nav-dropdown--literature > .nav-dropdown-panel > .nav-dropdown-link .nav-dropdown-link-title {
  font-size: 0.9rem;
  font-weight: 700;
  color: inherit;
}
"""
_ABOUT_NAV_LEGAL_CSS = """
.nav-dropdown--about > .nav-dropdown-panel {
  min-width: 18rem;
  max-width: min(380px, 92vw);
  overflow: visible;
}
.nav-dropdown--about .nav-mega-links--about {
  min-width: 16rem;
}
.nav-dropdown--about .nav-dropdown--nested[data-nav-legal-group] {
  margin-top: 2px;
}
.nav-dropdown--about .nav-dropdown--nested[data-nav-legal-group] > .nav-dropdown-panel--mega .nav-mega-links {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 16rem;
}
.nav-dropdown--about .nav-dropdown--nested.is-current > .nav-dropdown-toggle {
  color: var(--nav-blue-deep);
  background: rgba(0, 105, 180, 0.08);
  border-color: var(--line-14);
}
@media (hover: hover) and (pointer: fine) and (min-width: 1401px) {
  .nav-dropdown--about .nav-dropdown--nested.nav-dropdown--has-mega > .nav-dropdown-panel--mega {
    left: auto;
    right: calc(100% - 4px);
    top: 0;
    width: max-content;
    min-width: 16.5rem;
    max-width: min(22rem, calc(100vw - 24px));
    z-index: 61;
  }
}
"""

# Leftmost footer panel copy (do not reuse stories intro_lead).
FOOTER_ABOUT_SHORT = {
    "az": (
        "Biz bəşəriyyətin əsrlər boyu topladığı bilikləri və mənəvi irsi qoruyaraq "
        "gələcək nəsillərə çatdıran platformayıq. Böyük kəşflərdən ibrətamiz "
        "hekayələrədək sizi öyrənməyə, düşünməyə və ilham almağa dəvət edirik."
    ),
    "en": (
        "We are a platform dedicated to preserving the knowledge and wisdom humanity "
        "has accumulated over centuries and passing this legacy on to future generations. "
        "From groundbreaking discoveries to stories rich in wisdom, we invite you to learn, "
        "reflect, and be inspired."
    ),
    "ru": (
        "Мы сохраняем накопленные человечеством знания и духовное наследие, чтобы "
        "передать их будущим поколениям. От великих открытий до мудрых, поучительных "
        "историй — приглашаем вас узнавать новое, размышлять и вдохновляться."
    ),
    "ky": (
        "Биз адамзат кылымдар бою топтогон билимди жана руханий мурасты сактап, "
        "келечек муундарга жеткирген платформабыз. Улуу ачылыштардан таалимдүү "
        "окуяларга чейин сиздерди жаңы нерселерди үйрөнүүгө, ой жүгүртүүгө жана "
        "шыктанууга чакырабыз."
    ),
}

# Middle footer column credit (after brand mark). Names match existing story
# source attributions where available; see open questions for Cyrillic forms.
FOOTER_CREATOR_CREDIT = {
    "az": "Saytın yaradıcısı və idarəedicisi Bəxtiyar Siracovdur",
    "en": "Website created and managed by Bakhtiyar Sirajov",
    "ru": "Создатель и администратор сайта — Бахтияр Сираджов",
    "ky": "Сайттын жаратуучусу жана башкаруучусу — Бахтияр Сиражов",
    "de": "Website erstellt und betreut von Bakhtiyar Sirajov",
}

DISCOVERIES_HERO = {
    "az": (
        "Bu səhifədə bəşəriyyətin elm, mədəniyyət və mənəvi irsi haqqında məlumatlar "
        "təqdim olunur. Niyyətimiz bu dəyərli irsi qoruyub gələcək nəsillərə çatdırmaqdır."
    ),
    "en": (
        "This page presents information about humanity’s scientific, cultural, and moral "
        "heritage. Our aim is to preserve this valuable heritage and pass it on to future "
        "generations."
    ),
    "ru": (
        "На этой странице представлены сведения о научном, культурном и духовном наследии "
        "человечества. Наша цель — сохранить это ценное наследие и передать его будущим "
        "поколениям."
    ),
    "ky": (
        "Бул баракта адамзаттын илимий, маданий жана адеп-ахлактык мурасы жөнүндө маалымат "
        "берилет. Максатыбыз — бул баалуу мурасты сактоо жана келечек муундарга жеткирүү."
    ),
}

DISCOVERIES_SUMMARY = {
    "az": (
        "Bu səhifədə təqdim olunan ixtiralar, kəşflər və yeniliklər elm və texnologiyanın "
        "tam tarixi deyil. Onlar insanın yaşamağını, bilikini, istehsalını, sağlamlığını, "
        "ünsiyyətini, hərəkətini və gündəlik həyatını dəyişən mərhələlərin seçilmiş arayışıdır. "
        "Bir çoxu bir-biri ilə sıx bağlıdır: elektrik, elektromaqnitlik, yarımkeçiricilər, "
        "kompüterlər, internet və süni intellekt müasir texnoloji dönüşün vahid zəncirini təşkil "
        "edir; xəstəliklərin mikrob nəzəriyyəsi, mikroskopiya, peyvənd, antibiotiklər və DNT "
        "quruluşu isə tibbdə başqa bir zəncir əmələ gətirir.",
        "Sənəd boyu göstərilən multimedia və xarici mənbələr — Nobel mükafatı arxivi, "
        "Smithsonian İnstitutu, NASA, ÜST, Our World in Data, BBC, PBS, MIT OpenCourseWare, TED "
        "və aparıcı akademik nəşriyyatlardan — mövzunu daha dərindən öyrənmək istəyənlər "
        "üçündür. Onlar tükəndirici biblioqrafiya deyil, başlanğıc nöqtəsidir.",
    ),
    "en": (
        "The inventions, discoveries, and innovations presented on this page do not constitute "
        "a complete history of science and technology. Rather, they form a curated reference of "
        "milestones whose cumulative effects reshaped human survival, knowledge, production, "
        "health, communication, mobility, and everyday life. Many are deeply interconnected: "
        "electricity, electromagnetism, semiconductors, computers, the internet, and artificial "
        "intelligence form one continuous chain of modern technological transformation; the germ "
        "theory of disease, microscopy, vaccination, antibiotics, and DNA structure form another "
        "in medicine.",
        "The multimedia and external resources listed throughout this document — drawn from the "
        "Nobel Prize archive, Smithsonian Institution, NASA, WHO, Our World in Data, BBC, PBS, "
        "MIT OpenCourseWare, TED, and leading academic publishers — are intended to support "
        "readers who wish to explore any topic in greater depth. They represent a starting point "
        "rather than an exhaustive bibliography.",
    ),
    "ru": (
        "Представленные на этой странице изобретения, открытия и инновации не являются полной "
        "историей науки и техники. Это отобранный справочный обзор ключевых вех, совокупное "
        "влияние которых изменило условия выживания человека, накопление знаний, производство, "
        "здравоохранение, связь, мобильность и повседневную жизнь. Многие из этих достижений "
        "тесно взаимосвязаны: электричество, электромагнетизм, полупроводники, компьютеры, "
        "интернет и искусственный интеллект образуют непрерывную цепь современной технологической "
        "трансформации; микробная теория заболеваний, микроскопия, вакцинация, антибиотики и "
        "раскрытие структуры ДНК образуют другую важнейшую цепь — в медицине.",
        "Мультимедийные и внешние ресурсы, приведённые в этом документе — материалы архива "
        "Нобелевской премии, Smithsonian Institution, NASA, WHO, Our World in Data, BBC, PBS, "
        "MIT OpenCourseWare, TED и ведущих академических издательств, — предназначены для "
        "читателей, желающих глубже изучить отдельные темы. Они служат отправной точкой для "
        "дальнейшего изучения, а не исчерпывающей библиографией.",
    ),
    "ky": (
        "Бул баракта берилген ойлоп табуулар, ачылыштар жана инновациялар илим менен "
        "технологиянын толук тарыхы эмес. Алар адамзаттын жашап калуусун, билим топтоону, "
        "өндүрүштү, саламаттыкты сактоону, байланышты, мобилдүүлүктү жана күнүмдүк жашоону "
        "өзгөрткөн негизги этаптардын тандалган маалымдамасы. Көптөгөн жетишкендиктер "
        "бири-бири менен терең байланышкан: электр энергиясы, электромагнетизм, жарым өткөргүчтөр, "
        "компьютерлер, интернет жана жасалма интеллект заманбап технологиялык өзгөрүүнүн "
        "үзгүлтүксүз чынжырын түзөт; оорулардын микроб теориясы, микроскопия, вакцинация, "
        "антибиотиктер жана ДНК түзүлүшүнүн ачылышы медицинадагы дагы бир маанилүү чынжырды "
        "түзөт.",
        "Бул документте көрсөтүлгөн мультимедиялык жана тышкы ресурстар — Нобель сыйлыгынын "
        "архиви, Smithsonian Institution, NASA, WHO, Our World in Data, BBC, PBS, MIT "
        "OpenCourseWare, TED жана алдыңкы академиялык басмалардын материалдары — ар бир теманы "
        "тереңирээк изилдөөнү каалаган окурмандар үчүн берилген. Алар толук библиография эмес, "
        "андан ары изилдөөгө баштапкы багыт болуп саналат.",
    ),
}

_GO_BOTTOM_JS = r'''
  const goToBottom = document.getElementById("go-to-bottom");
  if (goToBottom) {
    goToBottom.addEventListener("click", (event) => {
      event.preventDefault();
      event.stopPropagation();
      const html = document.documentElement;
      const footer = document.getElementById("site-footer") || document.querySelector("footer.footer-pro, footer");
      html.classList.add("no-smooth-scroll");
      if (footer) {
        const top = Math.round(footer.getBoundingClientRect().top + window.pageYOffset);
        html.scrollTop = top;
        if (document.body) document.body.scrollTop = top;
        window.scrollTo(0, top);
      } else {
        const max = Math.max(html.scrollHeight, document.body ? document.body.scrollHeight : 0);
        window.scrollTo(0, max);
      }
      history.replaceState(null, "", window.location.pathname + window.location.search);
      requestAnimationFrame(() => {
        html.classList.remove("no-smooth-scroll");
      });
    });
  }
'''

_BACK_TO_TOP_BLOCK_RE = re.compile(
    r"\.back-to-top \{\n"
    r"  position: fixed;\n"
    r"  right: 1\.25rem;\n"
    r"  bottom: 1\.25rem;\n"
    r"  z-index: 50;\n"
    r"  display: inline-flex;\n"
    r"  align-items: center;\n"
    r"  justify-content: center;\n"
    r"  width: 3rem;\n"
    r"  height: 3rem;\n"
    r"  padding: 0;\n"
    r"  border-radius: var\(--radius-pill\);\n"
    r"  border: 1px solid rgba\(0, 105, 180, 0\.28\);\n"
    r"  background: var\(--nav-blue\);\n"
    r"  color: #fff;\n"
    r"  text-decoration: none;\n"
    r"  box-shadow: 0 8px 24px rgba\(0, 78, 140, 0\.18\);\n"
    r"  transition: transform 160ms ease, background 160ms ease;\n"
    r"\}\n"
    r"\.back-to-top::before \{\n"
    r"  content: \"\";\n"
    r"  width: 0\.7rem;\n"
    r"  height: 0\.7rem;\n"
    r"  border-top: 2\.5px solid currentColor;\n"
    r"  border-left: 2\.5px solid currentColor;\n"
    r"  transform: translateY\(0\.18rem\) rotate\(45deg\);\n"
    r"\}\n"
    r"\.back-to-top:hover \{\n"
    r"  transform: translateY\(-2px\);\n"
    r"  background: var\(--nav-blue-deep\);\n"
    r"  color: #fff;\n"
    r"\}\n"
    r"@media \(max-width: 620px\) \{\n"
    r"  \.back-to-top \{\n"
    r"    right: 0\.85rem;\n"
    r"    bottom: 0\.85rem;\n"
    r"    width: 2\.75rem;\n"
    r"    height: 2\.75rem;\n"
    r"  \}\n"
    r"\}",
)

_PAGE_JUMP_CORE = """\
.page-jump {
  position: fixed;
  right: 1.25rem;
  bottom: 1.25rem;
  z-index: 50;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1rem;
}
.back-to-top,
.go-to-bottom {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 3rem;
  height: 3rem;
  padding: 0;
  border-radius: var(--radius-pill);
  border: 1px solid rgba(0, 105, 180, 0.28);
  background: var(--nav-blue);
  color: #fff;
  text-decoration: none;
  box-shadow: 0 8px 24px rgba(0, 78, 140, 0.18);
  transition: transform 160ms ease, background 160ms ease;
}
.back-to-top::before,
.go-to-bottom::before {
  content: "";
  width: 0.7rem;
  height: 0.7rem;
  border-top: 2.5px solid currentColor;
  border-left: 2.5px solid currentColor;
}
.back-to-top::before {
  transform: translateY(0.18rem) rotate(45deg);
}
.go-to-bottom::before {
  transform: translateY(-0.12rem) rotate(225deg);
}
.back-to-top:hover,
.go-to-bottom:hover {
  transform: translateY(-2px);
  background: var(--nav-blue-deep);
  color: #fff;
}
@media (max-width: 620px) {
  .page-jump {
    right: 0.85rem;
    bottom: 0.85rem;
    gap: 0.85rem;
  }
  .back-to-top,
  .go-to-bottom {
    width: 2.75rem;
    height: 2.75rem;
  }
}
"""

_FOOTER_FRAMES_CORE = """\
.footer-col {
  position: relative;
  min-height: 7.5rem;
  padding: 22px 20px;
  text-align: center;
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.18);
  border-radius: var(--radius-sm);
  box-shadow: none;
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
}
.footer-col::before,
.footer-col::after {
  content: "";
  position: absolute;
  inset: 7px;
  pointer-events: none;
  border-radius: 8px;
}
.footer-col::after {
  border: 1px solid rgba(240, 199, 94, 0.4);
  box-shadow:
    inset 0 0 0 1px rgba(255, 255, 255, 0.16),
    0 0 0 1px rgba(255, 255, 255, 0.08);
}
.footer-col::before {
  background:
    radial-gradient(circle, var(--gold-bright) 0 1.35px, var(--gold) 1.45px 2px, transparent 2.2px) top 1px left 1px / 8px 8px no-repeat,
    radial-gradient(circle, var(--gold-bright) 0 1.35px, var(--gold) 1.45px 2px, transparent 2.2px) top 1px right 1px / 8px 8px no-repeat,
    radial-gradient(circle, var(--gold-bright) 0 1.35px, var(--gold) 1.45px 2px, transparent 2.2px) bottom 1px left 1px / 8px 8px no-repeat,
    radial-gradient(circle, var(--gold-bright) 0 1.35px, var(--gold) 1.45px 2px, transparent 2.2px) bottom 1px right 1px / 8px 8px no-repeat,
    linear-gradient(var(--gold-bright), var(--gold)) top left / 17px 1.5px no-repeat,
    linear-gradient(var(--gold-bright), var(--gold)) top left / 1.5px 17px no-repeat,
    linear-gradient(var(--gold-bright), var(--gold)) top right / 17px 1.5px no-repeat,
    linear-gradient(var(--gold-bright), var(--gold)) top right / 1.5px 17px no-repeat,
    linear-gradient(var(--gold-bright), var(--gold)) bottom left / 17px 1.5px no-repeat,
    linear-gradient(var(--gold-bright), var(--gold)) bottom left / 1.5px 17px no-repeat,
    linear-gradient(var(--gold-bright), var(--gold)) bottom right / 17px 1.5px no-repeat,
    linear-gradient(var(--gold-bright), var(--gold)) bottom right / 1.5px 17px no-repeat;
}
"""

_ROOT_ENTRY_CSS = """
.page-root-home .root-entry {
  max-width: var(--max-wide);
  margin: 0 auto;
  padding: 2rem 1.25rem 2.75rem;
}
.page-root-home .root-entry__grid {
  grid-template-columns: repeat(3, minmax(0, 1fr));
  align-items: stretch;
}
.page-root-home .root-entry-card.cat-card.page-card {
  min-height: 0;
  height: auto;
  padding: 20px 18px 18px;
  overflow: hidden;
}
.page-root-home .root-entry-card .card-desc {
  display: block;
  -webkit-line-clamp: unset;
  overflow: visible;
}
@media (max-width: 920px) {
  .page-root-home .root-entry__grid {
    grid-template-columns: 1fr;
  }
}
"""

_FOOTER_COL_STOCK_RE = re.compile(
    r"\.footer-col \{\n"
    r"  min-height: 7\.5rem;\n"
    r"  padding: 18px;\n"
    r"  text-align: center;\n"
    r"  background: rgba\(255, 255, 255, 0\.1\);\n"
    r"  border: 1px solid rgba\(255, 255, 255, 0\.18\);\n"
    r"  border-radius: var\(--radius-sm\);\n"
    r"  box-shadow: none;\n"
    r"  backdrop-filter: blur\(10px\);\n"
    r"  -webkit-backdrop-filter: blur\(10px\);\n"
    r"\}",
)

_FOOTER_ABOUT_FONT_RE = re.compile(
    r"(\.footer-about \{\n"
    r"  margin: 0;\n"
    r"  width: 100%;\n"
    r"  color: rgba\(255, 255, 255, 0\.92\);\n"
    r"  font-size: )0\.78rem(;\n)"
)

_BARE_BACK_TO_TOP_RE = re.compile(
    r"[ \t]*<a class=\"back-to-top\" href=\"#top\" id=\"back-to-top\"[^>]*>\s*</a>\s*",
)
_PAGE_JUMP_EXISTING_RE = re.compile(
    r"[ \t]*<nav class=\"page-jump\"[\s\S]*?</nav>\s*",
)
_FOOTER_OPEN_RE = re.compile(r"<footer class=\"footer-pro\"(?![^>]*\bid=)")
_FOOTER_ABOUT_RE = re.compile(
    r"(<p class=\"footer-about\">)([\s\S]*?)(</p>)",
    re.I,
)
_FOOTER_ABOUT_COL_RE = re.compile(
    r'(<div class="footer-col footer-col--about">)\s*'
    r'(?:<a class="footer-qr"[\s\S]*?</a>\s*)?'
    r'(<p class="footer-about">)',
    re.I,
)
_FOOTER_CREATOR_RE = re.compile(
    r'\s*<p\s+class="footer-creator"[^>]*>[\s\S]*?</p>',
    re.I,
)
_FOOTER_BRAND_COL_RE = re.compile(
    r'(<div class="footer-col footer-col--brand">)([\s\S]*?)(</div>\s*'
    r'<div class="footer-col footer-col--contact")',
    re.I,
)
FOOTER_QR_ALT = {
    "az": "birinci.cloud saytına keçid üçün QR kod",
    "en": "QR code linking to birinci.cloud",
    "ru": "QR-код со ссылкой на birinci.cloud",
    "ky": "birinci.cloud сайтына шилтеме берген QR kod",
}
_ABOUT_PANEL_LEAD_RE = re.compile(
    r"(<p class=\"about-panel__lead\">)([\s\S]*?)(</p>)",
    re.I,
)
_DISCOVERIES_PANEL_RE = re.compile(
    r"[ \t]*<aside class=\"about-hero__panel\"[\s\S]*?</aside>\s*",
    re.I,
)
_CONCLUSION_SECTION_RE = re.compile(
    r"\s*<section\b[^>]*\bid=[\"']concluding-note[\"'][^>]*>[\s\S]*?</section>",
    re.I,
)
_CONCLUSION_TOC_RE = re.compile(
    r"[ \t]*<li class=\"inventions-toc-extra\"[^>]*>\s*"
    r"<span class=\"tl-date\">[^<]*</span>\s*"
    r"<a href=\"#concluding-note\">[\s\S]*?</a>\s*</li>\s*",
    re.I,
)
_HERO_PILLS_RE = re.compile(
    r"[ \t]*<(?:nav|span) class=\"inventions-hero-pills\"[\s\S]*?</(?:nav|span)>\s*",
    re.I,
)
_TOC_OVERVIEW_RE = re.compile(
    r"[ \t]*<li class=\"inventions-toc-extra\"[^>]*>\s*"
    r"<span class=\"tl-date\">[^<]*</span>\s*"
    r"<a href=\"#overview-by-category\">[\s\S]*?</a>\s*</li>\s*",
    re.I,
)
_TOC_REFERENCES_RE = re.compile(
    r"[ \t]*<li class=\"inventions-toc-extra\"[^>]*>\s*"
    r"<span class=\"tl-date\">[^<]*</span>\s*"
    r"<a href=\"#references\">[\s\S]*?</a>\s*</li>\s*",
    re.I,
)
_TOC_REF_ROW_RE = re.compile(
    r"[ \t]*<li class=\"inventions-toc-ref-row\"[^>]*>[\s\S]*?</li>\s*",
    re.I,
)
_PANEL_PARAS_RE = re.compile(r"<p\b[^>]*>([\s\S]*?)</p>", re.I)
_ABOUT_HERO_CLOSE_RE = re.compile(
    r"(<header class=\"about-hero\">[\s\S]*?</section>\s*)(</div>\s*</header>)",
    re.I,
)
_HERO_H1_RE = re.compile(
    r'(<h1 class="about-hero__title" id="about-hero-title">)([\s\S]*?)(</h1>)',
    re.I,
)
_DOC_TITLE_RE = re.compile(r"(<title>)([^<]*?)( · Birİnci</title>)", re.I)
_CRUMB_CURRENT_RE = re.compile(
    r'(<li class="breadcrumbs__item" aria-current="page"><span>)([^<]*)(</span></li>)',
    re.I,
)
_OCAQ_SLOT_RE = re.compile(
    r"<div class=\"ocaq-video-slot\"[\s\S]*?</div>",
    re.I,
)
_OCAQ_I18N_RE = re.compile(
    r"[ \t]*<script type=\"application/json\" id=\"ocaq-video-i18n\">[\s\S]*?</script>\s*",
    re.I,
)


_SITEMAP_CSS_MARKER = "/* Human sitemap */"


def ensure_sitemap_page_css(css: str) -> str:
    if _SITEMAP_CSS_MARKER in css:
        return css
    snippet_path = TOOLS / "sitemap-page.css"
    if not snippet_path.is_file():
        return css
    snippet = snippet_path.read_text(encoding="utf-8").rstrip()
    marker = ".page-sitemap .about-hero__wrap {\n  grid-template-columns: 1fr;\n}"
    if marker in css:
        return css.replace(marker, marker + "\n" + snippet, 1)
    return css.rstrip() + "\n\n" + snippet + "\n"


def ensure_site_css_chrome(css: str) -> str:
    css = ensure_sitemap_page_css(css)
    # Keep pearl-only brand (strip any reintroduced brand-one flanking marks).
    css = (
        ensure_brand_one_mark(css)
        if ".brand::before" in css
        or ".brand::after" in css
        or ".footer-logo::before" in css
        or ".footer-logo::after" in css
        or "brand-one.webp" in css
        else css
    )

    if "body.audio-player-open .page-jump" not in css:
        css = css.replace(
            "body.audio-player-open .back-to-top {\n  bottom: calc(var(--audio-player-h, 6.5rem) + 0.85rem);\n}",
            "body.audio-player-open .page-jump,\nbody.audio-player-open .back-to-top {\n  bottom: calc(var(--audio-player-h, 6.5rem) + 0.85rem);\n}",
            1,
        )
        css = css.replace(
            "  body.audio-player-open .back-to-top {\n    bottom: calc(var(--audio-player-h, 9.5rem) + 0.85rem);\n  }",
            "  body.audio-player-open .page-jump,\n  body.audio-player-open .back-to-top {\n    bottom: calc(var(--audio-player-h, 9.5rem) + 0.85rem);\n  }",
            1,
        )

    # The page background is JPEG data. Point CSS at that file, not a missing WebP or PNG.
    if (ROOT / "assets" / "paisley-light.jpg").is_file():
        css = css.replace("diaspor-body-top-bg.webp", "paisley-light.jpg")
        css = css.replace("diaspor-body-top-bg.png", "paisley-light.jpg")
        css = css.replace("diaspor-body-top-bg.jpg", "paisley-light.jpg")

    if ".page-jump {" not in css:
        if not _BACK_TO_TOP_BLOCK_RE.search(css):
            raise ValueError("Could not find stock .back-to-top CSS block")
        css = _BACK_TO_TOP_BLOCK_RE.sub(_PAGE_JUMP_CORE.rstrip("\n"), css, count=1)
    elif ".go-to-bottom" not in css:
        raise ValueError("Partial .page-jump CSS without .go-to-bottom")

    if ".footer-col::before" not in css:
        if not _FOOTER_COL_STOCK_RE.search(css):
            # already framed variant without ::before marker — try framed padding form
            if "padding: 22px 20px" not in css:
                raise ValueError("Could not find stock .footer-col CSS block")
        else:
            css = _FOOTER_COL_STOCK_RE.sub(_FOOTER_FRAMES_CORE.rstrip("\n"), css, count=1)

    if ".page-root-home .root-entry-card .card-desc" not in css:
        if ".page-root-home .root-entry {" in css:
            css = re.sub(
                r"\.page-root-home \.root-entry \{[\s\S]*?@media \(max-width: 920px\) \{\n  \.page-root-home \.root-entry__grid \{\n    grid-template-columns: 1fr;\n  \}\n\}",
                _ROOT_ENTRY_CSS.strip(),
                css,
                count=1,
            )
        else:
            css = css.rstrip() + "\n" + _ROOT_ENTRY_CSS.strip() + "\n"

    if ".nav-dropdown--literature > .nav-dropdown-panel > .nav-dropdown-link {" not in css:
        css = css.rstrip() + "\n" + _LIT_PANEL_LINK_CSS.strip() + "\n"

    if ".nav-dropdown--about .nav-dropdown--nested[data-nav-legal-group]" not in css:
        css = css.rstrip() + "\n" + _ABOUT_NAV_LEGAL_CSS.strip() + "\n"

    if ".page-home:not(.page-root-home) .about-hero__panel" not in css:
        css = css.rstrip() + (
            "\n.page-home:not(.page-root-home) .about-hero__panel {\n"
            "  width: 100%;\n"
            "  max-width: none;\n"
            "  justify-self: stretch;\n"
            "}\n"
            ".page-home:not(.page-root-home) .about-panel__lead + .about-panel__lead {\n"
            "  margin-top: 0.7rem;\n"
            "}\n"
        )

    if ".page-home:not(.page-root-home) .about-hero__wrap" not in css:
        css = css.rstrip() + (
            "\n.page-home:not(.page-root-home) .about-hero__wrap,\n"
            ".page-about .about-hero__wrap,\n"
            ".page-sitemap .about-hero__wrap {\n"
            "  grid-template-columns: 1fr;\n"
            "}\n"
        )
    css = css.replace(
        ".page-home:not(.page-root-home) .about-hero__wrap,\n"
        ".page-inventions .about-hero__wrap,\n"
        ".page-sitemap .about-hero__wrap {\n"
        "  grid-template-columns: 1fr;\n"
        "}",
        ".page-home:not(.page-root-home) .about-hero__wrap,\n"
        ".page-about .about-hero__wrap,\n"
        ".page-sitemap .about-hero__wrap {\n"
        "  grid-template-columns: 1fr;\n"
        "}",
        1,
    )
    css = css.replace(
        ".page-home:not(.page-root-home) .about-hero__wrap,\n"
        ".page-inventions .about-hero__wrap,\n"
        ".page-about .about-hero__wrap,\n"
        ".page-sitemap .about-hero__wrap {\n"
        "  grid-template-columns: 1fr;\n"
        "}",
        ".page-home:not(.page-root-home) .about-hero__wrap,\n"
        ".page-about .about-hero__wrap,\n"
        ".page-sitemap .about-hero__wrap {\n"
        "  grid-template-columns: 1fr;\n"
        "}",
        1,
    )

    if ".page-home .about-hero" not in css:
        css = re.sub(
            r"\.page-inventions (\.about-(?:hero(?:__[a-z]+|::[a-z]+)?|panel(?:__[a-z]+)?))",
            r".page-inventions \1,\n.page-home \1",
            css,
        )

    css, n = _FOOTER_ABOUT_FONT_RE.subn(r"\g<1>0.92rem\2", css, count=1)
    if not n and "font-size: 0.92rem" not in css[css.find(".footer-about") : css.find(".footer-about") + 200]:
        # already bumped or different shape
        pass

    if ".footer-contact li:not(:has(.footer-contact__link))" not in css:
        css = css.rstrip() + (
            "\n.footer-contact li:not(:has(.footer-contact__link)) {\n"
            "  display: none;\n"
            "}\n"
        )

    if ".story-tts__note" not in css or "data-story-tts-note" not in css:
        css = css.rstrip() + (
            "\n.story-tts__note,\n"
            "[data-story-tts-note] {\n"
            "  display: none;\n"
            "}\n"
        )

    if ".tools-bar__field--filter .kt-multi-filter__trigger" not in css:
        css = css.rstrip() + (
            "\n:is(.page-home, .page-category, .page-inventions) .tools-bar__field--filter {\n"
            "  align-items: stretch;\n"
            "  min-width: 12rem;\n"
            "  max-width: 18rem;\n"
            "  flex: 0 1 14rem;\n"
            "}\n"
        )

    if ".story-nav .timeline-list > li.toc-group" not in css:
        css = css.rstrip() + (
            "\n.story-nav {\n"
            "  --toc-group-expanded-max: none;\n"
            "}\n"
            ".story-nav .timeline-list > li.toc-group {\n"
            "  display: block;\n"
            "  flex-direction: unset;\n"
            "  gap: unset;\n"
            "  padding: 0;\n"
            "  border-bottom: none;\n"
            "}\n"
            ".story-nav .toc-group.events-open .toc-group__body {\n"
            "  max-height: none;\n"
            "}\n"
            ".story-nav .toc-group__head a,\n"
            ".story-nav .toc-group__list a {\n"
            "  padding-left: 6px;\n"
            "}\n"
            ".story-nav .toc-group__head a::before,\n"
            ".story-nav .toc-group__list a::before {\n"
            "  content: none;\n"
            "  display: none;\n"
            "}\n"
            ".story-nav .toc-group.is-hidden,\n"
            ".story-nav .inventions-toc-entry.is-hidden {\n"
            "  display: none !important;\n"
            "}\n"
        )

    if ".story-nav .widget-actions {" not in css:
        css = css.rstrip() + (
            "\n.story-nav .widget-actions {\n"
            "  flex: 0 0 auto;\n"
            "  align-items: center;\n"
            "  background: #f4f8fc;\n"
            "  border-bottom: 1px solid rgba(0, 45, 82, 0.08);\n"
            "  display: flex;\n"
            "  flex-wrap: wrap;\n"
            "  gap: 8px;\n"
            "  justify-content: flex-end;\n"
            "  padding: 8px 16px;\n"
            "}\n"
        )

    if ".story-nav .sidebar-widget:not(.events-open) .widget-actions" not in css:
        css = css.rstrip() + (
            "\n@media (max-width: 1060px) {\n"
            "  .story-nav .sidebar-widget:not(.events-open) .widget-actions {\n"
            "    max-height: 0;\n"
            "    padding-top: 0;\n"
            "    padding-bottom: 0;\n"
            "    overflow: hidden;\n"
            "    border-bottom-width: 0;\n"
            "  }\n"
            "  .story-nav .sidebar-widget.events-open .widget-actions {\n"
            "    max-height: 88px;\n"
            "    padding: 8px 16px;\n"
            "  }\n"
            "}\n"
        )

    if '@import url("fonts.css")' not in css and "@import url('fonts.css')" not in css:
        css = '@import url("fonts.css");\n' + css

    return stamp_css_image_urls(css)


def ensure_site_js_go_to_bottom(js: str) -> str:
    if 'getElementById("go-to-bottom")' in js or "getElementById('go-to-bottom')" in js:
        return js
    marker = '  const backToTop = document.getElementById("back-to-top");'
    idx = js.find(marker)
    if idx < 0:
        raise ValueError("Could not find back-to-top handler in site.js")
    # Insert after the back-to-top if-block that follows marker
    # Find closing of that if block: look for "\n  }\n\n  const initGlobalSearch"
    end_marker = "\n  const initGlobalSearch"
    end = js.find(end_marker, idx)
    if end < 0:
        end_marker = "\n  const init"
        end = js.find("\n  const init", idx)
        if end < 0:
            raise ValueError("Could not find insertion point after back-to-top handler")
    return js[:end] + "\n" + _GO_BOTTOM_JS + js[end:]


SEARCH_INDEX_FAILED = {
    "az": "Axtarış indeksi yüklənmədi. Səhifəni yeniləyin.",
    "en": "Search index failed to load. Reload the page.",
    "ru": "Не удалось загрузить поисковый индекс. Обновите страницу.",
    "ky": "Издөө индекси жүктөлгөн жок. Баракты жаңыртыңыз.",
}

_OLD_GLOBAL_SEARCH_CORE = """    let index = null;
    let loading = null;
    let lastQuery = \"\";

    const closeSearch = () => {
      root.hidden = true;
      toggle.setAttribute(\"aria-expanded\", \"false\");
      document.body.classList.remove(\"global-search-open\");
    };

    const openSearch = () => {
      root.hidden = false;
      toggle.setAttribute(\"aria-expanded\", \"true\");
      document.body.classList.add(\"global-search-open\");
      window.setTimeout(() => input.focus(), 20);
      ensureIndex();
    };

    const ensureIndex = () => {
      if (index || loading) return loading;
      if (Array.isArray(window.__BIRINCI_SEARCH__)) {
        index = window.__BIRINCI_SEARCH__;
        if (status) status.textContent = `${index.length} hekayə`;
        if (lastQuery) render(lastQuery);
        return Promise.resolve(index);
      }
      const url = root.getAttribute(\"data-search-index\");
      if (!url) return null;
      if (status) status.textContent = \"İndeks yüklənir…\";
      loading = new Promise((resolve, reject) => {
        const script = document.createElement(\"script\");
        script.src = url;
        script.async = true;
        script.onload = () => {
          if (Array.isArray(window.__BIRINCI_SEARCH__)) resolve(window.__BIRINCI_SEARCH__);
          else reject(new Error(\"empty-index\"));
        };
        script.onerror = () => reject(new Error(\"script-error\"));
        document.head.appendChild(script);
      })
        .then((rows) => {
          index = rows || [];
          if (status) status.textContent = lastQuery ? status.textContent : `${index.length} hekayə`;
          if (lastQuery) render(lastQuery);
        })
        .catch(() => {
          index = [];
          if (status) {
            status.textContent =
              \"Axtarış indeksi yüklənmədi. Saytı http://localhost:8765/az/ ünvanından açın.\";
          }
        })
        .finally(() => {
          loading = null;
        });
      return loading;
    };

    const render = (query) => {
      lastQuery = query;
      const q = query.trim().toLocaleLowerCase(LOCALE_TAG);
      results.innerHTML = \"\";
      if (!q) {
        if (status) status.textContent = index ? `${index.length} hekayə` : \"\";
        return;
      }
      if (!index) {
        if (status) status.textContent = \"İndeks yüklənir…\";
        return;
      }
      const matches = index.filter((row) => row.hay.includes(q)).slice(0, 40);
      if (status) {
        status.textContent = matches.length
          ? `${matches.length} nəticə`
          : \"Uyğun hekayə tapılmadı.\";
      }
"""

_MID_GLOBAL_SEARCH_CORE = r"""    let index = null;
    let loading = null;
    let lastQuery = "";
    let loadedUrl = "";

    const searchLang = () =>
      (window.__BIRINCI_I18N__ && window.__BIRINCI_I18N__.lang) || LOCALE_TAG || "az";
    const currentSearchUrl = () => root.getAttribute("data-search-index") || "";
    const countStatus = (n) => `${n} ${tUi("stories_count_suffix", "hekayə")}`;
    const resetIndex = () => {
      index = null;
      loading = null;
      loadedUrl = "";
      window.__BIRINCI_SEARCH__ = undefined;
    };

    const closeSearch = () => {
      root.hidden = true;
      toggle.setAttribute("aria-expanded", "false");
      document.body.classList.remove("global-search-open");
    };

    const openSearch = () => {
      root.hidden = false;
      toggle.setAttribute("aria-expanded", "true");
      document.body.classList.add("global-search-open");
      window.setTimeout(() => input.focus(), 20);
      ensureIndex();
    };

    const ensureIndex = () => {
      const url = currentSearchUrl();
      if (loadedUrl && url && loadedUrl !== url) resetIndex();
      if (index && loadedUrl === url) {
        if (status && !lastQuery) status.textContent = countStatus(index.length);
        return Promise.resolve(index);
      }
      if (loading) return loading;
      if (!url) return null;
      if (status) status.textContent = tJs("index_loading", "İndeks yüklənir…");
      loadedUrl = url;
      loading = new Promise((resolve, reject) => {
        const script = document.createElement("script");
        script.src = url;
        script.async = true;
        script.onload = () => {
          if (Array.isArray(window.__BIRINCI_SEARCH__)) resolve(window.__BIRINCI_SEARCH__);
          else reject(new Error("empty-index"));
        };
        script.onerror = () => reject(new Error("script-error"));
        document.head.appendChild(script);
      })
        .then((rows) => {
          index = rows || [];
          if (status) status.textContent = lastQuery ? status.textContent : countStatus(index.length);
          if (lastQuery) render(lastQuery);
        })
        .catch(() => {
          index = [];
          loadedUrl = "";
          if (status) {
            status.textContent = tJs("index_failed", "Axtarış indeksi yüklənmədi.").replace(
              /\{lang\}/g,
              searchLang()
            );
          }
        })
        .finally(() => {
          loading = null;
        });
      return loading;
    };

    const render = (query) => {
      lastQuery = query;
      const q = query.trim().toLocaleLowerCase(searchLang());
      results.innerHTML = "";
      if (!q) {
        if (status) status.textContent = index ? countStatus(index.length) : "";
        return;
      }
      if (!index) {
        if (status) status.textContent = tJs("index_loading", "İndeks yüklənir…");
        return;
      }
      const matches = index.filter((row) => row.hay.includes(q)).slice(0, 40);
      if (status) {
        status.textContent = matches.length
          ? tJs("results_n", "{n} nəticə").replace(/\{n\}/g, String(matches.length))
          : tJs("no_match", "Uyğun hekayə tapılmadı.");
      }
"""

_NEW_GLOBAL_SEARCH_CORE = r"""    let index = null;
    let loading = null;
    let lastQuery = "";

    const searchLang = () =>
      (window.__BIRINCI_I18N__ && window.__BIRINCI_I18N__.lang) || LOCALE_TAG || "az";
    const countStatus = (rows) => {
      const list = Array.isArray(rows) ? rows : [];
      const byLang = {};
      LANG_ORDER.forEach((lang) => {
        byLang[lang] = 0;
      });
      list.forEach((row) => {
        const lang = normalizePageLang(row && row.lang);
        if (byLang[lang] != null) byLang[lang] += 1;
      });
      const parts = LANG_ORDER.map((lang) => {
        const short = (LANG_META[lang] && LANG_META[lang].short) || String(lang).toUpperCase();
        return `${short} (${byLang[lang]})`;
      });
      return `${list.length} ${tUi("stories_count_suffix", "hekayə")} - ${parts.join(", ")}`;
    };

    const parseSearchIndexSource = (source) => {
      const prev = window.__BIRINCI_SEARCH__;
      try {
        new Function(source)();
        return Array.isArray(window.__BIRINCI_SEARCH__) ? window.__BIRINCI_SEARCH__.slice() : [];
      } finally {
        window.__BIRINCI_SEARCH__ = prev;
      }
    };

    const loadLangSearchIndex = async (lang) => {
      const res = await fetch(langAssetUrl(lang, "search-index.js"), { credentials: "same-origin" });
      if (!res.ok) throw new Error("fetch-failed:" + lang);
      const rows = parseSearchIndexSource(await res.text());
      return rows.map((row) => Object.assign({}, row, { lang }));
    };

    const hrefForSearchResult = (row) => {
      const lang = normalizePageLang(row.lang || searchLang());
      const slug = encodeURIComponent(row.slug || "");
      const stem = encodeURIComponent(row.stem || "");
      const path = String(location.pathname || "").replace(/\\/g, "/");
      let base;
      if (/\/(categories|discoveries|about|prominent-figures)\//i.test(path)) {
        base = `../../${lang}/categories/${slug}.html`;
      } else if (document.body.classList.contains("page-root-home")) {
        base = `${lang}/categories/${slug}.html`;
      } else {
        base = `../${lang}/categories/${slug}.html`;
      }
      return `${base}#${stem}`;
    };

    const queryVariants = (query) => {
      const raw = query.trim();
      if (!raw) return [];
      const variants = new Set([raw.toLowerCase()]);
      LANG_ORDER.forEach((lang) => {
        try {
          variants.add(raw.toLocaleLowerCase(lang));
        } catch (_) {}
      });
      return [...variants].filter(Boolean);
    };

    const closeSearch = () => {
      root.hidden = true;
      toggle.setAttribute("aria-expanded", "false");
      document.body.classList.remove("global-search-open");
    };

    const openSearch = () => {
      root.hidden = false;
      toggle.setAttribute("aria-expanded", "true");
      document.body.classList.add("global-search-open");
      window.setTimeout(() => input.focus(), 20);
      ensureIndex();
    };

    const ensureIndex = () => {
      if (index) {
        if (status && !lastQuery) status.textContent = countStatus(index);
        return Promise.resolve(index);
      }
      if (loading) return loading;
      if (status) status.textContent = tJs("index_loading", "İndeks yüklənir…");
      loading = Promise.all(LANG_ORDER.map((lang) => loadLangSearchIndex(lang)))
        .then((chunks) => {
          index = chunks.flat();
          if (status) status.textContent = lastQuery ? status.textContent : countStatus(index);
          if (lastQuery) render(lastQuery);
          return index;
        })
        .catch(() => {
          index = [];
          if (status) {
            status.textContent = tJs("index_failed", "Axtarış indeksi yüklənmədi.").replace(
              /\{lang\}/g,
              searchLang()
            );
          }
          return index;
        })
        .finally(() => {
          loading = null;
        });
      return loading;
    };

    const render = (query) => {
      lastQuery = query;
      const variants = queryVariants(query);
      const highlightQ = variants[0] || "";
      results.innerHTML = "";
      if (!variants.length) {
        if (status) status.textContent = index ? countStatus(index) : "";
        return;
      }
      if (!index) {
        if (status) status.textContent = tJs("index_loading", "İndeks yüklənir…");
        return;
      }
      const current = normalizePageLang(searchLang());
      const matches = index
        .filter((row) => {
          const hay = row.hay || "";
          return variants.some((q) => hay.includes(q));
        })
        .sort((a, b) => {
          const aCur = a.lang === current ? 0 : 1;
          const bCur = b.lang === current ? 0 : 1;
          if (aCur !== bCur) return aCur - bCur;
          return LANG_ORDER.indexOf(a.lang) - LANG_ORDER.indexOf(b.lang);
        })
        .slice(0, 40);
      if (status) {
        status.textContent = matches.length
          ? tJs("results_n", "{n} nəticə").replace(/\{n\}/g, String(matches.length))
          : tJs("no_match", "Uyğun hekayə tapılmadı.");
      }
"""

_OLD_GLOBAL_SEARCH_RESULTS = r"""      const onRoot = document.body.classList.contains("page-root-home");
      const inCategories = window.location.pathname.includes("/categories/");
      const homeListBase = onRoot
        ? `${searchLang()}/index.html`
        : inCategories
          ? "../index.html"
          : "index.html";
      matches.forEach((row) => {
        const a = document.createElement("a");
        a.className = "global-search__item";
        a.href = `${homeListBase}?view=list#${encodeURIComponent(row.stem)}`;
        a.innerHTML =
          `<span class="global-search__item-title"></span>` +
          `<span class="global-search__item-meta"></span>`;
        a.querySelector(".global-search__item-title").textContent = row.title;
        a.querySelector(".global-search__item-meta").textContent = row.category;
        if (q) {
          applySearchHighlights(a.querySelector(".global-search__item-title"), q);
          applySearchHighlights(a.querySelector(".global-search__item-meta"), q);
        }
        a.addEventListener("click", closeSearch);
        results.appendChild(a);
      });
"""

_NEW_GLOBAL_SEARCH_RESULTS = r"""      matches.forEach((row) => {
        const a = document.createElement("a");
        a.className = "global-search__item";
        a.href = hrefForSearchResult(row);
        a.innerHTML =
          `<span class="global-search__item-title"></span>` +
          `<span class="global-search__item-meta"></span>`;
        a.querySelector(".global-search__item-title").textContent = row.title;
        const langMeta = LANG_META[row.lang] || LANG_META.en;
        a.querySelector(".global-search__item-meta").textContent = langMeta
          ? `${langMeta.short} · ${row.category}`
          : row.category;
        if (highlightQ) {
          applySearchHighlights(a.querySelector(".global-search__item-title"), highlightQ);
          applySearchHighlights(a.querySelector(".global-search__item-meta"), highlightQ);
        }
        a.addEventListener("click", closeSearch);
        results.appendChild(a);
      });
"""

_OLD_GLOBAL_SEARCH_KBD = """      toggle.title = \"Axtar (⌘K)\";
      toggle.setAttribute(\"aria-label\", \"Qlobal axtarış, Command+K\");
"""

_NEW_GLOBAL_SEARCH_KBD = """      toggle.title = tUi(\"global_search_title_attr\", \"Axtar (Ctrl+K)\").replace(\"Ctrl+K\", \"⌘K\");
      toggle.setAttribute(
        \"aria-label\",
        tUi(\"global_search_toggle\", \"Qlobal axtarış, Ctrl+K\").replace(\"Ctrl+K\", \"Command+K\")
      );
"""

_GLOBAL_SEARCH_OBSERVER = """
    if (typeof MutationObserver === \"function\") {
      new MutationObserver(() => {
        if (root.hidden || !index) return;
        render(input.value);
      }).observe(root, { attributes: true, attributeFilter: [\"data-search-index\"] });
    }

"""

_OLD_GLOBAL_SEARCH_OBSERVER = """
    if (typeof MutationObserver === \"function\") {
      new MutationObserver(() => {
        const url = currentSearchUrl();
        if (!url || url === loadedUrl) return;
        resetIndex();
        results.innerHTML = \"\";
        if (!root.hidden) ensureIndex();
      }).observe(root, { attributes: true, attributeFilter: [\"data-search-index\"] });
    }

"""


def update_locale_search_fail() -> None:
    for lang, text in SEARCH_INDEX_FAILED.items():
        path = TOOLS / "locales" / f"{lang}.json"
        if not path.is_file():
            continue
        raw = path.read_text(encoding="utf-8")
        new_raw, n = re.subn(
            r'("index_failed":\s*)"(?:\\.|[^"\\])*"',
            lambda m, value=text: m.group(1) + json.dumps(value, ensure_ascii=False),
            raw,
            count=1,
        )
        if n and new_raw != raw:
            path.write_text(new_raw, encoding="utf-8")


def _replace_i18n_index_failed(js: str, lang: str) -> str:
    text = SEARCH_INDEX_FAILED.get(lang)
    if not text:
        return js
    return re.sub(
        r'"index_failed":\s*"(?:\\.|[^"\\])*"',
        '"index_failed": ' + json.dumps(text, ensure_ascii=False),
        js,
        count=1,
    )


def ensure_site_js_search(js: str) -> str:
    if _OLD_GLOBAL_SEARCH_CORE in js:
        js = js.replace(_OLD_GLOBAL_SEARCH_CORE, _NEW_GLOBAL_SEARCH_CORE, 1)
    if _MID_GLOBAL_SEARCH_CORE in js:
        js = js.replace(_MID_GLOBAL_SEARCH_CORE, _NEW_GLOBAL_SEARCH_CORE, 1)
    if _OLD_GLOBAL_SEARCH_RESULTS in js:
        js = js.replace(_OLD_GLOBAL_SEARCH_RESULTS, _NEW_GLOBAL_SEARCH_RESULTS, 1)
    if _OLD_GLOBAL_SEARCH_OBSERVER in js:
        js = js.replace(_OLD_GLOBAL_SEARCH_OBSERVER, _GLOBAL_SEARCH_OBSERVER, 1)
    if _OLD_GLOBAL_SEARCH_KBD in js:
        js = js.replace(_OLD_GLOBAL_SEARCH_KBD, _NEW_GLOBAL_SEARCH_KBD, 1)
    needle = '    toggle.addEventListener("click", () => {'
    if (
        'attributeFilter: ["data-search-index"]' not in js
        and "attributeFilter: ['data-search-index']" not in js
        and needle in js
    ):
        js = js.replace(needle, _GLOBAL_SEARCH_OBSERVER + needle, 1)
    old_tui = (
        "  const tUi = (key, fallback) =>\n"
        "    (I18N.ui && I18N.ui[key]) || fallback || key;\n"
        "  const tJs = (key, fallback) =>\n"
        "    (I18N.js && I18N.js[key]) || fallback || key;"
    )
    new_tui = (
        "  const liveI18n = () => window.__BIRINCI_I18N__ || I18N;\n"
        "  const tUi = (key, fallback) => {\n"
        "    const ui = liveI18n().ui || {};\n"
        "    return ui[key] || fallback || key;\n"
        "  };\n"
        "  const tJs = (key, fallback) => {\n"
        "    const pack = liveI18n().js || {};\n"
        "    return pack[key] || fallback || key;\n"
        "  };"
    )
    if old_tui in js:
        js = js.replace(old_tui, new_tui, 1)
    old_home = (
        '      const inCategories = window.location.pathname.includes("/categories/");\n'
        '      const homeListBase = inCategories ? "../index.html" : "index.html";\n'
    )
    if old_home in js and "hrefForSearchResult" not in js:
        new_home = (
            '      const onRoot = document.body.classList.contains("page-root-home");\n'
            '      const inCategories = window.location.pathname.includes("/categories/");\n'
            '      const homeListBase = onRoot\n'
            '        ? `${searchLang()}/index.html`\n'
            '        : inCategories\n'
            '          ? "../index.html"\n'
            '          : "index.html";\n'
        )
        js = js.replace(old_home, new_home, 1)
    return js


def strip_ocaq_videos(html: str) -> str:
    html = _OCAQ_SLOT_RE.sub("", html)
    html = _OCAQ_I18N_RE.sub("", html)
    html = re.sub(
        r"^[ \t]*<link[^>]+ocaq-video\.css[^>]*>\s*\n?",
        "",
        html,
        flags=re.M,
    )
    html = re.sub(
        r"^[ \t]*<script[^>]+ocaq-video\.js[^>]*></script>\s*\n?",
        "",
        html,
        flags=re.M,
    )
    return html


_DISABLED_DISCOVERIES_NAV_RE = re.compile(
    r'<a(\s+class="primary-nav__link")\s+href="#"\s+aria-disabled="true"[^>]*>'
    r'(\s*<span class="menu-icon menu-icon--lightbulb")',
    re.I,
)
_KEY_FACTS_H4_RE = re.compile(
    r'(<div class="inventions-key-facts">\s*)<h4>(.*?)</h4>',
    re.I | re.S,
)
_TOOLBAR_MOBILE_JS_RE = re.compile(
    r"^[ \t]*<script[^>]+kt-catalog-toolbar-mobile\.js[^>]*></script>\s*\n?",
    re.M,
)
_ASSET_VERSION_RE = re.compile(r"(\?v=)(20\d{6,}[A-Za-z0-9]*)")
_DATA_ASSET_VERSION_RE = re.compile(r'data-asset-version="[^"]*"')
_PEARL_SRC_RE = re.compile(r'(src="[^"]*?pearl\.webp)(?:\?v=[^"]*)?(")', re.I)
_CSS_IMAGE_URL_RE = re.compile(
    r"url\((['\"]?)([^'\")]+?\.(?:png|jpe?g|webp))(?:\?[^'\")]+)?\1\)",
    re.I,
)
_DATA_AUDIO_RE = re.compile(r'\s+data-audio="[^"]*"')
_DATA_SEARCH_RE = re.compile(r'\s+data-search="[^"]*"')
_SEO_BLOCK_RE = re.compile(
    r"\n?[ \t]*<!-- birinci-seo:start -->[\s\S]*?<!-- birinci-seo:end -->\s*",
    re.I,
)
_TITLE_RE = re.compile(r"<title>(.*?)</title>", re.I | re.S)
_META_DESC_RE = re.compile(
    r'<meta\s+name="description"\s+content="([^"]*)"',
    re.I,
)
_LANG_PAGE_RE = re.compile(r'data-lang-page="([^"]+)"', re.I)
_CATEGORY_HREF_RE = re.compile(
    r'href="(?:\.\./)+(?:az|en|ru|ky)/categories/([^"]+\.html)"',
    re.I,
)
_I18N_ASSIGN_PREFIX = "window.__BIRINCI_I18N__ = "
_SITE_RUNTIME_SCRIPTS_RE = re.compile(
    r"(?:[ \t]*<script src=\"[^\"]*(?:i18n|tts-proxy|kt-sidebar-toc-groups|kt-catalog-multi-filter)\.js[^\"]*\"[^>]*></script>\s*)+"
    r"[ \t]*<script src=\"[^\"]*assets/site\.js\?v=[^\"]+\"[^>]*></script>\s*",
    re.I,
)
_SITE_JS_ONLY_RE = re.compile(
    r"[ \t]*<script src=\"[^\"]*assets/site\.js\?v=[^\"]+\"[^>]*></script>\s*",
    re.I,
)
_SITEMAP_NAV_RE = re.compile(
    r'<a class="primary-nav__link(?: is-active)?" href="[^"]*" data-nav-sitemap>[\s\S]*?</a>',
    re.I,
)
_ABOUT_DETAILS_RE = re.compile(
    r'(<details class="nav-dropdown nav-dropdown--about">[\s\S]*?</details>)',
    re.I,
)
_SITEMAP_NAV_ICON = (
    '<span class="menu-icon menu-icon--map" aria-hidden="true" '
    'style="--icon-from:#06b6d4;--icon-to:#0284c7;--icon-glow:#67e8f9">'
    '<svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" fill="none" '
    'stroke="#fff" stroke-width="2.15" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M14.106 5.553a2 2 0 0 0 1.788 0l3.659-1.83A1 1 0 0 1 21 4.619v12.764a1 1 0 0 1-.553.894l-4.553 2.277a2 2 0 0 1-1.788 0l-4.212-2.106a2 2 0 0 0-1.788 0l-3.659 1.83A1 1 0 0 1 3 19.381V6.618a1 1 0 0 1 .553-.894l4.553-2.277a2 2 0 0 1 1.788 0z"/>'
    '<path d="M15 5.764v15"/><path d="M9 3.236v15"/></svg></span>'
)


def _discoveries_nav_href(html: str) -> str:
    if "page-inventions" in html or 'data-lang-page="discoveries/' in html:
        return "discoveries-and-inventions.html"
    if re.search(r'href="\.\./(?:about|categories|discoveries)/', html):
        return "../discoveries/discoveries-and-inventions.html"
    return "discoveries/discoveries-and-inventions.html"


def ensure_discoveries_nav_link(html: str, lang: str) -> str:
    """Turn the disabled Discoveries stub into a real link when the page exists."""
    if not (ROOT / lang / "discoveries" / "discoveries-and-inventions.html").is_file():
        return html
    href = _discoveries_nav_href(html)

    def _repl(match: re.Match[str], target: str = href) -> str:
        return f'<a{match.group(1)} href="{target}">{match.group(2)}'

    return _DISABLED_DISCOVERIES_NAV_RE.sub(_repl, html, count=1)


def ensure_discoveries_heading_order(html: str) -> str:
    """Key-facts heading is H4 under an H2 entry title; use H3 instead."""
    return _KEY_FACTS_H4_RE.sub(r"\1<h3>\2</h3>", html)


def strip_unused_inventions_scripts(html: str) -> str:
    """Drop KT catalog-toolbar mobile JS — Birİnci uses .tools-bar--inventions."""
    return _TOOLBAR_MOBILE_JS_RE.sub("", html)


def stamp_css_image_urls(css: str) -> str:
    """Put the asset stamp on CSS image URLs so replaced files are not cached."""

    def _repl(match: re.Match[str]) -> str:
        quote = match.group(1)
        path = match.group(2)
        return f"url({quote}{path}?v={SITE_ASSET_VERSION}{quote})"

    return _CSS_IMAGE_URL_RE.sub(_repl, css)


def pin_asset_versions(html: str) -> str:
    def _repl(match: re.Match[str]) -> str:
        stamp = match.group(2)
        window = html[max(0, match.start() - 96) : match.start()]
        if window.endswith("story-routes.js"):
            return match.group(1) + story_routes_asset_version()
        # Shared story chrome. A new stamp so phones pick up illustration controls.
        if any(window.endswith(name) for name in ("site.js", "site.css", "story-routes.js", "story-navigation.js")):
            return match.group(1) + SITE_CHROME_ASSET_VERSION
        if window.endswith("kt-inventions.js"):
            return match.group(1) + KT_INVENTIONS_JS_VERSION
        if window.endswith("story-compare.js"):
            return match.group(1) + STORY_COMPARE_JS_VERSION
        if window.endswith("i18n.js"):
            if stamp in (SITE_ASSET_VERSION, I18N_JS_VERSION):
                return match.group(0)
            return match.group(1) + I18N_JS_VERSION
        if window.endswith("feedback-form.js"):
            return match.group(1) + FEEDBACK_FORM_JS_VERSION
        if window.endswith("story-compare.css"):
            if stamp in (STORY_COMPARE_CSS_VERSION, DISCOVERY_COMPARE_ASSET_VERSION):
                return match.group(0)
            return match.group(1) + STORY_COMPARE_CSS_VERSION
        if window.endswith("compare-window.js"):
            if stamp in (COMPARE_WINDOW_JS_VERSION, DISCOVERY_COMPARE_ASSET_VERSION):
                return match.group(0)
            return match.group(1) + COMPARE_WINDOW_JS_VERSION
        if window.endswith("discovery-compare.js"):
            return match.group(1) + DISCOVERY_COMPARE_ASSET_VERSION
        if window.endswith("user-manual.js") or window.endswith("user-manual.css"):
            return match.group(1) + USER_MANUAL_ASSET_VERSION
        if window.endswith("book.css") or window.endswith("book.js"):
            return match.group(1) + BOOK_ASSET_VERSION
        if window.endswith("root-home.js"):
            return match.group(1) + ROOT_HOME_JS_ASSET_VERSION
        # Story illustrations have their own cache version, independent of page chrome.
        lookback = html[max(0, match.start() - 220) : match.start()]
        lookback_l = lookback.lower()
        if lookback.rstrip().endswith((".webp", ".png")) and (
            "/illustrations/" in lookback_l or "story-previews/" in lookback_l
        ):
            if stamp in PRESERVED_STORY_IMAGE_STAMPS:
                return match.group(0)
            if "/illustrations/" in lookback_l:
                return match.group(1) + ILLUSTRATION_ASSET_VERSION
        # Kyrgyz illustration scripts use their own stamp. The background
        # stylesheets use 20260924bg so a cached copy cannot keep the old .png URL.
        if stamp in ("20260924kyill", "20260925azill"):
            return match.group(0)
        if stamp == STORY_VIDEO_ASSET_VERSION:
            return match.group(0)
        if window.endswith("inventions-bridge.css"):
            return match.group(1) + INVENTIONS_BRIDGE_ASSET_VERSION
        if window.endswith("fonts.css"):
            return match.group(1) + SITE_CHROME_ASSET_VERSION
        return match.group(1) + SITE_ASSET_VERSION

    # Every page using shared chrome gets the same generated story routes.
    html = re.sub(r'<script\b[^>]*src=["\'][^"\']*/(?:story-routes|story-navigation)\.js[^"\']*["\'][^>]*>\s*</script>\s*', '', html)
    html = re.sub(
        r'(<script\b[^>]*src=["\'])([^"\']*?assets/)site\.js([^>]*>\s*</script>)',
        lambda m: (f'<script src="{m[2]}story-routes.js?v={SITE_CHROME_ASSET_VERSION}" defer></script>\n'
                   f'<script src="{m[2]}story-navigation.js?v={SITE_CHROME_ASSET_VERSION}" defer></script>\n'
                   + m[0]), html)
    html = re.sub(
        r'(href=["\'][^"\']*assets/fonts\.css)(["\'])',
        rf'\1?v={SITE_CHROME_ASSET_VERSION}\2',
        html,
    )
    html = _ASSET_VERSION_RE.sub(_repl, html)
    html = _DATA_ASSET_VERSION_RE.sub(f'data-asset-version="{SITE_ASSET_VERSION}"', html)
    html = _PEARL_SRC_RE.sub(rf"\1?v={SITE_ASSET_VERSION}\2", html)
    return html


_HOME_VIEW_TOGGLE_RE = re.compile(
    r"\n\s*document\.body\.classList\.toggle\(\"inventions-view-cards\", view === \"cards\"\);\s*"
    r"\n\s*document\.body\.classList\.toggle\(\"inventions-view-list\", view === \"list\"\);\s*",
    re.I,
)


def dedupe_home_apply_view(html: str) -> str:
    """Strip duplicated inventions-view toggles from home inline applyView()."""
    if 'function applyView(view' not in html:
        return html
    while _HOME_VIEW_TOGGLE_RE.search(html):
        html = _HOME_VIEW_TOGGLE_RE.sub("\n", html)
    html = re.sub(
        r"(?m)^document\.body\.classList\.toggle\(\"inventions-view-cards\", view === \"cards\"\);\s*\n"
        r"\s*document\.body\.classList\.toggle\(\"inventions-view-list\", view === \"list\"\);\s*\n",
        "",
        html,
    )
    html = re.sub(
        r"function applyView\(view\)\s*\{",
        'function applyView(view, opts) {\n    opts = opts || {};',
        html,
        count=1,
    )
    if 'document.documentElement.setAttribute("data-home-view"' not in html:
        html = html.replace(
            "    window.__birinciHomeView = view;\n    try {\n"
            '      localStorage.setItem("birinci-home-view", view);',
            "    window.__birinciHomeView = view;\n    try {\n"
            '      document.documentElement.setAttribute("data-home-view", view);\n'
            "    } catch (_) {}\n    try {\n"
            '      localStorage.setItem("birinci-home-view", view);',
        )
    html = html.replace(
        '    if (view === "list" && prev !== "list") scrollHomeToolsIntoView();',
        "    if (opts.scroll !== false && view === \"list\" && prev && prev !== \"list\") {\n"
        "      scrollHomeToolsIntoView();\n"
        "    }",
    )
    return html


_STORY_TTS_GROUP_RE = re.compile(
    r"[ \t]*<div class=\"story__action-group(?:\s+story__action-group--audio)?\">\s*"
    r"(?:<span class=\"tools-bar__label\">[^<]*</span>\s*)?"
    r"<div class=\"tools-bar__views\"[^>]*>"
    r"(?:(?!</div>).)*data-story-tts(?:(?!</div>).)*</div>\s*"
    r"</div>\s*",
    re.I | re.S,
)
# Leftover shells: "Səs"/Audio text label with an empty views row (no buttons).
_EMPTY_AUDIO_LABEL_GROUP_RE = re.compile(
    r"[ \t]*<div class=\"story__action-group(?:\s+story__action-group--audio)?\">\s*"
    r"<span class=\"tools-bar__label\">[^<]*</span>\s*"
    r"<div class=\"tools-bar__views\"[^>]*>\s*</div>\s*"
    r"</div>\s*",
    re.I | re.S,
)
_STORY_ACTION_GROUP_BLOCK_RE = re.compile(
    r"<div class=\"story__action-group(?:\s+story__action-group--audio)?\">"
    r"[\s\S]*?</div>\s*</div>",
    re.I,
)
_PAGE_LISTEN_FIELD_RE = re.compile(
    r"[ \t]*<div class=\"tools-bar__field\"[^>]*>\s*"
    r"<span class=\"tools-bar__label\"[^>]*id=\"tools-listen-page-label\""
    r"[\s\S]*?</div>\s*</div>\s*",
    re.I,
)
_STORY_TTS_NOTE_RE = re.compile(
    r"[ \t]*<p class=\"story-tts__note\"[^>]*>[\s\S]*?</p>\s*",
    re.I,
)


def strip_tools_bar_listen_page(markup: str) -> str:
    """Remove Listen-to-page controls from Wisdom Stories toolbar markup."""
    patterns = (
        re.compile(
            r'[ \t]*<div class="tools-bar__field tools-bar__field--listen"[^>]*>[\s\S]*?</div>\s*',
            re.I,
        ),
        re.compile(
            r'[ \t]*<div class="tools-bar__field"[^>]*>\s*'
            r'<div class="tools-bar__field"[^>]*>[\s\S]*?id="tools-listen-page-label"[\s\S]*?</div>\s*</div>\s*',
            re.I,
        ),
        _PAGE_LISTEN_FIELD_RE,
    )
    for pattern in patterns:
        markup = pattern.sub("", markup)
    markup = markup.replace(
        '      if (el.classList.contains("tools-bar__field--listen")) { hideEl(el, false); return; }\n',
        "",
    )
    return markup


def strip_listen_chrome(html: str) -> str:
    """Remove Wisdom Stories Listen / page-listen controls from markup."""
    html = strip_tools_bar_listen_page(html)
    html = _STORY_TTS_GROUP_RE.sub("", html)
    html = _PAGE_LISTEN_FIELD_RE.sub("", html)
    html = _STORY_TTS_NOTE_RE.sub("", html)
    return html


def strip_data_audio(html: str, lang: str = "") -> str:
    # Keep data-audio only for languages with Listen enabled in languages.json.
    if _show_audio_controls_for(lang):
        return html
    return _DATA_AUDIO_RE.sub("", html)


_LISTEN_ICON = (
    '<svg class="tools-bar__glyph" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" '
    'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/>'
    '<path d="M15.54 8.46a5 5 0 0 1 0 7.07"/>'
    '<path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg>'
)
_STOP_ICON = (
    '<svg class="tools-bar__glyph" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" '
    'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/>'
    '<path d="M15.54 8.46a5 5 0 0 1 0 7.07"/>'
    '<path d="M19.07 4.93a10 10 0 0 1 0 14.14"/>'
    '<path d="M3 3l18 18"/></svg>'
)
_EYE_ICON = (
    '<svg class="tools-bar__glyph" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" '
    'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z"/>'
    '<circle cx="12" cy="12" r="3"/></svg>'
)
_EYE_OFF_ICON = (
    '<svg class="tools-bar__glyph" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" '
    'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M3 3l18 18"/>'
    '<path d="M10.6 10.6a3 3 0 0 0 4.2 4.2"/>'
    '<path d="M9.9 5.1A11 11 0 0 1 12 5c6.5 0 10 7 10 7a19 19 0 0 1-3.2 4.1"/>'
    '<path d="M6.1 6.1C3.6 7.8 2 12 2 12s3.5 7 10 7c1.6 0 3.1-.3 4.4-.9"/></svg>'
)
_TEXT_ICON = (
    '<svg class="tools-bar__glyph" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" '
    'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M7 3h7l5 5v13H7z"/>'
    '<path d="M14 3v5h5"/>'
    '<path d="M9 13h6"/>'
    '<path d="M9 17h6"/></svg>'
)
_TEXT_OFF_ICON = (
    '<svg class="tools-bar__glyph" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" '
    'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M7 3h7l5 5v13H7z"/>'
    '<path d="M14 3v5h5"/>'
    '<path d="M9 13h6"/>'
    '<path d="M9 17h6"/>'
    '<path d="M5 5l14 14"/></svg>'
)
_TOOLBAR_AFTER_VIEW_RE = re.compile(
    r'(<button[^>]*\bdata-home-view="list"[^>]*>[\s\S]*?</button>\s*</div>\s*</div>\s*)'
    r'(\n</div>)',
    re.I,
)
_TOOLBAR_AFTER_INVENTIONS_VIEW_RE = re.compile(
    r'(<button[^>]*\bdata-inventions-view="list"[^>]*>[\s\S]*?</button>\s*</div>\s*</div>\s*)'
    r'(\n</div>)',
    re.I,
)
_TOOLBAR_BEFORE_CHARTER_RE = re.compile(
    r'(<button[^>]*\bdata-inventions-view="list"[^>]*>[\s\S]*?</button>\s*</div>)'
    r'(\s*(?=<div class="charter-layout inventions-layout))',
    re.I,
)
_STORY_ACTIONS_OPEN = '<div class="story__actions">'
_CAT_STORY_CARD_RE = re.compile(
    r'(<a class="cat-card page-card"[^>]*\bdata-stem="([^"]+)"[^>]*>)(.*?)(</a>)',
    re.S,
)


def _inject_card_listen_buttons(markup: str, listen: str) -> str:
    """Put a Listen control on category story cards (the default cards view)."""
    disabled = "" if AUDIO_CONTROLS_ENABLED else ' disabled aria-disabled="true"'

    def repl(match: re.Match[str]) -> str:
        open_tag, stem, body, close = match.group(1), match.group(2), match.group(3), match.group(4)
        if "data-story-tts" in body:
            return match.group(0)
        btn = (
            f'<button type="button" class="story-tts cat-card__listen" '
            f'data-story-tts data-tts-mode="listen" data-story-stem="{html.escape(stem)}" '
            f'aria-pressed="false" title="{listen}" aria-label="{listen}"{disabled}>'
            f"{_LISTEN_ICON}</button>"
        )
        return f"{open_tag}{body}{btn}{close}"

    return _CAT_STORY_CARD_RE.sub(repl, markup)


def _story_toolbar_labels(lang: str) -> dict[str, str]:
    loc = _load_locale(lang)
    ui = loc.get("ui") if isinstance(loc.get("ui"), dict) else {}
    return {
        "images": str(ui.get("images") or "Images"),
        "texts": str(ui.get("texts") or "Texts"),
        "show_image": str(ui.get("show_image") or "Show image"),
        "hide_image": str(ui.get("hide_image") or "Hide image"),
        "show_text": str(ui.get("show_text") or "Show text"),
        "hide_text": str(ui.get("hide_text") or "Hide text"),
    }


def _story_toolbar_list_controls_html(labels: dict[str, str]) -> str:
    images = html.escape(labels["images"])
    texts = html.escape(labels["texts"])
    show_image = html.escape(labels["show_image"])
    hide_image = html.escape(labels["hide_image"])
    show_text = html.escape(labels["show_text"])
    hide_text = html.escape(labels["hide_text"])
    return (
        f'\n  <div class="tools-bar__field" data-home-list-only hidden data-inventions-list-only>\n'
        f'    <span class="tools-bar__label" id="tools-images-label">{images}</span>\n'
        f'    <div class="tools-bar__views tools-bar__images-toggle" role="group" '
        f'aria-labelledby="tools-images-label" data-tools-images>\n'
        f'      <button type="button" class="tools-bar__view-btn tools-bar__view-btn--icon" '
        f'data-images-mode="show" aria-pressed="true" title="{show_image}" aria-label="{show_image}">'
        f"{_EYE_ICON}</button>\n"
        f'      <button type="button" class="tools-bar__view-btn tools-bar__view-btn--icon" '
        f'data-images-mode="hide" aria-pressed="false" title="{hide_image}" aria-label="{hide_image}">'
        f"{_EYE_OFF_ICON}</button>\n"
        f"    </div>\n"
        f"  </div>\n"
        f'  <div class="tools-bar__field" data-home-list-only hidden data-inventions-list-only>\n'
        f'    <span class="tools-bar__label" id="tools-texts-label">{texts}</span>\n'
        f'    <div class="tools-bar__views tools-bar__texts-toggle" role="group" '
        f'aria-labelledby="tools-texts-label" data-tools-texts>\n'
        f'      <button type="button" class="tools-bar__view-btn tools-bar__view-btn--icon" '
        f'data-texts-mode="show" aria-pressed="true" title="{show_text}" aria-label="{show_text}">'
        f"{_TEXT_ICON}</button>\n"
        f'      <button type="button" class="tools-bar__view-btn tools-bar__view-btn--icon" '
        f'data-texts-mode="hide" aria-pressed="false" title="{hide_text}" aria-label="{hide_text}">'
        f"{_TEXT_OFF_ICON}</button>\n"
        f"    </div>\n"
        f"  </div>\n"
    )


def _inventions_toolbar_list_controls_html(labels: dict[str, str]) -> str:
    images = html.escape(labels["images"])
    texts = html.escape(labels["texts"])
    show_image = html.escape(labels["show_image"])
    hide_image = html.escape(labels["hide_image"])
    show_text = html.escape(labels["show_text"])
    hide_text = html.escape(labels["hide_text"])
    return (
        f'\n  <div class="tools-bar__field" data-inventions-list-only hidden>\n'
        f'    <span class="tools-bar__label" id="tools-images-label">{images}</span>\n'
        f'    <div class="tools-bar__views tools-bar__images-toggle" role="group" '
        f'aria-labelledby="tools-images-label" data-tools-images>\n'
        f'      <button type="button" class="tools-bar__view-btn tools-bar__view-btn--icon" '
        f'data-images-mode="show" aria-pressed="true" title="{show_image}" aria-label="{show_image}">'
        f"{_EYE_ICON}</button>\n"
        f'      <button type="button" class="tools-bar__view-btn tools-bar__view-btn--icon" '
        f'data-images-mode="hide" aria-pressed="false" title="{hide_image}" aria-label="{hide_image}">'
        f"{_EYE_OFF_ICON}</button>\n"
        f"    </div>\n"
        f"  </div>\n"
        f'  <div class="tools-bar__field" data-inventions-list-only hidden>\n'
        f'    <span class="tools-bar__label" id="tools-texts-label">{texts}</span>\n'
        f'    <div class="tools-bar__views tools-bar__texts-toggle" role="group" '
        f'aria-labelledby="tools-texts-label" data-tools-texts>\n'
        f'      <button type="button" class="tools-bar__view-btn tools-bar__view-btn--icon" '
        f'data-texts-mode="show" aria-pressed="true" title="{show_text}" aria-label="{show_text}">'
        f"{_TEXT_ICON}</button>\n"
        f'      <button type="button" class="tools-bar__view-btn tools-bar__view-btn--icon" '
        f'data-texts-mode="hide" aria-pressed="false" title="{hide_text}" aria-label="{hide_text}">'
        f"{_TEXT_OFF_ICON}</button>\n"
        f"    </div>\n"
        f"  </div>\n"
    )


_BOOK_ICON = (
    '<svg class="tools-bar__glyph" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" '
    'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M12 7v14"/>'
    '<path d="M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z"/>'
    "</svg>"
)


_BOOK_VIEW_LINK_RE = re.compile(
    r'\s*<a\b[^>]*\bdata-home-view="book"[^>]*>[\s\S]*?</a>',
    re.I,
)
_BOOK_OPEN_RE = re.compile(
    r'\s*<span class="tools-bar__book-sep"[^>]*>\s*</span>\s*'
    r'<a\b[^>]*\bdata-book-open\b[^>]*>[\s\S]*?</a>'
    r'(?:\s*<a\b[^>]*\bdata-toolbar-multilingual\b[^>]*>[\s\S]*?</a>)?',
    re.I,
)


def _story_toolbar_book_href(rel_path: str) -> str:
    path = (rel_path or "").replace("\\", "/")
    if "/categories/" in path:
        return "../stories/book.html"
    return "stories/book.html"


def _insert_before_story_toolbar_close(markup: str, block: str) -> str:
    match = re.search(
        r'<div\b[^>]*\bdata-tools="(?:home|category)"[^>]*>',
        markup,
        re.I,
    )
    if not match:
        return markup
    depth = 0
    pos = match.start()
    while pos < len(markup):
        next_open = markup.find("<div", pos)
        next_close = markup.find("</div>", pos)
        if next_close < 0:
            return markup
        if next_open != -1 and next_open < next_close:
            depth += 1
            pos = next_open + 4
            continue
        depth -= 1
        if depth == 0:
            return markup[:next_close] + block + markup[next_close:]
        pos = next_close + 6
    return markup


def _place_story_read_actions(markup: str, link: str, is_category: bool) -> str:
    """Place the book shortcut in each independently visible content panel."""
    row = f'\n      <div class="story-read-actions">{link}</div>'
    targets = (
        ('<div class="inventions-stack stories-stack category-main">',)
        if is_category else
        ('<div data-view="cards">', '<div class="inventions-stack stories-stack">')
    )
    for target in targets:
        if target not in markup:
            return markup
    for target in targets:
        markup = markup.replace(target, target + row, 1)
    return markup

def ensure_book_view_link(markup: str, lang: str, rel_path: str = "") -> str:
    """Restore the panel book shortcut and toolbar multilingual button."""
    path = (rel_path or "").replace("\\", "/")
    is_home = path.endswith("/index.html") or path == "index.html"
    is_category = "/categories/" in path and path.endswith(".html")
    if path and not is_home and not is_category:
        return markup
    if 'data-tools="home"' not in markup and 'data-tools="category"' not in markup:
        return markup
    loc = _load_locale(lang)
    ui = loc.get("ui") if isinstance(loc.get("ui"), dict) else {}
    label = html.escape(str(ui.get("view_book") or "Book"))
    href = _story_toolbar_book_href(path)
    ml_label = html.escape(str(ui.get("multilingual_view") or "Multilingual View"))
    compare_href = (
        "../stories/compare.html?from=" + lang
        if "/categories/" in path
        else "stories/compare.html?from=" + lang
    )
    asset_prefix = "../../assets/" if "/categories/" in path else "../assets/"
    globe_code = lang.upper() if lang in {"az", "en", "de", "ru", "ky"} else "EN"
    globe_webp = f"{asset_prefix}language-globe-turk-plus-{globe_code}.webp"
    globe_png = (
        globe_webp
        if lang == "de"
        else f"{asset_prefix}language-globe-turk-plus-{globe_code}.png"
    )
    link = (
        f'<a class="tools-bar__book" data-book-open href="{href}?reading=1" '
        f'aria-label="Oxu: {label}">{_BOOK_ICON}'
        '<span class="tools-bar__book-label">Oxu</span></a>'
    )
    block = (
        f'\n  <a class="tools-bar__multilingual" data-toolbar-multilingual '
        f'data-story-multilingual href="{compare_href}" '
        f'aria-label="{ml_label}" title="{ml_label}">'
        f'<picture class="story-multilingual-btn__picture">'
        f'<source type="image/webp" srcset="{globe_webp}" />'
        f'<img class="story-multilingual-btn__icon" src="{globe_png}" alt="" '
        f'width="28" height="28" decoding="async" draggable="false" '
        f'data-globe-lang="{lang}" />'
        f"</picture></a>\n"
    )
    cleaned = _BOOK_VIEW_LINK_RE.sub("", markup)
    cleaned = _BOOK_OPEN_RE.sub("", cleaned)
    cleaned = re.sub(r'\s*<div class="story-read-actions">\s*<a\b[^>]*\bdata-book-open\b[^>]*>[\s\S]*?</a>\s*</div>', "", cleaned)
    cleaned = re.sub(r'\s*<a\b[^>]*\bdata-toolbar-multilingual\b[^>]*>[\s\S]*?</a>', "", cleaned)
    with_panels = _place_story_read_actions(cleaned, link, is_category)
    if with_panels == cleaned:
        block = '\n  <span class="tools-bar__book-sep" aria-hidden="true"></span>\n  ' + link + block
    return _insert_before_story_toolbar_close(with_panels, block)


def ensure_story_toolbar_list_controls(markup: str, lang: str) -> str:
    """Restore Images / Text toolbar toggles when missing from static HTML."""
    if 'id="tools-images-label"' in markup:
        return markup
    if 'data-tools="home"' not in markup and 'data-tools="category"' not in markup:
        return markup
    block = _story_toolbar_list_controls_html(_story_toolbar_labels(lang))
    new, count = _TOOLBAR_AFTER_VIEW_RE.subn(r"\1" + block + r"\2", markup, count=1)
    return new if count else markup


def ensure_inventions_toolbar_list_controls(markup: str, lang: str) -> str:
    """Discoveries no longer restores Images / Texts toolbar toggles."""
    return markup


def _story_listen_labels(lang: str) -> dict[str, str]:
    loc = _load_locale(lang)
    ui = loc.get("ui") if isinstance(loc.get("ui"), dict) else {}
    return {
        "audio": str(ui.get("story_audio_label") or "Audio"),
        "listen": str(ui.get("listen") or "Mətni dinlə"),
        "stop": str(ui.get("stop") or "Dayandır"),
        "listen_page": str(ui.get("listen_page") or "Səhifəni dinlə"),
    }


_CAT_CARD_LISTEN_RE = re.compile(
    r"<button\b[^>]*\bcat-card__listen\b[^>]*>[\s\S]*?</button>",
    re.I,
)


def strip_story_listen_chrome(markup: str) -> str:
    """Remove per-story / category-card Listen controls (keep Discoveries alone)."""
    markup = _STORY_TTS_GROUP_RE.sub("", markup)
    markup = _CAT_CARD_LISTEN_RE.sub("", markup)
    return markup


def ensure_story_listen_markup(markup: str, lang: str) -> str:
    """Bake Listen buttons into static story HTML so they show without JS.

    Buttons are always visible (including KY). Interactivity is gated by
    AUDIO_CONTROLS_ENABLED in assets/site.js (disabled until voices are ready).
    Story audio groups show a text label above the Listen/Stop buttons.
    """
    labels = _story_listen_labels(lang)
    audio = html.escape(labels["audio"])
    listen = html.escape(labels["listen"])
    stop = html.escape(labels["stop"])
    disabled = "" if AUDIO_CONTROLS_ENABLED else ' disabled aria-disabled="true"'
    # Remove leftover empty audio shells that have a label but no buttons.
    markup = _EMPTY_AUDIO_LABEL_GROUP_RE.sub("", markup)

    def _normalize_audio_group(match: re.Match[str]) -> str:
        block = match.group(0)
        if "data-story-tts" not in block and "data-discovery-tts" not in block:
            return block
        block = re.sub(
            r'<div class="story__action-group(?:\s+story__action-group--audio)?"',
            '<div class="story__action-group story__action-group--audio"',
            block,
            count=1,
            flags=re.I,
        )
        if "data-story-tts" in block:
            if re.search(r'<span class="tools-bar__label">', block, flags=re.I):
                block = re.sub(
                    r'(<span class="tools-bar__label">)[^<]*(</span>)',
                    rf"\1{audio}\2",
                    block,
                    count=1,
                    flags=re.I,
                )
            else:
                block = re.sub(
                    r'(<div class="story__action-group story__action-group--audio">)\s*',
                    rf'\1\n            <span class="tools-bar__label">{audio}</span>\n            ',
                    block,
                    count=1,
                    flags=re.I,
                )
            block = re.sub(
                r'(<div class="tools-bar__views"[^>]*\saria-label=")[^"]*(")',
                rf"\1{audio}\2",
                block,
                count=1,
                flags=re.I,
            )
        else:
            block = re.sub(
                r"\s*<span class=\"tools-bar__label\">[^<]*</span>\s*",
                "\n            ",
                block,
                count=1,
                flags=re.I,
            )
        return block

    markup = _STORY_ACTION_GROUP_BLOCK_RE.sub(_normalize_audio_group, markup)
    group = (
        f'          <div class="story__action-group story__action-group--audio">\n'
        f'            <span class="tools-bar__label">{audio}</span>\n'
        f'            <div class="tools-bar__views" role="group" aria-label="{audio}">\n'
        f'              <button type="button" class="story-tts tools-bar__view-btn tools-bar__view-btn--icon" '
        f'data-story-tts data-tts-mode="listen" aria-pressed="false" title="{listen}" aria-label="{listen}"{disabled}>'
        f"{_LISTEN_ICON}</button>\n"
        f'              <button type="button" class="story-tts tools-bar__view-btn tools-bar__view-btn--icon" '
        f'data-story-tts data-tts-mode="stop" aria-pressed="true" title="{stop}" aria-label="{stop}"{disabled}>'
        f"{_STOP_ICON}</button>\n"
        f"            </div>\n"
        f"          </div>\n"
    )

    pieces = []
    cursor = 0
    while True:
        start = markup.find(_STORY_ACTIONS_OPEN, cursor)
        if start < 0:
            pieces.append(markup[cursor:])
            break
        insert_at = start + len(_STORY_ACTIONS_OPEN)
        next_text = markup.find('<div class="story__text', insert_at)
        end_at = next_text if next_text >= 0 else insert_at + 2500
        body = markup[insert_at:end_at]
        # Builder may already emit a TTS group with different attribute order;
        # keep a single group and only inject when none is present.
        tts_groups = list(_STORY_TTS_GROUP_RE.finditer(body))
        if len(tts_groups) > 1:
            for match in reversed(tts_groups[1:]):
                body = body[: match.start()] + body[match.end() :]
        pieces.append(markup[cursor:insert_at])
        # Notes use data-story-tts-note; only skip inject when a real Listen control exists.
        if not tts_groups and 'data-tts-mode="listen"' not in body:
            pieces.append("\n" + group)
        if body != markup[insert_at:end_at]:
            pieces.append(body)
            cursor = end_at
        else:
            cursor = insert_at
    markup = "".join(pieces)
    markup = _inject_card_listen_buttons(markup, listen)
    markup = _sync_story_tts_disabled_attrs(markup)
    return markup


_TTS_BUTTON_RE = re.compile(
    r"<button\b([^>]*\b(?:data-story-tts|data-discovery-tts|data-article-tts|data-lightbox-tts)\b[^>]*)>",
    re.I,
)


def _sync_story_tts_disabled_attrs(markup: str) -> str:
    """Keep baked Listen/Stop buttons aligned with AUDIO_CONTROLS_ENABLED."""

    def repl(match: re.Match[str]) -> str:
        attrs = match.group(1)
        attrs = re.sub(r"\s+disabled(?:\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+))?", "", attrs, flags=re.I)
        attrs = re.sub(r"\s+aria-disabled\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+)", "", attrs, flags=re.I)
        if not AUDIO_CONTROLS_ENABLED:
            attrs = attrs.rstrip() + ' disabled aria-disabled="true"'
        return f"<button{attrs}>"

    return _TTS_BUTTON_RE.sub(repl, markup)


def slim_discoveries_search(html: str) -> str:
    return _DATA_SEARCH_RE.sub("", html)


def strip_google_fonts(html: str) -> str:
    html = re.sub(
        r"[ \t]*<link[^>]+fonts\.googleapis\.com[^>]*>\n",
        "",
        html,
        flags=re.I,
    )
    html = re.sub(
        r"[ \t]*<link[^>]+fonts\.gstatic\.com[^>]*>\n",
        "",
        html,
        flags=re.I,
    )
    html = re.sub(
        r'<link rel=\\"stylesheet\\" href=\\"([^\\"]+)\\"',
        r'<link rel="stylesheet" href="\1"',
        html,
    )
    return html


def strip_stories_json_refs(html: str) -> str:
    html = re.sub(r'\s+data-stories-url="[^"]*"', "", html)
    html = re.sub(
        r"[ \t]*var jsonUrl = panel\.getAttribute\(\"data-stories-url\"\)[^;]+;\s*",
        "",
        html,
    )
    html = html.replace(
        """    loadViaScript()
      .catch(function () {
        return fetch(jsonUrl).then(function (res) {
          if (!res.ok) throw new Error("fetch-failed");
          return res.json();
        });
      })
      .then(function (catalog) {""",
        """    loadViaScript()
      .then(function (catalog) {""",
        1,
    )
    return html


def fix_ky_illustration_prefix(html: str, lang: str) -> str:
    if lang != "ky":
        return html
    return html.replace("Иллюстрация:", "Сүрөт:")


_INVENTION_CAPTION_RE = re.compile(
    r"\s*<figcaption\b[^>]*\binventions-entry-icon-caption\b[^>]*>.*?</figcaption>",
    re.I | re.S,
)


def strip_invention_icon_captions(html: str) -> str:
    return _INVENTION_CAPTION_RE.sub("", html)


_INVENTION_ARTICLE_RE = re.compile(
    r'<article\b[^>]*\binventions-entry\b[^>]*>.*?</article>',
    re.I | re.S,
)
_INVENTION_META_RE = re.compile(
    r'\s*<p\b[^>]*\binventions-entry-meta\b[^>]*>.*?</p>',
    re.I | re.S,
)
_INVENTION_FACTS_RE = re.compile(r'<div\b[^>]*\binventions-key-facts\b', re.I)


def relocate_invention_period_lines(html: str) -> str:
    def move_meta(match: re.Match[str]) -> str:
        article = match.group(0)
        meta_m = _INVENTION_META_RE.search(article)
        facts_m = _INVENTION_FACTS_RE.search(article)
        if not meta_m or not facts_m:
            return article
        if meta_m.start() < facts_m.start():
            return article
        meta = meta_m.group(0).strip()
        without = article[: meta_m.start()] + article[meta_m.end() :]
        facts_m = _INVENTION_FACTS_RE.search(without)
        if not facts_m:
            return article
        return without[: facts_m.start()] + meta + without[facts_m.start() :]

    return _INVENTION_ARTICLE_RE.sub(move_meta, html)


def _public_url(rel_path: str) -> str:
    rel = rel_path.replace("\\", "/").lstrip("/")
    if rel in ("", "index.html"):
        return f"{SITE_PUBLIC_ORIGIN}/"
    return f"{SITE_PUBLIC_ORIGIN}/{rel}"


def _hreflang_pairs(rel_path: str) -> list[tuple[str, str]]:
    rel = rel_path.replace("\\", "/").lstrip("/")
    pairs: list[tuple[str, str]] = []
    if rel in ("", "index.html"):
        pairs.append(("x-default", f"{SITE_PUBLIC_ORIGIN}/"))
        for lang in LIVE_LANGS:
            if not _locale_target_available(lang, "index.html"):
                continue
            pairs.append((lang, f"{SITE_PUBLIC_ORIGIN}/{lang}/index.html"))
        return pairs
    parts = rel.split("/", 1)
    if parts[0] in LIVE_LANGS and len(parts) == 2:
        rest = parts[1]
        if parts[0] == "de" and rest.startswith(("stories/", "authors/")):
            # Standalone German pages need not share a slug with older locales.
            # Their builders can supply precise cross-language equivalents.
            return [
                (lang, f"{SITE_PUBLIC_ORIGIN}/{lang}/{rest}")
                for lang in LIVE_LANGS
                if _locale_target_available(lang, rest) and (ROOT / lang / rest).is_file()
            ]
        pairs.append(("x-default", f"{SITE_PUBLIC_ORIGIN}/en/{rest}"))
        for lang in LIVE_LANGS:
            if not _locale_target_available(lang, rest):
                continue
            pairs.append((lang, f"{SITE_PUBLIC_ORIGIN}/{lang}/{rest}"))
    return pairs


_CATEGORY_SLUG_RE = re.compile(
    rf'/(?:{"|".join(re.escape(code) for code in LIVE_LANGS)})/categories/([^/"\s?]+\.html)',
    re.I,
)


def infer_html_rel_path(html: str, lang: str, *, inventions: bool = False) -> str:
    if "page-root-home" in html:
        return "index.html"
    page = _LANG_PAGE_RE.search(html)
    if page:
        return f"{lang}/{page.group(1).lstrip('/')}"
    if inventions or "page-inventions" in html:
        return f"{lang}/discoveries/discoveries-and-inventions.html"
    if "page-sitemap" in html or 'data-lang-page="sitemap.html"' in html:
        return f"{lang}/sitemap.html"
    if "page-about" in html:
        return f"{lang}/about/mission-vision-values.html"
    # Category pages must win over page-home heuristics and generic fallbacks.
    if 'class="page-category"' in html or "page-category" in html:
        cat = _CATEGORY_HREF_RE.search(html)
        if cat:
            return f"{lang}/categories/{cat.group(1)}"
        canon = _CATEGORY_SLUG_RE.search(html)
        if canon:
            return f"{lang}/categories/{canon.group(1)}"
        # Nested under {lang}/categories/ — keep asset depth correct even
        # when the slug is unknown (build overlays should pass rel_path).
        return f"{lang}/categories/index.html"
    if "page-home" in html and "page-legal" not in html and "page-sitemap" not in html:
        return f"{lang}/index.html"
    cat = _CATEGORY_HREF_RE.search(html)
    if cat:
        return f"{lang}/categories/{cat.group(1)}"
    return f"{lang}/index.html"


def _html_asset_depth(markup: str, rel_path: str = "") -> int:
    """Return ../ count from this HTML file up to the repo root."""
    if "page-root-home" in markup or rel_path in ("", "index.html"):
        return 0
    if rel_path:
        parts = Path(str(rel_path).replace("\\", "/")).parts
        return max(0, len(parts) - 1)
    # Infer nested depth from body classes when rel_path is missing/wrong.
    if (
        'class="page-category"' in markup
        or "page-category" in markup
        or 'class="page-about"' in markup
        or "page-inventions" in markup
        or "page-sitemap" in markup
    ):
        return 2
    return 1


def ensure_seo_head(markup: str, lang: str, rel_path: str = "") -> str:
    rel_path = rel_path or infer_html_rel_path(markup, lang)
    title_m = _TITLE_RE.search(markup)
    title = html.unescape(title_m.group(1)).strip() if title_m else "Birİnci"
    desc_m = _META_DESC_RE.search(markup)
    desc = html.unescape(desc_m.group(1)).strip() if desc_m else ""
    canonical = _public_url(rel_path)
    og_locale = OG_LOCALE.get(lang, lang)
    lines = [
        "  <!-- birinci-seo:start -->",
        f'  <link rel="canonical" href="{html.escape(canonical, quote=True)}" />',
    ]
    for hreflang, url in _hreflang_pairs(rel_path):
        lines.append(
            f'  <link rel="alternate" hreflang="{hreflang}" href="{html.escape(url, quote=True)}" />'
        )
    lines.extend(
        [
            '  <meta property="og:type" content="website" />',
            '  <meta property="og:site_name" content="Birİnci" />',
            f'  <meta property="og:title" content="{html.escape(title, quote=True)}" />',
            f'  <meta property="og:description" content="{html.escape(desc, quote=True)}" />',
            f'  <meta property="og:url" content="{html.escape(canonical, quote=True)}" />',
            f'  <meta property="og:image" content="{html.escape(OG_IMAGE_URL, quote=True)}" />',
            f'  <meta property="og:locale" content="{og_locale}" />',
            '  <meta name="twitter:card" content="summary_large_image" />',
            f'  <meta name="twitter:title" content="{html.escape(title, quote=True)}" />',
            f'  <meta name="twitter:description" content="{html.escape(desc, quote=True)}" />',
            f'  <meta name="twitter:image" content="{html.escape(OG_IMAGE_URL, quote=True)}" />',
            "  <!-- birinci-seo:end -->",
        ]
    )
    block = "\n".join(lines) + "\n"
    markup = _SEO_BLOCK_RE.sub("\n", markup)
    # Also drop orphaned canonical/alternate tags left outside the SEO markers.
    markup = re.sub(
        r'[ \t]*<link\b[^>]*\brel=["\'](?:canonical|alternate)["\'][^>]*>\s*',
        "",
        markup,
        flags=re.I,
    )
    if re.search(r"</head>", markup, re.I):
        markup = re.sub(r"[ \t]*</head>", block + "</head>", markup, count=1, flags=re.I)
    return markup


def ensure_page_jump_html(html: str, lang: str) -> str:
    nav = PAGE_JUMP_NAV.get(lang, PAGE_JUMP_NAV["en"])
    go = GO_TO_BOTTOM.get(lang, GO_TO_BOTTOM["en"])
    top = BACK_TO_TOP.get(lang, BACK_TO_TOP["en"])
    if lang == "de":
        nav = _german_ui_copy("page_jump_nav", nav)
        go = _german_ui_copy("go_to_bottom", go)
        top = _german_ui_copy("back_to_top", top)
    block = (
        f'  <nav class="page-jump" aria-label="{nav}">\n'
        f'    <a class="go-to-bottom" href="#site-footer" id="go-to-bottom" '
        f'title="{go}" aria-label="{go}"></a>\n'
        f'    <a class="back-to-top" href="#top" id="back-to-top" '
        f'title="{top}" aria-label="{top}"></a>\n'
        f"  </nav>\n"
    )
    if 'class="page-jump"' in html:
        html = _PAGE_JUMP_EXISTING_RE.sub(block, html, count=1)
    elif _BARE_BACK_TO_TOP_RE.search(html):
        html = _BARE_BACK_TO_TOP_RE.sub(block, html, count=1)
    else:
        # insert before footer
        html = re.sub(
            r"(<footer class=\"footer-pro\")",
            block + r"\1",
            html,
            count=1,
        )

    if 'id="site-footer"' not in html:
        html = _FOOTER_OPEN_RE.sub('<footer class="footer-pro" id="site-footer"', html, count=1)
    return html


def ensure_footer_about_html(html: str, lang: str) -> str:
    short = FOOTER_ABOUT_SHORT.get(lang)
    if lang == "de":
        short = _german_ui_copy("footer_about", "")
    if not short:
        return html
    if not _FOOTER_ABOUT_RE.search(html):
        return html
    return _FOOTER_ABOUT_RE.sub(rf"\1{short}\3", html, count=1)


def _footer_creator_credit_text(lang: str) -> str:
    text = FOOTER_CREATOR_CREDIT.get(lang) or ""
    if not text:
        try:
            ui = (_load_locale(lang).get("ui") or {})
            text = str(ui.get("footer_creator_credit") or "")
        except (OSError, json.JSONDecodeError, TypeError):
            text = ""
    if lang == "de" and not text:
        text = _german_ui_copy("footer_creator_credit", "")
    return text.strip()


def ensure_footer_creator_credit(markup: str, lang: str = "az") -> str:
    """Insert creator credit as the last element of the middle footer column."""
    if "footer-col--brand" not in markup:
        return markup
    text = _footer_creator_credit_text(lang)
    if not text:
        return markup
    markup = _FOOTER_CREATOR_RE.sub("", markup)
    block = (
        f'\n          <p class="footer-creator" lang="{html.escape(lang, quote=True)}">'
        f"{html.escape(text)}</p>"
    )

    def repl(match: re.Match[str]) -> str:
        inner = match.group(2).rstrip()
        return f"{match.group(1)}{inner}{block}\n        {match.group(3)}"

    updated, n = _FOOTER_BRAND_COL_RE.subn(repl, markup, count=1)
    return updated if n else markup


def _footer_qr_asset_href(rel_path: str) -> str:
    """Relative href from an HTML file to assets/qr/birinci-cloud-qr.png."""
    depth = Path(rel_path.replace("\\", "/")).as_posix().count("/")
    prefix = "../" * depth if depth else ""
    return f"{prefix}assets/qr/birinci-cloud-qr.png?v={SITE_ASSET_VERSION}"


def ensure_footer_qr_html(markup: str, lang: str, *, rel_path: str = "") -> str:
    if not _FOOTER_ABOUT_COL_RE.search(markup):
        return markup
    alt = html.escape(FOOTER_QR_ALT.get(lang) or FOOTER_QR_ALT["en"])
    src = _footer_qr_asset_href(rel_path or "index.html")
    block = (
        f'<a class="footer-qr" href="{SITE_PUBLIC_ORIGIN}" '
        f'rel="noopener noreferrer" title="birinci.cloud">'
        f'<img class="footer-qr__img" src="{src}" alt="{alt}" '
        f'width="88" height="88" decoding="async" /></a>\n          '
    )
    return _FOOTER_ABOUT_COL_RE.sub(rf"\1\n          {block}\2", markup, count=1)


_FOOTER_CONTACT_URL_RE = re.compile(
    r'\s*<a class="footer-contact__url" href="https://birinci\.cloud"[^>]*>birinci\.cloud</a>',
    re.I,
)
_FOOTER_WEBSITE_LABEL_RE = re.compile(
    r"(<a class=\"footer-contact__link\" href=\"https://birinci\.cloud\"[^>]*>"
    r"[\s\S]*?menu-icon--website[\s\S]*?</span>)\s*"
    r'<span class="footer-contact__label">[^<]*</span>',
    re.I,
)
_FOOTER_WEBSITE_LI_RE = re.compile(
    r'(<li>\s*<a class="footer-contact__link" href="https://birinci\.cloud"[^>]*>'
    r"[\s\S]*?</a>\s*</li>)",
    re.I,
)
_FOOTER_EMAIL_LI = (
    "            <li>\n"
    '              <a class="footer-contact__link" href="mailto:info@birinci.cloud">\n'
    '                <span class="menu-icon menu-icon--mail" aria-hidden="true" '
    'style="--icon-from:#a855f7;--icon-to:#7c3aed;--icon-glow:#d8b4fe">'
    '<svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" '
    'fill="none" stroke="#fff" stroke-width="2.15" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<rect width="20" height="16" x="2" y="4" rx="2"/>'
    '<path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>'
    "</svg></span>\n"
    '                <span class="footer-contact__value">info@birinci.cloud</span>\n'
    "              </a>\n"
    "            </li>"
)
_FOOTER_CONTACT_TITLE_FALLBACKS = {
    "az": {"website": "Veb sayt", "email": "E-poçt"},
    "en": {"website": "Website", "email": "Email"},
    "ru": {"website": "Сайт", "email": "Эл. почта"},
    "ky": {"website": "Веб-сайт", "email": "Электрондук почта"},
}
_FOOTER_STUB_LABEL_FALLBACKS = {
    "az": {"phone": "Telefon", "address": "Ünvan"},
    "en": {"phone": "Telephone", "address": "Address"},
    "ru": {"phone": "Телефон", "address": "Адрес"},
    "ky": {"phone": "Телефон", "address": "Дарек"},
}
_FOOTER_CONTACT_LINK_RE = re.compile(
    r'(<a class="footer-contact__link" href="([^"]*)"[^>]*>)([\s\S]*?)(</a>)',
    re.I,
)
_FOOTER_LOGO_BLOCK_RE = re.compile(
    r'<(?:a|div)\s+class="footer-logo"(?:\s+href="[^"]*")?\s*>([\s\S]*?)</(?:a|div)>',
    re.I,
)
_FOOTER_PHONE_ICON = """<span class="menu-icon menu-icon--phone" aria-hidden="true" style="--icon-from:#22c55e;--icon-to:#15803d;--icon-glow:#86efac"><svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="#fff" stroke-width="2.15" stroke-linecap="round" stroke-linejoin="round"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/></svg></span>"""
_FOOTER_ADDRESS_ICON = """<span class="menu-icon menu-icon--map-pin" aria-hidden="true" style="--icon-from:#f43f5e;--icon-to:#be123c;--icon-glow:#fda4af"><svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="#fff" stroke-width="2.15" stroke-linecap="round" stroke-linejoin="round"><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg></span>"""


def _footer_contact_titles(lang: str) -> tuple[str, str]:
    fallback = _FOOTER_CONTACT_TITLE_FALLBACKS.get(lang) or _FOOTER_CONTACT_TITLE_FALLBACKS["en"]
    try:
        ui = (_load_locale(lang).get("ui") or {})
    except (OSError, json.JSONDecodeError, TypeError):
        ui = {}
    return (
        str(ui.get("footer_website") or fallback["website"]),
        str(ui.get("footer_email") or fallback["email"]),
    )


def _footer_stub_labels(lang: str) -> tuple[str, str]:
    fallback = _FOOTER_STUB_LABEL_FALLBACKS.get(lang) or _FOOTER_STUB_LABEL_FALLBACKS["en"]
    try:
        ui = (_load_locale(lang).get("ui") or {})
    except (OSError, json.JSONDecodeError, TypeError):
        ui = {}
    return (
        str(ui.get("footer_phone") or fallback["phone"]),
        str(ui.get("footer_address") or fallback["address"]),
    )


def locale_home_href(html: str) -> str:
    """Locale home from a page under {lang}/… (not site-root chooser)."""
    if "../../assets/" in html:
        return "../index.html"
    return "index.html"


def ensure_footer_logo_link(markup: str) -> str:
    """Footer brand mark is always a home link (same as AZ/EN)."""
    if "footer-logo" not in markup:
        return markup
    href = locale_home_href(markup)
    if "page-root-home" in markup:
        href = "index.html"

    def repl(match: re.Match[str]) -> str:
        return f'<a class="footer-logo" href="{href}">{match.group(1)}</a>'

    return _FOOTER_LOGO_BLOCK_RE.sub(repl, markup, count=1)


def _footer_phone_address_stubs(lang: str) -> str:
    phone, address = _footer_stub_labels(lang)
    return (
        "            <li>\n"
        f"              {_FOOTER_PHONE_ICON}\n"
        f'              <span class="footer-contact__label">{html.escape(phone)}</span>\n'
        "            </li>\n"
        "            <li>\n"
        f"              {_FOOTER_ADDRESS_ICON}\n"
        f'              <span class="footer-contact__label">{html.escape(address)}</span>\n'
        "            </li>\n"
    )


def _set_or_replace_title(tag: str, title: str) -> str:
    escaped = html.escape(title, quote=True)
    if re.search(r"\btitle=", tag, re.I):
        return re.sub(r'\btitle="[^"]*"', f'title="{escaped}"', tag, count=1, flags=re.I)
    if tag.endswith("/>"):
        return tag[:-2] + f' title="{escaped}"/>'
    if tag.endswith(">"):
        return tag[:-1] + f' title="{escaped}">'
    return tag


def _apply_footer_contact_titles(markup: str, website: str, email: str) -> str:
    def repl(match: re.Match[str]) -> str:
        href = match.group(2) or ""
        if href.lower().startswith("mailto:"):
            title = email
        elif "birinci.cloud" in href.lower():
            title = website
        else:
            return match.group(0)
        open_tag = _set_or_replace_title(match.group(1), title)
        inner = match.group(3)
        inner = re.sub(
            r'<span class="menu-icon[^"]*"[^>]*>',
            lambda sm: _set_or_replace_title(sm.group(0), title),
            inner,
            count=1,
            flags=re.I,
        )
        inner = re.sub(
            r'<span class="footer-contact__value"[^>]*>',
            lambda sm: _set_or_replace_title(sm.group(0), title),
            inner,
            count=1,
            flags=re.I,
        )
        return open_tag + inner + match.group(4)

    return _FOOTER_CONTACT_LINK_RE.sub(repl, markup)


_FOOTER_BOTTOM_RE = re.compile(
    r'(<div class="footer-bottom">)[\s\S]*?(</div>\s*)(?=</footer>)',
    re.I,
)


def _legal_href_prefix(rel_path: str, lang: str) -> str:
    posix = Path(str(rel_path or "").replace("\\", "/")).as_posix()
    parts = [p for p in posix.split("/") if p]
    if not parts or parts[0] not in LIVE_LANGS:
        return f"{lang}/"
    rest = parts[1:]
    if len(rest) <= 1:
        return ""
    return "../" * (len(rest) - 1)


def _footer_legal_labels(lang: str) -> dict[str, str]:
    fallback = dict(FOOTER_LEGAL_LABEL_FALLBACKS.get(lang) or FOOTER_LEGAL_LABEL_FALLBACKS["en"])
    try:
        ui = _load_locale(lang).get("ui") or {}
    except (OSError, json.JSONDecodeError, TypeError):
        ui = {}
    for key in fallback:
        if ui.get(key):
            fallback[key] = str(ui[key])
    return fallback


def ensure_footer_legal_nav(markup: str, lang: str = "az", rel_path: str = "") -> str:
    if "footer-bottom" not in markup:
        return markup
    labels = _footer_legal_labels(lang)
    prefix = _legal_href_prefix(rel_path, lang)
    current_name = Path(str(rel_path).replace("\\", "/")).name if rel_path else ""
    items = []
    for filename, key in FOOTER_LEGAL_ITEMS:
        href = prefix + filename
        label = html.escape(labels.get(key) or filename)
        current = ' aria-current="page"' if current_name == filename else ""
        items.append(f'<li><a href="{html.escape(href, quote=True)}"{current}>{label}</a></li>')
    nav_label = html.escape(labels.get("footer_legal_nav") or "Legal")
    inner = (
        f'\n      <nav class="footer-legal" aria-label="{nav_label}">\n'
        f"        <ul>\n          {' '.join(items)}\n        </ul>\n"
        "      </nav>\n"
        '      <div class="footer-copy">© Birİnci - All rights reserved</div>\n    '
    )
    return _FOOTER_BOTTOM_RE.sub(rf"\1{inner}\2", markup, count=1)


def ensure_footer_contact_html(markup: str, lang: str = "az") -> str:
    if "footer-col--contact" not in markup:
        return markup
    markup = _FOOTER_CONTACT_URL_RE.sub("", markup)
    if _FOOTER_WEBSITE_LABEL_RE.search(markup):
        markup = _FOOTER_WEBSITE_LABEL_RE.sub(
            r'\1\n                <span class="footer-contact__value">birinci.cloud</span>',
            markup,
        )
    if "mailto:info@birinci.cloud" not in markup:
        match = _FOOTER_WEBSITE_LI_RE.search(markup)
        if match:
            markup = (
                markup[: match.end()]
                + "\n"
                + _FOOTER_EMAIL_LI
                + markup[match.end() :]
            )
    if "menu-icon--phone" not in markup:
        match = _FOOTER_WEBSITE_LI_RE.search(markup)
        if match:
            markup = (
                markup[: match.start()]
                + _footer_phone_address_stubs(lang)
                + markup[match.start() :]
            )
    elif "menu-icon--map-pin" not in markup:
        # Phone present but address stub missing — insert address after phone li.
        phone_li = re.search(
            r'(<li>\s*<span class="menu-icon menu-icon--phone"[\s\S]*?</li>)',
            markup,
            re.I,
        )
        if phone_li:
            _phone, address = _footer_stub_labels(lang)
            address_li = (
                "\n            <li>\n"
                f"              {_FOOTER_ADDRESS_ICON}\n"
                f'              <span class="footer-contact__label">{html.escape(address)}</span>\n'
                "            </li>"
            )
            markup = (
                markup[: phone_li.end()] + address_li + markup[phone_li.end() :]
            )
    else:
        # Keep stub labels in sync with locale strings.
        phone, address = _footer_stub_labels(lang)
        markup = re.sub(
            r'(menu-icon--phone[\s\S]*?<span class="footer-contact__label">)[^<]*(</span>)',
            rf"\g<1>{html.escape(phone)}\2",
            markup,
            count=1,
            flags=re.I,
        )
        markup = re.sub(
            r'(menu-icon--map-pin[\s\S]*?<span class="footer-contact__label">)[^<]*(</span>)',
            rf"\g<1>{html.escape(address)}\2",
            markup,
            count=1,
            flags=re.I,
        )
    website, email = _footer_contact_titles(lang)
    return _apply_footer_contact_titles(markup, website, email)


def _strip_hero_hearth_panel(html: str) -> str:
    if "about-hero__panel" not in html:
        return html
    return _DISCOVERIES_PANEL_RE.sub("", html, count=1)


_SUMMARY_TITLE_FALLBACK = {
    "az": "Xülasə",
    "en": "Summary",
    "ru": "Краткое содержание",
    "ky": "Корутунду",
}
_SECTION_PILL_FALLBACK = {
    "az": {
        "overview_button": "Kateqoriyalar üzrə cədvəl",
        "references_button": "İstinadlar",
        "pills_label": "Səhifə bölmələri",
    },
    "en": {
        "overview_button": "Overview by Category",
        "references_button": "References",
        "pills_label": "Page sections",
    },
    "ru": {
        "overview_button": "Обзор по категориям",
        "references_button": "Источники и литература",
        "pills_label": "Разделы страницы",
    },
    "ky": {
        "overview_button": "Категориялар боюнча сереп",
        "references_button": "Булактар жана адабияттар",
        "pills_label": "Барак бөлүмдөрү",
    },
}


def _discoveries_summary_title(lang: str) -> str:
    inv = _load_locale(lang).get("ui", {}).get("inventions", {})
    return inv.get("summary_title") or _SUMMARY_TITLE_FALLBACK.get(lang) or "Summary"


def _discoveries_section_labels(lang: str) -> dict:
    inv = _load_locale(lang).get("ui", {}).get("inventions", {})
    fallback = _SECTION_PILL_FALLBACK.get(lang) or _SECTION_PILL_FALLBACK["en"]
    return {
        "overview": inv.get("overview_button") or fallback["overview_button"],
        "references": inv.get("references_button") or fallback["references_button"],
        "nav": fallback["pills_label"],
    }


def _discoveries_summary_paragraphs(lang: str, markup: str = "") -> list[str]:
    canonical = [p for p in DISCOVERIES_SUMMARY.get(lang, ()) if p]
    if canonical:
        return canonical
    return _extract_summary_paragraphs(markup)


def _extract_summary_paragraphs(markup: str) -> list[str]:
    section = _CONCLUSION_SECTION_RE.search(markup)
    source = section.group(0) if section else None
    if not source:
        panel = _DISCOVERIES_PANEL_RE.search(markup)
        source = panel.group(0) if panel else ""
    paras = []
    for match in _PANEL_PARAS_RE.finditer(source):
        text = _HERO_PILLS_RE.sub("", match.group(1)).strip()
        if text:
            paras.append(text)
    return paras


def _build_discoveries_hero_pills(lang: str) -> str:
    labels = _discoveries_section_labels(lang)
    return (
        f'<span class="inventions-hero-pills" aria-label="{html.escape(labels["nav"])}">'
        f'<a class="inventions-hero-link" href="#overview-by-category" data-inventions-section="overview-by-category">{html.escape(labels["overview"])}</a>'
        f'<a class="inventions-hero-link" href="#references" data-inventions-section="references">{html.escape(labels["references"])}</a>'
        "</span>"
    )


def build_discoveries_hero_html(lang: str, paragraphs: list[str] | None = None) -> str:
    """Discoveries hero — same .intro composition as Wisdom Stories home."""
    data = _load_locale(lang)
    inv = data.get("ui", {}).get("inventions", {})
    title = inv.get("page_title") or {
        "az": "Kəşf və ixtiralar",
        "en": "Discoveries and Inventions",
        "ru": "Открытия и изобретения",
        "ky": "Ачылыштар жана ойлоп табуулар",
    }.get(lang, "Discoveries and Inventions")
    paras = [p for p in (paragraphs or _discoveries_summary_paragraphs(lang)) if p]
    leads = "".join(
        f'        <p class="intro__lead">{html.escape(para)}</p>\n' for para in paras
    )
    pills = _build_discoveries_hero_pills(lang)
    alt = html.escape(title)
    img = f"../../assets/inventions/icons/discovery.webp?v={SITE_ASSET_VERSION}"
    return (
        '<section class="intro">\n'
        '    <div class="intro__atmosphere" aria-hidden="true"></div>\n'
        '    <div class="intro__content">\n'
        '      <div class="intro__copy">\n'
        f'        <h1 class="intro__brand" id="about-hero-title">'
        f"{_about_title_html(title)}</h1>\n"
        f"{leads}"
        '        <p class="intro__source">'
        '<span class="intro__source-ornament" aria-hidden="true"></span>'
        f'<span class="intro__source-text">{pills}</span></p>\n'
        "      </div>\n"
        '      <div class="intro__visual">\n'
        f'        <img src="{img}" alt="{alt}" width="1024" height="512" decoding="async" />\n'
        "      </div>\n"
        "    </div>\n"
        "  </section>"
    )


def _build_discoveries_summary_panel(lang: str, paragraphs: list[str]) -> str:
    label = html.escape(_discoveries_summary_title(lang))
    pills = _build_discoveries_hero_pills(lang)
    leads = []
    for index, para in enumerate(paragraphs):
        if index == len(paragraphs) - 1:
            leads.append(f'        <p class="about-panel__lead">{para} {pills}</p>\n')
        else:
            leads.append(f'        <p class="about-panel__lead">{para}</p>\n')
    return (
        f'    <aside class="about-hero__panel" id="page-summary" aria-label="{label}">\n'
        '      <div class="about-panel">\n'
        f"{''.join(leads)}"
        "      </div>\n"
        "    </aside>\n"
    )


def _hide_discoveries_page_sections(markup: str) -> str:
    if 'id="overview-by-category"' in markup and 'id="overview-by-category" hidden' not in markup:
        markup = markup.replace(
            '<div id="overview-by-category">',
            '<div id="overview-by-category" class="inventions-section-source" hidden>',
            1,
        )
    if re.search(
        r'<section\b[^>]*\bid=["\']references["\'](?![^>]*\bhidden\b)',
        markup,
        flags=re.I,
    ):
        markup = re.sub(
            r'<section class="inventions-references" id="references">',
            '<section class="inventions-references inventions-section-source" id="references" hidden>',
            markup,
            count=1,
            flags=re.I,
        )
    return markup


def ensure_discoveries_hero_html(markup: str, lang: str) -> str:
    """Keep discoveries hero as Wisdom-style .intro with title, summary, and visual."""
    if "inventions-page-body" not in markup and "inventions-entry" not in markup:
        return markup
    paragraphs = _discoveries_summary_paragraphs(lang, markup)
    markup = _CONCLUSION_SECTION_RE.sub("", markup, count=1)
    markup = _CONCLUSION_TOC_RE.sub("", markup)
    markup = _TOC_OVERVIEW_RE.sub("", markup)
    markup = _TOC_REFERENCES_RE.sub("", markup)
    markup = _TOC_REF_ROW_RE.sub("", markup)
    markup = _HERO_PILLS_RE.sub("", markup)
    markup = _strip_hero_hearth_panel(markup)
    markup = _hide_discoveries_page_sections(markup)
    hero = build_discoveries_hero_html(lang, paragraphs)
    if _INTRO_RE.search(markup):
        markup = _INTRO_RE.sub(hero, markup, count=1)
    elif _ABOUT_HERO_RE.search(markup):
        markup = _ABOUT_HERO_RE.sub(hero, markup, count=1)
    else:
        markup = re.sub(
            r'(<header class="hero page-hero"><div class="hero-wrap shell(?: inventions-hero-wrap)?">)([\s\S]*?</section>)\s*(</div></header>)',
            hero,
            markup,
            count=1,
            flags=re.I,
        )
    title = (
        _load_locale(lang).get("ui", {}).get("inventions", {}).get("page_title") or ""
    )
    if not title:
        return markup
    escaped = html.escape(title)
    if _DOC_TITLE_RE.search(markup):
        markup = _DOC_TITLE_RE.sub(rf"\1{escaped}\3", markup, count=1)
    if _CRUMB_CURRENT_RE.search(markup):
        markup = _CRUMB_CURRENT_RE.sub(rf"\1{escaped}\3", markup, count=1)
    return markup


def build_about_hero_html(lang: str) -> str:
    """About hero — same .intro composition as Wisdom / Sitemap."""
    data = _load_locale(lang)
    about = data.get("ui", {}).get("about", {})
    page_title = about.get("page_title") or about.get("nav_item") or "About"
    lead = about.get("card_description") or about.get("page_description") or ""
    alt = html.escape(page_title)
    img = f"../../assets/mission.webp?v={SITE_ASSET_VERSION}"
    return (
        '<section class="intro">\n'
        '    <div class="intro__atmosphere" aria-hidden="true"></div>\n'
        '    <div class="intro__content">\n'
        '      <div class="intro__copy">\n'
        f'        <h1 class="intro__brand" id="about-hero-title">'
        f"{_about_title_html(page_title)}</h1>\n"
        f'        <p class="intro__lead">{html.escape(lead, quote=False)}</p>\n'
        "      </div>\n"
        '      <div class="intro__visual">\n'
        f'        <img src="{img}" alt="{alt}" width="1536" height="1024" decoding="async" />\n'
        "      </div>\n"
        "    </div>\n"
        "  </section>"
    )


def ensure_about_hero_html(html: str, lang: str) -> str:
    """Mission / Vision / Values hero uses the shared Wisdom-style .intro."""
    if "page-legal" in html:
        return html
    # Editorial Board keeps its own intro; do not force the Mission hero onto it.
    if "page-editorial-board" in html or "about-page--editorial" in html:
        return html
    if "page-about" not in html and "about-page" not in html:
        return html
    html = _strip_hero_hearth_panel(html)
    hero = build_about_hero_html(lang)
    if _ABOUT_HERO_RE.search(html):
        html = _ABOUT_HERO_RE.sub(hero, html, count=1)
    elif _INTRO_RE.search(html):
        html = _INTRO_RE.sub(hero, html, count=1)
    elif '<div class="about-page">' in html:
        html = html.replace(
            '<div class="about-page">',
            f'<div class="about-page">\n  {hero}\n',
            1,
        )
    return html


def _about_title_html(title: str) -> str:
    parts = str(title or "").rsplit(" ", 1)
    if len(parts) == 2:
        return f"{html.escape(parts[0])} <span>{html.escape(parts[1])}</span>"
    return html.escape(title)


def _stories_summary_title(lang: str) -> str:
    ui = _load_locale(lang).get("ui", {})
    return ui.get("stories_summary_title") or _SUMMARY_TITLE_FALLBACK.get(lang) or "Summary"


def _build_stories_summary_panel(lang: str) -> str:
    ui = _load_locale(lang).get("ui", {})
    label = html.escape(_stories_summary_title(lang))
    paragraphs = [
        ui.get("stories_summary_p1") or "",
        ui.get("stories_summary_p2") or "",
    ]
    leads = "".join(
        f'        <p class="about-panel__lead">{html.escape(para)}</p>\n'
        for para in paragraphs
        if para
    )
    if not leads:
        return ""
    return (
        f'    <aside class="about-hero__panel" id="page-summary" aria-label="{label}">\n'
        '      <div class="about-panel">\n'
        f"{leads}"
        "      </div>\n"
        "    </aside>\n"
    )


def build_stories_hero_html(lang: str) -> str:
    """Wisdom stories home hero — same .intro layout as root home, with wisdom.webp."""
    data = _load_locale(lang)
    ui = data.get("ui", {})
    page_title = data.get("nav_stories_label", "İbrətamiz hekayələr")
    lead = ui.get("stories_summary_p1") or data.get("nav_stories_desc") or ""
    source = ui.get("intro_source") or ui.get("story_source") or ""
    alt = html.escape(page_title)
    return (
        '<section class="intro">\n'
        '    <div class="intro__atmosphere" aria-hidden="true"></div>\n'
        '    <div class="intro__content">\n'
        '      <div class="intro__copy">\n'
        f'        <h1 class="intro__brand" id="about-hero-title">'
        f"{_about_title_html(page_title)}</h1>\n"
        f'        <p class="intro__lead">{html.escape(lead)}</p>\n'
        '        <p class="intro__source">'
        '<span class="intro__source-ornament" aria-hidden="true"></span>'
        f'<span class="intro__source-text">{_multiline_source_html(source)}</span></p>\n'
        "      </div>\n"
        '      <div class="intro__visual">\n'
        f'        <img src="../assets/inventions/icons/wisdom.webp?v={SITE_ASSET_VERSION}" '
        f'alt="{alt}" width="1774" height="887" decoding="async" />\n'
        "      </div>\n"
        "    </div>\n"
        "  </section>"
    )


def build_root_intro_hero_html() -> str:
    """Previous root-home hero: pearl visual + Birİnci copy."""
    data = _load_locale("az")
    ui = data.get("ui", {})
    tagline = ui.get("hero_lead", "Bilik və Mənəvi Dəyərlər İncisi")
    lead = ui.get("intro_lead", "")
    source = ui.get("intro_source", "")
    return (
        '<section class="intro">\n'
        '    <div class="intro__atmosphere" aria-hidden="true"></div>\n'
        '    <div class="intro__content">\n'
        '      <div class="intro__copy">\n'
        '        <h1 class="intro__brand">Bir<span>İnci</span></h1>\n'
        f'        <p class="intro__tagline">{html.escape(tagline)}</p>\n'
        f'        <p class="intro__lead">{html.escape(lead)}</p>\n'
        '        <p class="intro__source">'
        '<span class="intro__source-ornament" aria-hidden="true"></span>'
        f'<span class="intro__source-text">{_multiline_source_html(source)}</span></p>\n'
        "      </div>\n"
        '      <div class="intro__visual">\n'
        f'        <img src="../assets/pearl-hero.webp?v={ROOT_HOME_ASSET_VERSION}" '
        'alt="Birİnci" width="1536" height="1024" decoding="async" />\n'
        "      </div>\n"
        "    </div>\n"
        "  </section>"
    )


_BRAND_HREF_RE = re.compile(r'(<a\s+class="brand"\s+href=")[^"]*(")', re.I)


def site_root_index_href(html: str) -> str:
    if "../../assets/" in html:
        return "../../index.html"
    if "../assets/" in html:
        return "../index.html"
    return "index.html"


def ensure_brand_home_href(html: str) -> str:
    """Point the top-navbar logo to the site root home page."""
    href = site_root_index_href(html)
    return _BRAND_HREF_RE.sub(rf"\g<1>{href}\g<2>", html, count=1)


# First breadcrumb item Home link (not Wisdom Stories / #kateqoriyalar).
_BREADCRUMB_HOME_LINK_RE = re.compile(
    r'(<ol class="breadcrumbs__list">\s*'
    r'<li class="breadcrumbs__item"[^>]*>\s*'
    r'<a href=")[^"]*(")',
    re.I,
)


def ensure_breadcrumb_home_href(html: str) -> str:
    """Point breadcrumb Home at the site root (same target as the brand logo)."""
    if "page-root-home" in html:
        return html
    if 'class="breadcrumbs"' not in html:
        return html
    href = site_root_index_href(html)
    return _BREADCRUMB_HOME_LINK_RE.sub(rf"\g<1>{href}\g<2>", html, count=1)


_ABOUT_HERO_RE = re.compile(
    r"<header class=\"about-hero\">[\s\S]*?</header>",
    re.I,
)


def ensure_stories_hero_html(html: str, lang: str) -> str:
    """Keep stories home hero as root-style .intro with wisdom.webp."""
    if "page-root-home" in html:
        return html
    # Body may be class="page-home" or class="has-page-toolbar page-home".
    if not re.search(r'<body\b[^>]*\bpage-home\b', html) or 'id="kateqoriyalar"' not in html:
        return html
    hero = build_stories_hero_html(lang)
    if _INTRO_RE.search(html):
        return _INTRO_RE.sub(hero, html, count=1)
    if _ABOUT_HERO_RE.search(html):
        return _ABOUT_HERO_RE.sub(hero, html, count=1)
    return html


def _remove_balanced_details(html: str, class_name: str) -> str:
    """Remove a top-level ``<details class="... class_name ...">...</details>`` block."""
    needle = f'class="nav-dropdown {class_name}"'
    start = html.find(f"<details {needle}")
    if start < 0:
        # tolerate attribute order variants
        m = re.search(
            rf"<details\b[^>]*\b{re.escape(class_name)}\b[^>]*>",
            html,
        )
        if not m:
            return html
        start = m.start()
    i = start
    depth = 0
    while i < len(html):
        if html.startswith("<details", i):
            depth += 1
            i = html.find(">", i) + 1
            continue
        if html.startswith("</details>", i):
            depth -= 1
            i += len("</details>")
            if depth == 0:
                return html[:start] + html[i:]
            continue
        i += 1
    return html


_TOP_NAV_DISABLED_LINK_RE = re.compile(
    r"<a\s+class=\"primary-nav__link\"\s+href=\"#\"\s+aria-disabled=\"true\"[^>]*>"
    r"[\s\S]*?</a>\s*",
    re.I,
)


def _stories_all_href(html: str, lang: str) -> str:
    if "page-root-home" in html:
        return f"{lang}/index.html?view=list"
    if "page-inventions" in html or 'data-lang-page="discoveries/' in html:
        return "../index.html?view=list"
    if re.search(r'href="\.\./(?:about|categories|discoveries)/', html):
        return "../index.html?view=list"
    match = re.search(r'href="([^"]*categories/[^"]+\.html)"', html)
    if match:
        href = match.group(1)
        prefix = re.match(r"^([a-z]{2})/", href)
        if prefix:
            return f"{prefix.group(1)}/index.html?view=list"
        if href.startswith("../"):
            return "../index.html?view=list"
    return "index.html?view=list"


_ICON_LIST = (
    '<span class="menu-icon menu-icon--list" aria-hidden="true" '
    'style="--icon-from:#38bdf8;--icon-to:#0369a1;--icon-glow:#7dd3fc">'
    '<svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" '
    'fill="none" stroke="#fff" stroke-width="2.15" stroke-linecap="round" '
    'stroke-linejoin="round"><path d="M8 6h13"/><path d="M8 12h13"/>'
    '<path d="M8 18h13"/><circle cx="4" cy="6" r="1.2"/>'
    '<circle cx="4" cy="12" r="1.2"/><circle cx="4" cy="18" r="1.2"/>'
    "</svg></span>"
)
_ICON_MUSIC = (
    '<span class="menu-icon menu-icon--music" aria-hidden="true" '
    'style="--icon-from:#8b5cf6;--icon-to:#6d28d9;--icon-glow:#c4b5fd">'
    '<svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" '
    'fill="none" stroke="#fff" stroke-width="2.15" stroke-linecap="round" '
    'stroke-linejoin="round"><path d="M9 18V5l12-2v13"/>'
    '<circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>'
    "</svg></span>"
)


_LIT_FLAT_LINK_RE = re.compile(
    r'(<a class="primary-nav__link" href=")[^"]*(" data-nav-stories-all>'
    r'[\s\S]*?</svg></span>\s*<span>)([^<]*)(</span></a>)',
    re.I,
)
_LIT_BOOK_ICON_RE = re.compile(
    r'(<span class="menu-icon menu-icon--book"[^>]*>[\s\S]*?</span>)',
    re.I,
)


def _replace_balanced_details(html: str, class_name: str, replacement: str) -> str:
    """Replace a top-level ``<details class="... class_name ...">`` block."""
    removed = _remove_balanced_details(html, class_name)
    if removed == html:
        return html
    # Re-find the cut point by comparing prefixes is fragile; re-run locate.
    needle = f'class="nav-dropdown {class_name}"'
    start = html.find(f"<details {needle}")
    if start < 0:
        m = re.search(
            rf"<details\b[^>]*\b{re.escape(class_name)}\b[^>]*>",
            html,
        )
        if not m:
            return html
        start = m.start()
    i = start
    depth = 0
    while i < len(html):
        if html.startswith("<details", i):
            depth += 1
            i = html.find(">", i) + 1
            continue
        if html.startswith("</details>", i):
            depth -= 1
            i += len("</details>")
            if depth == 0:
                return html[:start] + replacement + html[i:]
            continue
        i += 1
    return html


_LIT_MEGA_TOGGLE_ICON = (
    '<span class="menu-icon menu-icon--layers" aria-hidden="true" '
    'style="--icon-from:#38bdf8;--icon-to:#0369a1;--icon-glow:#7dd3fc">'
    '<svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" '
    'fill="none" stroke="#fff" stroke-width="2.15" stroke-linecap="round" '
    'stroke-linejoin="round"><path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83z"/>'
    '<path d="M2 12a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 12"/>'
    '<path d="M2 17a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 17"/></svg></span>'
)

_CAT_CARD_NAV_RE = re.compile(
    r'<a class="cat-card page-card" href="categories/([^"]+)" '
    r'data-title="([^"]*)" data-blurb="([^"]*)"[^>]*>'
    r'(.*?)'
    r"</a>",
    re.S,
)
_MENU_ICON_RE = re.compile(
    r'(<span class="menu-icon menu-icon--[^"]+" aria-hidden="true"[^>]*>[\s\S]*?</span>)',
    re.I,
)
_LITERATURE_MEGA_CACHE: dict[str, str] = {}


def _load_locale_nav_copy(lang: str) -> dict[str, str]:
    path = TOOLS / "locales" / f"{lang}.json"
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return {
                "label": data.get("nav_label")
                or NAV_LITERATURE_LABEL.get(lang, "")
                or data.get("nav_stories_label")
                or "",
                "desc": data.get("nav_stories_desc") or "",
                "all": data.get("nav_stories_all") or NAV_STORIES_ALL.get(lang, ""),
                "by_category": data.get("nav_stories_by_category")
                or NAV_STORIES_BY_CATEGORY.get(lang, ""),
            }
        except json.JSONDecodeError:
            pass
    return {
        "label": NAV_LITERATURE_LABEL.get(lang, NAV_LITERATURE_LABEL["en"]),
        "desc": "",
        "all": NAV_STORIES_ALL.get(lang, NAV_STORIES_ALL["en"]),
        "by_category": NAV_STORIES_BY_CATEGORY.get(lang, NAV_STORIES_BY_CATEGORY["en"]),
    }


def _category_nav_href(source: str, slug_file: str, lang: str) -> str:
    if "page-category" in source or re.search(
        r'data-lang-page="categories/', source
    ):
        return slug_file
    if re.search(r'href="\.\./(?:about|categories|discoveries)/', source):
        return f"../categories/{slug_file}"
    if "page-root-home" in source:
        return f"{lang}/categories/{slug_file}"
    return f"categories/{slug_file}"


def _literature_mega_grid(lang: str, source: str) -> str:
    cache_key = f"{lang}:{_category_nav_href(source, 'x.html', lang).rsplit('/', 1)[0]}"
    if cache_key in _LITERATURE_MEGA_CACHE:
        return _LITERATURE_MEGA_CACHE[cache_key]

    index_path = ROOT / lang / "index.html"
    if not index_path.is_file():
        return ""
    index_html = index_path.read_text(encoding="utf-8")
    cards = []
    for match in _CAT_CARD_NAV_RE.finditer(index_html):
        slug_file, title, blurb, body = match.groups()
        icon_m = _MENU_ICON_RE.search(body)
        icon = icon_m.group(1) if icon_m else ""
        href = _category_nav_href(source, slug_file, lang)
        cards.append(
            f'<a class="nav-dropdown-link" href="{html.escape(href, quote=True)}">'
            f"{icon}"
            f'<span class="nav-dropdown-link-copy">'
            f'<span class="nav-dropdown-link-title">{html.escape(title)}</span>'
            f'<span class="nav-dropdown-link-desc">{html.escape(blurb)}</span>'
            f"</span></a>"
        )
    if not cards:
        return ""

    cols: list[list[str]] = [[], [], []]
    for i, card in enumerate(cards):
        cols[i % 3].append(card)
    col_html = "".join(
        f'<div class="nav-mega-col"><div class="nav-mega-links">{"".join(col)}</div></div>'
        for col in cols
        if col
    )
    grid = f'<div class="nav-mega-grid">{col_html}</div>'
    _LITERATURE_MEGA_CACHE[cache_key] = grid
    return grid


def _literature_book_icon(lang: str) -> str:
    index_path = ROOT / lang / "index.html"
    if index_path.is_file():
        m = _LIT_BOOK_ICON_RE.search(index_path.read_text(encoding="utf-8"))
        if m:
            return m.group(1)
    return (
        '<span class="menu-icon menu-icon--book" aria-hidden="true" '
        'style="--icon-from:#10b981;--icon-to:#059669;--icon-glow:#34d399">'
        '<svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" '
        'fill="none" stroke="#fff" stroke-width="2.15" stroke-linecap="round" '
        'stroke-linejoin="round"><path d="M12 7v14"/><path d="M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z"/></svg></span>'
    )


def _novels_available(lang: str) -> bool:
    return (ROOT / lang / NOVEL_LANDING_REL).is_file()


def _novels_href(html_src: str, lang: str) -> str:
    if "page-root-home" in html_src:
        return f"{lang}/{NOVEL_LANDING_REL}"
    if (
        "page-inventions" in html_src
        or 'data-lang-page="discoveries/' in html_src
        or re.search(r'href="\.\./(?:about|categories|discoveries)/', html_src)
        or re.search(r'href="\.\./\.\./', html_src)
    ):
        return f"../{NOVEL_LANDING_REL}"
    return NOVEL_LANDING_REL


def _literature_flat_link(source: str, lang: str) -> str:
    copy = _load_locale_nav_copy(lang)
    label = html.escape(copy["label"] or NAV_LITERATURE_LABEL.get(lang) or NAV_LITERATURE_LABEL["en"])
    href = html.escape(_stories_all_href(source, lang), quote=True)
    book_icon = _literature_book_icon(lang)
    return (
        f'<a class="primary-nav__link" href="{href}" '
        f'data-nav-stories-all>{book_icon}<span>{label}</span></a>'
    )


def _build_literature_nav_dropdown(source: str, lang: str) -> str:
    copy = _load_locale_nav_copy(lang)
    label = html.escape(copy["label"] or NAV_LITERATURE_LABEL.get(lang) or NAV_LITERATURE_LABEL["en"])
    stories_label = html.escape(
        NAV_STORIES_ITEM_LABEL.get(lang) or copy["label"] or NAV_LITERATURE_LABEL.get(lang, "")
    )
    novels_label = html.escape(NAV_NOVELS_ITEM_LABEL.get(lang) or "Novels")
    musicians_label = html.escape(NAV_MUSICIANS_ITEM_LABEL.get(lang) or "")
    stories_href = html.escape(_stories_all_href(source, lang), quote=True)
    novels_href = html.escape(_novels_href(source, lang), quote=True)
    musicians_href = html.escape(MUSICIANS_HREF, quote=True)
    book_icon = _literature_book_icon(lang)
    novels_link = ""
    if _novels_available(lang) and lang in NAV_NOVELS_ITEM_LABEL:
        novels_link = (
            f'<a class="nav-dropdown-link" href="{novels_href}" data-nav-novels>{book_icon}'
            f'<span class="nav-dropdown-link-copy">'
            f'<span class="nav-dropdown-link-title">{novels_label}</span>'
            f"</span></a>"
        )
    musicians_link = ""
    if lang in NAV_MUSICIANS_ITEM_LABEL:
        musicians_link = (
            f'<a class="nav-dropdown-link" href="{musicians_href}" data-nav-musicians>{_ICON_MUSIC}'
            f'<span class="nav-dropdown-link-copy">'
            f'<span class="nav-dropdown-link-title">{musicians_label}</span>'
            f"</span></a>"
        )
    return (
        f'<details class="nav-dropdown nav-dropdown--literature">\n'
        f'        <summary class="nav-dropdown__summary">\n'
        f"          {book_icon}\n"
        f"          <span>{label}</span>\n"
        f"        </summary>\n"
        f'        <div class="nav-dropdown-panel">\n'
        f'          <a class="nav-dropdown-link" href="{stories_href}" data-nav-stories-all>{_ICON_LIST}'
        f'<span class="nav-dropdown-link-copy">'
        f'<span class="nav-dropdown-link-title">{stories_label}</span>'
        f"</span></a>\n"
        f"          {novels_link}\n"
        f"          {musicians_link}\n"
        f"        </div>\n"
        f"      </details>"
    )


def ensure_literature_submenu(source: str, lang: str) -> str:
    """AZ stories nav is a dropdown: Hekayələr, Romanlar, and Musiqi dünyası. Other languages stay a stories link."""
    use_dropdown = lang == "az" and _novels_available(lang)
    replacement = (
        _build_literature_nav_dropdown(source, lang)
        if use_dropdown
        else _literature_flat_link(source, lang)
    )

    if "nav-dropdown--literature" in source:
        source = _replace_balanced_details(source, "nav-dropdown--literature", replacement)
        return ensure_literature_nav_label(source, lang)

    flat = re.search(
        r'<a class="primary-nav__link" href="[^"]*" data-nav-stories-all>[\s\S]*?</a>',
        source,
        re.I,
    )
    if use_dropdown and flat:
        source = source[: flat.start()] + replacement + source[flat.end() :]
        return ensure_literature_nav_label(source, lang)

    copy = _load_locale_nav_copy(lang)
    label = html.escape(copy["label"] or NAV_LITERATURE_LABEL.get(lang) or NAV_LITERATURE_LABEL["en"])
    href = html.escape(_stories_all_href(source, lang), quote=True)
    if _LIT_FLAT_LINK_RE.search(source):
        source = _LIT_FLAT_LINK_RE.sub(
            lambda m, h=href, t=label: m.group(1) + h + m.group(2) + t + m.group(4),
            source,
            count=1,
        )
    elif "data-nav-stories-all" not in source:
        nav_m = re.search(r'(<nav class="primary-nav"[^>]*>)', source, re.I)
        if nav_m:
            source = source[: nav_m.end()] + "\n      " + replacement + source[nav_m.end() :]
    return ensure_literature_nav_label(source, lang)


_STORIES_INVENTIONS_CSS_MARKER = "kt-inventions.css"
_STORIES_INVENTIONS_CSS_LINK = (
    '  <link rel="stylesheet" href="{prefix}inventions/kt-inventions.css?v={ver}" />\n'
    '  <link rel="stylesheet" href="{prefix}inventions/inventions-bridge.css?v={ver}" />\n'
)


def _asset_prefix_for_html(html: str) -> str:
    if re.search(r'href="\.\./\.\./assets/', html):
        return "../../assets/"
    if re.search(r'href="\.\./assets/', html):
        return "../assets/"
    return "assets/"


_HOME_STORIES_LAYOUT_CLASS = (
    "charter-layout inventions-layout stories-layout category-layout home-stories-layout"
)
_CATEGORY_STORIES_LAYOUT_CLASS = "charter-layout inventions-layout stories-layout category-layout"


def normalize_stories_layout_classes(html: str) -> str:
    """Idempotently fix duplicated layout class strings from older chrome_restore runs."""
    html = re.sub(
        r'class="[^"]*\bhome-stories-layout\b[^"]*"',
        f'class="{_HOME_STORIES_LAYOUT_CLASS}"',
        html,
    )
    html = re.sub(
        r'class="[^"]*\bcategory-layout\b[^"]*"(?=[^>]*>[\s\S]*?(?:story-nav|data-stories-list|category-main))',
        lambda m: (
            f'class="{_HOME_STORIES_LAYOUT_CLASS}"'
            if "home-stories-layout" in m.group(0)
            else f'class="{_CATEGORY_STORIES_LAYOUT_CLASS}"'
        ),
        html,
    )
    html = re.sub(
        r'class="(?![^"]*charter-sidebar)[^"]*\bstory-nav sidebar\b[^"]*"',
        'class="charter-sidebar toc-card story-nav sidebar"',
        html,
    )
    html = re.sub(
        r'class="charter-layout inventions-layout stories-layout"(?![^"]*\bcategory-layout\b)',
        f'class="{_HOME_STORIES_LAYOUT_CLASS}"',
        html,
    )
    html = re.sub(
        r'class="category-layout"(?![^"]*\bcharter-layout\b)',
        f'class="{_CATEGORY_STORIES_LAYOUT_CLASS}"',
        html,
    )
    return html


def fix_home_section_structure(html: str) -> str:
    """Ensure the home tools-bar closes before cards/list views; drop duplicate closes."""
    if 'id="kateqoriyalar"' not in html or 'data-tools="home"' not in html:
        return html

    def _close_tools_bar(match: re.Match[str]) -> str:
        body = match.group(1)
        opens = len(re.findall(r"<div\b", body, re.I))
        closes = body.count("</div>")
        missing = max(0, opens - closes)
        return body + ("</div>\n" * missing)

    html = re.sub(
        r'(<div class="tools-bar tools-bar--inventions" data-tools="home"[^>]*>[\s\S]*?)'
        r"(?=\s*<script>\s*\(function \(\)|\s*<div data-view=)",
        _close_tools_bar,
        html,
        count=1,
        flags=re.I,
    )
    html = re.sub(
        r"(</div>\s*\n(?:</div>\s*\n)+)(?:</div>\s*\n)+(?=\s*<script>|\s*<div data-view=)",
        r"\1",
        html,
        count=1,
        flags=re.I,
    )
    return html


def fix_discoveries_tools_bar_closure(html: str) -> str:
    """Close tools-bar before charter-layout (repairs a bad div-stripping pass)."""
    if 'data-tools="inventions"' not in html or "charter-layout inventions-layout" not in html:
        return html

    bar_m = re.search(r'<div class="tools-bar tools-bar--inventions"[^>]*>', html, re.I)
    charter_m = re.search(r'<div class="charter-layout inventions-layout', html, re.I)
    if not bar_m or not charter_m or charter_m.start() <= bar_m.start():
        return html

    chunk = html[bar_m.start() : charter_m.start()]
    opens = len(re.findall(r"<div\b", chunk, re.I))
    closes = chunk.count("</div>")
    missing = opens - closes
    if missing <= 0:
        return html

    insert = "</div>\n" * missing
    return html[: charter_m.start()] + insert + html[charter_m.start() :]


def ensure_discoveries_page_layout(html: str) -> str:
    """Match wisdom stories shell: inventions-page-body > page-home__content > hero, toolbar, catalog."""
    if "inventions-page-body" not in html:
        return html
    if 'class="page-inventions"' not in html and 'data-kt-page-id="discoveries-and-inventions"' not in html:
        return html

    if "stories-page-body" not in html:
        html = html.replace(
            'class="inventions-page-body"',
            'class="inventions-page-body stories-page-body"',
            1,
        )

    if "page-home__content" not in html:
        html = re.sub(
            r'(<div class="inventions-page-body stories-page-body">)',
            r'\1<div class="page-home__content">',
            html,
            count=1,
        )

    html = fix_discoveries_tools_bar_closure(html)

    html = re.sub(
        r'(<div class="charter-layout inventions-layout)(?![^"]*\bstories-layout\b)',
        r"\1 stories-layout",
        html,
        count=1,
    )

    if "page-home__content" in html and not re.search(
        r"</div>\s*</div>\s*</div>\s*</div>\s*</main>", html, re.I
    ):
        html = re.sub(
            r"(\n</div>\s*\n</div>\s*\n</div>)\s*\n\s*</main>",
            r"\1\n  </div>\n</main>",
            html,
            count=1,
            flags=re.I,
        )

    return html


def normalize_home_page_body_wrappers(html: str) -> str:
    """Collapse stacked inventions-page-body wrappers and extra closing divs before </main>."""
    if "page-home__content" not in html:
        return html
    html = re.sub(
        r"(<main\b[^>]*>\s*)(?:<div class=\"inventions-page-body stories-page-body\">\s*)+",
        r'\1<div class="inventions-page-body stories-page-body">',
        html,
        count=1,
        flags=re.I,
    )
    html = re.sub(
        r"(?:\s*</div>\s*)+(?=</main>)",
        "\n  </div>\n  </div>\n",
        html,
        count=1,
        flags=re.I,
    )
    return html


def ensure_stories_inventions_chrome(html: str) -> str:
    """Align wisdom stories pages with discoveries catalog layout and toolbar."""
    is_home = 'class="page-home"' in html or 'class="page-home ' in html
    is_category = 'class="page-category"' in html or 'class="page-category ' in html
    if not is_home and not is_category:
        return html

    if _STORIES_INVENTIONS_CSS_MARKER not in html:
        prefix = _asset_prefix_for_html(html)
        insert = _STORIES_INVENTIONS_CSS_LINK.format(prefix=prefix, ver=SITE_ASSET_VERSION)
        # page_shell may not yet include toolkit CSS; fall back through known anchors.
        inserted = False
        for pattern in (
            r'(<link rel="stylesheet" href="[^"]*kt-sidebar-widget\.css[^"]*"\s*/>\s*)',
            r'(<link rel="stylesheet" href="[^"]*kt-catalog-toolbar\.css[^"]*"\s*/>\s*)',
            r'(<link rel="stylesheet" href="[^"]*kt-tokens\.css[^"]*"\s*/>\s*)',
            r'(<link rel="stylesheet" href="[^"]*site\.css[^"]*"\s*/>\s*)',
        ):
            html, count = re.subn(pattern, rf"\1{insert}", html, count=1)
            if count:
                inserted = True
                break
        if not inserted:
            html = re.sub(
                r"(</head>)",
                insert + r"\1",
                html,
                count=1,
                flags=re.I,
            )

    html = normalize_stories_layout_classes(html)
    html = normalize_home_page_body_wrappers(html)
    html = html.replace('class="home-stories-main"', 'class="inventions-stack stories-stack"')
    html = html.replace('class="category-main"', 'class="inventions-stack stories-stack category-main"')

    html = html.replace(
        'class="tools-bar" data-tools="home"',
        'class="tools-bar tools-bar--inventions" data-tools="home"',
    )
    html = html.replace(
        'class="tools-bar tools-bar--dense" data-tools="category"',
        'class="tools-bar tools-bar--inventions tools-bar--dense" data-tools="category"',
    )

    html = re.sub(
        r'(<div class="tools-bar__field"(?:[^>]*data-home-list-only[^>]*)>)',
        lambda m: m.group(1).replace(">", ' data-inventions-list-only>') if "data-inventions-list-only" not in m.group(1) else m.group(1),
        html,
    )

    # Prefer attribute upgrade over wrapping (wrapping nested an extra field div).
    if is_category:
        html = re.sub(
            r'<div class="tools-bar__field" data-inventions-list-only hidden><div class="tools-bar__field">\s*'
            r'(<span class="tools-bar__label" id="tools-images-label">)',
            r'<div class="tools-bar__field" data-home-list-only hidden data-inventions-list-only>\n    \1',
            html,
            count=1,
        )
        html = re.sub(
            r'<div class="tools-bar__field" data-inventions-list-only hidden><div class="tools-bar__field">\s*'
            r'(<span class="tools-bar__label" id="tools-texts-label">)',
            r'<div class="tools-bar__field" data-home-list-only hidden data-inventions-list-only>\n    \1',
            html,
            count=1,
        )
    if is_category and "data-home-list-only" not in html:
        html = re.sub(
            r'<div class="tools-bar__field"(?: data-inventions-list-only hidden)?>\s*'
            r'(<span class="tools-bar__label" id="tools-images-label")',
            r'<div class="tools-bar__field" data-home-list-only hidden data-inventions-list-only>\n    \1',
            html,
            count=1,
        )
        html = re.sub(
            r'<div class="tools-bar__field"(?: data-inventions-list-only hidden)?>\s*'
            r'(<span class="tools-bar__label" id="tools-texts-label")',
            r'<div class="tools-bar__field" data-home-list-only hidden data-inventions-list-only>\n    \1',
            html,
            count=1,
        )

    html = strip_tools_bar_listen_page(html)
    lang_match = re.search(r'<html[^>]*\blang="([a-z]{2})"', html, re.I)
    if lang_match:
        html = ensure_story_toolbar_list_controls(html, lang_match.group(1))
        if is_home:
            html = ensure_book_view_link(html, lang_match.group(1), f"{lang_match.group(1)}/index.html")
    if is_home and "inventions-page-body" not in html:
        html = re.sub(
            r'(<div class="page-home__content">)',
            r'<div class="inventions-page-body stories-page-body">\1',
            html,
            count=1,
        )
        html = re.sub(
            r"(?:\s*</div>\s*)+(?=</main>)",
            "\n  </div>\n  </div>\n",
            html,
            count=1,
            flags=re.I,
        )

    if is_home:
        html = fix_home_section_structure(html)
        html = normalize_home_page_body_wrappers(html)

    return html


def ensure_literature_nav_label(source: str, lang: str) -> str:
    """Keep the Literature top-nav item on the current menu label.

    Breadcrumbs keep the stories-section name, which can differ from the top menu.
    """
    new_label = NAV_LITERATURE_LABEL.get(lang) or NAV_LITERATURE_LABEL["en"]
    old_label = OLD_NAV_LITERATURE.get(lang)
    escaped = html.escape(new_label)
    locale = _load_locale(lang)
    stories_section = html.escape(
        locale.get("nav_stories_label") or new_label
    )

    def _span(match: re.Match[str], title: str = escaped) -> str:
        return match.group(1) + title + match.group(3)

    source, _ = _LIT_NAV_SPAN_RE.subn(_span, source, count=1)

    def _crumb(match: re.Match[str], title: str = stories_section, old: str | None = old_label) -> str:
        first, second = match.group(2), match.group(5)
        if first == title and second == title:
            return match.group(4) + title + match.group(6)
        if old and first == old and second == title:
            return match.group(4) + title + match.group(6)
        if old and first == old and second == old:
            return match.group(4) + title + match.group(6)
        if first == old:
            return match.group(1) + title + match.group(3) + match.group(4) + second + match.group(6)
        return match.group(0)

    source = _LIT_CRUMB_DUP_RE.sub(_crumb, source)
    if old_label and old_label != stories_section:
        source = source.replace(f">{old_label}</a>", f">{stories_section}</a>")
    return source


def _parse_site_js_i18n_blob(js: str) -> tuple[dict, int, int] | None:
    start = js.find(_I18N_ASSIGN_PREFIX)
    if start < 0:
        return None
    payload_start = start + len(_I18N_ASSIGN_PREFIX)
    decoder = json.JSONDecoder()
    try:
        blob, end = decoder.raw_decode(js, payload_start)
    except json.JSONDecodeError:
        return None
    if end < len(js) and js[end] == ";":
        end += 1
    return blob, start, end


def sync_site_js_i18n_blob(js: str, lang: str) -> str:
    parsed = _parse_site_js_i18n_blob(js)
    if not parsed:
        return js
    blob, start, end = parsed
    locale = _load_locale(lang)
    ui = locale.get("ui") or {}
    blob_ui = blob.setdefault("ui", {})
    for key in STORY_I18N_UI_KEYS:
        if key in ui:
            blob_ui[key] = ui[key]
    # Keep nested packs (about / inventions / sitemap) and common footer keys current.
    for key in (
        "about",
        "inventions",
        "sitemap",
        "footer_about",
        "footer_creator_credit",
        "footer_email_url",
        "hero_lead",
    ):
        if key in ui:
            blob_ui[key] = ui[key]
    inventions = blob_ui.get("inventions")
    if isinstance(inventions, dict):
        for dead in DEAD_INVENTION_VIDEO_KEYS:
            inventions.pop(dead, None)
        loc_inv = ui.get("inventions") if isinstance(ui.get("inventions"), dict) else {}
        for key, value in loc_inv.items():
            inventions[key] = value
    if isinstance(locale.get("js"), dict):
        blob["js"] = locale["js"]
    blob["show_audio_controls"] = _show_audio_controls_for(lang)
    dumped = json.dumps(blob, ensure_ascii=False, separators=(", ", ": "))
    return js[:start] + _I18N_ASSIGN_PREFIX + dumped + ";" + js[end:]


def _show_audio_controls_for(lang: str) -> bool:
    path = ROOT / "languages.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    for item in data.get("languages") or []:
        if isinstance(item, dict) and item.get("code") == lang:
            return bool(item.get("show_audio_controls"))
    return False



def _multiline_source_html(source: str) -> str:
    """Render intro/story source as one sentence per row."""
    lines = [html.escape(part.strip()) for part in str(source or "").splitlines() if part.strip()]
    return "<br>".join(lines)


def write_lang_i18n_from_locale(lang: str) -> None:
    """Rebuild `{lang}/assets/i18n.js` from tools/locales/{lang}.json."""
    locale = _load_locale(lang)
    path = ROOT / lang / "assets" / "i18n.js"
    ui = dict(locale.get("ui") or {})
    inventions = ui.get("inventions")
    if isinstance(inventions, dict):
        for dead in DEAD_INVENTION_VIDEO_KEYS:
            inventions.pop(dead, None)
    tts_voice = ""
    # Story Listen MP3s: languages.json show_audio_controls (AZ + DE today).
    show_audio = lang == "az"
    show_discovery_listen = lang == "az"
    try:
        langs = json.loads((ROOT / "languages.json").read_text(encoding="utf-8"))
        for row in langs.get("languages") or []:
            if isinstance(row, dict) and row.get("code") == lang:
                tts_voice = str(row.get("tts_voice") or "")
                if "show_audio_controls" in row:
                    show_audio = bool(row.get("show_audio_controls"))
                if "show_discovery_listen" in row:
                    show_discovery_listen = bool(row.get("show_discovery_listen"))
                break
    except (OSError, json.JSONDecodeError, TypeError):
        tts_voice = ""
    blob = {
        "lang": lang,
        "ui": ui,
        "js": locale.get("js") or {},
        "show_audio_controls": show_audio,
        "show_discovery_listen": show_discovery_listen,
        "tts_voice": tts_voice,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        _I18N_ASSIGN_PREFIX
        + json.dumps(blob, ensure_ascii=False, separators=(", ", ": "))
        + ";\n",
        encoding="utf-8",
    )

def split_site_js_i18n(js: str) -> tuple[str, str]:
    parsed = _parse_site_js_i18n_blob(js)
    if not parsed:
        return "", js
    _blob, start, end = parsed
    i18n = js[start:end].strip()
    if i18n and not i18n.endswith(";"):
        i18n += ";"
    rest = (js[:start] + js[end:]).lstrip("\n")
    return (i18n + "\n") if i18n else "", rest


def ensure_shared_site_js_tags(markup: str, lang: str, rel_path: str = "") -> str:
    rel_path = rel_path or infer_html_rel_path(markup, lang)
    depth = _html_asset_depth(markup, rel_path)
    i18n_ver = SITE_ASSET_VERSION if lang == "az" else I18N_JS_VERSION
    if depth <= 0:
        i18n_src = f"az/assets/i18n.js?v={SITE_ASSET_VERSION}"
        tts_src = f"assets/tts-proxy.js?v={SITE_ASSET_VERSION}"
        site_src = f"assets/site.js?v={SITE_ASSET_VERSION}"
    elif depth == 1:
        i18n_src = f"assets/i18n.js?v={i18n_ver}"
        tts_src = f"../assets/tts-proxy.js?v={SITE_ASSET_VERSION}"
        site_src = f"../assets/site.js?v={SITE_ASSET_VERSION}"
    else:
        # Nested pages ({lang}/categories|about|discoveries/...): i18n is
        # per-language under {lang}/assets/, shared JS under /assets/.
        i18n_src = f"../assets/i18n.js?v={i18n_ver}"
        tts_src = f"../../assets/tts-proxy.js?v={SITE_ASSET_VERSION}"
        site_src = f"../../assets/site.js?v={SITE_ASSET_VERSION}"
    # Idempotent: drop every existing i18n tag first so repeated restores
    # cannot leave 2–4 copies on category footers.
    markup = re.sub(
        r"[ \t]*<script src=\"[^\"]*assets/i18n\.js[^\"]*\"[^>]*></script>\s*",
        "",
        markup,
        flags=re.I,
    )
    tts_tag = "" if OMIT_AUDIO_FROM_PUBLISH else f'  <script src="{tts_src}"></script>\n'
    block = (
        f'  <script src="{i18n_src}"></script>\n'
        f"{tts_tag}"
        f'  <script src="{site_src}" defer></script>\n'
    )
    if _SITE_RUNTIME_SCRIPTS_RE.search(markup):
        return _SITE_RUNTIME_SCRIPTS_RE.sub(block, markup, count=1)
    if _SITE_JS_ONLY_RE.search(markup):
        return _SITE_JS_ONLY_RE.sub(block, markup, count=1)
    return markup


_STORY_KT_CSS_RE = re.compile(
    r"[ \t]*<link rel=\"stylesheet\" href=\"[^\"]*assets/inventions/kt-tokens\.css[^\"]*\"\s*/>\s*"
    r"(?:[ \t]*<link rel=\"stylesheet\" href=\"[^\"]*assets/inventions/kt-catalog-toolbar\.css[^\"]*\"\s*/>\s*)?"
    r"[ \t]*<link rel=\"stylesheet\" href=\"[^\"]*assets/inventions/kt-sidebar-widget\.css[^\"]*\"\s*/>\s*",
    re.I,
)
_STORY_KT_JS_RE = re.compile(
    r"[ \t]*<script src=\"[^\"]*assets/inventions/kt-sidebar-toc-groups\.js[^\"]*\"[^>]*></script>\s*"
    r"(?:[ \t]*<script src=\"[^\"]*assets/inventions/kt-catalog-multi-filter\.js[^\"]*\"[^>]*></script>\s*)?",
    re.I,
)


_STORY_KT_ANY_CSS_RE = re.compile(
    r"[ \t]*<link rel=\"stylesheet\" href=\"[^\"]*assets/inventions/kt-(?:tokens|sidebar-widget|catalog-toolbar)\.css[^\"]*\"\s*/>\s*",
    re.I,
)


def ensure_story_sidebar_toc_assets(markup: str, lang: str = "", rel_path: str = "") -> str:
    """Discovery TOC CSS/JS on Wisdom Stories list and category pages."""
    rel_path = rel_path or infer_html_rel_path(markup, lang)
    if "page-root-home" in markup or rel_path in ("", "index.html"):
        markup = _STORY_KT_CSS_RE.sub("", markup)
        markup = _STORY_KT_ANY_CSS_RE.sub("", markup)
        markup = _STORY_KT_JS_RE.sub("", markup)
        return markup
    if 'class="page-home"' not in markup and 'class="page-category"' not in markup:
        return markup
    depth = _html_asset_depth(markup, rel_path)
    prefix = "../assets/inventions/" if depth <= 1 else "../../assets/inventions/"
    css = (
        f'  <link rel="stylesheet" href="{prefix}kt-tokens.css?v={SITE_ASSET_VERSION}" />\n'
        f'  <link rel="stylesheet" href="{prefix}kt-catalog-toolbar.css?v={SITE_ASSET_VERSION}" />\n'
        f'  <link rel="stylesheet" href="{prefix}kt-sidebar-widget.css?v={SITE_ASSET_VERSION}" />\n'
    )
    js = (
        f'  <script src="{prefix}kt-sidebar-toc-groups.js?v={SITE_ASSET_VERSION}" defer></script>\n'
        f'  <script src="{prefix}kt-catalog-multi-filter.js?v={SITE_ASSET_VERSION}" defer></script>\n'
    )
    if _STORY_KT_CSS_RE.search(markup):
        markup = _STORY_KT_CSS_RE.sub(css, markup, count=1)
    elif "kt-tokens.css" not in markup:
        markup = re.sub(
            r'(<link rel="stylesheet" href="[^"]*assets/site\.css\?v=[^"]+"\s*/>\s*)',
            r"\1" + css,
            markup,
            count=1,
            flags=re.I,
        )
    if _STORY_KT_JS_RE.search(markup):
        markup = _STORY_KT_JS_RE.sub(js, markup, count=1)
    elif "kt-sidebar-toc-groups.js" not in markup:
        markup = re.sub(
            r'([ \t]*<script src="[^"]*assets/site\.js\?v=[^"]+"[^>]*></script>)',
            js + r"\1",
            markup,
            count=1,
            flags=re.I,
        )
    return markup


_STORY_WIDGET_INSERT_RE = re.compile(
    r'(<aside class="story-nav sidebar"[^>]*>\s*<div class="sidebar-widget">\s*'
    r'<div class="widget-head">[\s\S]*?</div>)\s*'
    r'(<div class="widget-body")',
    re.I,
)
_DISC_WIDGET_INSERT_RE = re.compile(
    r'(<div class="sidebar-widget[^"]*" id="inventionsArticlesWidget">\s*'
    r'<div class="widget-head">[\s\S]*?</div>)\s*'
    r'(<div class="widget-body")',
    re.I,
)
_EXPAND_BTN_RE = re.compile(
    r'(<button\b[^>]*data-toc-action="expand-all"[^>]*>)([\s\S]*?)(</button>)',
    re.I,
)
_COLLAPSE_BTN_RE = re.compile(
    r'(<button\b[^>]*data-toc-action="collapse-all"[^>]*>)([\s\S]*?)(</button>)',
    re.I,
)
_BTN_LABEL_RE = re.compile(
    r'(<span\b[^>]*class="[^"]*widget-action-btn__label[^"]*"[^>]*>)([\s\S]*?)(</span>)',
    re.I,
)


def _sidebar_action_labels(lang: str) -> tuple[str, str, str, str, str]:
    expand = html.escape(SIDEBAR_EXPAND_ALL.get(lang, SIDEBAR_EXPAND_ALL["en"]))
    collapse = html.escape(SIDEBAR_COLLAPSE_ALL.get(lang, SIDEBAR_COLLAPSE_ALL["en"]))
    expand_aria = html.escape(SIDEBAR_EXPAND_ALL_ARIA.get(lang, SIDEBAR_EXPAND_ALL_ARIA["en"]))
    collapse_aria = html.escape(SIDEBAR_COLLAPSE_ALL_ARIA.get(lang, SIDEBAR_COLLAPSE_ALL_ARIA["en"]))
    actions_aria = html.escape(SIDEBAR_ACTIONS_ARIA.get(lang, SIDEBAR_ACTIONS_ARIA["en"]))
    if lang == "de":
        expand = html.escape(_german_ui_copy("expand_all", "Alle aufklappen"))
        collapse = html.escape(_german_ui_copy("collapse_all", "Alle einklappen"))
        expand_aria = html.escape(_german_ui_copy("expand_all_aria", "Alle Kategorien aufklappen"))
        collapse_aria = html.escape(_german_ui_copy("collapse_all_aria", "Alle Kategorien einklappen"))
        actions_aria = html.escape(_german_ui_copy("section_controls", "Abschnittssteuerung"))
    return expand, collapse, expand_aria, collapse_aria, actions_aria


def _sidebar_expand_collapse_html(lang: str) -> str:
    expand, collapse, expand_aria, collapse_aria, actions_aria = _sidebar_action_labels(lang)
    return (
        f'<div class="widget-actions" role="group" aria-label="{actions_aria}">'
        f'<div class="widget-actions__views" role="group">'
        f'<button type="button" class="widget-action-btn" data-toc-action="expand-all" '
        f'data-bulk-action="expand" aria-label="{expand_aria}" title="{expand_aria}">'
        f'<span class="widget-action-btn__icon" aria-hidden="true"></span>'
        f'<span class="widget-action-btn__label">{expand}</span></button>'
        f'<button type="button" class="widget-action-btn" data-toc-action="collapse-all" '
        f'data-bulk-action="collapse" aria-label="{collapse_aria}" title="{collapse_aria}">'
        f'<span class="widget-action-btn__icon" aria-hidden="true"></span>'
        f'<span class="widget-action-btn__label">{collapse}</span></button>'
        f"</div></div>"
    )


def _relabel_toc_action_button(markup: str, pattern: re.Pattern, label: str, aria: str) -> str:
    def repl(match: re.Match) -> str:
        open_tag, inner, close = match.group(1), match.group(2), match.group(3)
        if re.search(r'\baria-label="', open_tag, re.I):
            open_tag = re.sub(r'aria-label="[^"]*"', f'aria-label="{aria}"', open_tag, count=1, flags=re.I)
        else:
            open_tag = open_tag[:-1] + f' aria-label="{aria}">'
        if re.search(r'\btitle="', open_tag, re.I):
            open_tag = re.sub(r'title="[^"]*"', f'title="{aria}"', open_tag, count=1, flags=re.I)
        else:
            open_tag = open_tag[:-1] + f' title="{aria}">'
        if _BTN_LABEL_RE.search(inner):
            inner = _BTN_LABEL_RE.sub(rf"\1{label}\3", inner, count=1)
        elif "<span" not in inner:
            inner = label
        return open_tag + inner + close

    return pattern.sub(repl, markup)


def ensure_sidebar_expand_collapse_buttons(markup: str, lang: str) -> str:
    """Expand All / Collapse All under the left-hand item-list header."""
    is_stories = 'class="page-home"' in markup or 'class="page-category"' in markup
    is_discoveries = (
        'id="inventionsArticlesWidget"' in markup
        or 'data-kt-page-id="discoveries-and-inventions"' in markup
    )
    if not is_stories and not is_discoveries:
        return markup

    expand, collapse, expand_aria, collapse_aria, _ = _sidebar_action_labels(lang)
    actions = _sidebar_expand_collapse_html(lang)

    if is_stories and (
        'class="story-nav sidebar"' in markup or 'class="charter-sidebar' in markup
    ):
        if 'data-toc-action="expand-all"' not in markup:
            markup = _STORY_WIDGET_INSERT_RE.sub(rf"\1\n            {actions}\n            \2", markup, count=1)
        markup = _relabel_toc_action_button(markup, _EXPAND_BTN_RE, expand, expand_aria)
        markup = _relabel_toc_action_button(markup, _COLLAPSE_BTN_RE, collapse, collapse_aria)

    if is_discoveries:
        if (
            'id="inventionsArticlesWidget"' in markup
            and 'data-toc-action="expand-all"' not in markup
        ):
            markup = _DISC_WIDGET_INSERT_RE.sub(rf"\1\n{actions}\n\2", markup, count=1)
        markup = _relabel_toc_action_button(markup, _EXPAND_BTN_RE, expand, expand_aria)
        markup = _relabel_toc_action_button(markup, _COLLAPSE_BTN_RE, collapse, collapse_aria)

    return markup


def ensure_site_js_stable_story_spy(js: str) -> str:
    """Keep wrapped breadcrumbs from oscillating the active story on mobile."""
    old = "      return active || visible[0].link;"
    new = '''      // A new breadcrumb can wrap to another line on narrow screens. Its
      // changed sticky height must not switch the spy back to the preceding
      // story, which would shrink the breadcrumb and repeat the cycle.
      const currentIndex = visible.findIndex((entry) => entry.link === lastActiveLink);
      const candidate = active || visible[0].link;
      const candidateIndex = visible.findIndex((entry) => entry.link === candidate);
      if (currentIndex > candidateIndex) {
        const currentTop = visible[currentIndex].el.getBoundingClientRect().top;
        const crumb = document.querySelector(".breadcrumbs");
        const wrapAllowance = crumb ? crumb.getBoundingClientRect().height : 0;
        if (currentTop <= offset + wrapAllowance) return lastActiveLink;
      }
      return candidate;'''
    start = js.find("    const pickActiveStory = () => {")
    end = js.find("    const updateActive =", start)
    if start < 0 or end < 0:
        return js
    return js[:start] + js[start:end].replace(old, new) + js[end:]


def ensure_site_js_i18n_chrome(js: str) -> str:
    old_figure = (
        '      const figureHtml = story.hasImage\n'
        "        ? `\n"
        '    <figure class="story__figure" id="figure-${escapeHtml(story.stem)}">\n'
        '      <button type="button" class="story__figure-open" aria-label="${escapeHtml(story.title)} şəklini böyüt">\n'
        '        <img data-src="illustrations/${escapeHtml(story.stem)}.webp" alt="${escapeHtml(story.title)} illüstrasiyası" loading="lazy" width="1536" height="1024" />\n'
    )
    new_figure = (
        "      const enlargeLabel = escapeHtml(\n"
        '        tUi("enlarge_image", "{title} şəklini böyüt").replace("{title}", story.title || "")\n'
        "      );\n"
        "      const figAlt = escapeHtml(\n"
        '        tUi("illustration_alt", "{title} illüstrasiyası").replace("{title}", story.title || "")\n'
        "      );\n"
        "      const figureHtml = story.hasImage\n"
        "        ? `\n"
        '    <figure class="story__figure" id="figure-${escapeHtml(story.stem)}">\n'
        '      <button type="button" class="story__figure-open" aria-label="${enlargeLabel}">\n'
        '        <img data-src="wisdom-stories/illustrations/${escapeHtml(story.stem)}.webp" alt="${figAlt}" loading="lazy" width="1536" height="1024" />\n'
    )
    if old_figure in js:
        js = js.replace(old_figure, new_figure, 1)
    js = js.replace(
        '<img src="wisdom-stories/illustrations/${escapeHtml(story.stem)}.webp"',
        '<img data-src="wisdom-stories/illustrations/${escapeHtml(story.stem)}.webp"',
    )
    js = js.replace(
        '<img src="illustrations/${escapeHtml(story.stem)}.webp"',
        '<img data-src="illustrations/${escapeHtml(story.stem)}.webp"',
    )
    replacements = (
        (
            'aria-label="Böyüdülmüş illüstrasiya"',
            'aria-label="${tUi("lightbox_illustration", "Böyüdülmüş illüstrasiya")}"',
        ),
        (
            'aria-label="Böyüdülmüş hekayə mətni"',
            'aria-label="${tUi("lightbox_text", "Böyüdülmüş hekayə mətni")}"',
        ),
        (
            'class="illustration-lightbox__close" aria-label="Bağla"',
            'class="illustration-lightbox__close" aria-label="${tUi("close", "Bağla")}"',
        ),
        (
            'class="text-lightbox__close" aria-label="Bağla"',
            'class="text-lightbox__close" aria-label="${tUi("close", "Bağla")}"',
        ),
    )
    for old, new in replacements:
        if old in js:
            js = js.replace(old, new, 1)
    old_hide = (
        '    (root || document).querySelectorAll("[data-story-tts], [data-tools-play-visible]").forEach((el) => {'
    )
    new_hide = (
        '    (root || document).querySelectorAll("[data-story-tts], [data-tools-play-visible], [data-story-tts-note], .story-tts__note").forEach((el) => {'
    )
    if old_hide in js:
        js = js.replace(old_hide, new_hide, 1)
    js = js.replace(
        '    const storiesUrl = listPanel.getAttribute("data-stories-url") || "data/stories.json";\n',
        "",
        1,
    )
    js = js.replace(
        """          return loadCatalogViaScript().catch(() =>
            fetch(storiesUrl).then((res) => {
              if (!res.ok) throw new Error("fetch-failed");
              return res.json();
            })
          );""",
        "          return loadCatalogViaScript();",
        1,
    )
    return js


def _sitemap_nav_label(lang: str) -> str:
    loc = _load_locale(lang)
    label = ((loc.get("ui") or {}).get("sitemap") or {}).get("nav_item")
    if label:
        return str(label)
    return {
        "az": "Saytın xəritəsi",
        "en": "Sitemap",
        "ru": "Карта сайта",
        "ky": "Сайт картасы",
    }.get(lang, "Sitemap")


def _sitemap_nav_href(markup: str) -> str:
    if "page-root-home" in markup:
        return "az/sitemap.html"
    if re.search(r'https://birinci\.cloud/[a-z]{2}/(?:about|authors|categories|discoveries|stories)/', markup):
        return "../sitemap.html"
    if re.search(r'href="\.\./(?:about|categories|discoveries)/', markup):
        return "../sitemap.html"
    if re.search(r'data-lang-page="(?:about|categories|discoveries)/', markup):
        return "../sitemap.html"
    return "sitemap.html"


_ABOUT_NAV_ICONS = {
    "sparkles": (
        '<span class="menu-icon menu-icon--sparkles" aria-hidden="true" '
        'style="--icon-from:#7c5cff;--icon-to:#b44dff;--icon-glow:#a78bfa">'
        '<svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" fill="none" '
        'stroke="#fff" stroke-width="2.15" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z"/>'
        '<path d="M20 3v4"/><path d="M22 5h-4"/><path d="M4 17v2"/><path d="M5 18H3"/>'
        "</svg></span>"
    ),
    "message": (
        '<span class="menu-icon menu-icon--message" aria-hidden="true" '
        'style="--icon-from:#3b82f6;--icon-to:#1d4ed8;--icon-glow:#60a5fa">'
        '<svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" fill="none" '
        'stroke="#fff" stroke-width="2.15" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/></svg></span>'
    ),
    # Legal Information group: one indigo–blue–violet family (distinct steps, same palette).
    "scale": (
        '<span class="menu-icon menu-icon--scale" aria-hidden="true" '
        'style="--icon-from:#6366f1;--icon-to:#4f46e5;--icon-glow:#a5b4fc">'
        '<svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" fill="none" '
        'stroke="#fff" stroke-width="2.15" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/>'
        '<path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/>'
        '<path d="M7 21h10"/><path d="M12 3v18"/>'
        '<path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/></svg></span>'
    ),
    "shield": (
        '<span class="menu-icon menu-icon--shield" aria-hidden="true" '
        'style="--icon-from:#818cf8;--icon-to:#4f46e5;--icon-glow:#c7d2fe">'
        '<svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" fill="none" '
        'stroke="#fff" stroke-width="2.15" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>'
        "</svg></span>"
    ),
    "file": (
        '<span class="menu-icon menu-icon--file" aria-hidden="true" '
        'style="--icon-from:#60a5fa;--icon-to:#2563eb;--icon-glow:#93c5fd">'
        '<svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" fill="none" '
        'stroke="#fff" stroke-width="2.15" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/>'
        '<path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/>'
        '<path d="M16 17H8"/></svg></span>'
    ),
    "cookie": (
        '<span class="menu-icon menu-icon--cookie" aria-hidden="true" '
        'style="--icon-from:#a78bfa;--icon-to:#7c3aed;--icon-glow:#ddd6fe">'
        '<svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" fill="none" '
        'stroke="#fff" stroke-width="2.15" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M12 2a10 10 0 1 0 10 10 4 4 0 0 1-5-5 4 4 0 0 1-5-5"/>'
        '<path d="M8.5 8.5h.01"/><path d="M16 15.5h.01"/><path d="M11.5 14.5h.01"/>'
        "</svg></span>"
    ),
    "landmark": (
        '<span class="menu-icon menu-icon--landmark" aria-hidden="true" '
        'style="--icon-from:#6366f1;--icon-to:#4338ca;--icon-glow:#a5b4fc">'
        '<svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" fill="none" '
        'stroke="#fff" stroke-width="2.15" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M10 18v-7"/><path d="M11.12 2.198a2 2 0 0 1 1.76.006l7.866 3.847c.10.0.0.5-.22.949H3.474c-.53 0-.695-.716-.22-.949z"/>'
        '<path d="M14 18v-7"/><path d="M18 18v-7"/><path d="M3 22h18"/><path d="M6 18v-7"/>'
        "</svg></span>"
    ),
    "users": (
        '<span class="menu-icon menu-icon--users" aria-hidden="true" '
        'style="--icon-from:#0ea5e9;--icon-to:#0369a1;--icon-glow:#7dd3fc">'
        '<svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" fill="none" '
        'stroke="#fff" stroke-width="2.15" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>'
        '<circle cx="9" cy="7" r="4"/>'
        '<path d="M22 21v-2a4 4 0 0 0-3-3.87"/>'
        '<path d="M16 3.13a4 4 0 0 1 0 7.75"/>'
        "</svg></span>"
    ),
}


def _about_nav_copy(lang: str) -> dict:
    labels = _footer_legal_labels(lang)
    loc = _load_locale(lang)
    ui = loc.get("ui") or {}
    about = ui.get("about") or {}
    mission_title = about.get("nav_item") or about.get("page_title") or ""
    mission_desc = (about.get("page_description") or "").strip()
    if len(mission_desc) > 110:
        mission_desc = mission_desc[: mission_desc.rfind(" ", 0, 110)].rstrip(".,;:") + "…"
    from editorial_board_copy import ui_for as editorial_ui_for  # noqa: WPS433

    editorial = editorial_ui_for(lang)
    editorial_title = editorial.get("nav_item") or editorial.get("page_title") or ""
    editorial_desc = (editorial.get("page_description") or "").strip()
    if len(editorial_desc) > 110:
        editorial_desc = (
            editorial_desc[: editorial_desc.rfind(" ", 0, 110)].rstrip(".,;:") + "…"
        )
    group_title = str(ui.get("nav_legal_group") or ABOUT_LEGAL_GROUP_TITLE.get(lang) or "Legal")
    privacy = labels.get("footer_privacy") or ""
    terms = labels.get("footer_terms") or ""
    cookies = labels.get("footer_cookies") or ""
    imprint = labels.get("footer_imprint") or ""
    connector = ABOUT_LEGAL_AND.get(lang, "and")
    group_desc = f"{privacy}, {terms}, {cookies} {connector} {imprint}".strip()
    from legal_copy import page_for  # noqa: WPS433

    def _lead(slug: str) -> str:
        try:
            return str(page_for(lang, slug).get("lead") or "")
        except (KeyError, TypeError):
            return ""

    return {
        "summary": about.get("kicker") or "",
        "mission_title": mission_title,
        "mission_desc": mission_desc,
        "editorial_title": editorial_title,
        "editorial_desc": editorial_desc,
        "feedback_title": labels.get("footer_feedback") or "",
        "feedback_desc": _lead("feedback"),
        "legal_title": group_title,
        "legal_desc": group_desc,
        "privacy_title": privacy,
        "privacy_desc": _lead("privacy-notice"),
        "terms_title": terms,
        "terms_desc": _lead("terms-of-use"),
        "cookies_title": cookies,
        "cookies_desc": _lead("cookie-policy"),
        "imprint_title": imprint,
        "imprint_desc": _lead("legal-notice"),
    }


def _about_nav_link(href: str, nav_id: str, icon: str, title: str, desc: str = "") -> str:
    extra = ""
    if desc:
        extra = f'<span class="nav-dropdown-link-desc">{html.escape(desc)}</span>'
    return (
        f'<a class="nav-dropdown-link" href="{html.escape(href, quote=True)}" data-nav-id="{nav_id}">'
        f"{icon}<span class=\"nav-dropdown-link-copy\">"
        f'<span class="nav-dropdown-link-title">{html.escape(title)}</span>{extra}'
        f"</span></a>"
    )


def _build_about_nav_dropdown(markup: str, lang: str, rel_path: str = "") -> str:
    copy = _about_nav_copy(lang)
    prefix = _legal_href_prefix(rel_path or infer_html_rel_path(markup, lang), lang)
    mission_href = f"{prefix}about/mission-vision-values.html"
    if lang == "de" and not (ROOT / "de" / "about" / "mission-vision-values.html").is_file():
        # Older German trees linked About to English until the DE page shipped.
        prefix = f"{_rel_depth_prefix(rel_path or infer_html_rel_path(markup, lang))}en/"
        mission_href = f"{prefix}about/mission-vision-values.html"
    nested_links = []
    nested_icons = {
        "privacy-notice.html": "shield",
        "terms-of-use.html": "file",
        "cookie-policy.html": "cookie",
        "legal-notice.html": "landmark",
    }
    nested_ids = {
        "privacy-notice.html": ("privacy", "privacy_title", "privacy_desc"),
        "terms-of-use.html": ("terms", "terms_title", "terms_desc"),
        "cookie-policy.html": ("cookies", "cookies_title", "cookies_desc"),
        "legal-notice.html": ("imprint", "imprint_title", "imprint_desc"),
    }
    legal_block = ""
    if locale_shows_legal():
        for filename in ABOUT_LEGAL_NESTED_FILES:
            nav_id, title_key, desc_key = nested_ids[filename]
            nested_links.append(
                _about_nav_link(
                    (f"{_legal_href_prefix(rel_path, lang)}{filename}" if lang == "de" and (ROOT / lang / filename).is_file() else f"{prefix}{filename}"),
                    nav_id,
                    _ABOUT_NAV_ICONS[nested_icons[filename]],
                    copy[title_key],
                    copy[desc_key],
                )
            )
        legal_block = (
            '<div class="nav-dropdown--nested nav-dropdown--has-mega" data-nav-legal-group '
            'data-nav-branch="legal">\n'
            '            <button type="button" class="nav-dropdown-toggle" aria-expanded="false" '
            'aria-controls="about-legal-panel" data-nav-mega-toggle>\n'
            f"              {_ABOUT_NAV_ICONS['scale']}\n"
            '              <span class="nav-dropdown-toggle__copy">\n'
            f'                <span class="nav-dropdown-link-title">{html.escape(copy["legal_title"])}</span>\n'
            f'                <span class="nav-dropdown-link-desc">{html.escape(copy["legal_desc"])}</span>\n'
            "              </span>\n"
            '              <span class="nav-dropdown-caret" aria-hidden="true"></span>\n'
            "            </button>\n"
            '            <div class="nav-dropdown-panel nav-dropdown-panel--mega" id="about-legal-panel" '
            'role="menu">\n'
            f'              <div class="nav-mega-links">{"".join(nested_links)}</div>\n'
            "            </div>\n"
            "          </div>"
        )
    editorial_href = f"{prefix}about/editorial-board.html"
    # Sitemap stays a top-nav item only (data-nav-sitemap); not duplicated here.
    links = (
        _about_nav_link(
            mission_href,
            "mission",
            _ABOUT_NAV_ICONS["sparkles"],
            copy["mission_title"],
            copy["mission_desc"],
        )
        + _about_nav_link(
            editorial_href,
            "editorial-board",
            _ABOUT_NAV_ICONS["users"],
            copy["editorial_title"],
            copy["editorial_desc"],
        )
        + legal_block
    )  # Legal group is omitted when locale_shows_legal() is false.
    return (
        '<details class="nav-dropdown nav-dropdown--about">'
        '<summary class="nav-dropdown__summary">'
        f"{_ICON_INFO}<span>{html.escape(copy['summary'])}</span></summary>"
        '<div class="nav-dropdown-panel nav-dropdown-panel--about">'
        f'<div class="nav-mega-links nav-mega-links--about">{links}</div>'
        "</div></details>"
    )


def ensure_about_nav(markup: str, lang: str, rel_path: str = "") -> str:
    """Rebuild About and place Feedback beside it in the primary navigation."""
    if "nav-dropdown--about" not in markup:
        return markup
    markup = re.sub(r'<a\b[^>]*\bdata-nav-feedback\b[^>]*>[\s\S]*?</a>', '', markup)
    prefix = _legal_href_prefix(rel_path or infer_html_rel_path(markup, lang), lang)
    active = ' aria-current="page"' if rel_path.endswith('/feedback.html') else ''
    if lang == "de" and not (ROOT / "de/feedback.html").is_file():
        prefix = f"{_rel_depth_prefix(rel_path or infer_html_rel_path(markup, lang))}en/"
    feedback = (
        f'<a class="primary-nav__link" href="{prefix}feedback.html" data-nav-id="feedback" data-nav-feedback{active}>'
        f'{_ABOUT_NAV_ICONS["message"]}<span>{html.escape(_about_nav_copy(lang)["feedback_title"])}</span></a>'
    )
    block = _build_about_nav_dropdown(markup, lang, rel_path) + feedback
    return _replace_balanced_details(markup, "nav-dropdown--about", block)


def ensure_sitemap_nav_link(markup: str, lang: str) -> str:
    """Add or refresh the top-navbar Sitemap item."""
    active = (
        " is-active"
        if "page-sitemap" in markup or 'data-lang-page="sitemap.html"' in markup
        else ""
    )
    href = _sitemap_nav_href(markup)
    label = html.escape(_sitemap_nav_label(lang))
    link = (
        f'<a class="primary-nav__link{active}" href="{href}" data-nav-sitemap>'
        f"{_SITEMAP_NAV_ICON}<span>{label}</span></a>"
    )
    if _SITEMAP_NAV_RE.search(markup):
        return _SITEMAP_NAV_RE.sub(link, markup, count=1)
    if _ABOUT_DETAILS_RE.search(markup):
        return _ABOUT_DETAILS_RE.sub(rf"\1{link}", markup, count=1)

    def _append(match: re.Match[str]) -> str:
        return f"{match.group(1)}{match.group(2).rstrip()}{link}\n{match.group(3)}"

    return re.sub(
        r'(<nav class="primary-nav"[^>]*>)([\s\S]*?)(</nav>)',
        _append,
        markup,
        count=1,
        flags=re.I,
    )


HELP_NAV_LABELS = {"az": "Kömək", "de": "Hilfe", "en": "Help", "ky": "Жардам", "ru": "Помощь"}


def ensure_help_nav_link(markup: str, lang: str, rel_path: str = "") -> str:
    """Keep Help last in the primary menu, with a locale-relative manual link."""
    markup = re.sub(r'<a\b[^>]*\bdata-nav-help\b[^>]*>[\s\S]*?</a>', '', markup)
    prefix = _legal_href_prefix(rel_path or infer_html_rel_path(markup, lang), lang)
    link = (
        f'<a class="primary-nav__link" href="{prefix}user-manual.html" data-nav-help>'
        '<span class="menu-icon menu-icon--help" aria-hidden="true" '
        'style="--icon-from:#38bdf8;--icon-to:#0369a1;--icon-glow:#7dd3fc">'
        '<svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="#fff" stroke-width="2.15" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 0 1 5 0c0 2-2.5 2-2.5 4M12 16h.01"/></svg></span>'
        f'<span>{HELP_NAV_LABELS.get(lang, "Help")}</span></a>'
    )
    return re.sub(r'(<nav class="primary-nav"[^>]*>)([\s\S]*?)(</nav>)',
                  lambda m: m[1] + m[2].rstrip() + link + '\n' + m[3], markup, count=1)


def hide_empty_top_nav(html: str) -> str:
    """Strip unfinished top-nav sections (science, arts, figures, support)."""
    if HIDE_TOP_NAV.get("science"):
        html = _remove_balanced_details(html, "nav-dropdown--science")
    if HIDE_TOP_NAV.get("arts"):
        html = _remove_balanced_details(html, "nav-dropdown--arts")

    def _keep_or_drop(match: re.Match[str]) -> str:
        block = match.group(0)
        if HIDE_TOP_NAV.get("figures") and "menu-icon--landmark" in block:
            return ""
        if HIDE_TOP_NAV.get("support") and "menu-icon--hand-heart" in block:
            return ""
        return block

    if HIDE_TOP_NAV.get("figures") or HIDE_TOP_NAV.get("support"):
        html = _TOP_NAV_DISABLED_LINK_RE.sub(_keep_or_drop, html)
    return html


def _strip_balanced_div(html: str, open_at: int) -> str:
    if open_at < 0 or not html.startswith("<div", open_at):
        return html
    depth = 0
    pos = open_at
    while pos < len(html):
        if html.startswith("<div", pos):
            depth += 1
            gt = html.find(">", pos)
            pos = len(html) if gt < 0 else gt + 1
            continue
        if html.startswith("</div>", pos):
            depth -= 1
            pos += 6
            if depth == 0:
                while pos < len(html) and html[pos] in " \t\r\n":
                    pos += 1
                return html[:open_at] + html[pos:]
            continue
        pos += 1
    return html


def strip_pagination_control(html: str) -> str:
    """Remove the stories/Discoveries batch pager and ignore leftover page-size prefs."""
    marker = 'class="tools-bar__field tools-bar__batch"'
    while True:
        idx = html.find(marker)
        if idx < 0:
            break
        open_at = html.rfind("<div", 0, idx + 1)
        if open_at < 0:
            break
        html = _strip_balanced_div(html, open_at)
    html = re.sub(
        r"    var page = rows;\n"
        r"    var sizeEl = document\.querySelector\('\[data-tools=\"home\"\] \[data-home-batch-size\]'\);"
        r"[\s\S]*?    page = allMode \? rows : rows\.slice\(0, pageSize\);\n",
        "    var page = rows;\n",
        html,
        count=1,
    )
    return html


_FIGURE_ARIA_AZ_RE = re.compile(r'aria-label="([^"]+) şəklini böyüt"')
_FIGURE_ALT_AZ_RE = re.compile(r'alt="([^"]+) illüstrasiyası"')


def _story_figure_i18n(lang: str) -> tuple[str, str]:
    path = TOOLS / "locales" / f"{lang}.json"
    enlarge = "{title} şəklini böyüt"
    alt = "{title} illüstrasiyası"
    if lang == "de":
        enlarge = "Illustration zu {title} vergrößern"
        alt = "Illustration zu {title}"
    if path.is_file():
        data = json.loads(path.read_text(encoding="utf-8"))
        ui = data.get("ui") or {}
        enlarge = ui.get("enlarge_image") or enlarge
        alt = ui.get("illustration_alt") or alt
    return enlarge, alt


def localize_story_figure_labels(markup: str, lang: str) -> str:
    enlarge, alt = _story_figure_i18n(lang)

    def aria_sub(match: re.Match[str]) -> str:
        return f'aria-label="{enlarge.replace("{title}", match.group(1))}"'

    def alt_sub(match: re.Match[str]) -> str:
        return f'alt="{alt.replace("{title}", match.group(1))}"'

    markup = _FIGURE_ARIA_AZ_RE.sub(aria_sub, markup)
    markup = _FIGURE_ALT_AZ_RE.sub(alt_sub, markup)
    return markup


_LANG_SWITCHER_META = {
    code: (str(row.get("label") or code.upper()), str(row.get("name") or code))
    for code, row in _LANGUAGE_META.items()
}
_LANG_SWITCHER_NAV_RE = re.compile(
    r'<nav\s+class="lang-switcher(?:\s+lang-switcher--pills)?"[^>]*>[\s\S]*?</nav>',
    re.I,
)


def _rel_depth_prefix(rel_path: str) -> str:
    parts = Path(str(rel_path).replace("\\", "/")).parts
    depth = max(0, len(parts) - 1)
    return "../" * depth


def _locale_target_available(lang: str, rest: str) -> bool:
    """Partial locales advertise only pages that exist on disk.

    Full locales retain the established switch/hreflang behavior (may list
    planned siblings). For scoped locales such as German, any real file — wisdom,
    about, legal, feedback — is available once published.
    """
    sections = _LANGUAGE_META.get(lang, {}).get("available_sections")
    page = rest.split("?", 1)[0].split("#", 1)[0]
    if (ROOT / lang / page).is_file():
        return True
    if sections is None:
        return True
    return False


def _sibling_lang_href(rel_path: str, target_lang: str) -> str:
    parts = list(Path(str(rel_path).replace("\\", "/")).parts)
    if not parts or parts[0] not in LIVE_LANGS:
        return f"../{target_lang}/index.html"
    rest = "/".join(parts[1:])
    return f"{_rel_depth_prefix(rel_path)}{target_lang}/{rest}"


def ensure_lang_switcher_dropdown(markup: str, lang: str, rel_path: str = "") -> str:
    """Restore the classic header language dropdown (toggle + menu)."""
    if not _LANG_SWITCHER_NAV_RE.search(markup):
        return markup
    code = (lang or "az").lower()[:2]
    if code not in LIVE_LANGS:
        code = "az"
    resolved = rel_path or infer_html_rel_path(markup, code)
    label = "Language"
    if code == "de":
        label = "Sprache"
    try:
        label = str((_load_locale(code).get("ui") or {}).get("lang_switcher_label") or label)
    except (OSError, json.JSONDecodeError, TypeError, KeyError):
        pass
    prefix = _rel_depth_prefix(resolved) if resolved else "../"
    short, title = _LANG_SWITCHER_META[code]
    options: list[str] = []
    parts = resolved.replace("\\", "/").lstrip("/").split("/", 1)
    target_page = parts[1] if len(parts) == 2 and parts[0] in LIVE_LANGS else "index.html"
    for other in sorted(LIVE_LANGS):
        o_short, o_title = _LANG_SWITCHER_META[other]
        exists = (ROOT / other / target_page).is_file()
        href = f"{prefix}{other}/{target_page if exists else 'index.html'}"
        flag = f"{prefix}flags/{other}.svg"
        selected = "true" if other == code else "false"
        options.append(
            f'<a class="lang-switcher__option" role="option" href="{html.escape(href, quote=True)}" '
            f'hreflang="{other}" data-lang="{other}" data-lang-target="{html.escape(href, quote=True)}" aria-selected="{selected}" '
            f'title="{html.escape(o_title)}">'
            f'<img class="lang-switcher__flag" src="{html.escape(flag, quote=True)}" '
            f'alt="" width="20" height="14" decoding="async" /><span>{o_short}</span></a>'
        )
    flag_cur = f"{prefix}flags/{code}.svg"
    nav = (
        f'<nav class="lang-switcher" aria-label="{html.escape(label)}">'
        f'<button type="button" class="lang-switcher__toggle" aria-expanded="false" '
        f'aria-haspopup="listbox" aria-controls="lang-switcher-menu" title="{html.escape(title)}">'
        f'<img class="lang-switcher__flag" src="{html.escape(flag_cur, quote=True)}" '
        f'alt="" width="20" height="14" decoding="async" />'
        f'<span class="lang-switcher__name">{short}</span>'
        f'<span class="lang-switcher__caret" aria-hidden="true"></span></button>'
        f'<div class="lang-switcher__menu" id="lang-switcher-menu" role="listbox" '
        f'popover="manual" hidden>'
        + "".join(options)
        + "</div></nav>"
    )
    return _LANG_SWITCHER_NAV_RE.sub(nav, markup, count=1)


# Back-compat alias (pills belong on story headers, not the top nav)
ensure_lang_switcher_pills = ensure_lang_switcher_dropdown


def patch_emitted_html(
    html: str, lang: str, *, inventions: bool = False, rel_path: str = ""
) -> str:
    from story_note_markup import restore_story_note_classes

    html = restore_story_note_classes(html)
    # The scoped German builder owns exact DOCX text, verified counterparts and
    # English fallbacks for unavailable sections. Legacy full-site navigation
    # restoration would replace them with nonexistent German legal/about URLs.
    # Rebuild these pages through build_website.py --german-wisdom instead.
    if lang == "de" and 'data-wisdom-generator="german-docx"' in html:
        # Safe chrome only: refresh labels/stamps without replacing DE story bodies.
        # About/legal/help pages now exist under de/, so localized nav copy is safe.
        rel_path = rel_path or infer_html_rel_path(html, lang, inventions=inventions)
        html = ensure_about_nav(html, lang, rel_path=rel_path)
        html = ensure_sitemap_nav_link(html, lang)
        html = ensure_help_nav_link(html, lang, rel_path)
        html = ensure_stories_hero_html(html, lang)
        html = ensure_footer_creator_credit(html, lang)
        html = ensure_breadcrumb_home_href(html)
        html = strip_data_audio(html, lang)
        html = ensure_story_listen_markup(html, lang)
        html = strip_tools_bar_listen_page(html)
        html = strip_google_fonts(html)
        html = pin_asset_versions(html)
        from legal_visibility import ensure_dev_legal_markers  # noqa: WPS433

        html = ensure_dev_legal_markers(html)
        return html
    rel_path = rel_path or infer_html_rel_path(html, lang, inventions=inventions)
    html = hide_empty_top_nav(html)
    html = ensure_discoveries_nav_link(html, lang)
    html = ensure_about_nav(html, lang, rel_path=rel_path)
    html = ensure_sitemap_nav_link(html, lang)
    html = ensure_help_nav_link(html, lang, rel_path)
    html = ensure_page_jump_html(html, lang)
    html = ensure_literature_submenu(html, lang)
    html = ensure_literature_nav_label(html, lang)
    html = ensure_stories_inventions_chrome(html)
    html = ensure_lang_switcher_dropdown(html, lang, rel_path=rel_path)
    html = ensure_footer_about_html(html, lang)
    html = ensure_footer_qr_html(html, lang, rel_path=rel_path)
    html = ensure_footer_contact_html(html, lang)
    html = ensure_footer_legal_nav(html, lang, rel_path=rel_path)
    html = ensure_footer_logo_link(html)
    html = ensure_footer_creator_credit(html, lang)
    html = ensure_brand_home_href(html)
    html = ensure_info_page_breadcrumbs(html, lang, rel_path=rel_path)
    html = ensure_breadcrumb_home_href(html)
    html = ensure_stories_hero_html(html, lang)
    html = ensure_about_hero_html(html, lang)
    if inventions or "ocaq-video" in html or "inventions-entry" in html:
        if DISABLE_DISCOVERY_VIDEOS:
            html = strip_ocaq_videos(html)
        html = ensure_discoveries_hero_html(html, lang)
        html = ensure_discoveries_page_layout(html)
        html = ensure_discoveries_heading_order(html)
        html = strip_unused_inventions_scripts(html)
        html = slim_discoveries_search(html)
        html = fix_ky_illustration_prefix(html, lang)
        html = strip_invention_icon_captions(html)
        html = relocate_invention_period_lines(html)
    html = strip_data_audio(html, lang)
    html = localize_story_figure_labels(html, lang)
    html = ensure_story_listen_markup(html, lang)
    html = strip_tools_bar_listen_page(html)
    html = ensure_story_toolbar_list_controls(html, lang)
    html = ensure_book_view_link(html, lang, rel_path)
    html = ensure_inventions_toolbar_list_controls(html, lang)
    html = strip_google_fonts(html)
    html = strip_stories_json_refs(html)
    html = ensure_shared_site_js_tags(html, lang, rel_path)
    html = ensure_story_sidebar_toc_assets(html, lang, rel_path)
    html = ensure_sidebar_expand_collapse_buttons(html, lang)
    html = strip_pagination_control(html)
    html = pin_asset_versions(html)
    if rel_path.endswith("/index.html") and 'class="page-home"' in html:
        html = dedupe_home_apply_view(html)
    html = ensure_seo_head(html, lang, rel_path)
    html = rewrite_content_media_paths(html)
    html = dehydrate_story_illustrations(html)
    # Re-apply after later rewrites that may rebuild crumbs with bare index.html.
    html = ensure_breadcrumb_home_href(html)
    from legal_visibility import ensure_dev_legal_markers  # noqa: WPS433

    html = ensure_dev_legal_markers(html)
    return html


def update_locale_discoveries_descriptions() -> None:
    for lang, text in DISCOVERIES_HERO.items():
        path = TOOLS / "locales" / f"{lang}.json"
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        inv = data.setdefault("ui", {}).setdefault("inventions", {})
        if inv.get("page_description") != text:
            inv["page_description"] = text
            path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )


def apply_shared_assets() -> None:
    from story_note_markup import restore_shared_note_styles

    update_locale_search_fail()
    css_path = ROOT / "assets" / "site.css"
    css_path.write_text(restore_shared_note_styles(ensure_site_css_chrome(css_path.read_text(encoding="utf-8"))), encoding="utf-8")
    bridge_path = ROOT / "assets" / "inventions" / "inventions-bridge.css"
    if bridge_path.is_file():
        bridge_path.write_text(
            stamp_css_image_urls(bridge_path.read_text(encoding="utf-8")),
            encoding="utf-8",
        )

    shared_path = ROOT / "assets" / "site.js"
    shared_src = ""
    az_js = ROOT / "az" / "assets" / "site.js"
    if az_js.is_file():
        shared_src = az_js.read_text(encoding="utf-8")
    elif shared_path.is_file():
        shared_src = shared_path.read_text(encoding="utf-8")
    if shared_src:
        _i18n, rest = split_site_js_i18n(shared_src)
        rest = ensure_site_js_go_to_bottom(rest)
        rest = ensure_site_js_search(rest)
        rest = ensure_site_js_i18n_chrome(rest)
        rest = ensure_site_js_stable_story_spy(rest)
        rest = rewrite_content_media_paths(rest)
        shared_path.write_text(rest, encoding="utf-8")

    for lang in LIVE_LANGS:
        loc_path = ROOT / lang / "assets" / "site.js"
        if loc_path.is_file():
            # Prefer extracting an embedded blob when present, then always fall
            # through to locale JSON so truncated stubs cannot leave i18n.js missing.
            js = loc_path.read_text(encoding="utf-8")
            js = _replace_i18n_index_failed(js, lang)
            js = sync_site_js_i18n_blob(js, lang)
            i18n_line, _rest = split_site_js_i18n(js)
            if i18n_line:
                i18n_path = ROOT / lang / "assets" / "i18n.js"
                i18n_path.parent.mkdir(parents=True, exist_ok=True)
                i18n_path.write_text(i18n_line, encoding="utf-8")
            loc_path.unlink(missing_ok=True)
        # Locale JSON is authoritative — always (re)write {lang}/assets/i18n.js.
        write_lang_i18n_from_locale(lang)
        leftover = ROOT / lang / "assets" / "site.js"
        if leftover.is_file():
            leftover.unlink(missing_ok=True)

_BREADCRUMBS_RE = re.compile(
    r"[ \t]*<nav class=\"breadcrumbs\"[\s\S]*?</nav>\s*",
    re.I,
)


def _home_crumb_label(lang: str) -> str:
    return str(_load_locale(lang).get("home_crumb") or "Home")


def _about_kicker_label(lang: str) -> str:
    about = (_load_locale(lang).get("ui") or {}).get("about") or {}
    return str(about.get("kicker") or "About")


def _legal_group_crumb_label(lang: str) -> str:
    ui = _load_locale(lang).get("ui") or {}
    return str(
        ui.get("nav_legal_group")
        or ui.get("legal_crumb")
        or ABOUT_LEGAL_GROUP_TITLE.get(lang)
        or "Legal information"
    )


def _info_page_filename(html: str, rel_path: str) -> str:
    page = _LANG_PAGE_RE.search(html)
    if page:
        return Path(page.group(1).replace("\\", "/")).name
    posix = Path(str(rel_path or "").replace("\\", "/")).as_posix()
    return posix.rsplit("/", 1)[-1] if posix else ""


def _info_crumb_home_href(rel_path: str) -> str:
    """Site-root Home href for a locale HTML path (e.g. en/sitemap.html → ../index.html)."""
    parts = Path(str(rel_path or "").replace("\\", "/")).parts
    depth = max(0, len(parts) - 1)
    return f"{'../' * depth}index.html" if depth else "index.html"


def ensure_info_page_breadcrumbs(html: str, lang: str, rel_path: str = "") -> str:
    """Keep sticky crumbs aligned with primary-nav IA.

    Feedback and Sitemap are top-level nav items (Home → Page).
    Nested legal docs stay under About → Legal group.
    """
    if 'class="breadcrumbs"' not in html:
        return html
    filename = _info_page_filename(html, rel_path)
    home = _home_crumb_label(lang)
    about = _about_kicker_label(lang)
    home_href = _info_crumb_home_href(rel_path or infer_html_rel_path(html, lang))
    items: list[tuple[str | None, str, bool]] | None = None
    if filename == "feedback.html":
        from legal_copy import page_for  # noqa: WPS433

        try:
            page_title = str(page_for(lang, "feedback").get("title") or "")
        except (KeyError, TypeError):
            page_title = ""
        if not page_title:
            return html
        items = [
            (home_href, home, False),
            (None, page_title, True),
        ]
    elif filename in ABOUT_LEGAL_NESTED_FILES:
        from legal_copy import page_for  # noqa: WPS433

        slug = filename.replace(".html", "")
        try:
            page_title = str(page_for(lang, slug).get("title") or "")
        except (KeyError, TypeError):
            page_title = ""
        if not page_title:
            return html
        items = [
            (home_href, home, False),
            ("about/mission-vision-values.html", about, False),
            (None, _legal_group_crumb_label(lang), False),
            (None, page_title, True),
        ]
    elif filename == "editorial-board.html" or "page-editorial-board" in html:
        # Before the page-legal catch-all: Editorial Board reuses legal-hero CSS.
        from editorial_board_copy import ui_for as editorial_ui_for  # noqa: WPS433

        title = str(editorial_ui_for(lang).get("page_title") or "")
        if not title:
            return html
        items = [
            (home_href, home, False),
            (None, about, False),
            (None, title, True),
        ]
    elif filename in LEGAL_HTML_FILES or "page-legal" in html:
        # Unknown legal slug — leave authored crumbs alone.
        return html
    elif "page-sitemap" in html or filename == "sitemap.html":
        loc = _load_locale(lang)
        title = str(((loc.get("ui") or {}).get("sitemap") or {}).get("page_title") or "Sitemap")
        items = [
            (home_href, home, False),
            (None, title, True),
        ]
    elif "page-about" in html or filename == "mission-vision-values.html":
        about_ui = (_load_locale(lang).get("ui") or {}).get("about") or {}
        title = str(about_ui.get("page_title") or about_ui.get("nav_item") or "")
        if not title:
            return html
        items = [
            (home_href, home, False),
            (None, about, False),
            (None, title, True),
        ]
    else:
        return html
    crumbs = render_breadcrumbs_nav(items, lang)
    if _BREADCRUMBS_RE.search(html):
        return _BREADCRUMBS_RE.sub(crumbs, html, count=1)
    return html


_INTRO_RE = re.compile(
    r"<section class=\"intro\">[\s\S]*?</section>",
    re.I,
)
_HOME_INLINE_SCRIPT_RE = re.compile(
    r"[ \t]*<script>\s*\(function \(\) \{[\s\S]*?</script>\s*",
    re.I,
)
_CATEGORIES_SECTION_RE = re.compile(
    r"[ \t]*<section id=\"kateqoriyalar\"[\s\S]*?</section>\s*",
    re.I,
)
# Root gateway is not a story browser — drop the AZ home tools bar when cloning chrome.
_PAGE_TOOLBAR_RE = re.compile(
    r"[ \t]*<div class=\"page-toolbar\"[^>]*>[\s\S]*?</div>\s*(?=<main\b)",
    re.I,
)

ROOT_HOME_ASSET_VERSION = SITE_ASSET_VERSION

# Every available language translates the same root landing page in place.
ROOT_ENTRY_LANGS = tuple(sorted(_LANGUAGE_META))
ROOT_CHROME_UI_KEYS = (
    "skip_to_content",
    "open_menu",
    "close_menu",
    "main_menu",
    "lang_switcher_label",
    "sign_in",
    "sign_up",
    "sign_out",
    "auth_email",
    "auth_first_name",
    "auth_last_name",
    "auth_password",
    "auth_display_name",
    "auth_lead_login",
    "auth_lead_register",
    "auth_close",
    "auth_forgot",
    "auth_have_account",
    "auth_need_account",
    "auth_account",
    "settings",
    "settings_lead",
    "settings_save",
    "settings_saved",
    "settings_delete",
    "settings_delete_lead",
    "settings_delete_confirm",
    "settings_delete_forever",
    "settings_delete_cancel",
    "pref_view_stories",
    "pref_view_category",
    "pref_view_discoveries",
    "pref_view_list",
    "pref_view_cards",
    "pref_hide_images",
    "pref_hide_texts",
    "pref_verified",
    "pref_unverified",
    "pref_locale",
    "auth_no_account",
    "auth_create_account",
    "auth_bad_password",
    "auth_need_signin",
    "auth_photo",
    "auth_photo_hint",
    "search",
    "search_aria",
    "global_search",
    "global_search_toggle",
    "global_search_title_attr",
    "close_search",
    "close",
    "enlarge_image",
    "illustration_alt",
    "lightbox_illustration",
    "lightbox_text",
    "search_stories_label",
    "search_stories_placeholder",
    "search_filter_label",
    "search_results_count",
    "clear_search_filter",
    "go_to_bottom",
    "back_to_top",
    "footer_contact",
    "footer_phone",
    "footer_address",
    "footer_email",
    "footer_website",
    "footer_build",
    "footer_rights_reserved",
    "site_description",
)

ROOT_ENTRY_SECTION_LABEL = {
    "de": "Hauptbereiche",
    "az": "Əsas bölmələr",
    "en": "Main sections",
    "ru": "Основные разделы",
    "ky": "Негизги бөлүмдөр",
}

_ICON_LAYERS = (
    '<span class="menu-icon menu-icon--layers" aria-hidden="true" '
    'style="--icon-from:#38bdf8;--icon-to:#0369a1;--icon-glow:#7dd3fc">'
    '<svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" '
    'fill="none" stroke="#fff" stroke-width="2.15" stroke-linecap="round" '
    'stroke-linejoin="round"><path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83z"/>'
    '<path d="M2 12a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 12"/>'
    '<path d="M2 17a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 17"/></svg></span>'
)
_ICON_LIGHTBULB = (
    '<span class="menu-icon menu-icon--lightbulb" aria-hidden="true" '
    'style="--icon-from:#fbbf24;--icon-to:#f97316;--icon-glow:#fcd34d">'
    '<svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" '
    'fill="none" stroke="#fff" stroke-width="2.15" stroke-linecap="round" '
    'stroke-linejoin="round"><path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/>'
    '<path d="M9 18h6"/><path d="M10 22h4"/></svg></span>'
)
_ICON_INFO = (
    '<span class="menu-icon menu-icon--info" aria-hidden="true" '
    'style="--icon-from:#3b82f6;--icon-to:#1d4ed8;--icon-glow:#93c5fd">'
    '<svg class="menu-icon__svg" viewBox="0 0 24 24" width="18" height="18" '
    'fill="none" stroke="#fff" stroke-width="2.15" stroke-linecap="round" '
    'stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/>'
    '<path d="M12 8h.01"/></svg></span>'
)

_ROOT_ENTRY_SCRIPT = """\
(function () {
  var body = document.body;
  if (!body || !body.classList.contains("page-root-home")) return;
  var dataEl = document.getElementById("root-entry-i18n");
  if (!dataEl) return;
  var pack;
  try {
    pack = JSON.parse(dataEl.textContent || "{}");
  } catch (_) {
    return;
  }
  var langs = Object.keys(pack);
  function musiciansHrefForEnv(prodHref) {
    var host = String((typeof location !== "undefined" && location.hostname) || "").toLowerCase();
    var local = host === "localhost" || host === "127.0.0.1" || host === "[::1]" || host === "::1";
    return local ? "http://127.0.0.1:8879/" : (prodHref || "https://mircavad.birinci.cloud/");
  }
  function normLang(code) {
    return langs.indexOf(code) >= 0 ? code : "az";
  }
  function readLang() {
    try {
      var stored = localStorage.getItem("birinci-lang");
      if (stored && langs.indexOf(stored) >= 0) return stored;
    } catch (_) {}
    return "az";
  }
  function applyLang(code) {
    code = normLang(code);
    var L = pack[code] || pack.az;
    if (!L) return;
    document.documentElement.lang = code;
    body.setAttribute("data-lang", code);
    if (L.page_title) {
      document.title = L.page_title;
      var ogTitle = document.querySelector('meta[property="og:title"]');
      if (ogTitle) ogTitle.setAttribute("content", L.page_title);
      var twTitle = document.querySelector('meta[name="twitter:title"]');
      if (twTitle) twTitle.setAttribute("content", L.page_title);
    }
    document.querySelectorAll("[data-root-entry]").forEach(function (link) {
      var key = link.getAttribute("data-root-entry");
      var card = L.cards && L.cards[key];
      if (!card) return;
      link.href = card.href;
      var title = link.querySelector(".card-title");
      var desc = link.querySelector(".card-desc");
      if (title) title.textContent = card.title || "";
      if (desc) desc.textContent = card.desc || "";
    });
    var sectionTitle = document.getElementById("root-entry-title");
    if (sectionTitle && L.section_label) sectionTitle.textContent = L.section_label;
    var tagline = document.querySelector(".intro__tagline");
    if (tagline && L.hero_lead) tagline.textContent = L.hero_lead;
    var lead = document.querySelector(".intro__lead");
    if (lead && L.intro_lead) lead.textContent = L.intro_lead;
    var source = document.querySelector(".intro__source-text");
    if (source && L.intro_source) {
      var srcLines = String(L.intro_source).split(/\\n+/).map(function (line) {
        return String(line || "").trim();
      }).filter(Boolean);
      source.textContent = "";
      srcLines.forEach(function (line) {
        var row = document.createElement("span");
        row.className = "intro__source-line";
        row.textContent = line;
        source.appendChild(row);
      });
    }
    var crumb = document.querySelector(".breadcrumbs [aria-current='page'] span")
      || document.querySelector(".breadcrumbs__item span");
    if (crumb && L.home_crumb) crumb.textContent = L.home_crumb;
    var footerAbout = document.querySelector(".footer-about");
    if (footerAbout && L.footer_about) footerAbout.textContent = L.footer_about;
    var footerCreator = document.querySelector(".footer-creator");
    if (footerCreator && L.footer_creator_credit) {
      footerCreator.textContent = L.footer_creator_credit;
      footerCreator.setAttribute("lang", code);
    }
    var qrImg = document.querySelector(".footer-qr__img");
    if (qrImg && L.qr_label) qrImg.setAttribute("alt", L.qr_label);
    var litDrop = document.querySelector(".nav-dropdown--literature");
    var litSummary = litDrop && litDrop.querySelector(".nav-dropdown__summary > span:not(.menu-icon)");
    if (litSummary && L.nav_label) litSummary.textContent = L.nav_label;
    var storiesAll = document.querySelector("[data-nav-stories-all]");
    if (storiesAll) {
      if (L.stories_all_href) storiesAll.href = L.stories_all_href;
      var storiesTitle = storiesAll.querySelector(".nav-dropdown-link-title");
      if (storiesTitle) {
        storiesTitle.textContent = L.nav_stories_item || L.nav_label || storiesTitle.textContent;
      } else {
        var litNav = storiesAll.querySelector("span:not(.menu-icon)");
        if (litNav && L.nav_label) litNav.textContent = L.nav_label;
      }
    }
    var novelsLink = document.querySelector("[data-nav-novels]");
    if (novelsLink) {
      if (code === "az" && L.novels_href) {
        novelsLink.hidden = false;
        novelsLink.removeAttribute("hidden");
        novelsLink.href = L.novels_href;
        var novelsTitle = novelsLink.querySelector(".nav-dropdown-link-title");
        if (novelsTitle && L.nav_novels_item) novelsTitle.textContent = L.nav_novels_item;
      } else {
        novelsLink.hidden = true;
      }
    }
    var musiciansLink = document.querySelector("[data-nav-musicians]");
    if (musiciansLink) {
      if (code === "az" && L.musicians_href) {
        musiciansLink.hidden = false;
        musiciansLink.removeAttribute("hidden");
        musiciansLink.href = musiciansHrefForEnv(L.musicians_href);
        var musiciansTitle = musiciansLink.querySelector(".nav-dropdown-link-title");
        if (musiciansTitle && L.nav_musicians_item) musiciansTitle.textContent = L.nav_musicians_item;
      } else {
        musiciansLink.hidden = true;
      }
    }
    var search = document.getElementById("global-search");
    if (search && L.search_index) search.setAttribute("data-search-index", L.search_index);
    var ui = L.ui || {};
    function setText(el, text) {
      if (el && text) el.textContent = text;
    }
    function setAttr(el, name, value) {
      if (el && value) el.setAttribute(name, value);
    }
    function aboutMenuItem(id) {
      var items = L.about_menu || [];
      for (var i = 0; i < items.length; i += 1) {
        if (items[i] && items[i].id === id) return items[i];
      }
      return null;
    }
    function setNavTitle(titleEl, text) {
      if (!titleEl || !text) return;
      var badge = titleEl.querySelector(".dev-prod-hidden");
      titleEl.textContent = text;
      if (badge) {
        titleEl.appendChild(document.createTextNode(" "));
        titleEl.appendChild(badge);
      }
    }
    function hrefFile(href) {
      var path = String(href || "").split("?")[0].replace(/\\\\/g, "/");
      var parts = path.split("/");
      return parts[parts.length - 1] || "";
    }
    function rewriteFooterLink(fileName, href, label) {
      if (!fileName) return;
      document.querySelectorAll(".footer-legal a").forEach(function (link) {
        if (hrefFile(link.getAttribute("href")) !== fileName) return;
        if (href) link.setAttribute("href", href);
        if (label) link.textContent = label;
      });
    }
    setText(document.querySelector(".skip-link"), ui.skip_to_content);
    setAttr(document.getElementById("nav-toggle"), "aria-label", ui.open_menu);
    setAttr(document.getElementById("primaryNav"), "aria-label", ui.main_menu);
    setAttr(document.querySelector(".lang-switcher"), "aria-label", ui.lang_switcher_label);
    var sitemap = document.querySelector("[data-nav-sitemap]");
    var help = document.querySelector("[data-nav-help]");
    if (help && L.help) {
      help.setAttribute("href", L.help.href);
      setText(help.querySelector("span:not(.menu-icon)"), L.help.label);
    }
    if (sitemap && L.sitemap) {
      sitemap.setAttribute("href", L.sitemap.href);
      setText(sitemap.querySelector("span:not(.menu-icon)"), L.sitemap.label);
    }
    var feedbackItem = aboutMenuItem("feedback");
    var feedbackHref = (feedbackItem && feedbackItem.href) || L.footer_feedback_href || "";
    var feedbackLabel = (feedbackItem && feedbackItem.title) || L.footer_feedback || "";
    var feedbackNav = document.querySelector("[data-nav-feedback]");
    if (feedbackNav) {
      if (feedbackHref) feedbackNav.setAttribute("href", feedbackHref);
      setText(feedbackNav.querySelector("span:not(.menu-icon)"), feedbackLabel);
    }
    rewriteFooterLink("feedback.html", feedbackHref, feedbackLabel);
    rewriteFooterLink("privacy-notice.html", (aboutMenuItem("privacy") || {}).href, (aboutMenuItem("privacy") || {}).title);
    rewriteFooterLink("terms-of-use.html", (aboutMenuItem("terms") || {}).href, (aboutMenuItem("terms") || {}).title);
    rewriteFooterLink("cookie-policy.html", (aboutMenuItem("cookies") || {}).href, (aboutMenuItem("cookies") || {}).title);
    rewriteFooterLink("legal-notice.html", (aboutMenuItem("imprint") || {}).href, (aboutMenuItem("imprint") || {}).title);
    if (L.sitemap) rewriteFooterLink("sitemap.html", L.sitemap.href, L.sitemap.label);
    var footerLegal = document.querySelector(".footer-legal");
    if (footerLegal && L.footer_legal_label) {
      footerLegal.setAttribute("aria-label", L.footer_legal_label);
    }
    var disc = document.querySelector('.primary-nav a[href*="discoveries"]');
    if (disc) {
      if (L.discoveries_href) disc.setAttribute("href", L.discoveries_href);
      setText(disc.querySelector("span:not(.menu-icon)"), L.discoveries_label);
    }
    setText(
      document.querySelector(".nav-dropdown--about .nav-dropdown__summary > span:not(.menu-icon)"),
      L.about_label
    );
    (L.about_menu || []).forEach(function (item) {
      if (!item || !item.id) return;
      var el = document.querySelector('.nav-dropdown--about [data-nav-id="' + item.id + '"]');
      if (!el) return;
      if (item.href) el.setAttribute("href", item.href);
      setNavTitle(el.querySelector(".nav-dropdown-link-title"), item.title);
      setText(el.querySelector(".nav-dropdown-link-desc"), item.desc);
    });
    var legalTitle = document.querySelector(
      ".nav-dropdown--about [data-nav-legal-group] .nav-dropdown-link-title"
    );
    if (legalTitle && L.about_legal && L.about_legal.title) {
      legalTitle.textContent = L.about_legal.title;
    }
    var legalDesc = document.querySelector(
      ".nav-dropdown--about [data-nav-legal-group] .nav-dropdown-link-desc"
    );
    if (legalDesc && L.about_legal && L.about_legal.desc) {
      legalDesc.textContent = L.about_legal.desc;
    }
    var searchToggle = document.getElementById("global-search-toggle");
    setAttr(searchToggle, "title", ui.global_search_title_attr);
    setAttr(searchToggle, "aria-label", ui.global_search_toggle);
    setText(document.querySelector(".global-search-toggle__label"), ui.search);
    setText(document.getElementById("global-search-title"), ui.global_search);
    document.querySelectorAll("[data-global-search-close]").forEach(function (btn) {
      setAttr(
        btn,
        "aria-label",
        btn.classList.contains("global-search__backdrop") ? ui.close_search : ui.close
      );
    });
    setText(document.querySelector(".global-search__field .visually-hidden"), ui.search_stories_label);
    var searchInput = document.getElementById("global-search-input");
    if (searchInput && ui.search_stories_placeholder) {
      searchInput.setAttribute("placeholder", ui.search_stories_placeholder);
    }
    setAttr(document.querySelector(".page-jump"), "aria-label", L.page_jump);
    var goBottom = document.getElementById("go-to-bottom");
    setAttr(goBottom, "title", ui.go_to_bottom);
    setAttr(goBottom, "aria-label", ui.go_to_bottom);
    var backTop = document.getElementById("back-to-top");
    setAttr(backTop, "title", ui.back_to_top);
    setAttr(backTop, "aria-label", ui.back_to_top);
    setText(document.querySelector(".footer-logo__tagline"), L.hero_lead);
    setText(document.querySelector(".footer-contact__title"), ui.footer_contact);
    document.querySelectorAll(".footer-contact li").forEach(function (li) {
      if (li.querySelector(".footer-contact__link")) return;
      var label = li.querySelector(".footer-contact__label");
      if (!label) return;
      if (li.querySelector(".menu-icon--phone")) setText(label, ui.footer_phone);
      if (li.querySelector(".menu-icon--map-pin")) setText(label, ui.footer_address);
    });
    document.querySelectorAll(".footer-contact__link").forEach(function (link) {
      var href = link.getAttribute("href") || "";
      var tip = "";
      if (href.indexOf("mailto:") === 0) tip = ui.footer_email;
      else if (href.indexOf("birinci.cloud") !== -1) tip = ui.footer_website;
      if (!tip) return;
      setAttr(link, "title", tip);
      setAttr(link.querySelector(".menu-icon"), "title", tip);
      setAttr(link.querySelector(".footer-contact__value"), "title", tip);
    });
    var meta = document.querySelector('meta[name="description"]');
    if (meta && L.meta_description) meta.setAttribute("content", L.meta_description);
    if (L.meta_description) {
      var ogDesc = document.querySelector('meta[property="og:description"]');
      if (ogDesc) ogDesc.setAttribute("content", L.meta_description);
      var twDesc = document.querySelector('meta[name="twitter:description"]');
      if (twDesc) twDesc.setAttribute("content", L.meta_description);
    }
    var ogLocale = document.querySelector('meta[property="og:locale"]');
    if (ogLocale && L.og_locale) ogLocale.setAttribute("content", L.og_locale);
    var runtime = window.__BIRINCI_I18N__;
    if (runtime) {
      runtime.lang = code;
      if (!runtime.ui) runtime.ui = {};
      Object.keys(ui).forEach(function (key) {
        runtime.ui[key] = ui[key];
      });
      if (L.js) {
        if (!runtime.js) runtime.js = {};
        Object.keys(L.js).forEach(function (key) {
          runtime.js[key] = L.js[key];
        });
      }
    }
    var switcher = document.querySelector(".lang-switcher");
    if (switcher) {
      switcher.querySelectorAll("a[data-lang]").forEach(function (link) {
        var lc = link.getAttribute("data-lang");
        var selected = lc === code;
        link.setAttribute("aria-selected", selected ? "true" : "false");
        if (selected) {
          var toggle = switcher.querySelector(".lang-switcher__toggle");
          var flag = link.querySelector(".lang-switcher__flag");
          var label = link.querySelector("span:last-child");
          if (toggle && flag) {
            var toggleFlag = toggle.querySelector(".lang-switcher__flag");
            var toggleName = toggle.querySelector(".lang-switcher__name");
            if (toggleFlag) toggleFlag.src = flag.src;
            if (toggleName && label) toggleName.textContent = label.textContent;
            if (link.title) toggle.title = link.title;
          }
        }
      });
    }
    if (typeof window.__birinciRefreshAuthChrome === "function") {
      window.__birinciRefreshAuthChrome();
    }
  }
  document.addEventListener(
    "click",
    function (event) {
      var link =
        event.target.closest &&
        event.target.closest(".lang-switcher a[data-lang]");
      if (!link) return;
      event.preventDefault();
      event.stopPropagation();
      event.stopImmediatePropagation();
      var code = link.getAttribute("data-lang") || "az";
      try {
        localStorage.setItem("birinci-lang", code);
      } catch (_) {}
      if (!pack[code]) {
        window.location.assign(link.href);
        return;
      }
      applyLang(code);
    },
    true
  );
  document.querySelectorAll("[data-root-entry]").forEach(function (link) {
    link.addEventListener("click", function () {
      var key = link.getAttribute("data-root-entry");
      try {
        if (key === "stories") localStorage.setItem("birinci-home-view", "cards");
        if (key === "discoveries") localStorage.setItem("birinci-inventions-view", "cards");
      } catch (_) {}
    });
  });
  var storiesAllLink = document.querySelector("[data-nav-stories-all]");
  if (storiesAllLink) {
    storiesAllLink.addEventListener("click", function () {
      try {
        localStorage.setItem("birinci-home-view", "list");
      } catch (_) {}
    });
  }
  applyLang(readLang());
  document.addEventListener("DOMContentLoaded", function () {
    applyLang(readLang());
  });
})();
"""


def _load_locale(lang: str) -> dict:
    path = TOOLS / "locales" / f"{lang}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _german_ui_copy(key: str, fallback: str) -> str:
    """Prefer the German locale's explicit UI copy without borrowing AZ/EN."""
    try:
        ui = _load_locale("de").get("ui") or {}
        return str(ui.get(key) or fallback)
    except (OSError, json.JSONDecodeError, TypeError):
        return fallback


def _root_entry_locale_pack(lang: str) -> dict:
    data = _load_locale(lang)
    ui = data.get("ui", {})
    about = ui.get("about", {})
    inv = ui.get("inventions", {})
    about_copy = _about_nav_copy(lang)
    pack = {
        "sitemap": {"label": _sitemap_nav_label(lang), "href": f"{lang}/sitemap.html"},
        "help": {"label": HELP_NAV_LABELS[lang], "href": f"{lang}/user-manual.html"},
        "home_crumb": data.get("home_crumb") or "Home",
        "footer_legal_label": ui.get("footer_legal_nav") or "Legal information",
        "qr_label": {"az": "birinci.cloud saytına keçid üçün QR kod", "de": "QR-Code zur Website birinci.cloud", "en": "QR code for birinci.cloud", "ky": "birinci.cloud сайтынын QR коду", "ru": "QR-код сайта birinci.cloud"}.get(lang, "birinci.cloud"),
        "section_label": ROOT_ENTRY_SECTION_LABEL.get(lang, ROOT_ENTRY_SECTION_LABEL["en"]),
        "cards": {
            "stories": {
                "title": data.get("nav_stories_label", ""),
                "desc": data.get("nav_stories_desc", ""),
                "href": f"{lang}/index.html?view=cards",
            },
            "discoveries": {
                "title": inv.get("page_title", ""),
                "desc": inv.get("card_description") or inv.get("page_description", ""),
                "href": f"{lang}/discoveries/discoveries-and-inventions.html",
            },
            "about": {
                "title": about.get("kicker", ""),
                "desc": about.get("card_description") or about.get("page_description", ""),
                "href": f"{lang}/about/mission-vision-values.html",
            },
        },
        "hero_lead": ui.get("hero_lead", ""),
        "intro_lead": ui.get("intro_lead", ""),
        "intro_source": ui.get("intro_source", ""),
        "nav_label": data.get("nav_label") or NAV_LITERATURE_LABEL.get(lang, "Wisdom stories"),
        "nav_stories_all": data.get("nav_stories_all") or NAV_STORIES_ALL.get(lang, "All"),
        "nav_stories_by_category": data.get("nav_stories_by_category")
        or NAV_STORIES_BY_CATEGORY.get(lang, "By Category"),
        "stories_all_href": f"{lang}/index.html?view=list",
        "novels_href": f"{lang}/{NOVEL_LANDING_REL}" if _novels_available(lang) else "",
        "musicians_href": MUSICIANS_HREF if lang in NAV_MUSICIANS_ITEM_LABEL else "",
        "nav_stories_item": NAV_STORIES_ITEM_LABEL.get(lang, ""),
        "nav_novels_item": NAV_NOVELS_ITEM_LABEL.get(lang, ""),
        "nav_musicians_item": NAV_MUSICIANS_ITEM_LABEL.get(lang, ""),
        "footer_about": FOOTER_ABOUT_SHORT.get(lang)
        or ui.get("footer_about")
        or DISCOVERIES_HERO.get(lang, ""),
        "footer_creator_credit": FOOTER_CREATOR_CREDIT.get(lang)
        or ui.get("footer_creator_credit")
        or "",
        "search_index": f"{lang}/assets/search-index.js?v={ROOT_HOME_ASSET_VERSION}",
        "page_jump": PAGE_JUMP_NAV.get(lang, PAGE_JUMP_NAV["en"]),
        "page_title": data.get("site_name") or "Birİnci",
        "og_locale": OG_LOCALE.get(lang, lang),
        "meta_description": ui.get("site_description", ""),
        "discoveries_label": inv.get("page_title", ""),
        "discoveries_href": f"{lang}/discoveries/discoveries-and-inventions.html",
        "about_label": about.get("kicker", ""),
        "about_item": about.get("nav_item") or about.get("page_title", ""),
        "about_href": f"{lang}/about/mission-vision-values.html",
        "footer_feedback": ui.get("footer_feedback") or "",
        "footer_feedback_href": f"{lang}/feedback.html",
        "about_menu": [
            {
                "id": "mission",
                "href": f"{lang}/about/mission-vision-values.html",
                "title": about_copy["mission_title"]
                or about.get("nav_item")
                or about.get("page_title", ""),
                "desc": about_copy["mission_desc"],
            },
            {
                "id": "editorial-board",
                "href": f"{lang}/about/editorial-board.html",
                "title": about_copy["editorial_title"],
                "desc": about_copy["editorial_desc"],
            },
            {
                "id": "feedback",
                "href": f"{lang}/feedback.html",
                "title": about_copy["feedback_title"] or ui.get("footer_feedback") or "",
                "desc": about_copy["feedback_desc"],
            },
            {
                "id": "privacy",
                "href": f"{lang}/privacy-notice.html",
                "title": about_copy["privacy_title"] or ui.get("footer_privacy") or "",
                "desc": about_copy["privacy_desc"],
            },
            {
                "id": "terms",
                "href": f"{lang}/terms-of-use.html",
                "title": about_copy["terms_title"] or ui.get("footer_terms") or "",
                "desc": about_copy["terms_desc"],
            },
            {
                "id": "cookies",
                "href": f"{lang}/cookie-policy.html",
                "title": about_copy["cookies_title"] or ui.get("footer_cookies") or "",
                "desc": about_copy["cookies_desc"],
            },
            {
                "id": "imprint",
                "href": f"{lang}/legal-notice.html",
                "title": about_copy["imprint_title"] or ui.get("footer_imprint") or "",
                "desc": about_copy["imprint_desc"],
            },
        ],
        "about_legal": {
            "title": about_copy["legal_title"]
            or ui.get("nav_legal_group")
            or ABOUT_LEGAL_GROUP_TITLE.get(lang, "Legal"),
            "desc": about_copy["legal_desc"],
        },
        "ui": {key: ui[key] for key in ROOT_CHROME_UI_KEYS if key in ui},
        "js": data.get("js") or {},
    }
    if lang == "de":
        # Translate the homepage while linking only to published destinations.
        def available_links(value):
            if isinstance(value, dict):
                return {key: available_links(item) for key, item in value.items()}
            if isinstance(value, list):
                return [available_links(item) for item in value]
            if isinstance(value, str) and value.startswith("de/"):
                target = value.split("?", 1)[0]
                if not (ROOT / target).is_file():
                    return "en/" + value[3:]
            return value
        pack = available_links(pack)
        for card in pack["cards"].values():
            if card["href"].startswith("en/"):
                card["title"] += " (Englisch)"
    return pack


def _root_entry_card(key: str, icon_html: str, card: dict) -> str:
    title = card["title"]
    desc = card["desc"]
    href = card["href"]
    return (
        f'        <a class="cat-card page-card root-entry-card" data-root-entry="{key}" '
        f'href="{href}">\n'
        f'          <div class="card-icon-wrap" aria-hidden="true">{icon_html}</div>\n'
        f'          <div class="card-body">\n'
        f'            <h2 class="card-title">{title}</h2>\n'
        f'            <div class="card-desc">{desc}</div>\n'
        f"          </div>\n"
        f"        </a>"
    )


def build_root_entry_section() -> str:
    az = _root_entry_locale_pack("az")["cards"]
    i18n = {lang: _root_entry_locale_pack(lang) for lang in ROOT_ENTRY_LANGS}
    cards_html = "\n".join(
        [
            _root_entry_card("stories", _ICON_LAYERS, az["stories"]),
            _root_entry_card("discoveries", _ICON_LIGHTBULB, az["discoveries"]),
            _root_entry_card("about", _ICON_INFO, az["about"]),
        ]
    )
    section_label = ROOT_ENTRY_SECTION_LABEL["az"]
    i18n_json = json.dumps(i18n, ensure_ascii=False, separators=(",", ":"))
    return (
        f'\n  <section class="root-entry section" id="root-entry" '
        f'aria-labelledby="root-entry-title">\n'
        f'    <h2 id="root-entry-title" class="visually-hidden">{section_label}</h2>\n'
        f'    <div class="cat-grid root-entry__grid">\n'
        f"{cards_html}\n"
        f"    </div>\n"
        f"  </section>\n"
        f'  <script type="application/json" id="root-entry-i18n">{i18n_json}</script>\n'
        f'  <script src="assets/root-home.js?v={ROOT_HOME_JS_ASSET_VERSION}" defer></script>'
    )


def build_root_home_html(az_html: str) -> str:
    """Copy AZ home chrome to the site root: navbar, breadcrumbs, hero, footer."""
    html = az_html
    html = ensure_lang_switcher_dropdown(html, "az", "az/index.html")

    # Keep the sticky breadcrumbs strip (Home only) — do not strip it.
    html = _HOME_INLINE_SCRIPT_RE.sub("", html)
    html = _CATEGORIES_SECTION_RE.sub("", html)
    html = _PAGE_TOOLBAR_RE.sub("", html)
    html = re.sub(
        r'(<body\b[^>]*\bclass=")([^"]*)"',
        lambda m: m.group(1)
        + re.sub(r"\bhas-page-toolbar\b", "", m.group(2)).replace("  ", " ").strip()
        + '"',
        html,
        count=1,
        flags=re.I,
    )

    root_hero = build_root_intro_hero_html()
    entry = build_root_entry_section()
    def _root_content(_match: re.Match[str]) -> str:
        # A plain replacement string would treat JSON "\n" as a real line break.
        return (
            '<div class="page-home__content">\n'
            + root_hero
            + entry
            + "\n</div>\n"
        )

    html = re.sub(
        r"<div class=\"page-home__content\">[\s\S]*?</div>\s*(?=</main>)",
        _root_content,
        html,
        count=1,
        flags=re.I,
    )

    html = html.replace("../assets/", "assets/")
    html = html.replace("../flags/", "flags/")
    for lang in LIVE_LANGS:
        html = html.replace(f'href="../{lang}/', f'href="{lang}/')
    html = html.replace('href="categories/', 'href="az/categories/')
    html = html.replace('href="discoveries/', 'href="az/discoveries/')
    html = html.replace('href="about/', 'href="az/about/')
    html = html.replace('href="sitemap.html"', 'href="az/sitemap.html"')
    html = html.replace('href="user-manual.html"', 'href="az/user-manual.html"')
    for legal_name in LEGAL_HTML_FILES:
        html = html.replace(f'href="{legal_name}"', f'href="az/{legal_name}"')
    html = html.replace('href="index.html?view=list"', 'href="az/index.html?view=list"')
    html = html.replace(
        'data-search-index="assets/search-index.js',
        'data-search-index="az/assets/search-index.js',
    )
    if "page-root-home" not in html:
        html = re.sub(
            r'(<body\b[^>]*\bclass=")([^"]*\bpage-home\b)([^"]*")',
            r"\1\2 page-root-home\3",
            html,
            count=1,
            flags=re.I,
        )
    html = ensure_brand_home_href(html)
    html = ensure_literature_submenu(html, "az")
    html = re.sub(
        r"(\?v=)2026\d{4}[a-zA-Z0-9]*",
        rf"\g<1>{ROOT_HOME_ASSET_VERSION}",
        html,
    )
    return html


def write_root_home() -> None:
    az_index = ROOT / "az" / "index.html"
    if not az_index.is_file():
        raise FileNotFoundError(az_index)
    html = build_root_home_html(az_index.read_text(encoding="utf-8"))
    html = strip_google_fonts(html)
    html = strip_stories_json_refs(html)
    html = ensure_shared_site_js_tags(html, "az", "index.html")
    html = ensure_story_sidebar_toc_assets(html, "az", "index.html")
    html = ensure_footer_legal_nav(html, "az", "index.html")
    html = ensure_footer_creator_credit(html, "az")
    html = pin_asset_versions(html)
    html = ensure_seo_head(html, "az", "index.html")
    from legal_visibility import ensure_dev_legal_markers  # noqa: WPS433

    html = ensure_dev_legal_markers(html)
    (ROOT / "index.html").write_text(html, encoding="utf-8")


def apply_story_audio_cleanup() -> None:
    # Only KY keeps hasAudio forced off (no story MP3 / listen chrome).
    # EN/RU hasAudio is owned by generate_story_audio.link_story_audio.
    for lang in LIVE_LANGS:
        if lang != "ky":
            continue
        for rel in (
            Path(lang) / "assets" / "stories-data.js",
        ):
            path = ROOT / rel
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8")
            new = text.replace('"hasAudio": true', '"hasAudio": false')
            if new != text:
                path.write_text(new, encoding="utf-8")
    for lang in LIVE_LANGS:
        path = ROOT / lang / "data" / "stories.json"
        if path.is_file():
            path.unlink()
        data_dir = ROOT / lang / "data"
        if data_dir.is_dir() and not any(data_dir.iterdir()):
            data_dir.rmdir()


def apply_invention_source_bodies() -> None:
    for lang in LIVE_LANGS:
        path = TOOLS / "inventions" / f"{lang}-body.html"
        if not path.is_file():
            continue
        markup = path.read_text(encoding="utf-8")
        new = slim_discoveries_search(markup)
        new = fix_ky_illustration_prefix(new, lang)
        new = strip_invention_icon_captions(new)
        new = relocate_invention_period_lines(new)
        new = ensure_discoveries_hero_html(new, lang)
        new = ensure_sidebar_expand_collapse_buttons(new, lang)
        new = strip_pagination_control(new)
        if new != markup:
            path.write_text(new, encoding="utf-8")


def write_public_seo_files(*, include_discoveries: bool | None = None) -> None:
    """Write root sitemap.xml, robots.txt, and 404.html.

    Discoveries URLs are omitted by default so the repo sitemap matches the
    default Hostinger publish policy (see tools/publish_policy.py). Set
    BIRINCI_PUBLISH_DISCOVERIES=1 or pass include_discoveries=True when
    Discoveries is intentionally public.
    """
    with_discoveries = publish_discoveries_enabled(flag=include_discoveries)
    urls = [_public_url("index.html")]
    for lang in LIVE_LANGS:
        if _locale_target_available(lang, "index.html"):
            urls.append(_public_url(f"{lang}/index.html"))
        about = ROOT / lang / "about" / "mission-vision-values.html"
        if about.is_file():
            urls.append(_public_url(f"{lang}/about/mission-vision-values.html"))
        editorial = ROOT / lang / "about" / "editorial-board.html"
        if editorial.is_file():
            urls.append(_public_url(f"{lang}/about/editorial-board.html"))
        sitemap = ROOT / lang / "sitemap.html"
        if sitemap.is_file():
            urls.append(_public_url(f"{lang}/sitemap.html"))
        manual = ROOT / lang / "user-manual.html"
        if manual.is_file():
            urls.append(_public_url(f"{lang}/user-manual.html"))
        for legal_name in LEGAL_HTML_FILES:
            if legal_name != "feedback.html" and not locale_shows_legal():
                continue
            legal = ROOT / lang / legal_name
            if legal.is_file():
                urls.append(_public_url(f"{lang}/{legal_name}"))
        if with_discoveries:
            disc = ROOT / lang / "discoveries" / "discoveries-and-inventions.html"
            if disc.is_file():
                urls.append(_public_url(f"{lang}/discoveries/discoveries-and-inventions.html"))
        book = ROOT / lang / "stories" / "book.html"
        if book.is_file():
            urls.append(_public_url(f"{lang}/stories/book.html"))
        if lang == "az":
            novel_index = ROOT / "az" / "atamin-sesi" / "index.html"
            novel_book = ROOT / "az" / "atamin-sesi" / "book.html"
            if novel_index.is_file():
                urls.append(_public_url("az/atamin-sesi/index.html"))
            if novel_book.is_file():
                urls.append(_public_url("az/atamin-sesi/book.html"))
        cat = ROOT / lang / "categories"
        if cat.is_dir():
            for path in sorted(cat.glob("*.html")):
                urls.append(_public_url(f"{lang}/categories/{path.name}"))
        if lang == "de":
            for section in ("stories", "authors"):
                for path in sorted((ROOT / lang / section).glob("*.html")):
                    if section == "stories" and path.name in {"compare.html", "book.html"}:
                        continue
                    urls.append(_public_url(f"{lang}/{section}/{path.name}"))
    today = datetime.now(timezone.utc).date().isoformat()
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for url in urls:
        lines.extend(
            [
                "  <url>",
                f"    <loc>{html.escape(url)}</loc>",
                f"    <lastmod>{today}</lastmod>",
                "  </url>",
            ]
        )
    lines.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(
        "User-agent: *\n"
        "Allow: /\n"
        f"Sitemap: {SITE_PUBLIC_ORIGIN}/sitemap.xml\n",
        encoding="utf-8",
    )
    (ROOT / "404.html").write_text(_NOT_FOUND_HTML, encoding="utf-8")


def _load_stories_blob(lang: str) -> dict:
    path = ROOT / lang / "assets" / "stories-data.js"
    text = path.read_text(encoding="utf-8")
    prefix = "window.__BIRINCI_STORIES__ = "
    start = text.find(prefix)
    if start < 0:
        raise ValueError(f"Missing stories blob in {path}")
    blob, _end = json.JSONDecoder().raw_decode(text, start + len(prefix))
    return blob


def write_translation_manifest() -> None:
    blobs = {
        lang: _load_stories_blob(lang)
        for lang in LIVE_LANGS
        if (ROOT / lang / "assets" / "stories-data.js").is_file()
    }
    present = {
        lang: {
            story.get("stem")
            for cat in (blob.get("categories") or [])
            for story in (cat.get("stories") or [])
            if story.get("stem") and story.get("paragraphs")
        }
        for lang, blob in blobs.items()
    }
    az = blobs["az"]
    stems: dict[str, dict[str, str]] = {}
    for cat in az.get("categories") or []:
        for story in cat.get("stories") or []:
            stem = story.get("stem")
            if not stem:
                continue
            entry: dict[str, str] = {}
            for lang in LIVE_LANGS:
                entry[f"text_{lang}"] = "done" if stem in present.get(lang, set()) else "pending"
                audio = story_audio_dir(lang) / f"{stem}.mp3"
                entry[f"audio_{lang}"] = "done" if audio.is_file() else "pending"
                illu = story_illustrations_dir(lang) / f"{stem}.webp"
                entry[f"illustration_{lang}"] = "done" if illu.is_file() else "pending"
            stems[stem] = entry
    dest = ROOT / "docs" / "i18n" / "translation_manifest.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({"stems": stems}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def apply_all_html() -> int:
    update_locale_discoveries_descriptions()
    n = 0
    for lang in LIVE_LANGS:
        base = ROOT / lang
        if not base.is_dir():
            continue
        paths = [base / "index.html"]
        about = base / "about" / "mission-vision-values.html"
        if about.is_file():
            paths.append(about)
        editorial = base / "about" / "editorial-board.html"
        if editorial.is_file():
            paths.append(editorial)
        sitemap = base / "sitemap.html"
        if sitemap.is_file():
            paths.append(sitemap)
        manual = base / "user-manual.html"
        if manual.is_file():
            paths.append(manual)
        for legal_name in LEGAL_HTML_FILES:
            legal = base / legal_name
            if legal.is_file():
                paths.append(legal)
        disc = base / "discoveries" / "discoveries-and-inventions.html"
        if disc.is_file():
            paths.append(disc)
        for compare_rel in (
            ("stories", "compare.html"),
            ("discoveries", "compare.html"),
        ):
            compare = base.joinpath(*compare_rel)
            if compare.is_file():
                paths.append(compare)
        prominent = base / "prominent-figures" / "index.html"
        if prominent.is_file():
            paths.append(prominent)
        cat = base / "categories"
        if cat.is_dir():
            paths.extend(sorted(cat.glob("*.html")))
        book = base / "stories" / "book.html"
        if book.is_file():
            paths.append(book)
        if lang == "az":
            novel_dir = base / "atamin-sesi"
            if novel_dir.is_dir():
                paths.extend(sorted(novel_dir.glob("*.html")))
        if lang == "de":
            for section in ("stories", "authors"):
                section_dir = base / section
                if not section_dir.is_dir():
                    continue
                for path in sorted(section_dir.glob("*.html")):
                    # compare.html is already included above for every locale.
                    if section == "stories" and path.name == "compare.html":
                        continue
                    paths.append(path)
        for path in paths:
            if not path.is_file():
                continue
            markup = path.read_text(encoding="utf-8")
            inventions = "discoveries" in path.parts or "ocaq-video" in markup
            rel = path.relative_to(ROOT).as_posix()
            new_html = patch_emitted_html(
                markup, lang, inventions=inventions, rel_path=rel
            )
            if new_html != markup:
                write_text_resilient(path, new_html, encoding="utf-8", newline="\n")
                n += 1
    write_root_home()
    write_public_seo_files()
    from remove_generic_story_notices import apply as remove_generic_notices
    remove_generic_notices(ROOT)
    n += 1
    return n


def apply_review_fixes() -> int:
    apply_shared_assets()
    apply_story_audio_cleanup()
    apply_invention_source_bodies()
    from legal_pages import write_legal_pages  # noqa: WPS433

    write_legal_pages(
        lambda markup, lang, rel_path="": patch_emitted_html(
            markup, lang, rel_path=rel_path
        )
    )
    n = apply_all_html()
    n += write_html_sitemaps(
        lambda markup, lang, rel_path="": patch_emitted_html(
            markup, lang, rel_path=rel_path
        )
    )
    n += write_html_sitemaps(
        lambda markup, lang, rel_path="": patch_emitted_html(
            markup, lang, rel_path=rel_path
        ),
        langs=("de",),
    )
    write_public_seo_files()
    write_translation_manifest()
    return n


if __name__ == "__main__":
    count = apply_review_fixes()
    print(f"chrome_restore: patched {count} HTML files; asset {SITE_ASSET_VERSION}")

