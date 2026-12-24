# Birİnci

Multilingual static site: **AZ / DE / EN / RU / KY** (Azerbaijani, German, English, Russian, Kyrgyz).

Live URLs stay `{lang}/…` — do not rename those folders.

## What to edit

| Edit this | Leave this alone |
|-----------|------------------|
| `{lang}/wisdom-stories/*.docx` | `{az,de,en,ru,ky}/**/*.html` (generated) |
| `{lang}/discovery-articles/*.docx` | `deployment/` (local publish copy) |
| `tools/locales/{lang}.json` | `{lang}/assets/stories-data.js` (generated catalog) |
| `tools/inventions/{lang}-body.html` | `{lang}/assets/site.js` (removed; use shared JS) |
| `tools/chrome_restore.py` | |
| `tools/story-build-manifest.json` (routes and display conventions) | |
| `assets/site.css` | |
| `languages.json` | |

Shared runtime JS is `assets/site.js`. Per-locale strings are `{lang}/assets/i18n.js`.

## Build

Requires **Python 3.12+** and `tools/requirements.txt`. The readable builder uses reviewed Word sources, `tools/story-build-manifest.json` for stable categories/routes and display conventions, and the tracked HTML pages as layout templates. It validates every selected source and template before writing any output.

```bash
python tools/build_website.py --lang all --check  # validate without writing
python tools/build_website.py --lang all
python tools/build_deployment.py
```

**CI and publication:** GitHub Actions (`.github/workflows/site-qa.yml`) runs credential, tooling, source-parity, German-preservation, API and structural checks. It rebuilds the reviewed site and packages an allowlisted runtime artifact. A successful current `main` run triggers `deploy-runtime.yml`, which verifies and publishes the offline edition, then the online edition. A push to `main` can therefore publish. Dependencies in `tools/requirements.txt` are version-constrained, not a complete lockfile. For a full local browser matrix (optional): `pip install -r tools/requirements.txt && playwright install chromium`, then `python tools/full_site_qa.py`.

**Production deployment rule:** Upload only files required to run the public
website, using the audited `deployment/` tree rather than the repository root.
Never deploy Word sources or collections, backups, review reports, tests,
development tools, temporary files, `.env` files, or secrets. Publish the audited
CI artifact, never a manually copied repository or stale local deployment folder.
The receiver validates the inventory and performs an atomic switch, retaining
the previous runtime for rollback. Rebuild `deployment/` before local preview;
`python tools/full_site_qa.py --structural` detects stale shared scripts.

**Discoveries is dev-only by default.** `build_deployment.py` leaves the section out of the publish tree: it skips `{lang}/discoveries/` and `{lang}/discovery-articles/`, then removes the nav link, the home card, the sitemap chapter and the `sitemap.xml` entries from the copies. The root `sitemap.xml` also omits Discoveries unless you opt in (same flag), so accidentally uploading the repo root does not advertise unpublished URLs. The locale trees keep everything, so serving `az/`, `en/`, `ru/` or `ky/` locally still gives the full section. To publish it, add `--with-discoveries` (or set `BIRINCI_PUBLISH_DISCOVERIES=1`) and regenerate SEO with that env set.

**Legal information is hidden in production by default.** The one switch is `BIRINCI_SHOW_LEGAL` in `tools/publish_policy.py`. Missing, empty, or unreadable values keep legal pages out of `deployment/`. Locale trees keep the pages for development and mark each legal item “hidden in production”. To publish legal pages, set `BIRINCI_SHOW_LEGAL=1` before `python tools/build_deployment.py`.

**Story audio is enabled.** The shared `AUDIO_CONTROLS_ENABLED` switch in `assets/site.js` controls playback and audio publication. Azerbaijani stories have MP3 recordings in `az/wisdom-stories/audio`, linked by story stem to the Listen buttons and mini player. Other locales currently use browser speech when a suitable voice is available; they do not yet have story MP3 recordings. Availability depends on the device and installed voices. Private source material stays outside deployment.

