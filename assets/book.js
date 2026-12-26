(function () {
  "use strict";

  const LANGS = ["az", "en", "ru", "ky", "de"];
  const AUDIO_LANGS = { az: 1, de: 1 };
  const LISTEN_ICON =
    '<svg class="tools-bar__glyph" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon><path d="M15.54 8.46a5 5 0 0 1 0 7.07"></path><path d="M19.07 4.93a10 10 0 0 1 0 14.14"></path></svg>';
  const STOP_ICON =
    '<svg class="tools-bar__glyph" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon><path d="M15.54 8.46a5 5 0 0 1 0 7.07"></path><path d="M19.07 4.93a10 10 0 0 1 0 14.14"></path><path d="M3 3l18 18"></path></svg>';
  const VIDEO_ICON =
    '<svg class="tools-bar__glyph" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="6" width="13" height="12" rx="2"></rect><path d="m16 10 5-3v10l-5-3z"></path></svg>';
  const STORY_VIDEO_STEM = "stay-calm-arif";
  const STORY_VIDEO_SRC = "../../az/wisdom-stories/video/stay-calm-arif.mp4?v=20261223video";
  const UI = {
    az: {
      search: "Axtar",
      audio: "Audio",
      video: "Video",
      watch: "Videonu izlə",
      closeVideo: "Videonu bağla",
      listen: "Mətni dinlə",
      stop: "Dayandır",
      first: "Birinci",
      prev: "Əvvəlki",
      next: "Növbəti",
      last: "Sonuncu",
      empty: "Uyğun hekayə yoxdur.",
      noAudio: "Bu hekayənin səs yazısı yoxdur.",
      page: "Səhifə",
      play: "Oynat",
      resume: "Davam et",
      mute: "Səssiz",
      speed: "Sürət",
      close: "Pleyeri bağla",
      goto: "Cari hekayəyə keç",
      player: "Səs pleyeri",
      contents: "Mündəricat",
      closeContents: "Mündəricatı bağla",
      author: "Müəllif",
      allAuthors: "Bütün müəlliflər",
      bakhtiyar: "Bəxtiyar Siracov",
      etibar: "Etibar Siracsoy",
      category: "Kateqoriya",
      clearFilter: "Filtri sil",
      images: "Şəkillər",
      showImage: "Şəkli göstər",
      hideImage: "Şəkli gizlət",
      multilingual: "Çoxdilli görünüş",
      fullscreen: "Tam ekran",
      exitFullscreen: "Tam ekrandan çıx",
      closeCompare: "Bağla",
    },
    en: {
      search: "Search",
      audio: "AUDIO",
      listen: "Listen",
      stop: "Stop",
      first: "First",
      prev: "Previous",
      next: "Next",
      last: "Last",
      empty: "No matching story.",
      noAudio: "This story has no recording.",
      page: "Page",
      play: "Play",
      resume: "Resume",
      mute: "Mute",
      speed: "Speed",
      close: "Close player",
      goto: "Go to current story",
      player: "Audio player",
      contents: "Contents",
      closeContents: "Close contents",
      author: "Author",
      allAuthors: "All authors",
      bakhtiyar: "Bakhtiyar Sirajov",
      etibar: "Etibar Siracsoy",
      category: "Category",
      clearFilter: "Clear filter",
      images: "Images",
      showImage: "Show image",
      hideImage: "Hide image",
      multilingual: "Multilingual View",
      fullscreen: "Full screen",
      exitFullscreen: "Exit full screen",
      closeCompare: "Close",
    },
    de: {
      search: "Suche",
      audio: "AUDIO",
      listen: "Anhören",
      stop: "Stoppen",
      first: "Erste",
      prev: "Vorherige",
      next: "Nächste",
      last: "Letzte",
      empty: "Keine passende Geschichte.",
      noAudio: "Für diese Geschichte gibt es keine Aufnahme.",
      page: "Seite",
      play: "Abspielen",
      resume: "Fortsetzen",
      mute: "Stummschalten",
      speed: "Geschwindigkeit",
      close: "Wiedergabe schließen",
      goto: "Zur aktuellen Geschichte",
      player: "Audioplayer",
      contents: "Inhalt",
      closeContents: "Inhalt schließen",
      author: "Autor",
      allAuthors: "Alle Autoren",
      bakhtiyar: "Bakhtiyar Sirajov",
      etibar: "Etibar Siracsoy",
      category: "Kategorie",
      clearFilter: "Filter zurücksetzen",
      images: "Bilder",
      showImage: "Bild anzeigen",
      hideImage: "Bild ausblenden",
      multilingual: "Mehrsprachige Ansicht",
      fullscreen: "Vollbild",
      exitFullscreen: "Vollbild beenden",
      closeCompare: "Schließen",
    },
    ru: {
      search: "Поиск",
      audio: "АУДИО",
      listen: "Слушать",
      stop: "Стоп",
      first: "Первая",
      prev: "Предыдущая",
      next: "Следующая",
      last: "Последняя",
      empty: "Подходящих рассказов нет.",
      noAudio: "У этого рассказа нет записи.",
      page: "Страница",
      play: "Играть",
      resume: "Продолжить",
      mute: "Без звука",
      speed: "Скорость",
      close: "Закрыть плеер",
      goto: "К текущему рассказу",
      player: "Аудиоплеер",
      contents: "Содержание",
      closeContents: "Закрыть содержание",
      author: "Автор",
      allAuthors: "Все авторы",
      bakhtiyar: "Бахтияр Сираджов",
      etibar: "Этибар Сираджсой",
      category: "Категория",
      clearFilter: "Сбросить фильтр",
      images: "Изображения",
      showImage: "Показать изображение",
      hideImage: "Скрыть изображение",
      multilingual: "Многоязычный вид",
      fullscreen: "Полный экран",
      exitFullscreen: "Выйти из полного экрана",
      closeCompare: "Закрыть",
    },
    ky: {
      search: "Издөө",
      audio: "АУДИО",
      listen: "Текстти угуу",
      stop: "Токтотуу",
      first: "Биринчи",
      prev: "Мурунку",
      next: "Кийинки",
      last: "Акыркы",
      empty: "Дал келген аңгеме жок.",
      noAudio: "Бул аңгеменин үн жазуусу жок.",
      page: "Бет",
      play: "Ойнотуу",
      resume: "Улантуу",
      mute: "Үнсүз",
      speed: "Ылдамдык",
      close: "Плеерди жабуу",
      goto: "Учурдагы аңгемеге өтүү",
      player: "Аудио плеер",
      contents: "Мазмуну",
      closeContents: "Мазмунду жабуу",
      author: "Автор",
      allAuthors: "Бардык авторлор",
      bakhtiyar: "Бахтияр Сиражов",
      etibar: "Этибар Сиражсой",
      category: "Категория",
      clearFilter: "Фильтрди тазалоо",
      images: "Сүрөттөр",
      showImage: "Сүрөттү көрсөтүү",
      hideImage: "Сүрөттү жашыруу",
      multilingual: "Көп тилдүү көрүнүш",
      fullscreen: "Толук экран",
      exitFullscreen: "Толук экрандан чыгуу",
      closeCompare: "Жабуу",
    },
  };
  const ALPHABETS = {
    az: "A B C Ç D E Ə F G Ğ H X I İ J K Q L M N O Ö P R S Ş T U Ü V Y Z",
    ky: "А Б В Г Д Е Ё Ж З И Й К Л М Н Ң О Ө П Р С Т У Ү Ф Х Ц Ч Ш Щ Ъ Ы Ь Э Ю Я",
  };
  const MORAL_RE = /^(ibrət|ibret|nəticə|moral|lesson|(?:die\s+)?lehre|мораль|урок|үлгү|сабак)\s*:/i;
  const isMoralParagraph = (text) => MORAL_RE.test(String(text || "").trim().replace(/\u0130/g, "i"));

  const els = {
    search: document.getElementById("book-search"),
    searchLabel: document.getElementById("book-search-label"),
    results: document.getElementById("book-results"),
    status: document.getElementById("book-status"),
    left: document.getElementById("page-left"),
    right: document.getElementById("page-right"),
    flip: document.getElementById("flip"),
    flipFront: document.getElementById("flip-front"),
    flipBack: document.getElementById("flip-back"),
    first: document.getElementById("book-first"),
    prev: document.getElementById("book-prev"),
    next: document.getElementById("book-next"),
    last: document.getElementById("book-last"),
    count: document.getElementById("book-count"),
    book: document.getElementById("book"),
    player: document.getElementById("book-mini-player"),
    title: document.getElementById("book-player-title"),
    current: document.getElementById("book-player-current"),
    duration: document.getElementById("book-player-duration"),
    seek: document.getElementById("book-player-seek"),
    play: document.getElementById("book-player-play"),
    back: document.getElementById("book-player-back"),
    fwd: document.getElementById("book-player-fwd"),
    speed: document.getElementById("book-player-speed"),
    speedLabel: document.getElementById("book-player-speed-label"),
    mute: document.getElementById("book-player-mute"),
    volume: document.getElementById("book-player-volume"),
    close: document.getElementById("book-player-close"),
    goto: document.getElementById("book-goto-story"),
    measure: document.getElementById("book-measure"),
    contents: document.getElementById("book-contents"),
    contentsTitle: document.getElementById("book-contents-title"),
    contentsList: document.getElementById("book-contents-list"),
    contentsToggle: document.getElementById("book-contents-toggle"),
    contentsClose: document.getElementById("book-contents-close"),
    contentsBackdrop: document.getElementById("book-contents-backdrop"),
    author: document.getElementById("book-author"),
    category: document.getElementById("book-category"),
    images: document.querySelector(".book-bar__images"),
    multilingual: document.getElementById("book-multilingual"),
    fullscreen: document.getElementById("book-fullscreen"),
  };

  const state = {
    lang: "az",
    textScale: 100,
    singlePage: false,
    stories: [],
    pages: [],
    imageSizes: {},
    index: 0,
    focus: 0,
    turning: false,
    queue: false,
    playingStem: "",
    playerOpen: false,
    swipeClick: false,
    layoutKey: "",
    cues: {},
    analyzedCues: {},
    spokenCue: -1,
    allStories: [],
    categories: [],
    author: "",
    category: "",
    showImages: true,
    reading: false,
    readingUsedFullscreen: false,
    paginating: false,
    relayoutQueued: false,
  };

  const audio = document.getElementById("book-player");

  const ui = () => UI[state.lang] || UI.az;
  const NARROW_BOOK_QUERY = "(max-width: 1400px)";
  const LANDSCAPE_SPREAD_QUERY = "(orientation: landscape) and (min-width: 1024px)";
  const narrowBook = () => window.matchMedia(NARROW_BOOK_QUERY).matches;
  const landscapeSpread = () => window.matchMedia(LANDSCAPE_SPREAD_QUERY).matches;
  const readingSpread = () => {
    const stage = document.getElementById("book-stage");
    if (!stage) return false;
    return stage.clientWidth >= 900 && stage.clientHeight >= 520;
  };
  const novelReader = document.body.classList.contains("book-page--novel");
  // Use the outer screen for the same-origin reader dialog.
  let readerScreen = screen;
  try { readerScreen = window.top.screen; } catch {}
  const readerPhone = (navigator.maxTouchPoints > 0 || matchMedia("(any-pointer: coarse)").matches) &&
    Math.min(readerScreen.width, readerScreen.height) < 500;
  document.documentElement.classList.toggle("reader-phone", readerPhone);
  const novelLeaves = [els.left, els.right];
  let novelColumns = 1;

  const syncNovelSpread = () => {
    const stage = document.getElementById("book-stage");
    const { clientWidth, clientHeight } = stage;
    const touchPhone = (navigator.maxTouchPoints > 0 || matchMedia("(any-pointer: coarse)").matches) &&
      Math.min(innerWidth, innerHeight) < 500;
    if (state.singlePage || readerPhone || touchPhone) {
      novelColumns = 1;
    } else if (state.reading) {
      const styles = getComputedStyle(stage);
      const width = clientWidth - parseFloat(styles.paddingLeft) - parseFloat(styles.paddingRight);
      const height = clientHeight - parseFloat(styles.paddingTop) - parseFloat(styles.paddingBottom);
      novelColumns = Math.max(1, Math.floor((width + 8) / (Math.max(1, height * .74) + 8)));
    } else {
      novelColumns = clientWidth >= 760 && clientHeight >= 420 ? 2 : 1;
    }
    while (novelLeaves.length < novelColumns) {
      const leaf = document.createElement("article");
      leaf.className = "leaf";
      leaf.tabIndex = 0;
      els.book.insertBefore(leaf, els.flip);
      novelLeaves.push(leaf);
    }
    novelLeaves.forEach((leaf, slot) => {
      leaf.hidden = slot >= novelColumns;
      leaf.style.setProperty("--novel-slot", slot);
    });
    els.book.style.setProperty("--novel-columns", novelColumns);
    els.book.classList.toggle("book--many-pages", novelColumns > 2);
    document.body.classList.toggle("book-spread", novelColumns > 1);
    return novelColumns > 1;
  };

  const widePagesEnabled = () => document.body.dataset.bookWidePages === "true";
  const widePageCount = () => {
    if (state.singlePage || readerPhone) return 1;
    if (!state.reading || !widePagesEnabled()) return 0;
    const stage = document.getElementById("book-stage");
    if (!stage || stage.clientHeight < 520) return 1;
    if (stage.clientWidth >= 1680) return 4;
    if (stage.clientWidth >= 1200) return 3;
    if (stage.clientWidth >= 900) return 2;
    return 1;
  };
  const ensureWideLeaves = () => {
    if (!els.book || !widePagesEnabled()) return;
    ["page-wide-3", "page-wide-4"].forEach((id) => {
      if (document.getElementById(id)) return;
      const leaf = document.createElement("article");
      leaf.className = "leaf leaf--wide";
      leaf.id = id;
      leaf.tabIndex = 0;
      leaf.hidden = true;
      els.book.insertBefore(leaf, els.flip || null);
    });
  };
  const syncSpreadClass = () => {
    if (novelReader) return syncNovelSpread();
    ensureWideLeaves();
    const stage = document.getElementById("book-stage");
    const roomForSpread = !!(stage && stage.clientWidth >= 740);
    const wide = widePageCount();
    const spread = wide
      ? wide >= 2
      : state.reading
        ? readingSpread()
        : roomForSpread && (!narrowBook() || landscapeSpread());
    document.body.classList.toggle("book-spread", spread);
    if (els.right && document.body.classList.contains("has-reader-toolbar")) els.right.hidden = !spread;
    document.body.classList.toggle("book-pages-3", wide === 3);
    document.body.classList.toggle("book-pages-4", wide === 4);
    ["page-wide-3", "page-wide-4"].forEach((id, index) => {
      const leaf = document.getElementById(id);
      if (leaf) leaf.hidden = wide < index + 3;
    });
    return spread;
  };
  const spreadMode = () => document.body.classList.contains("book-spread");
  const pageStep = () => {
    if (novelReader) return novelColumns;
    if (document.body.classList.contains("book-pages-4")) return 4;
    if (document.body.classList.contains("book-pages-3")) return 3;
    return spreadMode() ? 2 : 1;
  };
  const visibleLeaves = () => {
    if (novelReader) return novelLeaves.slice(0, novelColumns);
    const leaves = [els.left];
    if (pageStep() >= 2 && els.right) leaves.push(els.right);
    if (pageStep() >= 3) leaves.push(document.getElementById("page-wide-3"));
    if (pageStep() >= 4) leaves.push(document.getElementById("page-wide-4"));
    return leaves.filter(Boolean);
  };
  const spreadStart = (index) => {
    const step = pageStep();
    const last = Math.max(0, state.pages.length - 1);
    const safe = Math.max(0, Math.min(index, last));
    return Math.max(0, Math.min(safe - (safe % step), last));
  };
  const pageBlocks = (page) => {
    if (!page) return [];
    if (Array.isArray(page.blocks)) return page.blocks;
    return [page];
  };
  const pageHasStory = (page, storyIndex) => pageBlocks(page).some((block) => block.storyIndex === storyIndex);
  const pageBlockFor = (page, storyIndex) => pageBlocks(page).find((block) => block.storyIndex === storyIndex) || null;
  const mirrorPage = (page) => {
    const first = pageBlocks(page)[0] || { storyIndex: 0, stem: "", image: null, wrap: false, paragraphs: [] };
    page.storyIndex = first.storyIndex;
    page.stem = first.stem || "";
    page.image = first.image || null;
    page.wrap = !!first.wrap;
    page.paragraphs = first.paragraphs || [];
    return page;
  };
  const storyFirstPage = (storyIndex) => {
    const found = state.pages.findIndex((page) => pageHasStory(page, storyIndex));
    return found < 0 ? 0 : found;
  };
  const storyPageLabel = (storyIndex) => {
    const first = storyFirstPage(storyIndex);
    let last = first;
    while (last + 1 < state.pages.length && pageHasStory(state.pages[last + 1], storyIndex)) last += 1;
    const start = first + 1;
    const end = last + 1;
    return start === end ? String(start) : `${start}–${end}`;
  };
  const pageAt = (index) => state.pages[index] || null;
  const storyOnPage = (index) => {
    const page = pageAt(index);
    const block = pageBlocks(page)[0];
    return block ? state.stories[block.storyIndex] || null : null;
  };
  const audioActive = () => state.playerOpen && !!state.playingStem;
  const playingIndex = () => state.stories.findIndex((story) => story.stem === state.playingStem);

  const escapeHtml = (value) =>
    String(value || "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");

  const fold = (value) =>
    String(value || "")
      .normalize("NFD")
      .replace(/\p{M}/gu, "")
      .toLocaleLowerCase(state.lang);

  const foldWithMap = (value) => {
    const source = String(value || "");
    let folded = "";
    const map = [];
    for (let i = 0; i < source.length; ) {
      const point = source.codePointAt(i);
      const char = String.fromCodePoint(point);
      const piece = fold(char);
      for (let k = 0; k < piece.length; k++) map.push(i);
      folded += piece;
      i += char.length;
    }
    map.push(source.length);
    return { source, folded, map };
  };

  const clearSearchHits = (root) => {
    if (!root) return;
    root.querySelectorAll("mark.search-hit").forEach((mark) => {
      const parent = mark.parentNode;
      if (!parent) return;
      while (mark.firstChild) parent.insertBefore(mark.firstChild, mark);
      parent.removeChild(mark);
      try {
        parent.normalize();
      } catch (_) {}
    });
  };

  const paintSearchHits = (root) => {
    if (!root) return;
    clearSearchHits(root);
    const raw = String(els.search && els.search.value || "").trim();
    const needle = fold(raw);
    if (!needle) return;
    const scopes = root.querySelectorAll(".leaf__title, .leaf__text");
    scopes.forEach((scope) => {
      const walker = document.createTreeWalker(scope, NodeFilter.SHOW_TEXT);
      const nodes = [];
      while (walker.nextNode()) nodes.push(walker.currentNode);
      nodes.forEach((node) => {
        if (!needle || !node.nodeValue) return;
        const mapped = foldWithMap(node.nodeValue);
        let from = 0;
        let at = mapped.folded.indexOf(needle, from);
        if (at < 0) return;
        const frag = document.createDocumentFragment();
        while (at >= 0) {
          const start = mapped.map[at];
          const end = mapped.map[at + needle.length];
          if (start > from) frag.appendChild(document.createTextNode(mapped.source.slice(from, start)));
          const mark = document.createElement("mark");
          mark.className = "search-hit";
          mark.textContent = mapped.source.slice(start, end);
          frag.appendChild(mark);
          from = end;
          at = mapped.folded.indexOf(needle, at + needle.length);
        }
        if (from < mapped.source.length) frag.appendChild(document.createTextNode(mapped.source.slice(from)));
        if (node.parentNode) node.parentNode.replaceChild(frag, node);
      });
    });
  };

  const paintBookHighlights = () => {
    visibleLeaves().forEach((leaf) => paintSearchHits(leaf));
    if (els.flip && !els.flip.hidden) {
      paintSearchHits(els.flipFront);
      paintSearchHits(els.flipBack);
    }
  };

  const compareTitles = (left, right) => {
    const collator = new Intl.Collator(state.lang, { usage: "sort", sensitivity: "accent" });
    const alphabet = (ALPHABETS[state.lang] || "").split(" ").filter(Boolean);
    if (!alphabet.length || !alphabet.some((letter, i) => i && collator.compare(alphabet[i - 1], letter) >= 0)) {
      return collator.compare(left, right);
    }
    const normalize = (text) =>
      (state.lang === "az" ? text.replace(/I/g, "ı").replace(/İ/g, "i") : text).toLocaleLowerCase(state.lang);
    const ranks = new Map(alphabet.map((letter, i) => [normalize(letter), i]));
    const a = Array.from(normalize(left));
    const b = Array.from(normalize(right));
    for (let i = 0; i < Math.min(a.length, b.length); i++) {
      if (a[i] === b[i]) continue;
      const ra = ranks.has(a[i]) ? ranks.get(a[i]) : 1000 + a[i].charCodeAt(0);
      const rb = ranks.has(b[i]) ? ranks.get(b[i]) : 1000 + b[i].charCodeAt(0);
      if (ra !== rb) return ra - rb;
    }
    return a.length - b.length;
  };

  const storyHasAudio = (story) => !!(story && story.hasAudio && AUDIO_LANGS[state.lang]);
  const storyHasVideo = (story) => state.lang === "az" && !!(story && story.stem === STORY_VIDEO_STEM);

  const formatTime = (seconds) => {
    const total = Math.max(0, Math.floor(Number(seconds) || 0));
    const mins = Math.floor(total / 60);
    const secs = String(total % 60).padStart(2, "0");
    return `${mins}:${secs}`;
  };

  const audioGroupHtml = (story) => {
    const copy = ui();
    const hasAudio = storyHasAudio(story);
    const hasVideo = storyHasVideo(story);
    if (!hasAudio && !hasVideo) return "";
    const active = audioActive() && story && story.stem === state.playingStem;
    const disabledAttrs = "";
    const missingAttr = "";
    const videoGroup = hasVideo
      ? `
        <div class="story__action-group story__action-group--video">
          <span class="tools-bar__label">${escapeHtml(copy.video || "Video")}</span>
          <div class="tools-bar__views" role="group" aria-label="${escapeHtml(copy.video || "Video")}">
            <button type="button" class="story-video tools-bar__view-btn tools-bar__view-btn--icon" data-story-video data-stem="${escapeHtml(story.stem)}" aria-pressed="false" title="${escapeHtml(copy.watch || "Videonu izlə")}" aria-label="${escapeHtml(copy.watch || "Videonu izlə")}">${VIDEO_ICON}</button>
          </div>
        </div>`
      : "";
    const audioGroup = hasAudio
      ? `
        <div class="story__action-group story__action-group--audio">
          <span class="tools-bar__label">${escapeHtml(copy.audio)}</span>
          <div class="tools-bar__views" role="group" aria-label="${escapeHtml(copy.audio)}">
            <button type="button" class="story-tts tools-bar__view-btn tools-bar__view-btn--icon" data-story-tts data-tts-mode="listen" data-stem="${escapeHtml(story.stem)}" aria-pressed="${active && !audio.paused ? "true" : "false"}" title="${escapeHtml(copy.listen)}" aria-label="${escapeHtml(copy.listen)}"${disabledAttrs}${missingAttr}>${LISTEN_ICON}</button>
            <button type="button" class="story-tts tools-bar__view-btn tools-bar__view-btn--icon" data-story-tts data-tts-mode="stop" data-stem="${escapeHtml(story.stem)}" aria-pressed="${active ? "false" : "true"}" title="${escapeHtml(copy.stop)}" aria-label="${escapeHtml(copy.stop)}"${disabledAttrs}${missingAttr}>${STOP_ICON}</button>
          </div>
        </div>`
      : "";
    return `
      <div class="story__actions">
        ${videoGroup}
        ${audioGroup}
      </div>
    `;
  };

  const imageSrc = (story) => {
    const image = String((story && story.image) || "").trim().replace(/\\/g, "/");
    if (image) {
      return "../" + image.split("/").map((part) => {
        try {
          return encodeURIComponent(decodeURIComponent(part));
        } catch (_) {
          return encodeURIComponent(part);
        }
      }).join("/");
    }
    return `../wisdom-stories/illustrations/${encodeURIComponent(story.stem)}.webp`;
  };

  const splitWords = (text) => String(text || "").trim().split(/\s+/).filter(Boolean);

  const isCreditParagraph = (text, last) => {
    const raw = String(text || "").trim();
    if (!raw) return true;
    if (/(internet\s+sources|internet\s+mənb|mənbə\s*:|source\s*:|kaynak\s*:|источник\s*:)/i.test(raw)) return true;
    if (!last || /[.!?…:]$/.test(raw)) return false;
    const count = splitWords(raw).length;
    return count >= 1 && count <= 4;
  };

  const cueWordsHtml = (text, cueStart) => {
    const words = splitWords(text);
    if (cueStart < 0 || !words.length) return escapeHtml(text);
    return words
      .map((word, index) => `<span class="cue-word" data-cue="${cueStart + index}">${escapeHtml(word)}</span>`)
      .join(" ");
  };

  const headHtml = (story, titleCueStart = -1) => `
      <div class="leaf__head">
        <div class="leaf__heading">
          <p class="leaf__kicker">${escapeHtml(story.category || "")}</p>
          <h2 class="leaf__title">${cueWordsHtml(story.title, titleCueStart)}</h2>
        </div>
        ${audioGroupHtml(story)}
      </div>`;

  const paragraphHtml = (paragraph) =>
    `<p${paragraph.moral ? ' class="is-moral"' : ""}>${cueWordsHtml(paragraph.text, Number.isInteger(paragraph.cueStart) ? paragraph.cueStart : -1)}</p>`;

  const figureHtml = (story, image, measureOnly = false, wrap = false) => {
    if (!story || !image) return "";
    const wrapClass = wrap ? " leaf__figure--wrap" : "";
    if (measureOnly) {
      return `<figure class="leaf__figure leaf__figure--panels${wrapClass}" style="width:${image.width}px;height:${image.height}px"></figure>`;
    }
    const size = state.imageSizes[story.stem] || {};
    const left = Number(size.cropLeft) || 0;
    const right = Number(size.cropRight) || 0;
    const top = Number(size.cropTop) || 0;
    const bottom = Number(size.cropBottom) || 0;
    const visibleW = Math.max(0.2, 1 - left - right);
    const visibleH = Math.max(0.2, 1 - top - bottom);
    const fullWidth = image.width / visibleW;
    const fullHeight = image.height / visibleH;
    const shiftX = fullWidth * left;
    const shiftY = fullHeight * top;
    return `<figure class="leaf__figure leaf__figure--panels${wrapClass}" style="width:${image.width}px;height:${image.height}px"><img src="${imageSrc(story)}" alt="" width="${Math.round(fullWidth)}" height="${Math.round(fullHeight)}" style="width:${fullWidth}px;height:${fullHeight}px;margin-left:-${shiftX}px;margin-top:-${shiftY}px" /></figure>`;
  };

  const blockHtml = (block, measureOnly = false) => {
    const story = state.stories[block.storyIndex];
    if (!story) return "";
    if (coverOnlyBlock(block)) {
      return `<section class="leaf__story leaf__story--cover" data-story-index="${block.storyIndex}" data-stem="${escapeHtml(story.stem)}">
        ${figureHtml(story, block.image, measureOnly, false)}
      </section>`;
    }
    const text = (block.paragraphs || []).map(paragraphHtml).join("");
    return `<section class="leaf__story" data-story-index="${block.storyIndex}" data-stem="${escapeHtml(story.stem)}">
        ${headHtml(story, Number.isInteger(block.titleCueStart) ? block.titleCueStart : -1)}
        ${figureHtml(story, block.image, measureOnly, block.wrap)}
        <div class="leaf__text">${text}</div>
      </section>`;
  };

  const pageHtml = (page, pageNumber) => {
    if (!page) {
      return `<div class="leaf--empty">${escapeHtml(ui().empty)}</div>`;
    }
    return `
      <div class="leaf__body">
        ${pageBlocks(page).map((block) => blockHtml(block, false)).join("")}
      </div>
      <p class="leaf__page">${pageNumber}</p>
    `;
  };

  const markPlayingStories = (node) => {
    if (!node) return;
    node.querySelectorAll(".leaf__story").forEach((storyNode) => {
      storyNode.classList.toggle("is-playing", !!(audioActive() && storyNode.dataset.stem === state.playingStem));
    });
  };

  const renderLeaf = (node, page, pageNumber) => {
    node.innerHTML = pageHtml(page, pageNumber);
    const blocks = page ? pageBlocks(page) : [];
    node.classList.toggle("leaf--cover", blocks.length === 1 && coverOnlyBlock(blocks[0]));
    node.dataset.stem = page ? page.stem : "";
    node.dataset.storyIndex = page ? String(page.storyIndex) : "";
    node.scrollTop = 0;
    if (node === els.right) node.hidden = pageStep() < 2;
    if (node && node.classList.contains("leaf--wide")) node.hidden = pageStep() < (node.id === "page-wide-4" ? 4 : 3);
    markPlayingStories(node);
    paintSearchHits(node);
  };

  const visiblePages = () => {
    const start = state.index;
    return {
      start,
      left: pageAt(start),
      right: spreadMode() ? pageAt(start + 1) : null,
    };
  };

  const pageSide = (pageIndex) => {
    if (pageStep() > 2) return "left";
    return !spreadMode() || pageIndex % 2 === 0 ? "left" : "right";
  };

  const contentMetrics = (side = "left") => {
    const leaf = side === "right" && spreadMode() && els.right ? els.right : els.left;
    const style = getComputedStyle(leaf);
    const width = Math.max(0, leaf.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight));
    const height = Math.max(0, leaf.clientHeight - parseFloat(style.paddingTop) - parseFloat(style.paddingBottom));
    return { width, height };
  };

  let fitMemo = null;

  const invalidateFitMemo = () => {
    fitMemo = null;
  };

  const paragraphMemo = (paragraph) => `${paragraph && paragraph.moral ? 1 : 0}:${paragraph && paragraph.text ? paragraph.text : ""}`;

  const blockMemo = (block) => ({
    storyIndex: block.storyIndex,
    image: block.image ? `${block.image.width}x${block.image.height}` : "",
    wrap: block.wrap ? 1 : 0,
    texts: (block.paragraphs || []).map(paragraphMemo),
  });

  const sameMemoPrefix = (left, right) =>
    left.storyIndex === right.storyIndex &&
    left.image === right.image &&
    left.wrap === right.wrap &&
    left.texts.length === right.texts.length &&
    left.texts.every((text, index) => text === right.texts[index]);

  const rebuildMeasure = (page, side, metrics) => {
    els.measure.style.width = `${metrics.width}px`;
    els.measure.innerHTML = pageBodyHtml(page);
    const body = els.measure.firstElementChild;
    const bottom = body ? pageContentBottom(body) : 0;
    fitMemo = {
      side,
      width: metrics.width,
      blocks: pageBlocks(page).map(blockMemo),
      bottom,
    };
    return bottom;
  };

  const appendedParagraph = (page, side, metrics) => {
    if (!fitMemo || fitMemo.side !== side || Math.abs(fitMemo.width - metrics.width) > 0.5) return null;
    const blocks = pageBlocks(page);
    if (!blocks.length || blocks.length !== fitMemo.blocks.length) return null;
    for (let index = 0; index < blocks.length - 1; index += 1) {
      if (!sameMemoPrefix(fitMemo.blocks[index], blockMemo(blocks[index]))) return null;
    }
    const last = blocks[blocks.length - 1];
    const previous = fitMemo.blocks[blocks.length - 1];
    const current = blockMemo(last);
    if (previous.storyIndex !== current.storyIndex || previous.image !== current.image || previous.wrap !== current.wrap) return null;
    if (current.texts.length !== previous.texts.length + 1) return null;
    if (!previous.texts.every((text, index) => text === current.texts[index])) return null;
    return (last.paragraphs || [])[last.paragraphs.length - 1] || null;
  };

  const measureBlock = (html, side = "left") => {
    invalidateFitMemo();
    const metrics = contentMetrics(side);
    els.measure.style.width = `${metrics.width}px`;
    els.measure.innerHTML = html;
    const node = els.measure.firstElementChild;
    if (!node) return 0;
    const rect = node.getBoundingClientRect();
    const style = getComputedStyle(node);
    return rect.height + (parseFloat(style.marginTop) || 0) + (parseFloat(style.marginBottom) || 0);
  };

  const pageBodyHtml = (page) => `
      <div class="leaf__body">
        ${pageBlocks(page).map((block) => blockHtml(block, true)).join("")}
      </div>`;

  const pageContentBottom = (body) => {
    const top = body.getBoundingClientRect().top;
    let bottom = 0;
    body.querySelectorAll(".leaf__story, .leaf__head, .leaf__figure, .leaf__text p").forEach((node) => {
      bottom = Math.max(bottom, node.getBoundingClientRect().bottom - top);
    });
    return bottom;
  };

  const pageFits = (page, side) => {
    const metrics = contentMetrics(side);
    const extra = appendedParagraph(page, side, metrics);
    if (extra) {
      const body = els.measure.firstElementChild;
      const text = body && body.querySelector(".leaf__story:last-child .leaf__text");
      if (text) {
        text.insertAdjacentHTML("beforeend", paragraphHtml(extra));
        const bottom = pageContentBottom(body);
        fitMemo.bottom = bottom;
        fitMemo.blocks = pageBlocks(page).map(blockMemo);
        return bottom <= metrics.height + 0.5;
      }
    }
    const body = els.measure;
    const bottom = rebuildMeasure(page, side, metrics);
    if (!body.firstElementChild) return true;
    return bottom <= metrics.height + 0.5;
  };

  const pageUsedHeight = (page, side) => {
    if (!pageBlocks(page).length) return 0;
    invalidateFitMemo();
    const metrics = contentMetrics(side);
    els.measure.style.width = `${metrics.width}px`;
    els.measure.innerHTML = pageBodyHtml(page);
    const body = els.measure.firstElementChild;
    return body ? pageContentBottom(body) : 0;
  };

  const shortLandscapeBook = () => window.matchMedia("(orientation: landscape) and (max-height: 520px)").matches;

  const readingImageBudget = (metrics, headHeight, figureGap) => {
    const available = metrics.height - headHeight - Math.max(0, figureGap);
    const shortLandscape = !state.reading && shortLandscapeBook();
    if (!state.reading && !shortLandscape) return { maxWidth: metrics.width, maxHeight: available, wrap: false };
    const root = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
    const wrapWidth = Math.floor(metrics.width * (shortLandscape ? 0.36 : 0.42));
    const textWidth = metrics.width - wrapWidth - Math.round(0.9 * root);
    const wrap = textWidth >= (shortLandscape ? 14 : 18) * root;
    const heightCap = Math.floor(metrics.height * (wrap ? 0.62 : 0.46));
    let maxHeight = Math.min(available, heightCap);
    if (maxHeight < 48 && available >= 48) maxHeight = available;
    return {
      maxWidth: wrap ? wrapWidth : metrics.width,
      maxHeight,
      wrap,
    };
  };

  const fitImage = (size, maxWidth, maxHeight) => {
    if (!size || !size.w || !size.h || maxWidth < 8 || maxHeight < 8) return null;
    const scale = Math.min(maxWidth / size.w, maxHeight / size.h, 1);
    return {
      width: Math.max(1, Math.floor(size.w * scale)),
      height: Math.max(1, Math.floor(size.h * scale)),
    };
  };

  const clonePage = (page) => ({
    blocks: pageBlocks(page).map((block) => ({
      ...block,
      paragraphs: (block.paragraphs || []).map((paragraph) => ({ ...paragraph })),
    })),
  });

  const splitParagraph = (paragraph, page, blockIndex, side) => {
    const words = splitWords(paragraph.text);
    if (words.length <= 1) return { head: paragraph, tail: null };
    let low = 1;
    let high = words.length - 1;
    let best = 1;
    while (low <= high) {
      const mid = Math.floor((low + high) / 2);
      const trial = clonePage(page);
      const block = trial.blocks[blockIndex];
      block.paragraphs = block.paragraphs.concat([{ text: words.slice(0, mid).join(" "), moral: paragraph.moral }]);
      if (pageFits(trial, side)) {
        best = mid;
        low = mid + 1;
      } else {
        high = mid - 1;
      }
    }
    const headText = words.slice(0, best).join(" ");
    const tailText = words.slice(best).join(" ");
    if (!tailText) return { head: paragraph, tail: null };
    return {
      head: { ...paragraph, text: headText, wordCount: best },
      tail: { ...paragraph, text: tailText, sourceWord: paragraph.sourceWord + best, wordCount: words.length - best },
    };
  };

  const storyParagraphs = (story) => {
    const paragraphs = Array.isArray(story.paragraphs) ? story.paragraphs : [];
    let moralIndex = -1;
    paragraphs.forEach((paragraph, i) => {
      if (isMoralParagraph(paragraph)) moralIndex = i;
    });
    return paragraphs
      .map((paragraph, i) => {
        const text = String(paragraph || "").trim();
        return { text, moral: i === moralIndex, sourceParagraph: i, sourceWord: 0, wordCount: splitWords(text).length };
      })
      .filter((paragraph) => paragraph.text);
  };

  const openingParagraphs = (queue, side) => {
    if (!queue.length) return [];
    const root = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
    const need = 3 * 1.02 * 1.5 * root;
    const chosen = [];
    const heightOf = (paragraphs) => measureBlock(`<div class="leaf__text">${paragraphs.map(paragraphHtml).join("")}</div>`, side);
    for (const paragraph of queue) {
      const words = splitWords(paragraph.text);
      let low = 1;
      let high = words.length;
      let best = words.length;
      while (low <= high) {
        const mid = Math.floor((low + high) / 2);
        const trial = chosen.concat([{ text: words.slice(0, mid).join(" "), moral: paragraph.moral }]);
        if (heightOf(trial) >= need) {
          best = mid;
          high = mid - 1;
        } else {
          low = mid + 1;
        }
      }
      chosen.push({ text: words.slice(0, best).join(" "), moral: paragraph.moral });
      if (heightOf(chosen) >= need) break;
    }
    return chosen;
  };

  const coverStory = (story) => !!(story && story.cover);
  const coverOnlyBlock = (block) => {
    const story = block ? state.stories[block.storyIndex] : null;
    return coverStory(story) && !!block.image && !(block.paragraphs || []).length;
  };

  const fitStoryImage = (story, side, roomHeight, figureGapFor) => {
    if (coverStory(story)) {
      const metrics = contentMetrics(side);
      const fitted = fitImage(state.imageSizes[story.stem], metrics.width, Math.max(0, metrics.height - 2));
      return { fitted, budget: { maxWidth: metrics.width, maxHeight: metrics.height, wrap: false } };
    }
    const metrics = contentMetrics(side);
    const room = { width: metrics.width, height: Math.max(0, roomHeight) };
    const headHeight = measureBlock(headHtml(story), side);
    const probe = readingImageBudget(room, headHeight, 0);
    const figureGap = figureGapFor(probe.wrap);
    const budget = readingImageBudget(room, headHeight, figureGap);
    const fitted = fitImage(state.imageSizes[story.stem], budget.maxWidth, budget.maxHeight);
    return { fitted, budget };
  };

  const storyOpeningFits = (page, story, storyIndex, side, imagePending, queue, figureGapFor) => {
    const metrics = contentMetrics(side);
    const roomHeight = metrics.height - pageUsedHeight(page, side);
    if (roomHeight < 48) return false;
    const trial = clonePage(page);
    const block = {
      storyIndex,
      stem: story.stem,
      image: null,
      wrap: false,
      paragraphs: openingParagraphs(queue, side),
    };
    if (imagePending) {
      const placed = fitStoryImage(story, side, roomHeight, figureGapFor);
      if (!placed.fitted || placed.budget.maxHeight < 48) return false;
      block.image = placed.fitted;
      block.wrap = placed.budget.wrap;
    }
    trial.blocks.push(block);
    return pageFits(trial, side);
  };

  const createPaginator = () => {
    const pages = [];
    const figureGapFor = (wrap) => measureBlock(`<figure class="leaf__figure${wrap ? " leaf__figure--wrap" : ""}"><img alt="" width="8" height="8" style="width:8px;height:8px" /></figure>`, "left") - 8;
    let page = null;
    const startPage = () => {
      page = { blocks: [] };
      pages.push(page);
      return page;
    };
    const addStory = (story, storyIndex) => {
      const queue = storyParagraphs(story);
      let imagePending = !!(state.showImages && story.hasImage && state.imageSizes[story.stem]);
      let guard = 0;
      let opened = false;
      while ((imagePending || queue.length || !opened) && guard < 40) {
        guard += 1;
        if (!page) startPage();
        const side = pageSide(pages.length - 1);
        if (!opened && page.blocks.length) {
          const pageHasCover = page.blocks.some((block) => coverStory(state.stories[block.storyIndex]));
          if (coverStory(story) || pageHasCover || !state.reading || !storyOpeningFits(page, story, storyIndex, side, imagePending, queue, figureGapFor)) {
            startPage();
          }
        }
        const block = {
          storyIndex,
          stem: story.stem,
          image: null,
          wrap: false,
          paragraphs: [],
        };
        page.blocks.push(block);
        opened = true;
        const blockIndex = page.blocks.length - 1;
        let deferImage = false;
        if (imagePending) {
          const metrics = contentMetrics(side);
          const roomHeight = page.blocks.length > 1 ? metrics.height - pageUsedHeight({ blocks: page.blocks.slice(0, -1) }, side) : metrics.height;
          const placed = fitStoryImage(story, side, roomHeight, figureGapFor);
          if (placed.fitted && placed.budget.maxHeight >= 48) {
            block.image = placed.fitted;
            block.wrap = placed.budget.wrap;
            imagePending = false;
          } else if (queue.length) {
            deferImage = true;
          } else {
            if (placed.fitted) {
              block.image = placed.fitted;
              block.wrap = placed.budget.wrap;
            }
            imagePending = false;
          }
        }
        while ((!imagePending || deferImage) && queue.length) {
          const next = queue[0];
          const trial = clonePage(page);
          trial.blocks[blockIndex].paragraphs = trial.blocks[blockIndex].paragraphs.concat([next]);
          if (pageFits(trial, side)) {
            block.paragraphs.push(next);
            queue.shift();
            continue;
          }
          if (!block.paragraphs.length) {
            const split = splitParagraph(next, page, blockIndex, side);
            const splitTrial = clonePage(page);
            splitTrial.blocks[blockIndex].paragraphs = [split.head];
            if (!block.image || pageFits(splitTrial, side)) {
              block.paragraphs.push(split.head);
              if (split.tail) queue[0] = split.tail;
              else queue.shift();
            }
          }
          break;
        }
        mirrorPage(page);
        if (!imagePending && !queue.length) {
          if (!state.reading || coverStory(story)) page = null;
          break;
        }
        page = null;
      }
      if (imagePending || queue.length) page = null;
    };
    const finish = () => (pages.length ? pages.map(mirrorPage) : [mirrorPage({ blocks: [{ storyIndex: 0, stem: "", image: null, paragraphs: [] }] })]);
    return { addStory, finish };
  };

  const paginate = () => {
    const paginator = createPaginator();
    state.stories.forEach((story, storyIndex) => paginator.addStory(story, storyIndex));
    state.pages = paginator.finish();
    assignSpeechCues();
  };

  const assignSpeechCues = () => {
    state.stories.forEach((story, storyIndex) => {
      const paragraphs = Array.isArray(story.paragraphs) ? story.paragraphs : [];
      const lastText = String(paragraphs[paragraphs.length - 1] || "").trim();
      let cue = splitWords(story.title).length;
      let firstPage = true;
      state.pages.forEach((page) => {
        pageBlocks(page).forEach((block) => {
          if (block.storyIndex !== storyIndex) return;
          block.titleCueStart = firstPage ? 0 : -1;
          block.bodyCueStart = cue;
          (block.paragraphs || []).forEach((paragraph) => {
            const last = String(paragraph.text || "").trim() === lastText;
            if (isCreditParagraph(paragraph.text, last)) {
              paragraph.cueStart = -1;
              return;
            }
            paragraph.cueStart = cue;
            cue += splitWords(paragraph.text).length;
          });
          block.bodyCueEnd = cue;
          firstPage = false;
        });
        mirrorPage(page);
      });
    });
  };

  const pageAnchor = (page) => {
    if (!page) return null;
    const block = pageBlockFor(page, state.focus) || pageBlocks(page)[0];
    if (!block) return null;
    const first = storyFirstPage(block.storyIndex);
    const paragraph = block.paragraphs?.[0];
    return {
      storyIndex: block.storyIndex,
      offset: Math.max(0, state.pages.indexOf(page) - first),
      image: !!block.image,
      sourceParagraph: paragraph?.sourceParagraph ?? -1,
      sourceWord: paragraph?.sourceWord ?? 0,
      text: paragraph?.text || "",
    };
  };

  const pageForAnchor = (anchor) => {
    if (!anchor) return 0;
    const matches = [];
    state.pages.forEach((page, index) => {
      const block = pageBlockFor(page, anchor.storyIndex);
      if (block) matches.push({ page, block, index });
    });
    if (!matches.length) return 0;
    // A paragraph can be split differently when the viewport or font size changes.
    const passage = matches.find(({ block }) => block.paragraphs?.some((paragraph) =>
      paragraph.sourceParagraph === anchor.sourceParagraph &&
      paragraph.sourceWord <= anchor.sourceWord &&
      anchor.sourceWord < paragraph.sourceWord + paragraph.wordCount
    ));
    if (passage) return passage.index;
    if (anchor.image) {
      const withImage = matches.find(({ block }) => block.image);
      if (withImage) return withImage.index;
    }
    if (anchor.text) {
      const prefix = anchor.text.slice(0, 48);
      const containing = matches.find(({ block }) =>
        (block.paragraphs || []).some((paragraph) => paragraph.text === anchor.text || paragraph.text.startsWith(prefix) || anchor.text.startsWith(paragraph.text))
      );
      if (containing) return containing.index;
    }
    const storyOffset = Number.isInteger(anchor.offset) ? anchor.offset : Math.max(0, state.index - storyFirstPage(anchor.storyIndex));
    const offset = Math.max(0, Math.min(storyOffset, matches.length - 1));
    return matches[offset].index;
  };

  const layoutSignature = () => {
    const left = contentMetrics("left");
    const right = contentMetrics("right");
    return [Math.round(left.width), Math.round(left.height), Math.round(right.width), Math.round(right.height), pageStep(), state.stories.length, state.showImages ? 1 : 0, state.reading ? 1 : 0, state.author, state.category, state.textScale].join(":");
  };

  const detectPanelCrop = (img) => {
    const none = { left: 0, right: 0, top: 0, bottom: 0 };
    if (!img.naturalWidth || !img.naturalHeight) return none;
    const sampleW = Math.min(768, img.naturalWidth);
    const sampleH = Math.max(1, Math.round((img.naturalHeight * sampleW) / img.naturalWidth));
    const canvas = document.createElement("canvas");
    canvas.width = sampleW;
    canvas.height = sampleH;
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    if (!ctx) return none;
    try {
      ctx.drawImage(img, 0, 0, sampleW, sampleH);
      const pixels = ctx.getImageData(0, 0, sampleW, sampleH).data;
      const lumAt = (x, y) => {
        const i = (y * sampleW + x) * 4;
        return 0.2126 * pixels[i] + 0.7152 * pixels[i + 1] + 0.0722 * pixels[i + 2];
      };
      const x0 = Math.floor(sampleW * 0.05);
      const x1 = Math.ceil(sampleW * 0.95);
      const rows = [];
      for (let y = 0; y < sampleH; y++) {
        let sum = 0;
        let sum2 = 0;
        let satSum = 0;
        let count = 0;
        for (let x = x0; x < x1; x++) {
          const i = (y * sampleW + x) * 4;
          const r = pixels[i];
          const g = pixels[i + 1];
          const b = pixels[i + 2];
          const lum = 0.2126 * r + 0.7152 * g + 0.0722 * b;
          sum += lum;
          sum2 += lum * lum;
          satSum += Math.max(r, g, b) - Math.min(r, g, b);
          count += 1;
        }
        const mean = sum / count;
        rows.push({
          sat: satSum / count,
          var: Math.sqrt(Math.max(0, sum2 / count - mean * mean)),
        });
      }
      const gold = (row) => row.sat >= 48 && row.var <= 16;
      const topHits = [];
      const bottomHits = [];
      for (let y = 4; y < Math.floor(sampleH * 0.28); y++) if (gold(rows[y])) topHits.push(y);
      for (let y = Math.floor(sampleH * 0.7); y < sampleH - 3; y++) if (gold(rows[y])) bottomHits.push(y);
      if (!topHits.length || !bottomHits.length) return none;
      const goldTop = Math.max(...topHits);
      const goldBottom = Math.min(...bottomHits);
      if (goldBottom - goldTop < sampleH * 0.4) return none;
      const bandTop = Math.max(0, goldTop - 2);
      const bandBottom = Math.min(sampleH, goldBottom + 3);
      const rowVar = (y) => {
        let sum = 0;
        let sum2 = 0;
        for (let x = 0; x < sampleW; x++) {
          const lum = lumAt(x, y);
          sum += lum;
          sum2 += lum * lum;
        }
        const mean = sum / sampleW;
        return Math.sqrt(Math.max(0, sum2 / sampleW - mean * mean));
      };
      let artTop = -1;
      let artBottom = -1;
      let artRows = 0;
      for (let y = bandTop; y < bandBottom; y++) {
        if (rowVar(y) < 18) continue;
        if (artTop < 0) artTop = y;
        artBottom = y;
        artRows += 1;
      }
      const verticalOnly = {
        left: 0,
        right: 0,
        top: goldTop / sampleH,
        bottom: (sampleH - goldBottom) / sampleH,
      };
      if (artTop < 0 || artRows < (bandBottom - bandTop) * 0.35) return verticalOnly;
      const colVar = (x) => {
        let sum = 0;
        let sum2 = 0;
        let count = 0;
        for (let y = artTop; y <= artBottom; y++) {
          const lum = lumAt(x, y);
          sum += lum;
          sum2 += lum * lum;
          count += 1;
        }
        const mean = sum / count;
        return Math.sqrt(Math.max(0, sum2 / count - mean * mean));
      };
      let artLeft = -1;
      let artRight = -1;
      let artCols = 0;
      for (let x = 0; x < sampleW; x++) {
        if (colVar(x) < 18) continue;
        if (artLeft < 0) artLeft = x;
        artRight = x;
        artCols += 1;
      }
      if (artLeft < 0 || artCols < sampleW * 0.45) return verticalOnly;
      return {
        left: artLeft / sampleW,
        right: (sampleW - 1 - artRight) / sampleW,
        top: artTop / sampleH,
        bottom: (sampleH - 1 - artBottom) / sampleH,
      };
    } catch (_) {
      return none;
    }
  };

  const rememberImageSize = (story, naturalW, naturalH, crop) => {
    const visibleW = Math.max(0.2, 1 - crop.left - crop.right);
    const visibleH = Math.max(0.2, 1 - crop.top - crop.bottom);
    state.imageSizes[story.stem] = {
      w: Math.max(1, Math.round(naturalW * visibleW)),
      h: Math.max(1, Math.round(naturalH * visibleH)),
      cropLeft: crop.left,
      cropRight: crop.right,
      cropTop: crop.top,
      cropBottom: crop.bottom,
    };
  };

  const FONT_SAMPLE = "AaƏəĞğİıÖöŞşÜüÇçWw АаБбВвҮүӨөҢңWw";

  const ensureBookFonts = async () => {
    if (!document.fonts || typeof document.fonts.load !== "function") return;
    try {
      await Promise.all([
        document.fonts.load('400 1.02rem "Source Serif 4"', FONT_SAMPLE),
        document.fonts.load('700 1.02rem "Source Serif 4"', FONT_SAMPLE),
        document.fonts.load('italic 400 1.02rem "Source Serif 4"', FONT_SAMPLE),
        document.fonts.load('italic 700 1.02rem "Source Serif 4"', FONT_SAMPLE),
        document.fonts.load('650 1.55rem Fraunces', FONT_SAMPLE),
        document.fonts.load('600 0.75rem "Source Sans 3"', FONT_SAMPLE),
      ]);
      if (document.fonts.ready) await document.fonts.ready;
    } catch (_) {}
  };

  const loadCropMap = async () => {
    try {
      const response = await fetch("../assets/book-crops.json?v=20261220bookhome");
      if (!response.ok) return {};
      const data = await response.json();
      return data && typeof data === "object" ? data : {};
    } catch (_) {
      return {};
    }
  };

  const loadImageSizes = async () => {
    const crops = await loadCropMap();
    const missing = [];
    state.stories
      .filter((story) => story.hasImage)
      .forEach((story) => {
        const entry = crops[story.stem];
        if (entry && entry.w && entry.h) {
          rememberImageSize(story, Number(entry.w), Number(entry.h), {
            left: Number(entry.left) || 0,
            right: Number(entry.right) || 0,
            top: Number(entry.top) || 0,
            bottom: Number(entry.bottom) || 0,
          });
          return;
        }
        missing.push(story);
      });
    if (!missing.length) return;
    await Promise.all(
      missing.map(
        (story) =>
          new Promise((resolve) => {
            const img = new Image();
            img.onload = () => {
              const crop = story.crop === false ? { left: 0, right: 0, top: 0, bottom: 0 } : detectPanelCrop(img);
              rememberImageSize(story, img.naturalWidth, img.naturalHeight, crop);
              resolve();
            };
            img.onerror = () => resolve();
            img.src = imageSrc(story);
          })
      )
    );
  };

  const spokenWordList = (story) => {
    const words = splitWords(story && story.title);
    const paragraphs = Array.isArray(story && story.paragraphs) ? story.paragraphs : [];
    paragraphs.forEach((text, index) => {
      if (!isCreditParagraph(text, index === paragraphs.length - 1)) words.push(...splitWords(text));
    });
    return words;
  };

  const estimatedCueStarts = (story) => {
    const words = spokenWordList(story);
    const duration = Number.isFinite(audio.duration) ? audio.duration : 0;
    if (!words.length || duration <= 0) return [];
    const titleCount = splitWords(story.title).length;
    const weights = words.map((word) => Math.max(1, word.replace(/[^\p{L}\p{N}]+/gu, "").length));
    const titleWeight = weights.slice(0, titleCount).reduce((sum, weight) => sum + weight, 0) || 1;
    const bodyWeight = weights.slice(titleCount).reduce((sum, weight) => sum + weight, 0) || 1;
    const pause = duration > 4 ? 1.8 : Math.min(1.8, Math.max(0, duration * 0.2));
    const titleBudget = Math.min(duration * 0.18, Math.max(1.2, duration * (titleWeight / (titleWeight + bodyWeight))));
    const bodyBudget = Math.max(0.4, duration - titleBudget - pause);
    const starts = [];
    let cursor = 0;
    weights.forEach((weight, index) => {
      if (index < titleCount) {
        starts.push(titleBudget * (cursor / titleWeight));
        cursor += weight;
        return;
      }
      if (index === titleCount) cursor = 0;
      starts.push(titleBudget + pause + bodyBudget * (cursor / bodyWeight));
      cursor += weight;
    });
    return starts;
  };

  const evenCueStarts = (starts) => {
    const out = (starts || []).map((value) => Number(value) || 0);
    let index = 0;
    while (index < out.length) {
      let end = index + 1;
      while (end < out.length && out[end] <= out[index] + 0.001) end += 1;
      if (end - index > 1) {
        const next = end < out.length ? out[end] : out[index] + 0.32 * (end - index);
        const span = Math.max(0.05, next - out[index]);
        for (let cursor = index; cursor < end; cursor += 1) {
          out[cursor] = out[index] + span * ((cursor - index) / (end - index));
        }
      }
      index = end;
    }
    return out;
  };

  const cueTrackReliable = (starts) => {
    if (!Array.isArray(starts) || starts.length < 2) return false;
    let flat = 0;
    let run = 1;
    let longest = 1;
    for (let index = 1; index < starts.length; index += 1) {
      if (Number(starts[index]) <= Number(starts[index - 1]) + 0.001) {
        flat += 1;
        run += 1;
        if (run > longest) longest = run;
      } else {
        run = 1;
      }
    }
    return longest <= 4 && flat <= Math.max(6, Math.round(starts.length * 0.1));
  };

  const savedCueStarts = (story) => {
    if (!story) return null;
    const saved = state.cues[story.stem];
    const expected = spokenWordList(story).length;
    if (Array.isArray(saved) && saved.length === expected && cueTrackReliable(saved)) return evenCueStarts(saved);
    return null;
  };

  const cueStartsFor = (story) => {
    if (!story) return [];
    const saved = savedCueStarts(story);
    if (saved) return saved;
    const analyzed = state.analyzedCues[story.stem];
    const expected = spokenWordList(story).length;
    if (Array.isArray(analyzed) && analyzed.length === expected) return analyzed;
    return estimatedCueStarts(story);
  };

  const cueIndexAt = (starts, time) => {
    if (!starts.length) return -1;
    const lead = 0.08 * (audio.playbackRate || 1);
    let found = 0;
    for (let i = 0; i < starts.length; i++) {
      if (starts[i] <= time + lead) found = i;
      else break;
    }
    return found;
  };

  const pageIndexForCue = (storyIndex, cue) => {
    let last = -1;
    for (let i = 0; i < state.pages.length; i++) {
      const page = state.pages[i];
      const block = pageBlockFor(page, storyIndex);
      if (!block) continue;
      last = i;
      const titleHit = block.titleCueStart === 0 && cue < splitWords(state.stories[storyIndex].title).length;
      const bodyHit = cue >= block.bodyCueStart && cue < block.bodyCueEnd;
      if (titleHit || bodyHit) return i;
    }
    return last;
  };

  const paintSpokenWord = () => {
    document.querySelectorAll(".cue-word.is-spoken").forEach((node) => node.classList.remove("is-spoken"));
    if (!audioActive() || state.spokenCue < 0 || !state.playingStem) return;
    const scope = `.leaf .leaf__story[data-stem="${CSS.escape(state.playingStem)}"], .flip__face .leaf__story[data-stem="${CSS.escape(state.playingStem)}"], .flip__slice .leaf__story[data-stem="${CSS.escape(state.playingStem)}"]`;
    document.querySelectorAll(scope).forEach((root) => {
      root.querySelectorAll(`.cue-word[data-cue="${state.spokenCue}"]`).forEach((node) => node.classList.add("is-spoken"));
    });
  };

  let followTicket = 0;
  const followSpokenPage = () => {
    if (!audioActive() || state.turning || state.paginating || state.spokenCue < 0) return;
    const storyIndex = playingIndex();
    if (storyIndex < 0) return;
    const pageIndex = pageIndexForCue(storyIndex, state.spokenCue);
    if (pageIndex < 0) return;
    const visibleEnd = state.index + pageStep();
    if (pageIndex >= state.index && pageIndex < visibleEnd) return;
    const ticket = ++followTicket;
    turnTo(pageIndex, pageIndex > state.index ? "next" : "prev").then(() => {
      if (ticket === followTicket) paintSpokenWord();
    });
  };

  const syncSpeechHighlight = (follow = false) => {
    if (!audioActive()) {
      state.spokenCue = -1;
      paintSpokenWord();
      return;
    }
    const story = state.stories[playingIndex()];
    const starts = cueStartsFor(story);
    state.spokenCue = cueIndexAt(starts, audio.currentTime || 0);
    paintSpokenWord();
    if (follow && !audio.paused) followSpokenPage();
  };

  const loadSpeechCues = async () => {
    if (!AUDIO_LANGS[state.lang]) return;
    try {
      const response = await fetch(`../assets/book-audio-cues.json?v=${Date.now()}`, { cache: "no-store" });
      if (!response.ok) return;
      const data = await response.json();
      if (data && typeof data === "object") state.cues = data;
    } catch (_) {}
  };

  let cueContext = null;
  const cueAudioContext = async () => {
    const Ctor = window.AudioContext || window.webkitAudioContext;
    if (!Ctor) return null;
    if (!cueContext) cueContext = new Ctor();
    if (cueContext.state === "suspended") {
      try {
        await cueContext.resume();
      } catch (_) {}
    }
    return cueContext;
  };

  const wordWeight = (word) => Math.max(1, String(word || "").replace(/[^\p{L}\p{N}]+/gu, "").length);

  const placeWords = (words, start, end) => {
    if (!words.length) return [];
    const weights = words.map(wordWeight);
    const total = weights.reduce((sum, weight) => sum + weight, 0) || 1;
    const span = Math.max(0.2, end - start);
    const starts = [];
    let cursor = 0;
    weights.forEach((weight) => {
      starts.push(start + span * (cursor / total));
      cursor += weight;
    });
    return starts;
  };

  const speechSpansFromBuffer = (buffer) => {
    const sampleRate = buffer.sampleRate || 44100;
    const frames = buffer.length;
    const channel = new Float32Array(frames);
    for (let channelIndex = 0; channelIndex < buffer.numberOfChannels; channelIndex += 1) {
      const data = buffer.getChannelData(channelIndex);
      for (let index = 0; index < frames; index += 1) channel[index] += data[index] / buffer.numberOfChannels;
    }
    const hop = Math.max(1, Math.round(sampleRate * 0.02));
    const energies = [];
    for (let index = 0; index < frames; index += hop) {
      const end = Math.min(frames, index + hop);
      let sum = 0;
      for (let cursor = index; cursor < end; cursor += 1) sum += channel[cursor] * channel[cursor];
      energies.push(Math.sqrt(sum / Math.max(1, end - index)));
    }
    const ranked = energies.slice().sort((a, b) => a - b);
    const noise = ranked[Math.floor(ranked.length * 0.2)] || 0;
    const peak = ranked[Math.floor(ranked.length * 0.95)] || 1;
    const threshold = Math.max(noise * 3.5, peak * 0.08, 250 / 32768);
    const mask = energies.map((energy) => energy >= threshold);
    const gap = Math.max(1, Math.round(0.12 / 0.02));
    for (let index = 0; index < mask.length; ) {
      if (mask[index]) {
        index += 1;
        continue;
      }
      let end = index;
      while (end < mask.length && !mask[end]) end += 1;
      if (index > 0 && end < mask.length && end - index <= gap) {
        for (let cursor = index; cursor < end; cursor += 1) mask[cursor] = true;
      }
      index = end;
    }
    const minRun = Math.max(1, Math.round(0.06 / 0.02));
    for (let index = 0; index < mask.length; ) {
      if (!mask[index]) {
        index += 1;
        continue;
      }
      let end = index;
      while (end < mask.length && mask[end]) end += 1;
      if (end - index < minRun) {
        for (let cursor = index; cursor < end; cursor += 1) mask[cursor] = false;
      }
      index = end;
    }
    const spans = [];
    for (let index = 0; index < mask.length; ) {
      if (!mask[index]) {
        index += 1;
        continue;
      }
      let end = index;
      while (end < mask.length && mask[end]) end += 1;
      spans.push([index * 0.02, end * 0.02]);
      index = end;
    }
    return { spans, duration: frames / sampleRate };
  };

  const boundaryCueStarts = (story, buffer) => {
    const words = spokenWordList(story);
    const titleCount = splitWords(story.title).length;
    const { spans, duration } = speechSpansFromBuffer(buffer);
    if (!words.length) return [];
    if (!spans.length) return placeWords(words, 0, Math.max(0.4, duration));
    const window = Math.min(duration, Math.max(8, titleCount * 0.85));
    let splitAt = -1;
    let bestGap = 0.55;
    for (let index = 1; index < spans.length; index += 1) {
      const gap = spans[index][0] - spans[index - 1][1];
      if (spans[index - 1][1] <= window && gap > bestGap) {
        bestGap = gap;
        splitAt = index;
      }
    }
    const titleStart = spans[0][0];
    const speechEnd = spans[spans.length - 1][1];
    const titleEnd = splitAt < 0 ? titleStart : spans[splitAt - 1][1];
    const bodyStart = splitAt < 0 ? titleStart : spans[splitAt][0];
    return placeWords(words.slice(0, titleCount), titleStart, Math.max(titleStart + 0.2, titleEnd)).concat(
      placeWords(words.slice(titleCount), bodyStart, Math.max(bodyStart + 0.2, speechEnd))
    );
  };

  const analyzeStoryCues = async (story) => {
    if (!story || savedCueStarts(story) || state.analyzedCues[story.stem]) return;
    try {
      const context = await cueAudioContext();
      if (!context) return;
      const response = await fetch(`../wisdom-stories/audio/${encodeURIComponent(story.stem)}.mp3`);
      if (!response.ok) return;
      const bytes = await response.arrayBuffer();
      const buffer = await context.decodeAudioData(bytes.slice(0));
      if (savedCueStarts(story)) return;
      const starts = boundaryCueStarts(story, buffer);
      if (starts.length === spokenWordList(story).length) state.analyzedCues[story.stem] = starts;
    } catch (_) {}
  };

  let speechFrame = 0;
  let cuePoll = 0;
  const stopSpeechClock = () => {
    if (speechFrame) cancelAnimationFrame(speechFrame);
    speechFrame = 0;
  };
  const startSpeechClock = () => {
    stopSpeechClock();
    const tick = () => {
      speechFrame = 0;
      if (!audioActive() || audio.paused || audio.ended) return;
      syncSpeechHighlight(true);
      speechFrame = requestAnimationFrame(tick);
    };
    speechFrame = requestAnimationFrame(tick);
  };
  const stopCuePoll = () => {
    if (cuePoll) clearInterval(cuePoll);
    cuePoll = 0;
  };
  const refreshPlayingCues = async () => {
    const stem = state.playingStem;
    if (!stem) return;
    await loadSpeechCues();
    if (state.playingStem !== stem) return;
    const story = state.stories[playingIndex()];
    if (!story) return;
    if (!savedCueStarts(story)) await analyzeStoryCues(story);
    if (state.playingStem === stem) syncSpeechHighlight(!audio.paused);
  };
  const watchPlayingCues = () => {
    stopCuePoll();
    cuePoll = setInterval(() => {
      const story = state.stories[playingIndex()];
      if (!audioActive() || !story) {
        stopCuePoll();
        return;
      }
      if (savedCueStarts(story)) {
        stopCuePoll();
        return;
      }
      loadSpeechCues().then(() => {
        if (state.playingStem === story.stem && savedCueStarts(story)) {
          stopCuePoll();
          syncSpeechHighlight(!audio.paused);
        }
      });
    }, 8000);
  };

  let audioLayoutHeight = 0;

  const syncPlayer = () => {
    const copy = ui();
    const active = audioActive();
    els.player.hidden = !active;
    els.player.toggleAttribute("hidden", !active);
    document.body.classList.toggle("audio-player-open", active);
    els.player.setAttribute("aria-label", copy.player);
    els.goto.textContent = copy.goto;
    els.goto.hidden = !active;
    els.goto.disabled = !active;
    els.goto.toggleAttribute("hidden", !active);
    els.speedLabel.textContent = copy.speed;
    els.speed.setAttribute("aria-label", copy.speed);
    els.mute.setAttribute("aria-label", copy.mute);
    els.mute.textContent = copy.mute;
    els.close.setAttribute("aria-label", copy.close);
    const playing = active && !audio.paused && !audio.ended;
    els.play.setAttribute("aria-pressed", playing ? "true" : "false");
    els.play.setAttribute("aria-label", playing ? copy.stop : audio.paused && audio.currentTime ? copy.resume : copy.play);
    els.play.textContent = playing ? "❚❚" : "▶";
    if (active) {
      const story = state.stories[playingIndex()];
      els.title.textContent = story ? story.title : "";
    }
    const duration = Number.isFinite(audio.duration) ? audio.duration : 0;
    els.current.textContent = formatTime(audio.currentTime);
    els.duration.textContent = formatTime(duration);
    els.seek.max = String(duration || 0);
    if (document.activeElement !== els.seek) els.seek.value = String(audio.currentTime || 0);
    let nextHeight = 0;
    if (active) {
      const height = Math.ceil(els.player.getBoundingClientRect().height);
      if (height > 0) {
        document.body.style.setProperty("--audio-player-h", `${height}px`);
        nextHeight = height;
      } else {
        nextHeight = audioLayoutHeight;
      }
    } else {
      document.body.style.removeProperty("--audio-player-h");
    }
    if (nextHeight !== audioLayoutHeight) {
      audioLayoutHeight = nextHeight;
      if (state.pages.length) scheduleDeferredRelayout();
    }
  };

  const syncChrome = () => {
    const copy = ui();
    const total = state.pages.length;
    const start = state.index;
    const end = Math.min(total, start + pageStep());
    document.documentElement.lang = state.lang;
    if (els.search) els.search.placeholder = `${copy.search}…`;
    if (els.searchLabel) els.searchLabel.textContent = copy.search;
    syncFilterChrome();
    els.count.textContent = total
      ? (start + 1 === end ? `${end} / ${total}` : `${start + 1}–${end} / ${total}`)
      : "0 / 0";
    if (!els.count.getAttribute("aria-live")) {
      els.count.setAttribute("aria-live", "polite");
      els.count.setAttribute("aria-atomic", "true");
    }
    const navigationBusy = state.turning || state.paginating;
    els.first.disabled = start <= 0 || navigationBusy;
    els.prev.disabled = start <= 0 || navigationBusy;
    els.next.disabled = end >= total || navigationBusy;
    els.last.disabled = end >= total || navigationBusy;
    const showCorners = peelReading();
    cornerGrips?.show(showCorners && start > 0, showCorners && end < total);
    const focused = state.stories[state.focus];
    if (focused && focused.stem) rememberStem(focused.stem);
    syncLangLinks();
    visibleLeaves().forEach((leaf, slot) => {
      const page = pageAt(start + slot);
      leaf.classList.toggle("is-focused", !!(page && pageHasStory(page, state.focus)));
      leaf.classList.toggle("is-playing", !!(audioActive() && page && pageBlocks(page).some((block) => block.stem === state.playingStem)));
      markPlayingStories(leaf);
    });
    document.querySelectorAll("[data-story-tts]").forEach((button) => {
      const active = audioActive() && button.getAttribute("data-stem") === state.playingStem;
      if (button.getAttribute("data-tts-mode") === "listen") {
        button.setAttribute("aria-pressed", active && !audio.paused ? "true" : "false");
      } else {
        button.setAttribute("aria-pressed", active ? "false" : "true");
      }
    });
    document.body.toggleAttribute("data-audio-playing", audioActive());
    if (els.status) els.status.textContent = "";
    syncContentsChrome();
    syncReadingButton();
    syncPlayer();
  };

  const ETIBAR_STEMS = new Set([
    "thoughtfulness",
    "time-has-passed",
    "life-flows-silently",
    "flowers",
    "another-day",
    "reflections",
    "my-lifes-journey",
    "humanity-etibar-siracsoy",
    "relationships",
    "pandemic-and-quarantine",
    "small-changes-great-value",
  ]);
  const ETIBAR_CREDIT_RE = /Etibar\s+Siracsoy|Этибар\s+Сираджсой|Этибар\s+Сиражсой/i;
  const BAKHTIYAR_CREDIT_RE = /Bakhtiyar|Baxhtiyar|Bəxtiyar|Бахтияр|Sirajov|Siracov|Сираджов|Сиражов/i;

  const storyAuthorKey = (story) => {
    const stem = String((story && story.stem) || "").trim();
    if (stem && ETIBAR_STEMS.has(stem)) return "etibar";
    const paragraphs = (story && story.paragraphs) || [];
    const source = String(paragraphs[paragraphs.length - 1] || "");
    if (ETIBAR_CREDIT_RE.test(source)) return "etibar";
    if (source.trim() && BAKHTIYAR_CREDIT_RE.test(source)) return "bakhtiyar";
    return "";
  };

  const storyMatchesFilter = (story) => {
    if (state.author && story.author !== state.author) return false;
    if (state.category && story.categorySlug !== state.category) return false;
    return true;
  };

  const syncFilterChrome = () => {
    const copy = ui();
    if (els.author) {
      const wrap = els.author.closest(".book-bar__sel");
      if (wrap) wrap.classList.toggle("active", !!els.author.value);
      els.author.setAttribute("aria-label", copy.author);
    }
    if (els.category) {
      const wrap = els.category.closest(".book-bar__sel");
      if (wrap) wrap.classList.toggle("active", !!els.category.value);
      els.category.setAttribute("aria-label", copy.category);
    }
    document.querySelectorAll(".book-bar__clear").forEach((button) => {
      button.title = copy.clearFilter;
      button.setAttribute("aria-label", copy.clearFilter);
    });
    if (els.images) {
      els.images.setAttribute("aria-label", copy.images);
      els.images.querySelectorAll("[data-images-mode]").forEach((button) => {
        const show = button.getAttribute("data-images-mode") === "show";
        const label = show ? copy.showImage : copy.hideImage;
        button.title = label;
        button.setAttribute("aria-label", label);
        button.setAttribute("aria-pressed", state.showImages === show ? "true" : "false");
      });
    }
    if (els.multilingual) {
      els.multilingual.setAttribute("aria-label", copy.multilingual);
      els.multilingual.title = copy.multilingual;
    }
  };

  const fillCategorySelect = () => {
    if (!els.category) return;
    const copy = ui();
    const keep = state.category;
    els.category.innerHTML =
      `<option value="">${escapeHtml(copy.category)}</option>` +
      state.categories
        .map((category) => `<option value="${escapeHtml(category.slug)}">${escapeHtml(category.title)}</option>`)
        .join("");
    els.category.value = state.categories.some((category) => category.slug === keep) ? keep : "";
    state.category = els.category.value;
  };

  const applyStoryFilter = () => {
    const stem = state.stories[state.focus] && state.stories[state.focus].stem;
    state.stories = state.allStories.filter(storyMatchesFilter);
    if (state.playingStem && !state.stories.some((story) => story.stem === state.playingStem)) {
      stopAudio(false);
    }
    const nextFocus = state.stories.findIndex((story) => story.stem === stem);
    state.focus = nextFocus >= 0 ? nextFocus : 0;
    cancelLayoutJob();
    if (document.body.dataset.bookPaginate === "defer") {
      state.pages = [];
      state.layoutKey = "";
      renderContents();
      revealCurrentContents();
      placeContents();
      relayout({ defer: true });
      return;
    }
    paginate();
    state.layoutKey = layoutSignature();
    state.index = state.pages.length ? spreadStart(storyFirstPage(state.focus)) : 0;
    renderContents();
    revealCurrentContents();
    renderSpread(true);
    placeContents();
  };

  const setShowImages = (show) => {
    const next = !!show;
    if (state.showImages === next) {
      syncFilterChrome();
      return;
    }
    state.showImages = next;
    state.layoutKey = "";
    relayout();
    syncFilterChrome();
  };

  const closeCompareOverlay = () => {
    const overlay = document.getElementById("story-compare-overlay");
    if (!overlay) return;
    const previous = overlay._bookPrevFocus;
    overlay.remove();
    document.body.classList.remove("story-compare-open");
    if (previous && typeof previous.focus === "function") previous.focus({ preventScroll: true });
  };

  const openCompareOverlay = () => {
    const story = state.stories[state.focus];
    if (!story || !story.stem) return;
    closeCompareOverlay();
    const copy = ui();
    const url = new URL("compare.html", window.location.href);
    url.searchParams.set("stem", story.stem);
    url.searchParams.set("from", state.lang);
    const overlay = document.createElement("div");
    overlay.id = "story-compare-overlay";
    overlay.className = "story-compare-overlay";
    overlay.setAttribute("role", "dialog");
    overlay.setAttribute("aria-modal", "true");
    overlay.setAttribute("aria-label", copy.multilingual);
    overlay._bookPrevFocus = document.activeElement;
    overlay.innerHTML =
      `<div class="story-compare-overlay__chrome">` +
      `<p class="story-compare-overlay__title">${escapeHtml(copy.multilingual)}</p>` +
      `<button type="button" class="story-compare-overlay__close" data-story-compare-close aria-label="${escapeHtml(copy.closeCompare)}">&times;</button>` +
      `</div>` +
      `<iframe class="story-compare-overlay__frame" title="${escapeHtml(copy.multilingual)}" src="${escapeHtml(url.href)}"></iframe>`;
    overlay.addEventListener("click", (event) => {
      if (event.target.closest("[data-story-compare-close]")) closeCompareOverlay();
    });
    document.body.appendChild(overlay);
    document.body.classList.add("story-compare-open");
    const closeBtn = overlay.querySelector("[data-story-compare-close]");
    if (closeBtn) closeBtn.focus({ preventScroll: true });
  };

  const placeContents = () => {
    const bar = document.querySelector(".book-chrome") || document.querySelector(".book-bar");
    const nav = document.querySelector(".book-nav");
    if (bar) document.body.style.setProperty("--book-bar-h", `${Math.ceil(bar.getBoundingClientRect().height)}px`);
    document.body.style.setProperty("--book-nav-h", nav ? `${Math.ceil(nav.getBoundingClientRect().height)}px` : "0px");
  };

  const contentsDrawerMode = () => document.body.classList.contains("has-reader-toolbar") || narrowBook() || state.reading;
  const contentsDrawerOpen = () => document.body.classList.contains("book-contents-open");
  const READING_KEY = document.body.dataset.bookStorage
    ? `${document.body.dataset.bookStorage}-reading`
    : "birinci-book-reading";

  const fullscreenElement = () => document.fullscreenElement || document.webkitFullscreenElement || null;
  const launch = new URLSearchParams(location.search);
  const embeddedReading = window.parent !== window && launch.get("embedded") === "1";
  let returnToStoryList = false;
  let readingScroll = null;

  const rememberBookLauncher = () => {
    if (history.length < 2) return false;
    if (history.state?.birinciBookFromList) return true;
    if (!document.referrer) return false;
    const previous = new URL(document.referrer);
    const listPath = /^\/(az|en|de|ru|ky)\/(?:index\.html|categories\/[^/]+\.html)?$/i;
    if (previous.origin !== location.origin || !listPath.test(previous.pathname)) return false;
    // Keep the launcher associated with this history entry through reloads and story changes.
    history.replaceState({ ...history.state, birinciBookFromList: true }, "");
    return true;
  };

  const rememberReading = (on) => {
    try {
      sessionStorage.setItem(READING_KEY, on ? "1" : "0");
    } catch (_) {}
  };

  const readingRemembered = () => {
    try {
      return sessionStorage.getItem(READING_KEY) === "1";
    } catch (_) {
      return false;
    }
  };

  const syncReadingButton = () => {
    if (!els.fullscreen) return;
    const copy = ui();
    const label = state.reading ? copy.exitFullscreen : copy.fullscreen;
    els.fullscreen.setAttribute("aria-pressed", state.reading ? "true" : "false");
    els.fullscreen.setAttribute("aria-label", label);
    els.fullscreen.title = label;
    const expand = els.fullscreen.querySelector(".book-bar__fullscreen-expand");
    const collapse = els.fullscreen.querySelector(".book-bar__fullscreen-collapse");
    if (expand) expand.hidden = state.reading;
    if (collapse) collapse.hidden = !state.reading;
  };

  let readingLayoutToken = 0;
  let readingLayoutTimer = 0;
  let readingLayoutQueued = false;
  let fullscreenPending = false;

  const cancelReadingLayoutWait = () => {
    readingLayoutToken += 1;
    readingLayoutQueued = false;
    if (readingLayoutTimer) window.clearTimeout(readingLayoutTimer);
    readingLayoutTimer = 0;
  };

  const refreshReadingLayout = () => {
    placeContents();
    syncSpreadClass();
    if (state.pages.length) renderSpread();
    state.layoutKey = "";
    if (state.stories.length) relayout({ defer: true });
    else syncSpreadClass();
  };

  const beginReadingLayout = (token, started) => {
    if (token !== readingLayoutToken) return;
    const waitingForFullscreen = state.reading && fullscreenPending && !fullscreenElement() && performance.now() - started < 280;
    if (waitingForFullscreen) {
      readingLayoutTimer = window.setTimeout(() => beginReadingLayout(token, started), 32);
      return;
    }
    readingLayoutTimer = 0;
    readingLayoutQueued = false;
    refreshReadingLayout();
  };

  const scheduleReadingLayout = () => {
    cancelReadingLayoutWait();
    readingLayoutQueued = true;
    const token = readingLayoutToken;
    window.requestAnimationFrame(() => {
      if (token !== readingLayoutToken) return;
      window.requestAnimationFrame(() => {
        if (token !== readingLayoutToken) return;
        readingLayoutTimer = window.setTimeout(() => {
          if (token !== readingLayoutToken) return;
          beginReadingLayout(token, performance.now());
        }, 0);
      });
    });
  };

  const setReadingMode = (on, options = {}) => {
    const next = !!on;
    if (state.reading === next && !options.force) {
      syncReadingButton();
      return;
    }
    state.reading = next;
    if (!next) state.readingUsedFullscreen = false;
    rememberReading(next);
    document.body.classList.toggle("book-reading", next);
    document.documentElement.classList.toggle("book-reading", next);
    if (next) window.scrollTo(0, 0);
    setContentsDrawer(false);
    syncReadingButton();
    syncSpreadClass();
    if (state.pages.length) renderSpread();
    scheduleReadingLayout();
  };

  const requestBookFullscreen = () => {
    const root = document.documentElement;
    const request = root.requestFullscreen || root.webkitRequestFullscreen;
    if (!request) {
      fullscreenPending = false;
      state.readingUsedFullscreen = false;
      return;
    }
    fullscreenPending = true;
    try {
      const result = request.call(root);
      if (result && typeof result.then === "function") {
        result.then(() => {
          fullscreenPending = false;
          if (state.reading) state.readingUsedFullscreen = !!fullscreenElement();
          else leaveBookFullscreen();
        }).catch(() => {
          fullscreenPending = false;
          state.readingUsedFullscreen = false;
        });
      } else {
        fullscreenPending = false;
        state.readingUsedFullscreen = !!fullscreenElement();
      }
    } catch (_) {
      fullscreenPending = false;
      state.readingUsedFullscreen = false;
    }
  };

  const leaveBookFullscreen = () => {
    if (!fullscreenElement()) return;
    const exit = document.exitFullscreen || document.webkitExitFullscreen;
    if (!exit) return;
    try {
      return exit.call(document)?.catch?.(() => {});
    } catch (_) {}
  };

  const enterReadingMode = () => {
    if (state.reading) return;
    readingScroll = { left: scrollX, top: scrollY };
    setReadingMode(true);
    requestBookFullscreen();
  };

  const exitReadingMode = () => {
    if (!state.reading && !fullscreenElement()) return;
    if (embeddedReading) {
      rememberReading(false);
      window.parent.postMessage("birinci-book-exit", location.protocol === "file:" ? "*" : location.origin);
      return;
    }
    setReadingMode(false, { force: true });
    const exit = leaveBookFullscreen();
    if (novelReader && launch.get("reading") === "1") {
      location.replace(new URL("./index.html", location.href));
      return;
    }
    if (returnToStoryList) {
      history.back();
      return;
    }
    const url = new URL(location.href);
    if (url.searchParams.get("reading") === "1") {
      url.searchParams.delete("reading");
      history.replaceState(history.state, "", url);
    }
    const previousScroll = readingScroll;
    readingScroll = null;
    if (previousScroll) {
      Promise.resolve(exit).then(() => requestAnimationFrame(() => {
        if (!state.reading) window.scrollTo({ ...previousScroll, behavior: "instant" });
      }));
    }
  };

  const toggleReadingMode = () => {
    if (state.reading) exitReadingMode();
    else enterReadingMode();
  };

  const onFullscreenChange = () => {
    if (fullscreenElement()) {
      if (state.reading) state.readingUsedFullscreen = true;
      return;
    }
    if (state.reading && state.readingUsedFullscreen) exitReadingMode();
  };

  const setContentsDrawer = (open) => {
    const drawer = contentsDrawerMode();
    const next = !!(drawer && open);
    document.body.classList.toggle("book-contents-open", next);
    if (els.contentsToggle) els.contentsToggle.setAttribute("aria-expanded", next ? "true" : "false");
    if (els.contentsBackdrop) els.contentsBackdrop.hidden = !next;
    if (els.contents) {
      els.contents.setAttribute("aria-hidden", drawer && !next ? "true" : "false");
      els.contents.inert = drawer && !next;
    }
    if (next) {
      placeContents();
      revealCurrentContents();
      if (els.contentsClose) els.contentsClose.focus({ preventScroll: true });
    }
  };

  const syncContentsChrome = () => {
    if (!els.contents) return;
    const copy = ui();
    if (els.contentsTitle) {
      els.contentsTitle.textContent = `${copy.contents} (${state.stories.length})`;
    }
    if (els.contentsToggle) {
      const label = els.contentsToggle.querySelector(".book-bar__contents-label");
      if (label) label.textContent = copy.contents;
      els.contentsToggle.setAttribute("aria-label", copy.contents);
      els.contentsToggle.setAttribute("title", copy.contents);
      els.contentsToggle.setAttribute("aria-expanded", contentsDrawerOpen() ? "true" : "false");
    }
    if (els.contentsClose) els.contentsClose.setAttribute("aria-label", copy.closeContents);
    if (els.contentsBackdrop) els.contentsBackdrop.setAttribute("aria-label", copy.closeContents);
    if (!contentsDrawerMode()) setContentsDrawer(false);
    else if (!contentsDrawerOpen() && els.contents) {
      els.contents.setAttribute("aria-hidden", "true");
      els.contents.inert = true;
    }
    if (!els.contentsList) return;
    const playing = audioActive() ? playingIndex() : -1;
    els.contentsList.querySelectorAll("[data-index]").forEach((button) => {
      const index = Number(button.dataset.index);
      const current = index === state.focus;
      if (current) button.setAttribute("aria-current", "true");
      else button.removeAttribute("aria-current");
      button.classList.toggle("is-playing", index === playing);
    });
  };

  const renderContents = () => {
    if (!els.contentsList) return;
    if (!state.stories.length) {
      els.contentsList.innerHTML = `<li class="book-contents__empty">${escapeHtml(ui().empty)}</li>`;
    } else {
      els.contentsList.innerHTML = state.stories
        .map((story, index) => {
          const current = index === state.focus ? ' aria-current="true"' : "";
          const playing = audioActive() && story.stem === state.playingStem ? " is-playing" : "";
          return `<li><button type="button" class="${playing.trim()}" data-index="${index}"${current}><span class="book-contents__title">${escapeHtml(story.title)}</span><span class="book-contents__pages">${escapeHtml(storyPageLabel(index))}</span></button></li>`;
        })
        .join("");
    }
    syncContentsChrome();
  };

  const revealCurrentContents = () => {
    const current = els.contentsList && els.contentsList.querySelector("[aria-current='true']");
    if (current) current.scrollIntoView({ block: "nearest" });
  };

  const renderSpread = (remember = false) => {
    const start = state.index;
    const leaves = visibleLeaves();
    const visible = [];
    leaves.forEach((leaf, slot) => {
      const page = pageStep() === 1 && slot > 0 ? null : pageAt(start + slot);
      renderLeaf(leaf, page, start + slot + 1);
      if (leaf) leaf.dataset.storyIndex = page ? String(page.storyIndex) : "";
      if (page) visible.push(page);
    });
    if (els.right && pageStep() < 2) renderLeaf(els.right, null, start + 2);
    paintSpokenWord();
    if (!visible.some((page) => pageHasStory(page, state.focus)) && visible[0]) {
      state.focus = visible[0].storyIndex;
    }
    syncChrome();
    if (remember) rememberPassage();
  };

  const visibleFocusPage = () => {
    const pages = [];
    for (let slot = 0; slot < pageStep(); slot += 1) {
      const page = pageAt(state.index + slot);
      if (page) pages.push(page);
    }
    return pages.find((page) => pageHasStory(page, state.focus)) || pages[0] || pageAt(state.index);
  };

  let layoutJobToken = 0;
  let deferredRelayoutTimer = 0;
  let activeLayoutKey = "";

  const cancelLayoutJob = () => {
    layoutJobToken += 1;
    state.paginating = false;
    activeLayoutKey = "";
  };

  const applyRelayout = (key, anchor, focusIndex) => {
    state.layoutKey = key;
    state.index = spreadStart(pageForAnchor(anchor));
    state.focus = focusIndex;
    state.paginating = false;
    renderContents();
    revealCurrentContents();
    renderSpread(!anchorForSavedPassage());
  };

  const showStoryPreview = (anchor) => {
    const storyIndex = Number.isInteger(anchor.storyIndex) ? anchor.storyIndex : state.focus;
    const story = state.stories[storyIndex];
    if (!story) return;
    const paginator = createPaginator();
    paginator.addStory(story, storyIndex);
    const previewPages = paginator.finish();
    const savedPages = state.pages;
    state.pages = previewPages;
    assignSpeechCues();
    const previewIndex = spreadStart(pageForAnchor(anchor));
    state.pages = savedPages;
    visibleLeaves().forEach((leaf, slot) => {
      const page = previewPages[previewIndex + slot] || (slot === 0 ? previewPages[0] : null) || null;
      renderLeaf(leaf, pageStep() === 1 && slot > 0 ? null : page, state.index + slot + 1);
      if (leaf) leaf.dataset.storyIndex = page ? String(page.storyIndex) : "";
    });
    paintSpokenWord();
  };

  const startDeferredRelayout = (key, anchor, focusIndex) => {
    const token = ++layoutJobToken;
    state.paginating = true;
    syncChrome();
    state.layoutKey = "";
    activeLayoutKey = key;
    showStoryPreview(anchor);
    const paginator = createPaginator();
    let storyIndex = 0;
    let revealed = false;
    const revealReadyPages = () => {
      const pages = paginator.finish();
      if (!pages.some((page) => pageHasStory(page, anchor.storyIndex))) return;
      const saved = state.pages;
      state.pages = pages;
      const nextIndex = spreadStart(pageForAnchor(anchor));
      state.pages = saved;
      if (revealed && state.index === nextIndex) return;
      revealed = true;
      state.pages = pages;
      state.index = nextIndex;
      state.focus = focusIndex;
      renderSpread();
      state.pages = saved;
      state.index = nextIndex;
    };
    const step = () => {
      if (token !== layoutJobToken) return;
      const deadline = performance.now() + 12;
      do {
        paginator.addStory(state.stories[storyIndex], storyIndex);
        storyIndex += 1;
      } while (storyIndex < state.stories.length && performance.now() < deadline);
      if (storyIndex < state.stories.length) {
        revealReadyPages();
        window.setTimeout(step, 0);
        return;
      }
      if (token !== layoutJobToken) return;
      if (layoutSignature() !== key) {
        activeLayoutKey = "";
        relayout({ defer: true });
        return;
      }
      state.pages = paginator.finish();
      assignSpeechCues();
      activeLayoutKey = "";
      applyRelayout(key, anchor, focusIndex);
    };
    window.requestAnimationFrame(() => {
      window.setTimeout(step, 0);
    });
  };

  const scheduleDeferredRelayout = () => {
    window.clearTimeout(deferredRelayoutTimer);
    deferredRelayoutTimer = window.setTimeout(() => {
      deferredRelayoutTimer = 0;
      if (!state.stories.length || readingLayoutQueued) return;
      if (state.paginating && activeLayoutKey && layoutSignature() === activeLayoutKey) return;
      relayout({ defer: true });
    }, 80);
  };

  const relayout = (options = {}) => {
    if (!state.stories.length) return;
    if (state.turning) {
      state.relayoutQueued = true;
      return;
    }
    if (!options.defer) cancelLayoutJob();
    syncSpreadClass();
    syncChrome();
    void els.left.offsetHeight;
    const key = layoutSignature();
    if (state.paginating && activeLayoutKey === key) return;
    if (key === state.layoutKey && state.pages.length && !state.paginating) {
      renderSpread();
      return;
    }
    const leftMetrics = contentMetrics("left");
    const rightMetrics = spreadMode() ? contentMetrics("right") : leftMetrics;
    if (leftMetrics.width < 80 || leftMetrics.height < 64 || rightMetrics.width < 80 || rightMetrics.height < 64) {
      window.setTimeout(() => relayout({ defer: true }), 120);
      return;
    }
    const focusIndex = state.focus;
    const anchor = options.anchor || anchorForSavedPassage() || pageAnchor(visibleFocusPage()) ||
      { storyIndex: focusIndex, image: false, text: "" };
    if (options.defer || document.body.dataset.bookPaginate === "defer") {
      startDeferredRelayout(key, anchor, focusIndex);
      return;
    }
    paginate();
    applyRelayout(key, anchor, focusIndex);
  };

  const wait = (ms) => new Promise((resolve) => window.setTimeout(resolve, ms));

  const TURN_MS = 620;
  const reduceMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const peelReading = () => state.reading;
  const lightFlip = () =>
    document.documentElement.classList.contains("is-phone") ||
    window.innerWidth < 744 ||
    (window.matchMedia("(pointer: coarse)").matches && window.innerWidth < 900);
  const pageZoomed = () => !!(window.visualViewport && window.visualViewport.scale > 1.02);
  const easeInOut = (t) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2);

  let turnSession = null;
  let cornerGrips = null;

  const finishTurnChrome = () => {
    state.turning = false;
    turnSession = null;
    if (els.flip) {
      els.flip.hidden = true;
      els.flip.className = "flip";
      els.flip.style.transform = "";
      els.flip.classList.remove("is-turning", "is-dragging", "flip--peel");
      els.flip.querySelectorAll(".flip__fold").forEach((node) => node.remove());
      els.flipFront?.style.removeProperty("clip-path");
    }
    if (state.relayoutQueued) {
      state.relayoutQueued = false;
      relayout({ defer: true });
    }
    if (audioActive() && !audio.paused) followSpokenPage();
  };

  const paintFlipChrome = (sourceLeaf) => {
    if (!els.flip) return;
    if (!els.flip.querySelector(":scope > .flip__shade")) {
      const shade = document.createElement("div");
      shade.className = "flip__shade";
      const gloss = document.createElement("div");
      gloss.className = "flip__gloss";
      els.flip.append(shade, gloss);
    }
    if (!sourceLeaf) return;
    const style = getComputedStyle(sourceLeaf);
    const faces = [els.flipFront, els.flipBack];
    faces.forEach((node) => {
      if (!node) return;
      node.style.padding = style.padding;
      node.style.background = style.background;
    });
  };

  const fillFlipFaces = (goingNext, target, peeledLeaf) => {
    const current = visiblePages();
    const step = pageStep();
    const wide = step > 2;
    const frontPage = wide
      ? pageAt(goingNext ? state.index + step - 1 : state.index)
      : goingNext
        ? (spreadMode() ? current.right : current.left)
        : current.left;
    const backPage = wide
      ? pageAt(goingNext ? target : Math.min(target + step - 1, state.pages.length - 1))
      : goingNext
        ? pageAt(target)
        : spreadMode()
          ? pageAt(target + 1) || pageAt(target)
          : pageAt(target);
    const frontNumber = wide
      ? (goingNext ? state.index + step : state.index + 1)
      : goingNext
        ? (spreadMode() ? state.index + 2 : state.index + 1)
        : state.index + 1;
    const backNumber = wide
      ? (goingNext ? target + 1 : Math.min(target + step, state.pages.length))
      : goingNext
        ? target + 1
        : spreadMode()
          ? target + 2
          : target + 1;
    els.flipFront.innerHTML = pageHtml(frontPage, frontNumber);
    els.flipBack.innerHTML = pageHtml(backPage, backNumber);
    els.flipFront.dataset.storyIndex = frontPage ? String(frontPage.storyIndex) : "";
    els.flipBack.dataset.storyIndex = backPage ? String(backPage.storyIndex) : "";
    els.flipFront.dataset.stem = frontPage ? frontPage.stem : "";
    els.flipBack.dataset.stem = backPage ? backPage.stem : "";
    markPlayingStories(els.flipFront);
    markPlayingStories(els.flipBack);
    paintSearchHits(els.flipFront);
    paintSearchHits(els.flipBack);
    paintSpokenWord();
    if (peeledLeaf) {
      const revealIndex = target + visibleLeaves().indexOf(peeledLeaf);
      renderLeaf(peeledLeaf, pageAt(revealIndex), revealIndex + 1);
    } else if (!wide && goingNext && spreadMode()) {
      renderLeaf(els.right, pageAt(target + 1), target + 2);
    } else if (!wide && !goingNext && spreadMode()) {
      renderLeaf(els.left, pageAt(target), target + 1);
    }
    return { frontPage, backPage, frontNumber, backNumber };
  };

  function bindCornerGrips(book, { available, start, draw, finish }) {
    let drag = null;

    function clear() {
      const current = drag;
      drag = null;
      book.classList.remove("is-corner-held");
      if (current?.grip.hasPointerCapture(current.id)) current.grip.releasePointerCapture(current.id);
      return current;
    }

    function cancel() {
      const current = clear();
      if (current?.effect) finish(current.effect, false);
    }

    function follow(event) {
      const inward = Math.max(0, (drag.x - event.clientX) * drag.direction);
      const lift = Math.max(0, drag.y - event.clientY);
      const distance = Math.hypot(inward, lift);
      if (!drag.effect && distance >= 6) drag.effect = start(drag.direction);
      if (!drag.effect) return;
      const { width, height } = drag.effect;
      const angle = Math.atan2(lift, inward);
      // The crease bisects the line from the original corner to the pointer.
      const extent = width * Math.cos(angle) + height * Math.sin(angle);
      const progress = Math.min(0.94, distance / (2 * extent));
      const threshold = Math.max(52, Math.min(140, width * 0.29));
      drag.ready = inward >= threshold;
      draw(drag.effect, progress, angle);
    }

    const grips = [-1, 1].map((direction) => {
      const grip = document.createElement("span");
      grip.className = "page-corner-grip page-corner-grip--" + (direction > 0 ? "next" : "prev");
      grip.hidden = true;
      grip.setAttribute("aria-hidden", "true");
      grip.addEventListener("pointerdown", (event) => {
        if (drag || !event.isPrimary || event.button !== 0 || !available(direction)) return;
        event.stopPropagation();
        event.preventDefault();
        drag = { grip, direction, id: event.pointerId, x: event.clientX, y: event.clientY, effect: null };
        grip.setPointerCapture(event.pointerId);
        book.classList.add("is-corner-held");
      });
      grip.addEventListener("pointermove", (event) => {
        if (event.pointerId === drag?.id) follow(event);
      });
      grip.addEventListener("pointerup", (event) => {
        if (event.pointerId !== drag?.id) return;
        follow(event);
        const current = clear();
        if (current.effect) finish(current.effect, current.ready);
      });
      grip.addEventListener("pointercancel", (event) => {
        if (event.pointerId === drag?.id) cancel();
      });
      grip.addEventListener("lostpointercapture", (event) => {
        if (event.pointerId === drag?.id) cancel();
      });
      grip.addEventListener("click", (event) => event.stopPropagation());
      book.append(grip);
      return grip;
    });
    document.addEventListener("pointerdown", (event) => {
      if (drag && event.pointerType === "touch" && event.pointerId !== drag.id) cancel();
    }, true);

    return {
      get active() { return !!drag; },
      clear,
      show(previous, next) {
        grips[0].hidden = !previous;
        grips[1].hidden = !next;
      },
    };
  }

  const peelSlant = (progress) => 0.66 * (1 - progress) ** 1.3;

  function drawCornerPeel({ front, fold, paper, width, height, goingNext }, progress, angle = peelSlant(progress)) {
    if (progress === 0) {
      front.style.removeProperty("clip-path");
      fold.hidden = true;
      return;
    }
    const cornerX = goingNext ? width : 0;
    const nx = Math.cos(angle) * (goingNext ? -1 : 1);
    const ny = -Math.sin(angle);
    const reach = progress * (width * Math.abs(nx) - height * ny);
    const points = [[0, 0], [width, 0], [width, height], [0, height]];
    const face = [];
    const flap = [];
    const distance = ([x, y]) => (x - cornerX) * nx + (y - height) * ny - reach;
    const reflect = ([x, y], d) => [x - 2 * d * nx, y - 2 * d * ny];

    // Split the current sheet at the crease and reflect its lifted corner.
    points.forEach((point, index) => {
      const next = points[(index + 1) % points.length];
      const a = distance(point);
      const b = distance(next);
      if (a >= 0) face.push(point);
      else flap.push(reflect(point, a));
      if ((a < 0) !== (b < 0)) {
        const ratio = a / (a - b);
        const crease = point.map((value, axis) => value + (next[axis] - value) * ratio);
        face.push(crease);
        flap.push(crease);
      }
    });

    const polygon = (vertices, left = 0, top = 0) => {
      const verticesCss = vertices.map(([x, y]) => `${(x - left).toFixed(2)}px ${(y - top).toFixed(2)}px`);
      return vertices.length >= 3 ? `polygon(${verticesCss.join(",")})` : "polygon(0 0, 0 0, 0 0)";
    };
    front.style.clipPath = polygon(face);
    fold.hidden = flap.length < 3;
    if (fold.hidden) return;
    const left = Math.min(...flap.map(([x]) => x));
    const top = Math.min(...flap.map(([, y]) => y));
    Object.assign(fold.style, {
      left: left + "px",
      top: top + "px",
      width: Math.max(...flap.map(([x]) => x)) - left + "px",
      height: Math.max(...flap.map(([, y]) => y)) - top + "px",
      opacity: Math.min(1, (1 - progress) / 0.16),
    });
    paper.style.clipPath = polygon(flap, left, top);
    paper.style.setProperty("--peel-angle", Math.atan2(nx, -ny) + "rad");
  }

  const preparePeel = (goingNext) => {
    const { width, height } = els.flip.getBoundingClientRect();
    els.flip.classList.add("flip--peel");
    const fold = document.createElement("div");
    fold.className = "flip__fold";
    const paper = document.createElement("div");
    paper.className = "flip__paper";
    fold.append(paper);
    els.flip.append(fold);
    return { front: els.flipFront, fold, paper, width, height, goingNext };
  };

  const setTurnProgress = (progress, goingNext, peel, dragSlant) => {
    const p = Math.max(0, Math.min(1, progress));
    if (peel) {
      drawCornerPeel(peel, p, dragSlant);
      return;
    }
    const shade = els.flip.querySelector(":scope > .flip__shade");
    const gloss = els.flip.querySelector(":scope > .flip__gloss");
    const lift = Math.sin(p * Math.PI);
    if (shade) shade.style.opacity = String(p < 0.55 ? 0.08 + lift * 0.35 : (1 - p) * 0.4);
    if (gloss) {
      gloss.style.opacity = String(lift * 0.85);
      gloss.style.transform = `translateX(${(goingNext ? 1 - p : p - 1) * 28}%)`;
    }
    const angle = (goingNext ? -180 : 180) * p;
    els.flip.style.transform = `rotateY(${angle}deg) translateZ(${lift * (lightFlip() ? 12 : 20)}px)`;
  };

  const animateProgress = (from, to, duration, goingNext, peel, dragAngle) =>
    new Promise((resolve) => {
      const started = performance.now();
      const step = (now) => {
        const t = duration <= 0 || (peel && reduceMotion()) ? 1 : Math.min(1, (now - started) / duration);
        const eased = peel
          ? (from === 0 ? t * t * (3 - 2 * t) : 1 - (1 - t) ** 2)
          : easeInOut(t);
        const value = from + (to - from) * eased;
        const angle = dragAngle == null ? undefined : dragAngle + (peelSlant(value) - dragAngle) * eased;
        setTurnProgress(value, goingNext, peel, angle);
        if (t < 1) window.requestAnimationFrame(step);
        else resolve();
      };
      window.requestAnimationFrame(step);
    });

  const prepareTurn = (target, goingNext) => {
    const outerLeaf = goingNext && pageStep() > 2
      ? visibleLeaves()[pageStep() - 1]
      : goingNext && spreadMode() && els.right && !els.right.hidden
        ? els.right
        : els.left;
    const sourceLeaf = outerLeaf || els.left;
    els.flip.hidden = false;
    els.flip.className = "flip " + (goingNext ? "flip--next" : "flip--prev");
    els.flip.style.transform = "";
    els.flip.querySelectorAll(".flip__fold").forEach((node) => node.remove());
    els.flip.inert = true;
    const usePeel = peelReading();
    fillFlipFaces(goingNext, target, usePeel ? sourceLeaf : null);
    const peel = usePeel ? preparePeel(goingNext) : null;
    paintFlipChrome(sourceLeaf);
    turnSession = { target, goingNext, peel, progress: 0 };
    setTurnProgress(0, goingNext, peel);
    return turnSession;
  };

  const completePreparedTurn = async (fromProgress) => {
    if (!turnSession) return;
    const { target, goingNext, peel, dragAngle } = turnSession;
    const duration = peel ? 540 : TURN_MS;
    const remain = Math.max(180, Math.round(duration * (1 - fromProgress)));
    els.flip.classList.add("is-turning");
    els.flip.classList.remove("is-dragging");
    await animateProgress(fromProgress, 1, reduceMotion() ? 0 : remain, goingNext, peel, dragAngle);
    state.index = target;
    finishTurnChrome();
    renderSpread(true);
  };

  const cancelPreparedTurn = async (fromProgress) => {
    if (!turnSession) return;
    const { goingNext, peel, dragAngle } = turnSession;
    await animateProgress(fromProgress, 0, peel ? 240 : 220, goingNext, peel, dragAngle);
    finishTurnChrome();
    renderSpread();
  };

  const fadeTo = async (target) => {
    state.turning = true;
    syncChrome();
    els.book.classList.add("is-fading");
    state.index = target;
    renderSpread(true);
    await wait(reduceMotion() ? 0 : 180);
    els.book.classList.remove("is-fading");
    state.turning = false;
    syncChrome();
    if (state.relayoutQueued) {
      state.relayoutQueued = false;
      relayout({ defer: true });
    }
    if (audioActive() && !audio.paused) followSpokenPage();
  };

  const turnTo = async (nextIndex, direction, options = {}) => {
    if (state.paginating) return Promise.resolve();
    const total = state.pages.length;
    const target = spreadStart(Math.max(0, Math.min(nextIndex, Math.max(0, total - 1))));
    if (state.turning) return;
    if (target === state.index) {
      renderSpread(true);
      return;
    }
    const goingNext = direction !== "prev" && target > state.index;
    const jump = Math.abs(target - state.index) > pageStep() || (pageStep() > 2 && !peelReading());
    if (reduceMotion() || (jump && !options.flip)) {
      await fadeTo(target);
      return;
    }
    state.turning = true;
    syncChrome();
    prepareTurn(target, goingNext);
    await completePreparedTurn(0);
  };

  const go = (index, direction, options) => {
    const pageIndex = Math.max(0, Math.min(index, Math.max(0, state.pages.length - 1)));
    const page = pageAt(spreadStart(pageIndex));
    if (page) state.focus = page.storyIndex;
    return turnTo(pageIndex, direction, options);
  };

  const searchPageForStory = (storyIndex) => {
    const first = storyFirstPage(storyIndex);
    const needle = fold(String(els.search && els.search.value || "").trim());
    if (!needle) return first;
    const story = state.stories[storyIndex];
    if (story && fold(story.title).includes(needle)) return first;
    const hit = state.pages.findIndex((page) => {
      const block = pageBlockFor(page, storyIndex);
      return block && fold((block.paragraphs || []).map((paragraph) => paragraph.text).join(" ")).includes(needle);
    });
    return hit >= 0 ? hit : first;
  };

  const focusStory = (index, pageIndex) => {
    if (state.paginating) return Promise.resolve();
    state.focus = index;
    const targetPage = Number.isInteger(pageIndex) ? pageIndex : storyFirstPage(index);
    const start = spreadStart(targetPage);
    if (start !== state.index) {
      return turnTo(targetPage, targetPage > state.index ? "next" : "prev");
    }
    syncChrome();
    rememberPassage();
    const leaf = visibleLeaves()[Math.max(0, targetPage - state.index)] || els.left;
    leaf.focus({ preventScroll: true });
    return Promise.resolve();
  };

  let playToken = 0;

  const stopAudio = (shouldRelayout = true) => {
    playToken += 1;
    state.queue = false;
    state.playingStem = "";
    state.playerOpen = false;
    state.spokenCue = -1;
    stopSpeechClock();
    stopCuePoll();
    audio.pause();
    audio.removeAttribute("src");
    audio.load();
    if (shouldRelayout) relayout();
  };

  window.__birinciStopBookAudio = () => {
    if (audioActive()) stopAudio();
  };

  let storyVideoModal = null;
  let storyVideoOpener = null;

  const storyVideoPlayer = () => storyVideoModal && storyVideoModal.querySelector("video");

  const closeStoryVideo = () => {
    const player = storyVideoPlayer();
    if (player) {
      player.pause();
      player.removeAttribute("src");
      player.load();
    }
    if (storyVideoModal) storyVideoModal.hidden = true;
    document.body.classList.remove("story-video-open");
    document.querySelectorAll("[data-story-video]").forEach((button) => {
      button.setAttribute("aria-pressed", "false");
    });
    const opener = storyVideoOpener;
    storyVideoOpener = null;
    if (opener && typeof opener.focus === "function") opener.focus({ preventScroll: true });
  };

  const ensureStoryVideoModal = () => {
    if (storyVideoModal) return storyVideoModal;
    const copy = ui();
    const modal = document.createElement("div");
    modal.className = "story-video-modal";
    modal.hidden = true;
    modal.innerHTML =
      '<div class="story-video-modal__backdrop" data-story-video-close></div>' +
      '<div class="story-video-modal__dialog" role="dialog" aria-modal="true" aria-labelledby="story-video-title">' +
      '<div class="story-video-modal__bar">' +
      '<p class="story-video-modal__title" id="story-video-title"></p>' +
      '<button type="button" class="story-video-modal__close" data-story-video-close aria-label="' +
      escapeHtml(copy.closeVideo || "Videonu bağla") +
      '">×</button>' +
      "</div>" +
      '<video class="story-video-modal__player" controls playsinline preload="metadata"></video>' +
      "</div>";
    modal.addEventListener("click", (event) => {
      if (event.target.closest("[data-story-video-close]")) closeStoryVideo();
    });
    document.body.appendChild(modal);
    storyVideoModal = modal;
    return modal;
  };

  const openStoryVideo = (button) => {
    const story = state.stories.find((item) => item && item.stem === STORY_VIDEO_STEM);
    if (!storyHasVideo(story)) return;
    if (audioActive()) stopAudio();
    if (typeof window.__birinciStopStoryTts === "function") {
      try {
        window.__birinciStopStoryTts();
      } catch (_) {}
    }
    const modal = ensureStoryVideoModal();
    const player = storyVideoPlayer();
    const title = modal.querySelector("#story-video-title");
    if (title) title.textContent = story.title || "";
    storyVideoOpener = button || null;
    modal.hidden = false;
    document.body.classList.add("story-video-open");
    document.querySelectorAll("[data-story-video]").forEach((item) => {
      item.setAttribute("aria-pressed", "true");
    });
    if (player) {
      player.src = STORY_VIDEO_SRC;
      const start = player.play();
      if (start && typeof start.catch === "function") start.catch(() => {});
    }
    const closeBtn = modal.querySelector(".story-video-modal__close");
    if (closeBtn) closeBtn.focus({ preventScroll: true });
  };

  const pauseOrResumeCurrent = () => {
    if (!audioActive()) return;
    if (audio.paused) {
      const token = playToken;
      audio.play().catch(() => {
        if (token === playToken) stopAudio();
      });
    } else {
      audio.pause();
    }
    syncChrome();
  };

  const playIndex = async (index, { follow = true } = {}) => {
    const story = state.stories[index];
    if (!storyHasAudio(story)) return;
    closeStoryVideo();
    const token = ++playToken;
    audio.pause();
    state.queue = true;
    state.playingStem = story.stem;
    state.playerOpen = true;
    state.focus = index;
    syncChrome();
    relayout();
    if (token !== playToken) return;
    audio.src = `../wisdom-stories/audio/${encodeURIComponent(story.stem)}.mp3`;
    audio.playbackRate = Number(els.speed.querySelector('[aria-pressed="true"]')?.dataset.speed || 1);
    refreshPlayingCues();
    watchPlayingCues();
    try {
      await audio.play();
    } catch (_) {
      if (token === playToken) stopAudio();
      return;
    }
    if (token !== playToken) return;
    syncChrome();
    startSpeechClock();
    if (follow) focusStory(index);
  };

  const nextAudioIndex = (fromIndex) => {
    for (let i = fromIndex + 1; i < state.stories.length; i++) {
      if (storyHasAudio(state.stories[i])) return i;
    }
    return -1;
  };

  const playNextInQueue = () => {
    if (!state.queue) return;
    const next = nextAudioIndex(playingIndex());
    if (next < 0) {
      stopAudio();
      return;
    }
    playIndex(next, { follow: true });
  };

  const placeResults = () => {
    if (!els.results || !els.search || els.results.hidden) return;
    const bar = els.results.parentElement;
    if (!bar) return;
    const barRect = bar.getBoundingClientRect();
    const inputRect = els.search.getBoundingClientRect();
    const width = Math.min(Math.max(inputRect.width, 12 * 16), Math.max(0, barRect.width - 16));
    const left = Math.min(
      Math.max(8, inputRect.left - barRect.left),
      Math.max(8, barRect.width - width - 8)
    );
    els.results.style.left = `${left}px`;
    els.results.style.width = `${width}px`;
    els.results.style.transform = "none";
  };

  let novelSearchIndex = -1;
  const searchNovel = (direction = 0) => {
    const query = fold(els.search.value.trim());
    if (!direction) novelSearchIndex = -1;
    els.results.hidden = true;
    if (!query || state.paginating) return;
    const matches = [];
    state.pages.forEach((page, pageIndex) => {
      const block = pageBlocks(page).find(({ storyIndex, paragraphs }) =>
        (pageIndex === storyFirstPage(storyIndex) && fold(state.stories[storyIndex].title).includes(query)) ||
        fold((paragraphs || []).map((paragraph) => paragraph.text).join(" ")).includes(query));
      if (block) matches.push({ pageIndex, storyIndex: block.storyIndex });
    });
    if (!matches.length) {
      els.results.innerHTML = '<button type="button" disabled>' + escapeHtml(ui().empty) + '</button>';
      els.results.hidden = false;
      placeResults();
      return;
    }
    novelSearchIndex = novelSearchIndex < 0
      ? (direction < 0 ? matches.length - 1 : 0)
      : (novelSearchIndex + direction + matches.length) % matches.length;
    const match = matches[novelSearchIndex];
    state.index = spreadStart(match.pageIndex);
    state.focus = match.storyIndex;
    renderSpread();
    rememberPassage();
  };

  const renderResults = () => {
    if (!els.search || !els.results) return;
    const query = fold(els.search.value.trim());
    if (!query) {
      els.results.hidden = true;
      els.results.innerHTML = "";
      return;
    }
    const matches = state.stories
      .map((story, index) => ({ story, index }))
      .filter(({ story }) => fold(story.title).includes(query) || fold((story.paragraphs || []).join(" ")).includes(query))
      .slice(0, 8);
    if (!matches.length) {
      els.results.hidden = false;
      els.results.innerHTML = `<button type="button" disabled>${escapeHtml(ui().empty)}</button>`;
      placeResults();
      return;
    }
    els.results.hidden = false;
    els.results.innerHTML = matches
      .map(({ story, index }) => `<button type="button" data-index="${index}">${escapeHtml(story.title)}</button>`)
      .join("");
    placeResults();
  };

  const loadCatalog = (lang) =>
    new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = document.body.dataset.bookCatalog || "../assets/stories-data.js";
      const globalName = document.body.dataset.bookGlobal || "__BIRINCI_STORIES__";
      script.onload = () => resolve(window[globalName]);
      script.onerror = () => reject(new Error("catalog"));
      document.head.appendChild(script);
    });

  const chosenLang = () => {
    const pathLang = (window.location.pathname.match(/\/(az|en|ru|ky|de)\/stories\/book\.html$/i) || [])[1];
    if (pathLang) return pathLang.toLowerCase();
    const query = new URLSearchParams(window.location.search).get("lang");
    if (LANGS.includes(query)) return query;
    return "az";
  };

  const storageKey = () => document.body.dataset.bookStorage || `birinci-book-stem-${state.lang}`;

  const passageKey = () => `${storageKey()}-passage-v1`;
  let savedPassage = null;

  const loadSavedPassage = () => {
    if (!document.body.classList.contains("has-reader-toolbar")) return null;
    try {
      const saved = JSON.parse(localStorage.getItem(passageKey()));
      if (typeof saved?.stem === "string" && Number.isInteger(saved.sourceParagraph) && saved.sourceParagraph >= -1 &&
          Number.isInteger(saved.sourceWord) && saved.sourceWord >= 0 &&
          Number.isInteger(saved.offset) && saved.offset >= 0 && typeof saved.image === "boolean") {
        return saved;
      }
    } catch (_) {}
    return null;
  };

  const anchorForSavedPassage = () => {
    const story = state.stories[state.focus];
    return savedPassage && story?.stem === savedPassage.stem
      ? { ...savedPassage, storyIndex: state.focus }
      : null;
  };

  const rememberPassage = () => {
    if (!document.body.classList.contains("has-reader-toolbar") || state.paginating) return;
    const anchor = pageAnchor(visibleFocusPage());
    const stem = state.stories[state.focus]?.stem;
    if (!stem || anchor?.storyIndex !== state.focus) return;
    const { sourceParagraph, sourceWord, offset, image } = anchor;
    savedPassage = { stem, sourceParagraph, sourceWord, offset, image };
    try { localStorage.setItem(passageKey(), JSON.stringify(savedPassage)); } catch (_) {}
  };

  const rememberedStem = () => {
    try {
      return localStorage.getItem(storageKey()) || "";
    } catch (_) {
      return "";
    }
  };

  const rememberStem = (stem) => {
    if (!stem) return;
    try {
      localStorage.setItem(storageKey(), stem);
    } catch (_) {}
    const url = new URL(window.location.href);
    if (url.searchParams.get("story") !== stem) {
      url.searchParams.set("story", stem);
      window.history.replaceState(window.history.state, "", url);
    }
  };

  const syncLangLinks = () => {
    if (document.body.dataset.bookLangMode === "site") return;
    const stem = state.stories[state.focus] && state.stories[state.focus].stem;
    document.querySelectorAll("[data-book-lang]").forEach((link) => {
      const lang = link.getAttribute("data-book-lang");
      const url = new URL(`../../${lang}/stories/book.html`, window.location.href);
      if (stem) url.searchParams.set("story", stem);
      if (embeddedReading) {
        url.searchParams.set("embedded", "1");
        url.searchParams.set("reading", "1");
      }
      const target = location.protocol === "file:" ? url.href : url.pathname + url.search;
      link.setAttribute("href", target);
      if (link.hasAttribute("data-lang-target")) link.setAttribute("data-lang-target", target);
      if (lang === state.lang) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    });
  };

  const bindBookSwipe = () => {
    const stage = document.getElementById("book-stage");
    if (!stage) return;
    let gesture = null;
    const pointers = new Set();

    const swipeBlocked = (target) => {
      if (document.getElementById("story-compare-overlay")) return true;
      if (document.body.classList.contains("story-video-open")) return true;
      if (contentsDrawerOpen()) return true;
      if (pageZoomed()) return true;
      if (!target || !target.closest) return true;
      return !!target.closest("button, a, input, select, textarea, .book-contents, .book-bar, .book-nav, .audio-player, .site-header, .breadcrumbs, .story-video-modal");
    };

    const pageWidth = () => {
      const leaf = spreadMode() && els.right && !els.right.hidden ? els.right : els.left;
      return Math.max(1, leaf.getBoundingClientRect().width);
    };

    const edgeBounce = (dx) => {
      const shift = Math.max(-18, Math.min(18, dx * 0.18));
      els.book.classList.remove("is-edge-bounce");
      els.book.style.transform = `translateX(${shift}px)`;
      window.requestAnimationFrame(() => {
        els.book.classList.add("is-edge-bounce");
        els.book.style.transform = "";
        window.setTimeout(() => els.book.classList.remove("is-edge-bounce"), 200);
      });
    };

    const cornerDrag = (event) => {
      if (event.pointerType !== "mouse") return true;
      const leaf = event.target.closest(".leaf");
      if (!leaf) return false;
      const rect = leaf.getBoundingClientRect();
      const x = event.clientX - rect.left;
      const y = event.clientY - rect.top;
      const nearOuter = leaf.classList.contains("leaf--right") || !spreadMode() ? x > rect.width * 0.78 : x < rect.width * 0.22;
      const nearCorner = y < rect.height * 0.28 || y > rect.height * 0.72;
      return nearOuter && nearCorner;
    };

    cornerGrips = bindCornerGrips(els.book, {
      available: (direction) => peelReading() && !reduceMotion() && !state.turning && !state.paginating &&
        !swipeBlocked(els.book) && !(direction > 0 ? els.next : els.prev).disabled,
      start: (direction) => {
        if (!peelReading() || state.turning || state.paginating) return null;
        const target = spreadStart(state.index + direction * pageStep());
        if (target === state.index) return null;
        state.turning = true;
        syncChrome();
        const session = prepareTurn(target, direction > 0);
        els.flip.classList.add("is-dragging");
        return { width: session.peel.width, height: session.peel.height, session };
      },
      draw: ({ session }, progress, angle) => {
        if (session !== turnSession) return;
        session.progress = progress;
        session.dragAngle = angle;
        setTurnProgress(progress, session.goingNext, session.peel, angle);
      },
      finish: ({ session }, ready) => {
        if (session !== turnSession) return;
        if (ready && peelReading()) {
          const page = pageAt(session.target);
          if (page) state.focus = page.storyIndex;
          completePreparedTurn(session.progress);
        } else {
          cancelPreparedTurn(session.progress);
        }
      },
    });

    stage.addEventListener("pointerdown", (event) => {
      if (event.target.closest(".page-corner-grip")) return;
      pointers.add(event.pointerId);
      if (pointers.size > 1) {
        if (gesture && turnSession?.peel) cancelPreparedTurn(turnSession.progress);
        gesture = null;
        return;
      }
      if (!event.isPrimary || state.turning || state.paginating || swipeBlocked(event.target) || !els.book.contains(event.target)) {
        gesture = null;
        return;
      }
      if (event.pointerType === "mouse" && !cornerDrag(event)) {
        gesture = null;
        return;
      }
      if (event.clientX < 24 || event.clientX > window.innerWidth - 24) {
        gesture = null;
        return;
      }
      gesture = {
        id: event.pointerId,
        x: event.clientX,
        y: event.clientY,
        t: performance.now(),
        locked: false,
        vertical: false,
        goingNext: false,
        target: state.index,
      };
    });

    stage.addEventListener("pointermove", (event) => {
      if (!gesture || event.pointerId !== gesture.id || pointers.size > 1 || pageZoomed()) return;
      const dx = event.clientX - gesture.x;
      const dy = event.clientY - gesture.y;
      if (!gesture.locked) {
        if (Math.abs(dy) > 12 && Math.abs(dy) > Math.abs(dx)) {
          gesture.vertical = true;
          return;
        }
        if (gesture.vertical || Math.abs(dx) < 10 || Math.abs(dx) < Math.abs(dy) * 1.35) return;
        const goingNext = dx < 0;
        const atStart = state.index <= 0;
        const atEnd = state.index + pageStep() >= state.pages.length;
        if ((goingNext && atEnd) || (!goingNext && atStart) || reduceMotion() || (pageStep() > 2 && !peelReading())) {
          gesture.locked = true;
          gesture.edge = (goingNext && atEnd) || (!goingNext && atStart);
          gesture.goingNext = goingNext;
          return;
        }
        const target = spreadStart(goingNext ? state.index + pageStep() : state.index - pageStep());
        if (target === state.index) {
          gesture.locked = true;
          gesture.edge = true;
          gesture.goingNext = goingNext;
          return;
        }
        gesture.locked = true;
        gesture.goingNext = goingNext;
        gesture.target = target;
        const page = pageAt(target);
        if (page) state.focus = page.storyIndex;
        state.turning = true;
        syncChrome();
        prepareTurn(target, goingNext);
        els.flip.classList.add("is-dragging");
        try {
          stage.setPointerCapture(event.pointerId);
        } catch (_) {}
      }
      if (gesture.edge) {
        if (!gesture.bounced) {
          gesture.bounced = true;
          edgeBounce(dx);
        }
        return;
      }
      if (!turnSession) return;
      if (event.cancelable) event.preventDefault();
      const width = pageWidth();
      const raw = gesture.goingNext ? -dx / width : dx / width;
      turnSession.progress = Math.max(0, Math.min(1, raw));
      setTurnProgress(turnSession.progress, gesture.goingNext, turnSession.peel);
    });

    const finishSwipe = (event) => {
      pointers.delete(event.pointerId);
      if (!gesture || event.pointerId !== gesture.id) return;
      const current = gesture;
      gesture = null;
      const dx = event.clientX - current.x;
      const dy = event.clientY - current.y;
      const elapsed = Math.max(1, performance.now() - current.t);
      if (!current.locked || current.vertical) return;
      state.swipeClick = true;
      window.setTimeout(() => {
        state.swipeClick = false;
      }, 450);
      if (current.edge) {
        edgeBounce(dx);
        return;
      }
      if (!turnSession) {
        if (Math.abs(dx) > Math.abs(dy) * 1.35 && (Math.abs(dx) > pageWidth() * 0.25 || Math.abs(dx) / elapsed > 0.45)) {
          go(current.goingNext ? state.index + pageStep() : state.index - pageStep(), current.goingNext ? "next" : "prev");
        }
        return;
      }
      const progress = turnSession.progress || 0;
      const flick = Math.abs(dx) / elapsed > 0.45 && progress > 0.08;
      if (progress >= 0.25 || flick) completePreparedTurn(progress);
      else cancelPreparedTurn(progress);
    };

    stage.addEventListener("pointerup", finishSwipe);
    stage.addEventListener("pointercancel", (event) => {
      pointers.delete(event.pointerId);
      if (!gesture || event.pointerId !== gesture.id) return;
      const progress = turnSession ? turnSession.progress || 0 : 0;
      gesture = null;
      if (turnSession) cancelPreparedTurn(progress);
    });
    stage.addEventListener("touchmove", (event) => {
      if (gesture && gesture.locked && !gesture.edge && !gesture.vertical) event.preventDefault();
    }, { passive: false });
  };

  const bind = () => {
    els.first.addEventListener("click", () => go(0, "prev", { flip: true }));
    els.prev.addEventListener("click", () => go(state.index - pageStep(), "prev", { flip: true }));
    els.next.addEventListener("click", () => go(state.index + pageStep(), "next", { flip: true }));
    els.last.addEventListener("click", () => go(state.pages.length - 1, "next", { flip: true }));
    els.book.addEventListener("click", (event) => {
      if (state.swipeClick) {
        event.preventDefault();
        event.stopPropagation();
        return;
      }
      const videoButton = event.target.closest("[data-story-video]");
      if (videoButton) {
        event.preventDefault();
        event.stopPropagation();
        openStoryVideo(videoButton);
        return;
      }
      const button = event.target.closest("[data-story-tts]");
      if (button) {
        event.preventDefault();
        event.stopPropagation();
        closeStoryVideo();
        if (button.disabled || button.getAttribute("data-audio-missing") === "1") return;
        const stem = button.getAttribute("data-stem");
        const index = state.stories.findIndex((story) => story.stem === stem);
        if (index < 0) return;
        if (button.getAttribute("data-tts-mode") === "stop") {
          if (audioActive() && state.playingStem === stem) stopAudio();
          return;
        }
        if (audioActive() && state.playingStem === stem) {
          pauseOrResumeCurrent();
          return;
        }
        playIndex(index, { follow: false });
        return;
      }
      const leaf = event.target.closest(".leaf");
      const storyNode = event.target.closest(".leaf__story");
      const clickedStory = storyNode ? Number(storyNode.dataset.storyIndex) : NaN;
      const slot = visibleLeaves().indexOf(leaf);
      if (slot >= 0 && pageAt(state.index + slot)) {
        focusStory(Number.isInteger(clickedStory) ? clickedStory : pageAt(state.index + slot).storyIndex);
      }
    });
    document.addEventListener("keydown", (event) => {
      if (event.key !== "Escape" || !storyVideoModal || storyVideoModal.hidden) return;
      event.preventDefault();
      closeStoryVideo();
    });
    if (els.contentsToggle) {
      els.contentsToggle.addEventListener("click", () => setContentsDrawer(!contentsDrawerOpen()));
    }
    if (els.contentsClose) {
      els.contentsClose.addEventListener("click", () => {
        setContentsDrawer(false);
        if (els.contentsToggle) els.contentsToggle.focus({ preventScroll: true });
      });
    }
    if (els.contentsBackdrop) {
      els.contentsBackdrop.addEventListener("click", () => setContentsDrawer(false));
    }
    if (els.contentsList) {
      els.contentsList.addEventListener("click", (event) => {
        const button = event.target.closest("[data-index]");
        if (!button) return;
        const index = Number(button.dataset.index);
        focusStory(index);
        revealCurrentContents();
        if (contentsDrawerMode()) setContentsDrawer(false);
      });
    }
    if (els.search) {
      els.search.addEventListener("input", () => {
        if (novelReader) searchNovel();
        else renderResults();
        paintBookHighlights();
      });
    }
    if (els.author) {
      els.author.addEventListener("change", () => {
        state.author = els.author.value === "bakhtiyar" || els.author.value === "etibar" ? els.author.value : "";
        applyStoryFilter();
      });
    }
    if (els.category) {
      els.category.addEventListener("change", () => {
        state.category = els.category.value || "";
        applyStoryFilter();
      });
    }
    document.querySelectorAll(".book-bar__clear").forEach((button) => {
      button.addEventListener("click", () => {
        const which = button.getAttribute("data-clear");
        if (which === "author" && els.author) {
          els.author.value = "";
          state.author = "";
        }
        if (which === "category" && els.category) {
          els.category.value = "";
          state.category = "";
        }
        applyStoryFilter();
      });
    });
    if (els.images) {
      els.images.addEventListener("click", (event) => {
        const button = event.target.closest("[data-images-mode]");
        if (!button) return;
        setShowImages(button.getAttribute("data-images-mode") === "show");
      });
    }
    if (els.multilingual) els.multilingual.addEventListener("click", openCompareOverlay);
    if (els.fullscreen) els.fullscreen.addEventListener("click", toggleReadingMode);
    document.addEventListener("fullscreenchange", onFullscreenChange);
    document.addEventListener("webkitfullscreenchange", onFullscreenChange);
    if (els.search) {
      els.search.addEventListener("keydown", (event) => {
        if (event.key === "Enter" && novelReader) {
          event.preventDefault();
          searchNovel(event.shiftKey ? -1 : 1);
          return;
        }
        if (event.key === "Enter") {
          const first = els.results && els.results.querySelector("[data-index]");
          if (first) first.click();
        }
        if (event.key === "Escape" && els.results) els.results.hidden = true;
      });
    }
    if (els.results) {
      els.results.addEventListener("click", (event) => {
        const button = event.target.closest("[data-index]");
        if (!button) return;
        els.results.hidden = true;
        const index = Number(button.dataset.index);
        focusStory(index, searchPageForStory(index));
      });
    }
    bindBookSwipe();
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && document.getElementById("story-compare-overlay")) {
        closeCompareOverlay();
        return;
      }
      if (event.key === "Escape" && contentsDrawerOpen()) {
        setContentsDrawer(false);
        if (els.contentsToggle) els.contentsToggle.focus({ preventScroll: true });
        return;
      }
      if (event.key === "Escape" && state.reading) {
        exitReadingMode();
        return;
      }
      if (document.getElementById("story-compare-overlay")) return;
      if (event.target === els.search || event.target === els.author || event.target === els.category) return;
      if (els.contents && els.contents.contains(event.target)) return;
      if (event.target.closest && event.target.closest(".site-header, .breadcrumbs, .global-search, .nav-dropdown")) return;
      if (novelReader && ["ArrowRight", "ArrowLeft", "PageDown", "PageUp", "Home", "End"].includes(event.key)) {
        event.preventDefault();
      }
      if (novelReader && event.key === "PageDown") go(state.index + pageStep(), "next");
      if (novelReader && event.key === "PageUp") go(state.index - pageStep(), "prev");
      if (event.key === "ArrowRight") go(state.index + pageStep(), "next");
      if (event.key === "ArrowLeft") go(state.index - pageStep(), "prev");
      if (event.key === "Home") go(0, "prev");
      if (event.key === "End") go(state.pages.length - 1, "next");
    });
    els.play.addEventListener("click", () => {
      if (!audioActive()) return;
      if (audio.paused) audio.play();
      else audio.pause();
      syncChrome();
    });
    els.back.addEventListener("click", () => {
      audio.currentTime = Math.max(0, audio.currentTime - 15);
    });
    els.fwd.addEventListener("click", () => {
      audio.currentTime = Math.min(audio.duration || 0, audio.currentTime + 15);
    });
    els.seek.addEventListener("input", () => {
      audio.currentTime = Number(els.seek.value) || 0;
    });
    els.speed.addEventListener("click", (event) => {
      const button = event.target.closest("[data-speed]");
      if (!button) return;
      els.speed.querySelectorAll("[data-speed]").forEach((item) => item.setAttribute("aria-pressed", item === button ? "true" : "false"));
      audio.playbackRate = Number(button.dataset.speed) || 1;
    });
    els.volume.addEventListener("input", () => {
      audio.volume = Number(els.volume.value);
      audio.muted = audio.volume === 0;
      els.mute.setAttribute("aria-pressed", audio.muted ? "true" : "false");
    });
    els.mute.addEventListener("click", () => {
      audio.muted = !audio.muted;
      els.mute.setAttribute("aria-pressed", audio.muted ? "true" : "false");
    });
    els.close.addEventListener("click", stopAudio);
    els.goto.addEventListener("click", () => {
      if (!audioActive()) return;
      const index = playingIndex();
      if (index >= 0) focusStory(index);
    });
    audio.volume = Number(els.volume.value);
    audio.addEventListener("timeupdate", () => {
      syncPlayer();
      syncSpeechHighlight(true);
    });
    audio.addEventListener("seeked", () => {
      syncPlayer();
      syncSpeechHighlight(true);
    });
    audio.addEventListener("loadedmetadata", syncPlayer);
    audio.addEventListener("play", () => {
      syncChrome();
      syncSpeechHighlight(true);
      startSpeechClock();
    });
    audio.addEventListener("pause", () => {
      syncChrome();
      stopSpeechClock();
      syncSpeechHighlight(false);
    });
    audio.addEventListener("ended", () => {
      stopSpeechClock();
      state.spokenCue = -1;
      paintSpokenWord();
      playNextInQueue();
    });
    window.addEventListener("resize", () => {
      syncPlayer();
      placeContents();
      if (!contentsDrawerMode()) setContentsDrawer(false);
      placeResults();
      if (state.reading && state.readingUsedFullscreen && !fullscreenElement()) {
        exitReadingMode();
        return;
      }
      scheduleDeferredRelayout();
    });
    if (novelReader) {
      window.visualViewport?.addEventListener("resize", scheduleDeferredRelayout);
      new ResizeObserver(scheduleDeferredRelayout).observe(document.getElementById("book-stage"));
    }
    window.matchMedia(LANDSCAPE_SPREAD_QUERY).addEventListener("change", () => {
      scheduleDeferredRelayout();
    });
    if (document.fonts) {
      document.fonts.addEventListener("loadingdone", () => {
        if (!state.pages.length) return;
        state.layoutKey = "";
        relayout();
      });
    }
  };

  function createReaderToolbar(anchor, controls, label) {
    const toolbar = document.createElement("div");
    toolbar.className = "reader-toolbar";
    toolbar.setAttribute("role", "group");
    toolbar.setAttribute("aria-label", label);

    const appendGroup = (name, children, groupLabel) => {
      const group = document.createElement(groupLabel ? "nav" : "div");
      if (groupLabel) group.setAttribute("aria-label", groupLabel);
      group.className = `reader-toolbar__${name}`;
      group.append(...children);
      toolbar.append(group);
    };
    const { contents, search, pages, pagesLabel, zoom, single, fullscreen } = controls;
    contents.innerHTML = readerToolbarIcon("M9 6h12M9 12h12M9 18h12M3 6h.01M3 12h.01M3 18h.01");
    search.className = "reader-toolbar__search";
    single.innerHTML = readerToolbarIcon("M6 3h12v18H6zM9 8h6m-6 4h6m-6 4h6");
    fullscreen.innerHTML =
      readerToolbarIcon("M8 3H3v5m13-5h5v5M3 16v5h5m8 0h5v-5", "book-bar__fullscreen-expand") +
      readerToolbarIcon("M3 8h5V3m8 0v5h5M8 21v-5H3m13 5v-5h5", "book-bar__fullscreen-collapse", true);
    for (const button of [contents, ...pages.filter((el) => el.tagName === "BUTTON"), ...zoom, single, fullscreen]) {
      button.classList.add("reader-toolbar__button");
    }
    appendGroup("find", [contents, search]);
    appendGroup("pages", pages, pagesLabel);
    appendGroup("view", [...zoom, single, fullscreen]);
    anchor.before(toolbar);
    return toolbar;
  }

  function readerToolbarIcon(path, className = "", hidden = false) {
    return `<svg class="${className}" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"${hidden ? " hidden" : ""}><path d="${path}"/></svg>`;
  }

  function installReaderToolbar() {
    const labels = {
      az: ["Oxu idarəetməsi", "Mətni kiçilt", "Mətni böyüt", "Bir səhifə"],
      en: ["Reading controls", "Decrease text size", "Increase text size", "Single page"],
      de: ["Lesesteuerung", "Schrift verkleinern", "Schrift vergrößern", "Einzelseite"],
      ru: ["Управление чтением", "Уменьшить шрифт", "Увеличить шрифт", "Одна страница"],
      ky: ["Окуу башкаргычтары", "Текстти кичирейтүү", "Текстти чоңойтуу", "Бир бет"],
    };
    const pageLabels = { az: "Kitab səhifələri", en: "Book pages", de: "Buchseiten", ru: "Страницы книги", ky: "Китептин беттери" };
    const [label, smaller, larger, singleLabel] = labels[state.lang] || labels.en;
    const copy = ui();
    const pageButtons = [
      [els.first, copy.first, "M10 5 3 12l7 7M20 5l-7 7 7 7"],
      [els.prev, copy.prev, "M15 5l-7 7 7 7"],
      [els.next, copy.next, "m9 5 7 7-7 7"],
      [els.last, copy.last, "m4 5 7 7-7 7m10-14 7 7-7 7"],
    ];
    for (const [control, name, icon] of pageButtons) {
      control.setAttribute("aria-label", name);
      control.title = name;
      control.innerHTML = readerToolbarIcon(icon);
    }
    const button = (id, name, text = "") => {
      const el = document.createElement("button");
      el.type = "button";
      el.id = id;
      el.title = name;
      el.setAttribute("aria-label", name);
      el.textContent = text;
      return el;
    };
    const zoomOut = button("book-zoom-out", smaller, "A−");
    const zoomIn = button("book-zoom-in", larger, "A+");
    const single = button("book-single-page", singleLabel);
    single.setAttribute("aria-pressed", "false");
    const bar = document.querySelector(".book-bar") || els.status;
    const search = els.search.closest("label");
    const nav = document.querySelector(".book-nav");
    els.contentsToggle.classList.remove("book-bar__contents");
    els.fullscreen.classList.remove("book-bar__fullscreen");
    els.search.setAttribute("aria-controls", "book-results");
    els.search.enterKeyHint = "search";
    const toolbar = createReaderToolbar(bar, {
      contents: els.contentsToggle,
      search,
      pages: [els.first, els.prev, els.count, els.next, els.last],
      pagesLabel: pageLabels[state.lang] || pageLabels.en,
      zoom: [zoomOut, zoomIn],
      single,
      fullscreen: els.fullscreen,
    }, label);
    toolbar.append(els.results);
    nav.remove();
    document.body.classList.add("has-reader-toolbar");

    const textScaleKey = novelReader ? "birinci-atamin-sesi-text-scale-v1" : "birinci-book-text-scale-v1";
    const minScale = 90;
    const maxScale = 140;
    const scaleStep = 10;
    try {
      const savedScale = Number(localStorage.getItem(textScaleKey));
      if (savedScale >= minScale && savedScale <= maxScale && (savedScale - minScale) % scaleStep === 0) {
        state.textScale = savedScale;
      }
    } catch (_) {}

    const syncTextScale = () => {
      document.body.style.setProperty("--reader-text-scale", state.textScale / 100);
      zoomOut.disabled = state.textScale === minScale;
      zoomIn.disabled = state.textScale === maxScale;
    };
    syncTextScale();

    const changeScale = (delta) => {
      state.textScale = Math.min(maxScale, Math.max(minScale, state.textScale + delta));
      syncTextScale();
      try { localStorage.setItem(textScaleKey, String(state.textScale)); } catch (_) {}
      relayout();
    };
    zoomOut.addEventListener("click", () => changeScale(-scaleStep));
    zoomIn.addEventListener("click", () => changeScale(scaleStep));
    single.addEventListener("click", () => {
      const anchor = anchorForSavedPassage() || pageAnchor(visibleFocusPage());
      state.singlePage = !state.singlePage;
      single.setAttribute("aria-pressed", String(state.singlePage));
      relayout({ anchor });
    });
  }

  if (embeddedReading) {
    document.addEventListener("click", (event) => {
      const link = event.target.closest("a[data-book-lang]");
      if (!link || event.defaultPrevented || event.button !== 0 ||
          event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      const target = new URL(link.href, location.href);
      target.searchParams.set("embedded", "1");
      target.searchParams.set("reading", "1");
      // Replacing the iframe navigation leaves Back available to dismiss the reader.
      location.replace(target.href);
    }, true);
  }

  const start = async () => {
    state.lang = chosenLang();
    if (!novelReader) returnToStoryList = !embeddedReading && rememberBookLauncher();
    installReaderToolbar();
    syncSpreadClass();
    placeContents();
    bind();
    if (launch.get("reading") === "1" || readingRemembered()) setReadingMode(true, { force: true });
    if (contentsDrawerMode()) setContentsDrawer(false);
    const catalog = await loadCatalog(state.lang);
    const stories = [];
    state.categories = (catalog.categories || []).map((category) => ({
      slug: category.slug || "",
      title: category.title || "",
    }));
    (catalog.categories || []).forEach((category) => {
      (category.stories || []).forEach((story) => {
        stories.push({
          ...story,
          category: category.title || "",
          categorySlug: category.slug || "",
          author: story.authorKey || storyAuthorKey(story),
        });
      });
    });
    if (document.body.dataset.bookOrder !== "source") {
      stories.sort((a, b) => compareTitles(a.title || "", b.title || ""));
    }
    state.allStories = stories;
    state.stories = stories;
    fillCategorySelect();
    const requestedStory = launch.get("story");
    const saved = loadSavedPassage();
    const wanted = requestedStory || saved?.stem || rememberedStem();
    const wantedIndex = stories.findIndex((story) => story.stem === wanted);
    state.focus = wantedIndex >= 0 ? wantedIndex : 0;
    if (saved?.stem === stories[state.focus]?.stem && (!requestedStory || launch.get("reading") === "1")) {
      savedPassage = saved;
    }
    state.index = 0;
    await ensureBookFonts();
    await loadImageSizes();
    await loadSpeechCues();
    syncSpreadClass();
    cancelLayoutJob();
    if (document.body.dataset.bookPaginate === "defer") {
      renderContents();
      revealCurrentContents();
      placeContents();
      relayout({ defer: true });
      return;
    }
    paginate();
    state.layoutKey = layoutSignature();
    const resume = anchorForSavedPassage();
    state.index = spreadStart(resume ? pageForAnchor(resume) : storyFirstPage(state.focus));
    renderContents();
    revealCurrentContents();
    renderSpread(!resume);
    placeContents();
  };

  start().catch(() => {
    if (els.status) els.status.textContent = "Stories could not be loaded.";
  });
})();
