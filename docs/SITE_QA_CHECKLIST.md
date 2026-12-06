# Site QA checklist

Manual and automated checks before publishing Birİnci. Automated coverage lives in `tools/full_site_qa.py` (structural + optional Playwright matrix), Site QA CI (`.github/workflows/site-qa.yml`), and the audio/story verifiers under `tools/`.

## Before every publish

1. Rebuild from reviewed sources:
   - `python tools/build_website.py --lang all`
   - `python tools/build_deployment.py` **without** `--with-discoveries` (Discoveries stays dev-only unless explicitly opted in)
2. Confirm you will upload **only** `deployment/` (never the repo root, Word sources, `docs/`, `tools/`, `.env`, or secrets).
3. Run structural QA: `python tools/full_site_qa.py --structural`
4. AZ audio parity: `python tools/verify_story_audio.py --lang az --require-complete`
5. AZ audio flags: `python tools/verify_story_audio_flags.py --lang az`

## Automated structural checks (`full_site_qa.py --structural`)

- Shared `/assets/` CSS/JS references carry non-empty `?v=` stamps on the known allowlist
- `site.css` / `site.js` use one chrome stamp (`SITE_CHROME_ASSET_VERSION`)
- Critical shared assets match between source and `deployment/` (content fingerprint; publish-time `?v=` restamps ignored)
- Sample pages have header / main / footer landmarks and page-jump controls (`go-to-bottom` above `back-to-top`)
- No Ocaq / video launch controls on Discoveries
- CSS `url(...)` image and font paths resolve on disk
- Repo and `deployment/` `sitemap.xml` Discoveries entries match publish policy (hidden by default)
- Per-locale `assets/i18n.js` present with matching `lang`; no per-locale `site.js` stub
- `translation_manifest` audio flags match on-disk MP3s
- Footer chrome (logo home link, contact stubs) for each live language
- Story body typography tokens and Discoveries entry spacing/color basics

## Optional browser matrix

```bash
pip install -r tools/requirements.txt
playwright install chromium
python tools/full_site_qa.py
```

Covers widths `360 / 390 / 768 / 1024 / 1440` for representative home, category, story, Discoveries, and about pages. Report: `tools/_qa_report.txt`.

## Manual / device checks (not fully automated)

- Physical devices: iOS Safari, Android Chrome, Samsung Internet
- Portrait and landscape; real touch on the language switcher and Listen / Stop controls
- Hard-refresh after an asset-version bump so cached CSS/JS/MP3s update
- After feedback SMTP changes: labelled live delivery test (`info@birinci.cloud`) with the private password file beside `public_html`
- Confirm Discoveries is absent from the published tree and public sitemap unless you opted in

## AZ story audio

- Files live at `az/wisdom-stories/audio/{stem}.mp3`
- Player contract: `data-audio` / Listen loads that stem path (`assets/site.js`)
- Casting: Tural / Arif / Amalya / Jamila; English Sarah must not be used for AZ
- Title pause: 1.8s silence after the spoken title

## Policy reminders

- Deploy only runtime files required to run the site
- Keep testing proportional to the change; do not restart broad recurring QA without a new reason or an explicit request
- Pushing to `main` can publish after Site QA succeeds — treat `main` merges as release candidates