Verify existing files and links with `python tools/verify_story_audio.py`. Missing recordings are reported as coverage gaps; use `--lang az --require-complete` to require complete Azerbaijani coverage. Verification does not require synthesis voices or credentials. Run `python tools/test_en_story_audio_player.py` for a browser regression using a generated test audio fixture and controlled speech voices; it does not require production English MP3s.

**Local page text edit (dev only):** set `EDIT_MODE=1` (or double-click `start-story-edit.bat`). That starts the edit API on `http://127.0.0.1:8768`, serves the site on `http://127.0.0.1:8765` (or the next free Birİnci port), and opens a page with `?edit=1`. Use the **Edit mode** badge and **Dev page edit** panel (bottom-right) to turn editing on, change text, then **Save** / **Cancel** (or Ctrl+S / Esc). Editable surfaces: wisdom stories, home category cards, category heroes, About mission/vision/values body, Discoveries articles, and Prominent Figures. Saves update true sources (DOCX / `tools/locales` / `story-build-manifest`) plus the matching live HTML/JS; the panel shows a short diff after each save. `build_deployment.py` forces the editor flag off in `deployment/assets/site.js`, so production publish trees never activate it. Never enable this against production hosting.


Serve `deployment/` (or a locale folder) for a local preview. Hard-refresh after an asset-version bump (`tools/chrome_restore.py` → `SITE_ASSET_VERSION`).

Chrome and version policy live in `tools/chrome_restore.py`. The supported website build uses `tools/build_reviewed_site.py`; legacy bytecode is no longer needed.

## Layout

```text
{lang}/wisdom-stories/     Story Word sources and illustrations
{lang}/discovery-articles/ Discovery Word sources
tools/locales/             UI strings
tools/inventions/          Discoveries HTML bodies
tools/chrome_restore.py    Durable chrome / SEO / i18n
tools/optional/            ElevenLabs and other helpers
docs/                      QA checklist, Hostinger deploy, i18n notes
assets/                    Shared CSS, fonts, icons, site.js
az/ de/ en/ ru/ ky/        Locale trees (HTML routes stay {lang}/…)
index.html                 Root home
{lang}/sitemap.html        Human sitemap (also in the top nav)
deployment/                Generated publish tree (not in git)
```

## Optional

### Feedback email

The five language feedback handlers use authenticated SMTP at `smtp.hostinger.com:465` with verified implicit TLS. Login, From and recipient are `info@birinci.cloud`; Reply-To is the validated visitor email. PHP cURL with SMTPS support is required. SMTP rejection or missing configuration returns an error instead of falling back to PHP `mail()`.

On each hosting site, store the mailbox password in `private-feedback/smtp-password.txt` beside `public_html`, outside its web root, readable by the PHP account only. The production and staging sites need separate private files. Never commit or include these files in a runtime archive. The receiver replaces `public_html` and leaves its sibling configuration directory intact. `tools/feedback_smtp_transport.php` is the shared transport template embedded in `tools/mail_feedback.php`; the five `{lang}/mail-feedback.php` copies must match that canonical source. SMTP acceptance does not guarantee inbox delivery, so a labelled live delivery test is required after publication.

```bash
python tools/optional/elevenlabs_stories_to_mp3.py --lang ky --limit 2
python tools/vendor_google_fonts.py
```

### Reviewed rebuild inputs

Keep the tracked HTML layouts and `tools/story-build-manifest.json` in a checkout. The build regenerates story bodies, catalog/search data, locale strings and cache references while preserving the approved page chrome, shared CSS/JS and illustrations. To add or move a story, register its source, category and image in the manifest and supply its page layout; unregistered or missing sources fail validation before writes. Display-only title capitalization, selected line breaks and author-credit spelling are explicit manifest settings. Discoveries content and legal-page layouts retain their separate authoring tools.
