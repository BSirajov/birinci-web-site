/* Wisdom Stories adapter for the shared multilingual compare window. */
(function () {
  "use strict";

  const CW = window.__birinciCompareWindow;
  if (!CW || typeof window.__birinciBootCompareWindow !== "function") {
    return;
  }

  const escapeHtml = CW.escapeHtml;
  const tUi = CW.tUi;
  const flagImgHtml = CW.flagImgHtml;

  const foldAzI = (s) => String(s || "").replace(/[İIı]/g, "i");
  const classifyParagraphs = (paragraphs, storyStem, lang) => {
    const list = Array.isArray(paragraphs) ? paragraphs.map((p) => String(p || "")) : [];
    if (!list.length) return { body: [], moral: "", source: "" };
    const last = list.length - 1;
    const srcRe =
      /(internet|открыт\w*\s+источник|интернет|(?:source|quelle|quellen|mənbə|kaynak|источник|булак|булагы)\s*:)/i;
    const moralRe = /^(ibrət|ibret|nəticə|moral|lesson|(?:die\s+)?lehre|мораль|урок|үлгү|сабак)\s*:/i;
    const authorSrcStems = {      "thoughtfulness": 1,
      "discussion-and-conflict": 1,
      "without-a-plan": 1,
      "time-has-passed": 1,
      "life-flows-silently": 1,
      "flowers": 1,
      "another-day": 1,
      "everyone-has-work-to-do": 1,
      "reflections": 1,
      "my-lifes-journey": 1,
      "humanity-etibar-siracsoy": 1,
      "if-fate-allows": 1,
      "relationships": 1,
      "nails-lesson": 1,
      "pandemic-and-quarantine": 1,
      "silent-corridor": 1,
      "small-changes-great-value": 1,
      "weeds": 1,
    };
    const authorSrc = !!(storyStem && authorSrcStems[storyStem]);
    const lastIsSrc = last >= 0 && (
      (lang !== "de" && authorSrc) || srcRe.test(foldAzI(list[last] || "")) ||
      (lang === "de" && /Internetquellen|^(?:Etibar Siracsoy|Bəxtiyar Siracov)\s*$/i.test(list[last] || ""))
    );
    let moralI = -1;
    for (let j = lastIsSrc ? last - 1 : last; j >= 0; j--) {
      if (moralRe.test(foldAzI(String(list[j] || "").trim()))) {
        moralI = j;
        break;
      }
    }
    // Poems may intentionally have no moral; never turn their last stanza into one.
    const body = [];
    let moral = "";
    let source = "";
    list.forEach((p, i) => {
      if ((moralI >= 0 && i > moralI) || (lastIsSrc && i === last)) source += (source ? "\n" : "") + p;
      else if (i === moralI) moral = p;
      else body.push(p);
    });
    return { body, moral, source };
  };

  const findStory = (catalog, storyStem) => {
    const cats = (catalog && catalog.categories) || [];
    const wanted = String(storyStem || "").toLowerCase();
    for (let i = 0; i < cats.length; i++) {
      const stories = cats[i].stories || [];
      for (let j = 0; j < stories.length; j++) {
        const stem = stories[j] && String(stories[j].stem || "");
        if (!stem) continue;
        if (stem === storyStem || stem.toLowerCase() === wanted) return stories[j];
      }
    }
    return null;
  };

  const flattenStems = (catalog) => {
    const out = [];
    const seen = Object.create(null);
    const cats = (catalog && catalog.categories) || [];
    cats.forEach((cat) => {
      (cat.stories || []).forEach((story) => {
        const stem = story && String(story.stem || "").trim();
        if (!stem || seen[stem]) return;
        seen[stem] = 1;
        out.push(stem);
      });
    });
    return out;
  };

  const parseStoriesData = (source) => {
    const text = String(source || "");
    const key = "window.__BIRINCI_STORIES__ = ";
    const start = text.indexOf(key);
    if (start < 0) return null;
    try {
      let body = text.slice(start + key.length).trim();
      if (body.endsWith(";")) body = body.slice(0, -1);
      return JSON.parse(body);
    } catch (_) {
      return null;
    }
  };

  const catalogUrlsFor = (lang, assetQuery) => {
    const q = assetQuery() || "";
    const here = window.location.href;
    const origin = window.location.origin || "";
    const base = new URL("../../" + lang + "/assets/", here);
    const urls = [
      new URL("stories-data.js" + q, base).href,
      new URL("stories-data.json" + q, base).href,
    ];
    if (origin && origin !== "null" && origin !== "file://") {
      urls.push(origin + "/" + lang + "/assets/stories-data.js" + q);
      urls.push(origin + "/" + lang + "/assets/stories-data.json" + q);
    }
    return urls.filter((url, idx, all) => all.indexOf(url) === idx);
  };

  const loadCatalogViaFetch = async (lang, assetQuery) => {
    const urls = catalogUrlsFor(lang, assetQuery);
    let lastErr = "";
    for (let i = 0; i < urls.length; i++) {
      const url = urls[i];
      try {
        const res = await fetch(url, { cache: "no-cache", credentials: "same-origin" });
        if (!res.ok) {
          lastErr = "HTTP " + res.status + " for " + url;
          continue;
        }
        const source = await res.text();
        if (/\.json(\?|$)/i.test(url)) {
          const catalog = JSON.parse(source);
          if (catalog && catalog.categories) return catalog;
          lastErr = "Invalid JSON catalog " + lang;
          continue;
        }
        const catalog = parseStoriesData(source);
        if (catalog && catalog.categories) return catalog;
        lastErr = "Invalid JS catalog " + lang;
      } catch (err) {
        lastErr = String((err && err.message) || err || "fetch failed");
      }
    }
    throw new Error(lastErr || "Failed to load " + lang);
  };

  const loadCatalogViaScript = (lang, assetQuery) =>
    new Promise((resolve, reject) => {
      const urls = catalogUrlsFor(lang, assetQuery).filter((url) => /\.js(\?|$)/i.test(url));
      const url = urls[0];
      if (!url) {
        reject(new Error("No script URL for " + lang));
        return;
      }
      const prev = window.__BIRINCI_STORIES__;
      try {
        window.__BIRINCI_STORIES__ = undefined;
      } catch (_) {}
      const script = document.createElement("script");
      script.src = url;
      script.async = true;
      const cleanup = () => {
        try {
          script.remove();
        } catch (_) {}
      };
      script.onload = () => {
        const catalog = window.__BIRINCI_STORIES__;
        try {
          window.__BIRINCI_STORIES__ = prev;
        } catch (_) {}
        cleanup();
        if (catalog && catalog.categories) resolve(catalog);
        else reject(new Error("Empty script catalog " + lang));
      };
      script.onerror = () => {
        try {
          window.__BIRINCI_STORIES__ = prev;
        } catch (_) {}
        cleanup();
        reject(new Error("Script load failed " + lang));
      };
      document.head.appendChild(script);
    });

  let scriptQueue = Promise.resolve();
  const loadCatalog = (lang, ctx) =>
    loadCatalogViaFetch(lang, ctx.assetQuery).catch(() => {
      const job = scriptQueue.then(() => loadCatalogViaScript(lang, ctx.assetQuery));
      scriptQueue = job.catch(() => {});
      return job;
    });

  const illustrationUrl = (lang, storyStem, _assetQuery, bakedImage) => {
    const kyBakhtiyar =
      lang === "ky" &&
      /^(discussion-and-conflict|everyone-has-work-to-do|if-fate-allows-we-will-meet|organization-without-an-action-plan|silent-corridor|weeds-must-be-pulled-from-the-root)$/.test(
        storyStem || ""
      );
    const stamp = "?v=20261110auditfixes";
    const baked = String(bakedImage || "").trim().replace(/^\/+/, "");
    if (baked) {
      const stamped = baked.indexOf("?") >= 0 ? baked : baked + stamp;
      return new URL("../../" + lang + "/" + stamped, window.location.href).href;
    }
    const illustExt = ".webp";
    const illustDir = kyBakhtiyar
      ? "/wisdom-stories/Bakhtiyar%20Sirajov/illustrations/"
      : "/wisdom-stories/illustrations/";
    return new URL(
      "../../" + lang + illustDir + storyStem + illustExt + stamp,
      window.location.href
    ).href;
  };

  const RECORDED_AUDIO_LANGS = { az: 1, de: 1 };
  const AUDIO_UI = {
    az: { label: "Audio", listen: "Mətni dinlə", stop: "Dayandır" },
    de: { label: "AUDIO", listen: "Anhören", stop: "Stoppen" },
    en: { label: "AUDIO", listen: "Listen", stop: "Stop" },
    ru: { label: "АУДИО", listen: "Слушать", stop: "Стоп" },
    ky: { label: "АУДИО", listen: "Текстти угуу", stop: "Токтотуу" },
  };

  const columnHasAudio = (code, story) => {
    if (!AUDIO_UI[code] || !RECORDED_AUDIO_LANGS[code]) return false;
    return !!(story && story.stem && story.hasAudio);
  };

  const STORY_VIDEO_STEM = "stay-calm-arif";
  const VIDEO_ICON =
    '<svg class="tools-bar__glyph" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="6" width="13" height="12" rx="2"></rect><path d="m16 10 5-3v10l-5-3z"></path></svg>';

  const columnHasVideo = (code, story, ctx) => {
    const stem = (story && story.stem) || (ctx && ctx.state && ctx.state.stem) || "";
    return code === "az" && stem === STORY_VIDEO_STEM;
  };

  const columnVideoHtml = (code, story, ctx) => {
    if (!columnHasVideo(code, story, ctx)) return "";
    const stem = (story && story.stem) || (ctx && ctx.state && ctx.state.stem) || "";
    return (
      '<div class="sc-col__video story__action-group story__action-group--video" data-sc-video-slot>' +
      '<span class="tools-bar__label">Video</span>' +
      '<div class="tools-bar__views" role="group" aria-label="Video">' +
      '<button type="button" class="story-video tools-bar__view-btn tools-bar__view-btn--icon" data-story-video data-lang="az" data-story-stem="' +
      escapeHtml(stem) +
      '" aria-pressed="false" title="Videonu izlə" aria-label="Videonu izlə">' +
      VIDEO_ICON +
      "</button>" +
      "</div></div>"
    );
  };

  const columnAudioHtml = (code, story, ctx) => {
    const ui = AUDIO_UI[code];
    const icons = (ctx && ctx.VIEW_ICONS) || {};
    const stem = (story && story.stem) || (ctx && ctx.state && ctx.state.stem) || "";
    if (!columnHasAudio(code, story) || !ui) {
      return "";
    }
    const label = escapeHtml(ui.label);
    const listen = escapeHtml(ui.listen);
    const stop = escapeHtml(ui.stop);
    const stemAttr = escapeHtml(stem);
    const disabledAttrs = "";
    return (
      '<div class="sc-col__audio story__action-group story__action-group--audio" data-sc-audio-slot>' +
      '<span class="tools-bar__label">' +
      label +
      "</span>" +
      '<div class="tools-bar__views" role="group" aria-label="' +
      label +
      '">' +
      '<button type="button" class="story-tts tools-bar__view-btn tools-bar__view-btn--icon" data-sc-tts="listen" data-lang="' +
      escapeHtml(code) +
      '" data-story-stem="' +
      stemAttr +
      '" aria-pressed="false" title="' +
      listen +
      '" aria-label="' +
      listen +
      '"' +
      disabledAttrs +
      ">" +
      (icons.listen || "") +
      "</button>" +
      '<button type="button" class="story-tts tools-bar__view-btn tools-bar__view-btn--icon" data-sc-tts="stop" data-lang="' +
      escapeHtml(code) +
      '" data-story-stem="' +
      stemAttr +
      '" aria-pressed="true" title="' +
      stop +
      '" aria-label="' +
      stop +
      '"' +
      disabledAttrs +
      ">" +
      (icons.stop || "") +
      "</button>" +
      "</div></div>"
    );
  };

  const audioUrl = (code, ctx) => {
    const story = ctx.state.byLang[code];
    const stem = (story && story.stem) || ctx.state.stem;
    if (!RECORDED_AUDIO_LANGS[code] || !stem) return "";
    return new URL(
      "../../" + code + "/wisdom-stories/audio/" + stem + ".mp3?v=audio4",
      window.location.href
    ).href;
  };

  const kyMidTopPercent = (w, h, topPx, botPx) => {
    const r = h / w;
    const topF = topPx / h;
    const botF = botPx / h;
    const midR = 2 / 3 - r * (topF + botF);
    if (!(midR > 0.02)) return "0%";
    const artCenter = topF + (1 - topF - botF) / 2;
    return (50 - artCenter * (r / midR) * 100).toFixed(4) + "%";
  };

  const kyPlateVars = (w, h, topPx, botPx) =>
    "--ky-w:" +
    w +
    ";--ky-h:" +
    h +
    ";--ky-top-px:" +
    topPx +
    ";--ky-bot-px:" +
    botPx +
    ";--ky-mid-top:" +
    kyMidTopPercent(w, h, topPx, botPx) +
    ";";

  const isKyGold = (r, g, b) =>
    r >= 145 && g >= 85 && g <= 215 && b <= 170 && r > g + 8 && g > b + 10 && r - b > 40;

  const isKyCream = (r, g, b) =>
    r >= 220 && g >= 200 && b >= 155 && Math.abs(r - g) < 55 && r + g + b > 600;

  /* Per-image title and moral plate bounds. Plates are cream bands edged
     with thin gold rules; the middle is the artwork. */
  const detectKyPlates = (img) => {
    const w = img.naturalWidth;
    const h = img.naturalHeight;
    const canvas = document.createElement("canvas");
    canvas.width = w;
    canvas.height = h;
    const ctx2 = canvas.getContext("2d", { willReadFrequently: true });
    if (!ctx2) return null;
    ctx2.drawImage(img, 0, 0, w, h);
    let data;
    try {
      data = ctx2.getImageData(0, 0, w, h).data;
    } catch (_) {
      return null;
    }
    const x0 = (w * 0.22) | 0;
    const x1 = (w * 0.78) | 0;
    const sideSpans = [
      [(w * 0.06) | 0, (w * 0.18) | 0],
      [(w * 0.82) | 0, (w * 0.94) | 0],
    ];
    const step = 5;
    const gold = new Uint8Array(h);
    const cream = new Uint8Array(h);
    const frame = new Uint8Array(h);
    for (let y = 0; y < h; y++) {
      let g = 0;
      let c = 0;
      let n = 0;
      const row = y * w;
      for (let x = x0; x < x1; x += step) {
        const i = (row + x) * 4;
        const r = data[i];
        const gg = data[i + 1];
        const b = data[i + 2];
        n += 1;
        if (isKyGold(r, gg, b)) g += 1;
        else if (isKyCream(r, gg, b)) c += 1;
      }
      if (n && g / n >= 0.48) gold[y] = 1;
      if (n && c / n >= 0.55) cream[y] = 1;
      let sg = 0;
      let sn = 0;
      for (let s = 0; s < sideSpans.length; s++) {
        for (let x = sideSpans[s][0]; x < sideSpans[s][1]; x += step) {
          const i = (row + x) * 4;
          sn += 1;
          if (isKyGold(data[i], data[i + 1], data[i + 2]) || isKyCream(data[i], data[i + 1], data[i + 2])) {
            sg += 1;
          }
        }
      }
      if (sn && sg / sn >= 0.62) frame[y] = 1;
    }
    const clusters = [];
    let y = 0;
    while (y < h) {
      if (gold[y]) {
        const s = y;
        while (y < h && gold[y]) y += 1;
        for (;;) {
          let gap = 0;
          let k = y;
          while (k < h && !gold[k] && gap < 10) {
            k += 1;
            gap += 1;
          }
          if (k < h && gold[k] && gap <= 10) {
            y = k;
            while (y < h && gold[y]) y += 1;
          } else break;
        }
        clusters.push([s, y - 1]);
      } else {
        y += 1;
      }
    }
    const thin = clusters.filter((c) => c[1] - c[0] <= 22);
    const creamAfter = (y0, limit) => {
      let last = y0;
      let yy = y0 + 1;
      let steps = 0;
      while (yy < h && steps < limit) {
        if (cream[yy] || gold[yy]) {
          last = yy;
          yy += 1;
          steps += 1;
        } else break;
      }
      return last;
    };
    const header = thin.filter((c) => c[0] < h * 0.22);
    let topEnd = 0;
    if (header.length >= 2 && header[0][0] < h * 0.05) {
      topEnd = creamAfter(header[1][1], 16) + 1;
    } else if (header.length === 1 && header[0][0] > h * 0.04) {
      topEnd = creamAfter(header[0][1], 16) + 1;
    }
    if (topEnd < h * 0.045) {
      let last = 0;
      let gap = 0;
      const limitY = (h * 0.22) | 0;
      for (let yy = 0; yy < limitY; yy++) {
        if (frame[yy] || cream[yy] || gold[yy]) {
          last = yy;
          gap = 0;
        } else {
          gap += 1;
          if (gap > 8 && last > 8) break;
        }
      }
      topEnd = Math.max(topEnd, last + 1);
    }
    const creamBefore = (y0, limit) => {
      let last = y0;
      let yy = y0 - 1;
      let steps = 0;
      while (yy >= 0 && steps < limit) {
        if (cream[yy] || gold[yy]) {
          last = yy;
          yy -= 1;
          steps += 1;
        } else break;
      }
      return last;
    };
    let outer = null;
    for (let i = thin.length - 1; i >= 0; i--) {
      if (thin[i][1] > h * 0.9) {
        outer = thin[i];
        break;
      }
    }
    let botStart = h;
    if (outer) {
      const windowTop = outer[0] - ((h * 0.32) | 0);
      const minGap = (h * 0.045) | 0;
      let chosen = null;
      thin.forEach((c) => {
        if (c[0] < windowTop || c[0] >= outer[0] - minGap) return;
        let creamRows = 0;
        let total = 0;
        for (let yy = c[1] + 1; yy < outer[0]; yy += 3) {
          total += 1;
          if (cream[yy] || gold[yy]) creamRows += 1;
        }
        if (total && creamRows / total >= 0.42 && (!chosen || c[0] > chosen[0])) chosen = c;
      });
      botStart = creamBefore(chosen ? chosen[0] : outer[0], 14);
    }
    if (h - botStart < h * 0.06) {
      let last = h - 1;
      let gap = 0;
      for (let yy = h - 1; yy > ((h * 0.75) | 0); yy--) {
        if (frame[yy] || cream[yy]) {
          last = yy;
          gap = 0;
        } else {
          gap += 1;
          if (gap > 8 && h - last > ((h * 0.05) | 0)) break;
        }
      }
      botStart = Math.min(botStart, last);
    }
    if (!(topEnd > 1) || !(botStart > topEnd + 8) || !(botStart < h)) return null;
    return { topPx: topEnd, botPx: h - botStart };
  };

  window.__birinciFitKyPlate = (img) => {
    if (!img || img.dataset.kyFit === "1") return;
    const figure = img.closest("figure");
    if (!figure) return;
    const w = img.naturalWidth;
    const h = img.naturalHeight;
    if (!w || !h) return;
    const plates = detectKyPlates(img);
    const topPx = plates ? plates.topPx : Math.max(1, Math.round(h * 0.12));
    const botPx = plates ? plates.botPx : Math.max(1, Math.round(h * 0.135));
    figure.setAttribute("style", kyPlateVars(w, h, topPx, botPx));
    figure.dataset.kyTop = String(topPx);
    figure.dataset.kyBot = String(botPx);
    img.dataset.kyFit = "1";
    try {
      window.dispatchEvent(new Event("resize"));
    } catch (_) {}
  };

  const renderColumn = (code, ctx) => {
    const story = ctx.state.byLang[code];
    const meta = ctx.LANG_META[code];
    const parts = classifyParagraphs(story ? story.paragraphs : [], ctx.state.stem, code);
    // Flat title / prose / moral / source / figure slots so .sc-grid can align
    // rows across language columns via CSS subgrid (space sits above moral).
    const bodyHtml = (parts.body || [])
      .map((p) =>
        !String(p || "").trim()
          ? '<p class="story__stanza-break sc-col__text" aria-hidden="true"><br /></p>'
          : '<p class="sc-col__text" style="white-space: pre-line">' + escapeHtml(p) + "</p>"
      )
      .join("");
    const moralHtml = parts.moral
      ? '<p class="sc-col__moral story__moral" style="white-space: pre-line">' + escapeHtml(parts.moral.replace(/^\s*(?:[İiIı]brət|ibret|nəticə|moral|lesson|(?:die\s+)?lehre|мораль|урок|үлгү|сабак)\s*:\s*/i, "")) + "</p>"
      : "";
    const sourceRaw = parts.source || "";
    const sourceLines = String(sourceRaw)
      .split(/\n+/)
      .map((line) => String(line || "").trim())
      .filter(Boolean);
    const sourceHtml = sourceLines.length
      ? '<p class="sc-col__source story__source">' +
        sourceLines
          .map((line) => '<span class="story__source-line">' + escapeHtml(line) + "</span>")
          .join("") +
        "</p>"
      : "";
    const title = (story && story.title) || "";
    const videoHtml = columnVideoHtml(code, story, ctx);
    const audioHtml = columnAudioHtml(code, story, ctx);
    const showImage = !!(story && story.stem && story.hasImage !== false);
    const alt = (code === "de" ? "Illustration zu „{title}“" : tUi("illustration_alt", "{title} illustration")).replace(
      "{title}",
      title || (story && story.stem) || ""
    );
    const cropStem = (story && story.stem) || "";
    const imgSrc = escapeHtml(
      illustrationUrl(code, story && (story.imageStem || story.stem), ctx.assetQuery, story && story.image)
    );
    const imgHtml =
      '<img class="sc-col__image" alt="' +
      escapeHtml(alt) +
      '" decoding="async" data-fallback-src="' +
      imgSrc +
      '" />';
    let figureHtml = "";
    if (showImage) {
      figureHtml =
        '<figure class="sc-col__figure sc-col__figure--crop" data-crop-lang="' +
        escapeHtml(code) +
        '" data-crop-stem="' +
        escapeHtml(cropStem) +
        '">' +
        imgHtml +
        "</figure>";
    }
    return (
      '<article class="sc-col sc-col--align" data-lang="' +
      code +
      '">' +
      '<header class="sc-col__head">' +
      flagImgHtml(code, 22, 16) +
      "<span>" +
      escapeHtml(meta.short) +
      "</span>" +
      '<span class="sc-col__head-name">' +
      escapeHtml(meta.title) +
      "</span>" +
      "</header>" +
      '<div class="sc-col__title-row">' +
      '<h2 class="sc-col__title">' +
      escapeHtml(title || "—") +
      "</h2>" +
      videoHtml +
      audioHtml +
      "</div>" +
      '<div class="sc-col__panel-scroll">' +
      '<div class="sc-col__prose">' +
      bodyHtml +
      "</div>" +
      '<div class="sc-col__moral-slot">' +
      moralHtml +
      "</div>" +
      '<div class="sc-col__source-slot">' +
      sourceHtml +
      "</div>" +
      '<div class="sc-col__figure-slot">' +
      figureHtml +
      "</div>" +
      "</div>" +
      "</article>"
    );
  };

  const columnSpeakText = (code, ctx) => {
    const story = ctx.state.byLang[code];
    if (!story) return "";
    const parts = classifyParagraphs(story.paragraphs, ctx.state.stem, code);
    return [story.title || "", ...(parts.body || []), parts.moral || ""]
      .map((p) => String(p || "").trim())
      .filter(Boolean)
      .join(". ");
  };

  const CROP_MAP_VERSION = "20261219bookcrop";
  const cropMaps = {};
  const cropMapLoads = {};
  const runtimeCrops = {};
  let fitGeneration = 0;

  const standardIllustrationUrl = (lang, stem) =>
    new URL(
      "../../" + lang + "/wisdom-stories/illustrations/" + encodeURIComponent(stem) + ".webp",
      window.location.href
    ).href;

  const loadCropMap = (lang) => {
    if (cropMaps[lang]) return Promise.resolve(cropMaps[lang]);
    if (cropMapLoads[lang]) return cropMapLoads[lang];
    if (typeof fetch !== "function") {
      cropMaps[lang] = {};
      return Promise.resolve(cropMaps[lang]);
    }
    cropMapLoads[lang] = fetch(
      new URL("../../" + lang + "/assets/book-crops.json?v=" + CROP_MAP_VERSION, window.location.href).href
    )
      .then((response) => (response.ok ? response.json() : {}))
      .then((data) => {
        cropMaps[lang] = data && typeof data === "object" ? data : {};
        return cropMaps[lang];
      })
      .catch(() => {
        cropMaps[lang] = {};
        return cropMaps[lang];
      });
    return cropMapLoads[lang];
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

  const sizeFromCrop = (naturalW, naturalH, crop) => {
    const visibleW = Math.max(0.2, 1 - crop.left - crop.right);
    const visibleH = Math.max(0.2, 1 - crop.top - crop.bottom);
    return {
      w: Math.max(1, Math.round(naturalW * visibleW)),
      h: Math.max(1, Math.round(naturalH * visibleH)),
      cropLeft: crop.left,
      cropRight: crop.right,
      cropTop: crop.top,
      cropBottom: crop.bottom,
    };
  };

  const fitCroppedImage = (size, maxWidth) => {
    if (!size || !size.w || !size.h || maxWidth < 8) return null;
    const scale = Math.min(maxWidth / size.w, 1);
    return {
      width: Math.max(1, Math.floor(size.w * scale)),
      height: Math.max(1, Math.floor(size.h * scale)),
    };
  };

  const slotContentWidth = (slot) => {
    if (!slot) return 0;
    const style = getComputedStyle(slot);
    return Math.max(
      0,
      slot.clientWidth - (parseFloat(style.paddingLeft) || 0) - (parseFloat(style.paddingRight) || 0)
    );
  };

  const applyCroppedFigure = (figure, size) => {
    const slot = figure.parentElement;
    const fitted = fitCroppedImage(size, slotContentWidth(slot));
    const img = figure.querySelector(".sc-col__image");
    if (!fitted || !img) return;
    const left = Number(size.cropLeft) || 0;
    const right = Number(size.cropRight) || 0;
    const top = Number(size.cropTop) || 0;
    const bottom = Number(size.cropBottom) || 0;
    const visibleW = Math.max(0.2, 1 - left - right);
    const visibleH = Math.max(0.2, 1 - top - bottom);
    const fullWidth = fitted.width / visibleW;
    const fullHeight = fitted.height / visibleH;
    figure.style.width = fitted.width + "px";
    figure.style.height = fitted.height + "px";
    img.style.width = fullWidth + "px";
    img.style.height = fullHeight + "px";
    img.style.marginLeft = -fullWidth * left + "px";
    img.style.marginTop = -fullHeight * top + "px";
    figure.dataset.cropReady = "1";
  };

  const cropForFigure = (figure, img) => {
    const lang = figure.getAttribute("data-crop-lang") || "";
    const stem = figure.getAttribute("data-crop-stem") || "";
    const mapped = cropMaps[lang] && cropMaps[lang][stem];
    if (mapped && mapped.w && mapped.h) {
      return sizeFromCrop(Number(mapped.w), Number(mapped.h), {
        left: Number(mapped.left) || 0,
        right: Number(mapped.right) || 0,
        top: Number(mapped.top) || 0,
        bottom: Number(mapped.bottom) || 0,
      });
    }
    const cached = runtimeCrops[lang] && runtimeCrops[lang][stem];
    if (cached) return cached;
    if (!img || !img.complete || !img.naturalWidth) return null;
    const detected = detectPanelCrop(img);
    const size = sizeFromCrop(img.naturalWidth, img.naturalHeight, detected);
    if (!runtimeCrops[lang]) runtimeCrops[lang] = {};
    runtimeCrops[lang][stem] = size;
    return size;
  };

  const prepareFigureImage = (figure) => {
    const img = figure.querySelector(".sc-col__image");
    if (!img) return;
    const lang = figure.getAttribute("data-crop-lang") || "";
    const stem = figure.getAttribute("data-crop-stem") || "";
    const mapped = cropMaps[lang] && cropMaps[lang][stem];
    const nextSrc = mapped && mapped.w ? standardIllustrationUrl(lang, stem) : img.getAttribute("data-fallback-src");
    if (nextSrc && img.getAttribute("src") !== nextSrc) {
      img.addEventListener(
        "error",
        () => {
          const fallback = img.getAttribute("data-fallback-src");
          if (fallback && img.getAttribute("src") !== fallback) {
            img.setAttribute("src", fallback);
            return;
          }
          figure.hidden = true;
        },
        { once: true }
      );
      img.setAttribute("src", nextSrc);
    }
  };

  const syncPanelViewport = () => {
    const scroll = document.getElementById("sc-scroll");
    if (!scroll) return;
    document.documentElement.style.setProperty("--sc-panel-max", scroll.clientHeight + "px");
  };

  const panelColumnCount = () => {
    const grid = document.getElementById("sc-grid");
    if (!grid) return 1;
    const tracks = getComputedStyle(grid).gridTemplateColumns;
    if (!tracks || tracks === "none") return 1;
    return tracks.split(" ").filter(Boolean).length;
  };

  const clearPanelAlignment = (cols) => {
    cols.forEach((col) => {
      const titleRow = col.querySelector(".sc-col__title-row");
      const prose = col.querySelector(".sc-col__prose");
      const moral = col.querySelector(".sc-col__moral-slot");
      const source = col.querySelector(".sc-col__source-slot");
      if (titleRow) titleRow.style.minHeight = "";
      if (prose) prose.style.minHeight = "";
      if (moral) moral.style.minHeight = "";
      if (source) source.style.minHeight = "";
    });
  };

  const alignStoryPanels = () => {
    if (typeof document === "undefined") return;
    const cols = Array.prototype.slice.call(document.querySelectorAll(".sc-col--align"));
    clearPanelAlignment(cols);
    if (cols.length < 2 || panelColumnCount() < 2) return;
    const rows = cols.map((col) => ({
      titleRow: col.querySelector(".sc-col__title-row"),
      prose: col.querySelector(".sc-col__prose"),
      moral: col.querySelector(".sc-col__moral-slot"),
      source: col.querySelector(".sc-col__source-slot"),
    }));
    const maxTitle = Math.max.apply(
      null,
      rows.map((row) => (row.titleRow ? row.titleRow.getBoundingClientRect().height : 0))
    );
    rows.forEach((row) => {
      if (row.titleRow && maxTitle > 0) row.titleRow.style.minHeight = Math.ceil(maxTitle) + "px";
    });
    const maxProse = Math.max.apply(
      null,
      rows.map((row) => (row.prose ? row.prose.getBoundingClientRect().height : 0))
    );
    rows.forEach((row) => {
      if (row.prose && maxProse > 0) row.prose.style.minHeight = Math.ceil(maxProse) + "px";
    });
    const maxMoral = Math.max.apply(
      null,
      rows.map((row) => (row.moral ? row.moral.getBoundingClientRect().height : 0))
    );
    rows.forEach((row) => {
      if (row.moral && maxMoral > 0) row.moral.style.minHeight = Math.ceil(maxMoral) + "px";
    });
    const maxSource = Math.max.apply(
      null,
      rows.map((row) => (row.source ? row.source.getBoundingClientRect().height : 0))
    );
    rows.forEach((row) => {
      if (row.source && maxSource > 0) row.source.style.minHeight = Math.ceil(maxSource) + "px";
    });
  };

  const fitStoryFigures = async () => {
    const generation = ++fitGeneration;
    syncPanelViewport();
    alignStoryPanels();
    const figures = Array.prototype.slice.call(document.querySelectorAll(".sc-col__figure--crop"));
    const langs = [];
    figures.forEach((figure) => {
      const lang = figure.getAttribute("data-crop-lang");
      if (lang && langs.indexOf(lang) < 0) langs.push(lang);
    });
    await Promise.all(langs.map((lang) => loadCropMap(lang)));
    if (generation !== fitGeneration) return;
    figures.forEach((figure) => {
      if (!figure.isConnected) return;
      prepareFigureImage(figure);
      const img = figure.querySelector(".sc-col__image");
      const size = cropForFigure(figure, img);
      if (size) applyCroppedFigure(figure, size);
      if (!img || img.dataset.cropBound === "1") return;
      img.dataset.cropBound = "1";
      const refit = () => {
        if (!figure.isConnected) return;
        const next = cropForFigure(figure, img);
        if (next) applyCroppedFigure(figure, next);
      };
      img.addEventListener("load", refit);
      if (img.complete) refit();
    });
    alignStoryPanels();
  };

  if (typeof document !== "undefined" && document.fonts) {
    if (document.fonts.ready) {
      document.fonts.ready.then(() => alignStoryPanels()).catch(() => {});
    }
    if (typeof document.fonts.addEventListener === "function") {
      document.fonts.addEventListener("loadingdone", () => alignStoryPanels());
    }
  }

  if (typeof fetch === "function") {
    ["az", "de", "en", "ky", "ru"].forEach((lang) => {
      loadCropMap(lang);
    });
  }

  let storyVideoModal = null;
  let storyVideoOpener = null;

  const storyVideoUrl = () =>
    new URL("../../az/wisdom-stories/video/stay-calm-arif.mp4?v=20261223video", window.location.href).href;

  const stopPageAudio = () => {
    document.querySelectorAll("audio, video").forEach((media) => {
      if (storyVideoModal && storyVideoModal.contains(media)) return;
      try {
        media.pause();
      } catch (_) {}
    });
    try {
      if (window.speechSynthesis) window.speechSynthesis.cancel();
    } catch (_) {}
    try {
      if (typeof window.__birinciStopCompareAudio === "function") window.__birinciStopCompareAudio();
    } catch (_) {}
    const host = window.parent && window.parent !== window ? window.parent : null;
    if (!host) return;
    try {
      if (typeof host.__birinciStopBookAudio === "function") host.__birinciStopBookAudio();
    } catch (_) {}
    try {
      if (typeof host.__birinciStopStoryTts === "function") host.__birinciStopStoryTts();
    } catch (_) {}
  };

  const closeStoryVideo = () => {
    const player = storyVideoModal && storyVideoModal.querySelector("video");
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
    const modal = document.createElement("div");
    modal.className = "story-video-modal";
    modal.hidden = true;
    modal.innerHTML =
      '<div class="story-video-modal__backdrop" data-story-video-close></div>' +
      '<div class="story-video-modal__dialog" role="dialog" aria-modal="true" aria-labelledby="story-video-title">' +
      '<div class="story-video-modal__bar">' +
      '<p class="story-video-modal__title" id="story-video-title">Baba və nəvəsi bazarlıqda</p>' +
      '<button type="button" class="story-video-modal__close" data-story-video-close aria-label="Videonu bağla">×</button>' +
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
    stopPageAudio();
    const modal = ensureStoryVideoModal();
    const player = modal.querySelector("video");
    const title = button.closest(".sc-col") && button.closest(".sc-col").querySelector(".sc-col__title");
    const titleNode = modal.querySelector("#story-video-title");
    if (titleNode) titleNode.textContent = (title && title.textContent.trim()) || "Baba və nəvəsi bazarlıqda";
    storyVideoOpener = button;
    modal.hidden = false;
    document.body.classList.add("story-video-open");
    button.setAttribute("aria-pressed", "true");
    if (player) {
      player.src = storyVideoUrl();
      const start = player.play();
      if (start && typeof start.catch === "function") start.catch(() => {});
    }
    const closeBtn = modal.querySelector(".story-video-modal__close");
    if (closeBtn) closeBtn.focus({ preventScroll: true });
  };

  if (typeof document !== "undefined" && typeof document.addEventListener === "function") {
    document.addEventListener(
      "click",
      (event) => {
        const videoButton = event.target.closest("[data-story-video]");
        if (videoButton) {
          event.preventDefault();
          event.stopPropagation();
          openStoryVideo(videoButton);
          return;
        }
        if (event.target.closest("[data-sc-tts]") && storyVideoModal && !storyVideoModal.hidden) {
          closeStoryVideo();
        }
      },
      true
    );

    document.addEventListener("keydown", (event) => {
      if (event.key !== "Escape" || !storyVideoModal || storyVideoModal.hidden) return;
      event.preventDefault();
      event.stopPropagation();
      closeStoryVideo();
    });
  }

  window.__birinciBootCompareWindow({
    scriptName: "story-compare.js",
    languages: ["az", "de", "en", "ky", "ru"],
    showContentViews: true,
    showTextToggle: false,
    pagerLabelKey: "stories_nav",
    pagerLabelFallback: "Stories",
    loadLang: loadCatalog,
    findItem: findStory,
    flattenStems,
    renderColumn,
    afterRender: fitStoryFigures,
    columnSpeakText,
    audioUrl,
    logLoadFailure: (info) => {
      try {
        console.error("story-compare catalog load failed", info);
      } catch (_) {}
    },
  });
})();
