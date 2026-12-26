"""Write the per-language book reading pages."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from chrome_restore import BOOK_ASSET_VERSION, SITE_CHROME_ASSET_VERSION  # noqa: E402

LANGS = {
    "az": {
        "playbackPosition": "Oxutma mövqeyi",
        "volume": "Səs səviyyəsi",
        "title": "Kitab · Birİnci",
        "heading": "Kitab",
        "description": "İbrətamiz hekayələri kitab səhifələri kimi oxuyun.",
        "search": "Axtar",
        "searchPlaceholder": "Axtar…",
        "contents": "Mündəricat",
        "closeContents": "Mündəricatı bağla",
        "author": "Müəllif",
        "allAuthors": "Bütün müəlliflər",
        "bakhtiyar": "Bəxtiyar Siracov",
        "etibar": "Etibar Siracsoy",
        "category": "Kateqoriya",
        "clearFilter": "Filtri sil",
        "images": "Şəkillər",
        "showImage": "Şəkli göstər",
        "hideImage": "Şəkli gizlət",
        "multilingual": "Çoxdilli görünüş",
        "fullscreen": "Tam ekran",
        "exitFullscreen": "Tam ekrandan çıx",
        "crumbHome": "Ana səhifə",
        "crumbStories": "İbrətamiz hekayələr",
        "crumbLabel": "Səhifə yolu",
    },
    "en": {
        "playbackPosition": "Playback position",
        "volume": "Volume",
        "title": "Book · Birİnci",
        "heading": "Book",
        "description": "Read the edifying stories as book pages.",
        "search": "Search",
        "searchPlaceholder": "Search…",
        "contents": "Contents",
        "closeContents": "Close contents",
        "author": "Author",
        "allAuthors": "All authors",
        "bakhtiyar": "Bakhtiyar Sirajov",
        "etibar": "Etibar Siracsoy",
        "category": "Category",
        "clearFilter": "Clear filter",
        "images": "Images",
        "showImage": "Show image",
        "hideImage": "Hide image",
        "multilingual": "Multilingual View",
        "fullscreen": "Full screen",
        "exitFullscreen": "Exit full screen",
        "crumbHome": "Home",
        "crumbStories": "Wisdom stories",
        "crumbLabel": "Breadcrumb",
    },
    "de": {
        "playbackPosition": "Wiedergabeposition",
        "volume": "Lautstärke",
        "title": "Buch · Birİnci",
        "heading": "Buch",
        "description": "Die lehrreichen Geschichten als Buchseiten lesen.",
        "search": "Suche",
        "searchPlaceholder": "Suche…",
        "contents": "Inhalt",
        "closeContents": "Inhalt schließen",
        "author": "Autor",
        "allAuthors": "Alle Autoren",
        "bakhtiyar": "Bakhtiyar Sirajov",
        "etibar": "Etibar Siracsoy",
        "category": "Kategorie",
        "clearFilter": "Filter zurücksetzen",
        "images": "Bilder",
        "showImage": "Bild anzeigen",
        "hideImage": "Bild ausblenden",
        "multilingual": "Mehrsprachige Ansicht",
        "fullscreen": "Vollbild",
        "exitFullscreen": "Vollbild beenden",
        "crumbHome": "Startseite",
        "crumbStories": "Weisheitsgeschichten",
        "crumbLabel": "Brotkrumennavigation",
    },
    "ru": {
        "playbackPosition": "Позиция воспроизведения",
        "volume": "Громкость",
        "title": "Книга · Birİnci",
        "heading": "Книга",
        "description": "Читайте поучительные рассказы как страницы книги.",
        "search": "Поиск",
        "searchPlaceholder": "Поиск…",
        "contents": "Содержание",
        "closeContents": "Закрыть содержание",
        "author": "Автор",
        "allAuthors": "Все авторы",
        "bakhtiyar": "Бахтияр Сираджов",
        "etibar": "Этибар Сираджсой",
        "category": "Категория",
        "clearFilter": "Сбросить фильтр",
        "images": "Изображения",
        "showImage": "Показать изображение",
        "hideImage": "Скрыть изображение",
        "multilingual": "Многоязычный вид",
        "fullscreen": "Полный экран",
        "exitFullscreen": "Выйти из полного экрана",
        "crumbHome": "Главная",
        "crumbStories": "Нравоучительные рассказы",
        "crumbLabel": "Breadcrumb",
    },
    "ky": {
        "playbackPosition": "Ойнотуу орду",
        "volume": "Үн деңгээли",
        "title": "Китеп · Birİnci",
        "heading": "Китеп",
        "description": "Таалим-тарбиялык аңгемелерди китеп барактарындай окуңуз.",
        "search": "Издөө",
        "searchPlaceholder": "Издөө…",
        "contents": "Мазмуну",
        "closeContents": "Мазмунду жабуу",
        "author": "Автор",
        "allAuthors": "Бардык авторлор",
        "bakhtiyar": "Бахтияр Сиражов",
        "etibar": "Этибар Сиражсой",
        "category": "Категория",
        "clearFilter": "Фильтрди тазалоо",
        "images": "Сүрөттөр",
        "showImage": "Сүрөттү көрсөтүү",
        "hideImage": "Сүрөттү жашыруу",
        "multilingual": "Көп тилдүү көрүнүш",
        "fullscreen": "Толук экран",
        "exitFullscreen": "Толук экрандан чыгуу",
        "crumbHome": "Башкы бет",
        "crumbStories": "Үлгүлүү аңгемелер",
        "crumbLabel": "Breadcrumb",
    },
}
LANG_LINKS = ("az", "de", "en", "ky", "ru")
LANG_TITLES = {
    "az": "Azərbaycan",
    "en": "English",
    "ru": "Русский",
    "ky": "Кыргызча",
    "de": "Deutsch",
}
VERSION = BOOK_ASSET_VERSION
BOOK_JS_VERSION = BOOK_ASSET_VERSION
FONT_VERSION = SITE_CHROME_ASSET_VERSION
SITE_CSS_VERSION = SITE_CHROME_ASSET_VERSION
SITE_JS_VERSION = SITE_CHROME_ASSET_VERSION


def site_chrome(lang: str) -> tuple[str, str]:
    source = (ROOT / lang / "categories" / "aile-ve-terbiye.html").read_text(encoding="utf-8")
    start = source.find('<a class="skip-link"')
    if start < 0:
        start = source.find('<header class="site-header">')
    end = source.find('<nav class="breadcrumbs"')
    if start < 0 or end < 0 or end <= start:
        raise SystemExit(f"Could not copy site chrome from {lang} category page")
    chrome = source[start:end].strip()
    chrome = chrome.replace('href="#main"', 'href="#book-stage"', 1)
    chrome = chrome.replace("/categories/aile-ve-terbiye.html", "/stories/book.html")
    chrome = chrome.replace('href="aile-ve-terbiye.html"', 'href="book.html"')
    chrome = chrome.replace('data-lang-target="aile-ve-terbiye.html"', 'data-lang-target="book.html"')
    chrome = chrome.replace(
        '<a class="brand" href="../../index.html">',
        '<a class="brand" href="../index.html">',
        1,
    )
    for code in LANG_LINKS:
        chrome = chrome.replace(
            f'href="../../{code}/stories/book.html"',
            f'href="../../{code}/stories/book.html" data-book-lang="{code}"',
        )
    i18n = re.search(r'src="\.\./assets/i18n\.js\?v=([^"]+)"', source)
    i18n_version = i18n.group(1) if i18n else "20261219audiolabel"
    return chrome, i18n_version


def site_footer(lang: str) -> str:
    source = (ROOT / lang / "categories" / "aile-ve-terbiye.html").read_text(encoding="utf-8")
    start = source.find('<nav class="page-jump"')
    end = source.find("</footer>", start)
    if start < 0 or end < 0:
        raise SystemExit(f"Could not copy site footer from {lang} category page")
    return source[start : end + len("</footer>")].strip()


def contents_toggle(label: str) -> str:
    return (
        '<button type="button" class="book-bar__contents" id="book-contents-toggle"'
        f' aria-expanded="false" aria-controls="book-contents" aria-label="{label}" title="{label}">'
        '<svg class="book-bar__contents-icon" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round">'
        '<path d="M9 7h11M9 12h11M9 17h11"/>'
        '<path d="M5 7h.01M5 12h.01M5 17h.01"/>'
        "</svg>"
        f'<span class="book-bar__contents-label">{label}</span>'
        "</button>"
    )


def page_html(lang: str) -> str:
    copy = LANGS[lang]
    globe = lang.upper()
    globe_png = ROOT / "assets" / f"language-globe-turk-plus-{globe}.png"
    globe_img = globe_png.name if globe_png.exists() else f"language-globe-turk-plus-{globe}.webp"
    chrome, i18n_version = site_chrome(lang)
    footer = site_footer(lang)
    alternates = "\n".join(
        f'  <link rel="alternate" hreflang="{code}" href="https://birinci.cloud/{code}/stories/book.html" />'
        for code in LANG_LINKS
    )
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
  <meta charset="utf-8" />
  <script src="../../assets/force-local-http.js"></script>
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <meta name="theme-color" content="#0069b4" />
  <meta name="color-scheme" content="light" />
  <title>{copy["title"]}</title>
  <meta name="description" content="{copy["description"]}" />
  <link rel="canonical" href="https://birinci.cloud/{lang}/stories/book.html" />
  <link rel="alternate" hreflang="x-default" href="https://birinci.cloud/en/stories/book.html" />
{alternates}
  <link rel="icon" href="../../assets/favicon-32.png" type="image/png" sizes="32x32" />
  <link rel="stylesheet" href="../../assets/fonts.css?v={FONT_VERSION}" />
  <link rel="stylesheet" href="../../assets/site.css?v={SITE_CSS_VERSION}" />
  <link rel="stylesheet" href="../../assets/book.css?v={VERSION}" />
</head>
<body id="top" class="book-page" data-lang="{lang}" data-wisdom-static-breadcrumbs="true" data-book-wide-pages="true">
  <div class="book-viewport">
  <div class="book-chrome">
    {chrome}
    <nav class="breadcrumbs" aria-label="{copy["crumbLabel"]}">
      <div class="breadcrumbs__inner">
        <ol class="breadcrumbs__list">
          <li class="breadcrumbs__item"><a href="../../index.html">{copy["crumbHome"]}</a></li>
          <li class="breadcrumbs__item"><a href="../index.html#kateqoriyalar">{copy["crumbStories"]}</a></li>
          <li class="breadcrumbs__item" aria-current="page"><span>{copy["heading"]}</span></li>
        </ol>
      </div>
    </nav>
    <div class="book-bar">
      <div class="book-bar__tools">
        <h1 class="visually-hidden">{copy["heading"]}</h1>
        <label class="book-bar__search">
          <span class="visually-hidden" id="book-search-label">{copy["search"]}</span>
          <input id="book-search" type="search" autocomplete="off" spellcheck="false" placeholder="{copy["searchPlaceholder"]}" />
        </label>
        <div class="book-bar__filter">
          <span class="visually-hidden" id="book-author-label">{copy["author"]}</span>
          <div class="book-bar__sel">
            <select id="book-author" aria-labelledby="book-author-label" aria-label="{copy["author"]}">
              <option value="">{copy["allAuthors"]}</option>
              <option value="bakhtiyar">{copy["bakhtiyar"]}</option>
              <option value="etibar">{copy["etibar"]}</option>
            </select>
            <button type="button" class="book-bar__clear" data-clear="author" title="{copy["clearFilter"]}" aria-label="{copy["clearFilter"]}">×</button>
          </div>
        </div>
        <div class="book-bar__filter">
          <span class="visually-hidden" id="book-category-label">{copy["category"]}</span>
          <div class="book-bar__sel">
            <select id="book-category" aria-labelledby="book-category-label" aria-label="{copy["category"]}">
              <option value="">{copy["category"]}</option>
            </select>
            <button type="button" class="book-bar__clear" data-clear="category" title="{copy["clearFilter"]}" aria-label="{copy["clearFilter"]}">×</button>
          </div>
        </div>
        <div class="book-bar__images" role="group" aria-label="{copy["images"]}">
          <button type="button" class="book-bar__icon-btn" data-images-mode="show" aria-pressed="true" title="{copy["showImage"]}" aria-label="{copy["showImage"]}"><svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/></svg></button>
          <button type="button" class="book-bar__icon-btn" data-images-mode="hide" aria-pressed="false" title="{copy["hideImage"]}" aria-label="{copy["hideImage"]}"><svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3l18 18"/><path d="M10.6 10.6a3 3 0 0 0 4.2 4.2"/><path d="M9.9 5.1A11 11 0 0 1 12 5c6.5 0 10 7 10 7a19 19 0 0 1-3.2 4.1"/><path d="M6.1 6.1C3.6 7.8 2 12 2 12s3.5 7 10 7c1.6 0 3.1-.3 4.4-.9"/></svg></button>
        </div>
        <button type="button" class="book-bar__multilingual" id="book-multilingual" aria-label="{copy["multilingual"]}" title="{copy["multilingual"]}">
          <picture>
            <source type="image/webp" srcset="../../assets/language-globe-turk-plus-{globe}.webp" />
            <img src="../../assets/{globe_img}" alt="" width="28" height="28" decoding="async" draggable="false" />
          </picture>
        </button>
        <button type="button" class="book-bar__fullscreen" id="book-fullscreen" aria-pressed="false" title="{copy["fullscreen"]}" aria-label="{copy["fullscreen"]}">
          <svg class="book-bar__fullscreen-expand" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M8 3H5a2 2 0 0 0-2 2v3"/><path d="M16 3h3a2 2 0 0 1 2 2v3"/><path d="M8 21H5a2 2 0 0 1-2-2v-3"/><path d="M16 21h3a2 2 0 0 0 2-2v-3"/></svg>
          <svg class="book-bar__fullscreen-collapse" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" hidden fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M8 3v3a2 2 0 0 1-2 2H3"/><path d="M16 3v3a2 2 0 0 0 2 2h3"/><path d="M8 21v-3a2 2 0 0 0-2-2H3"/><path d="M16 21v-3a2 2 0 0 1 2-2h3"/></svg>
        </button>
        <div class="book-bar__results" id="book-results" hidden></div>
        <p class="book-bar__status" id="book-status" aria-live="polite"></p>
      </div>
    </div>
  </div>

  <main class="book-stage" id="book-stage">
    <div class="book" id="book">
      <div class="book__cast" aria-hidden="true"></div>
      <div class="book__edge book__edge--left" aria-hidden="true"></div>
      <div class="book__edge book__edge--right" aria-hidden="true"></div>
      <article class="leaf leaf--left" id="page-left" tabindex="0"></article>
      <article class="leaf leaf--right" id="page-right" tabindex="0"></article>
      <div class="flip" id="flip" hidden aria-hidden="true">
        <div class="flip__face flip__face--front" id="flip-front"></div>
        <div class="flip__face flip__face--back" id="flip-back"></div>
      </div>
      <div class="book__spine" aria-hidden="true"></div>
    </div>
  </main>

  <button type="button" class="book-contents-backdrop" id="book-contents-backdrop" hidden aria-label="{copy["closeContents"]}"></button>
  <aside class="book-contents" id="book-contents" aria-labelledby="book-contents-title">
    <div class="book-contents__head">
      <h2 id="book-contents-title">{copy["contents"]}</h2>
      <button type="button" class="book-contents__close" id="book-contents-close" aria-label="{copy["closeContents"]}">&times;</button>
    </div>
    <ol class="book-contents__list" id="book-contents-list"></ol>
  </aside>

  <nav class="book-nav" aria-label="Book pages">
    {contents_toggle(copy["contents"])}
    <button type="button" id="book-first" aria-label="First" disabled></button>
    <button type="button" id="book-prev" aria-label="Previous" disabled></button>
    <p class="book-nav__count" id="book-count"></p>
    <button type="button" id="book-next" aria-label="Next" disabled></button>
    <button type="button" id="book-last" aria-label="Last" disabled></button>
  </nav>

  <div class="audio-player" id="book-mini-player" hidden role="region" aria-label="Audio player">
    <div class="audio-player__inner">
      <div class="audio-player__meta">
        <p class="audio-player__title" id="book-player-title"></p>
      </div>
      <div class="audio-player__progress">
        <span class="audio-player__time" id="book-player-current">0:00</span>
        <input class="audio-player__seek" id="book-player-seek" type="range" aria-label="{copy['playbackPosition']}" min="0" max="0" value="0" step="0.1" />
        <span class="audio-player__time audio-player__time--duration" id="book-player-duration">0:00</span>
      </div>
      <div class="audio-player__controls">
        <button type="button" class="audio-player__btn audio-player__goto" id="book-goto-story" hidden disabled></button>
        <button type="button" class="audio-player__btn" id="book-player-back" aria-label="−15">−15</button>
        <button type="button" class="audio-player__btn audio-player__btn--play" id="book-player-play" aria-pressed="false"></button>
        <button type="button" class="audio-player__btn" id="book-player-fwd" aria-label="+15">+15</button>
        <div class="audio-player__speed" id="book-player-speed" role="group">
          <span class="audio-player__speed-label" id="book-player-speed-label">Speed</span>
          <button type="button" class="audio-player__speed-btn" data-speed="0.75" aria-pressed="false">0.75×</button>
          <button type="button" class="audio-player__speed-btn" data-speed="1" aria-pressed="true">1×</button>
          <button type="button" class="audio-player__speed-btn" data-speed="1.25" aria-pressed="false">1.25×</button>
          <button type="button" class="audio-player__speed-btn" data-speed="1.5" aria-pressed="false">1.5×</button>
          <button type="button" class="audio-player__speed-btn" data-speed="1.75" aria-pressed="false">1.75×</button>
          <button type="button" class="audio-player__speed-btn" data-speed="2" aria-pressed="false">2×</button>
        </div>
        <div class="audio-player__volume-wrap">
          <button type="button" class="audio-player__btn" id="book-player-mute" aria-pressed="false"></button>
          <input class="audio-player__volume" id="book-player-volume" type="range" aria-label="{copy['volume']}" min="0" max="1" value="0.8" step="0.01" />
        </div>
        <button type="button" class="audio-player__btn audio-player__btn--close" id="book-player-close">&times;</button>
      </div>
    </div>
    <audio id="book-player" preload="auto" playsinline></audio>
  </div>

  <div class="leaf leaf--measure" id="book-measure" aria-hidden="true"></div>
  </div>

  {footer}
  <script src="../assets/i18n.js?v={i18n_version}"></script>
  <script src="../../assets/site.js?v={SITE_JS_VERSION}" defer></script>
  <script src="../../assets/book.js?v={BOOK_JS_VERSION}"></script>
</body>
</html>
"""


def main() -> None:
    for lang in LANGS:
        path = ROOT / lang / "stories" / "book.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(page_html(lang), encoding="utf-8")
        print(path.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    main()
