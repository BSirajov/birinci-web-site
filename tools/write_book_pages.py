"""Write the per-language book reading pages."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANGS = {
    "az": {
        "title": "Kitab · Birİnci",
        "heading": "Kitab",
        "description": "İbrətamiz hekayələri kitab səhifələri kimi oxuyun.",
        "back": "Ana səhifə",
        "search": "Axtar",
        "contents": "Mündəricat",
        "closeContents": "Mündəricatı bağla",
    },
    "en": {
        "title": "Book · Birİnci",
        "heading": "Book",
        "description": "Read the edifying stories as book pages.",
        "back": "Home",
        "search": "Search",
        "contents": "Contents",
        "closeContents": "Close contents",
    },
    "de": {
        "title": "Buch · Birİnci",
        "heading": "Buch",
        "description": "Die lehrreichen Geschichten als Buchseiten lesen.",
        "back": "Startseite",
        "search": "Suche",
        "contents": "Inhalt",
        "closeContents": "Inhalt schließen",
    },
    "ru": {
        "title": "Книга · Birİnci",
        "heading": "Книга",
        "description": "Читайте поучительные рассказы как страницы книги.",
        "back": "Главная",
        "search": "Поиск",
        "contents": "Содержание",
        "closeContents": "Закрыть содержание",
    },
    "ky": {
        "title": "Китеп · Birİnci",
        "heading": "Китеп",
        "description": "Таалим-тарбиялык аңгемелерди китеп барактарындай окуңуз.",
        "back": "Башкы бет",
        "search": "Издөө",
        "contents": "Мазмуну",
        "closeContents": "Мазмунду жабуу",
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
VERSION = "20261220booksync2"
FONT_VERSION = "20261220hero"


def page_html(lang: str) -> str:
    copy = LANGS[lang]
    links = "\n".join(
        (
            f'      <a href="../../{code}/stories/book.html" hreflang="{code}" '
            f'data-book-lang="{code}" title="{LANG_TITLES[code]}">'
            f'<img class="book-bar__lang-flag" src="../../flags/{code}.svg" alt="" '
            f'width="20" height="14" decoding="async" />'
            f"<span>{code.upper()}</span></a>"
        )
        for code in LANG_LINKS
    )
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
  <link rel="stylesheet" href="../../assets/book.css?v={VERSION}" />
</head>
<body class="book-page" data-lang="{lang}">
  <header class="book-bar">
    <h1 class="visually-hidden">{copy["heading"]}</h1>
    <a class="book-bar__back" href="../index.html">{copy["back"]}</a>
    <button type="button" class="book-bar__contents" id="book-contents-toggle" aria-expanded="false" aria-controls="book-contents">{copy["contents"]}</button>
    <label class="book-bar__search">
      <span class="visually-hidden" id="book-search-label">{copy["search"]}</span>
      <input id="book-search" type="search" autocomplete="off" spellcheck="false" />
    </label>
    <nav class="book-bar__langs" aria-label="Language">
{links}
    </nav>
    <div class="book-bar__results" id="book-results" hidden></div>
    <p class="book-bar__status" id="book-status" aria-live="polite"></p>
  </header>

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

  <aside class="book-contents" id="book-contents" hidden>
    <div class="book-contents__head">
      <h2 id="book-contents-title">{copy["contents"]}</h2>
      <button type="button" class="book-contents__close" id="book-contents-close" aria-label="{copy["closeContents"]}">&times;</button>
    </div>
    <ol class="book-contents__list" id="book-contents-list"></ol>
  </aside>

  <nav class="book-nav" aria-label="Book pages">
    <button type="button" id="book-first" aria-label="First"><span class="book-nav__glyph" aria-hidden="true">«</span></button>
    <button type="button" id="book-prev" aria-label="Previous"><span class="book-nav__glyph" aria-hidden="true">‹</span></button>
    <p class="book-nav__count" id="book-count"></p>
    <button type="button" id="book-next" aria-label="Next"><span class="book-nav__glyph" aria-hidden="true">›</span></button>
    <button type="button" id="book-last" aria-label="Last"><span class="book-nav__glyph" aria-hidden="true">»</span></button>
  </nav>

  <div class="audio-player" id="book-mini-player" hidden role="region" aria-label="Audio player">
    <div class="audio-player__inner">
      <div class="audio-player__meta">
        <p class="audio-player__title" id="book-player-title"></p>
      </div>
      <div class="audio-player__progress">
        <span class="audio-player__time" id="book-player-current">0:00</span>
        <input class="audio-player__seek" id="book-player-seek" type="range" min="0" max="0" value="0" step="0.1" />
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
          <input class="audio-player__volume" id="book-player-volume" type="range" min="0" max="1" value="0.8" step="0.01" />
        </div>
        <button type="button" class="audio-player__btn audio-player__btn--close" id="book-player-close">&times;</button>
      </div>
    </div>
    <audio id="book-player" preload="auto" playsinline></audio>
  </div>

  <div class="leaf leaf--measure" id="book-measure" aria-hidden="true"></div>
  <script src="../../assets/book.js?v={VERSION}"></script>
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
