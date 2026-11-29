# Thorough quality check — 2026-11-29

**Repo:** `C:\dev\birinci-web-site`  
**Git:** `main` @ `96a21ac1` (*Defer edge-tts import so hasAudio re-link works in CI.*)  
**Outdir:** `docs/reviews/quality-check-20261129-235402/`  
**Timezone for wall-clock notes:** Asia/Baku (UTC+4)

## Verdict

**Pass with one tooling FAIL and a few low-severity docs/help notes.**  
Core content, audio flags, publish tree, credentials, German integration, and pytest are green. Live production matches the post-deploy audio fix. No blockers for the current site runtime.

## Suite results

| Check | Exit | Result |
|-------|------|--------|
| Credential scan (`scan_for_credentials`) | 0 | PASS |
| AZ audio flags (`verify_story_audio_flags`) | 0 | `hasAudio` ok — **251** flagged, **262** MP3 on disk |
| Story sync (`check_story_sync`) | 0 | az 251 / en·ru·ky·de 246; `errors: []` |
| German Wisdom integration | 0 | PASS (255 DOCX/images; 246 catalog + redirects) |
| Project consistency audit | 0 | **0 error / 0 warn / 23 info** (policy AZ-only stems + EN draft page) |
| Full-surface quality check | 0 | **0 error / 1 warn / 1 info** |
| Help vs site | 0 | **2 info** only |
| Publish-tree audit (`audit_publish_tree`) | 0 | **120** pages, **14864** refs, **0** errors/warnings |
| Pytest (`tools/`) | 0 | **106 passed**, 45 skipped (~15s) |
| `build_deployment.py` (default, no Discoveries) | 0 | ~3438 files; Discoveries dirs in `deployment/`: **0** |
| Structural QA (`full_site_qa.py --structural`) | 1 | **FAIL=1** after fresh deploy rebuild (was FAIL=3 before rebuild) |

## Live production spot-check

- `https://birinci.cloud/assets/build-info.json` → `"id": "20261129-1010"`
- AZ `stories-data.js`: **`hasAudio` true = 251 / 251**
- HTTP 200: `/az/`, `/assets/site.js`, `/az/wisdom-stories/audio/being-human.mp3`

Confirms the Listen / hasAudio deploy path is healthy on production.

## Only FAIL (structural allowlist)

**CSS/JS `?v=` stamps not on known allowlist — 4 pages:**

- `en|ru|ky|de/stories/compare.html` → `story-compare.js?v=20261109panels1530`

**What this is:** `20261109panels1530` is `ILLUSTRATION_ASSET_VERSION` in `tools/chrome_restore.py`, but it is **not** listed in `ILLUSTRATION_STAMPS`, and the canonical `STORY_COMPARE_JS_VERSION` is `20261119poemstanzas1`. Compare pages still pin the older illustration stamp.

**Impact:** Cache-bust allowlist / QA noise. Not a content or audio regression. Fix options: retarget those four pages to `STORY_COMPARE_JS_VERSION` (preferred), or add `ILLUSTRATION_ASSET_VERSION` to `KNOWN_ASSET_STAMPS` if the stamp must stay.

**Resolved during this run:** Two earlier FAILs (`deployment/assets/site.css` and `site.js` hash mismatch vs locale trees) cleared after `python tools/build_deployment.py` rebuilt the publish tree.

## Warnings / info (non-blocking)

### Surface — WARN (1)

- **DE Help:** `user-manual.html` does not document DE author-directory pages that exist in the sitemap.

### Consistency — INFO (23)

- EN-only `prominent-figures/index.html` (noindex draft) intentionally missing in az/ru/ky/de.
- Five AZ-only catalog stems (policy): `flowers`, `my-lifes-journey`, `pandemic-and-quarantine`, `reflections`, `time-has-passed`.
- DE stem coverage matches policy (246 vs AZ 251; unexpected missing = 0).
- Shared `site.js` pin consistent: `20261128footercredit`.

### Help vs site — INFO (2)

- Offline / UI help notes only (no errors).

### Story-sync note

- DE `article_copies` = 260 vs `stories` = 246 (script reports no errors; extras are outside the failure criteria).

## Explicitly not treated as failures

- Discoveries absent from `deployment/` and sitemap — **correct** (dev-only by default).
- Playwright matrix skipped under `--structural` — expected; full browser matrix not requested for this pass.
- Manual device checks (iOS Safari / Android / real touch) remain outside automated coverage.
- Older `deep-findings2.json` under `docs/reviews/project-consistency-20261119/` lists spurious “stories-data but missing HTML” errors (wrong path assumption vs `wisdom-stories/`). The **authoritative** consistency audit REPORT for this run has **0 errors**.

## Artifacts

| Path | Role |
|------|------|
| `docs/reviews/quality-check-20261129-235402/` | Tonight’s logs, JSON, this report |
| `docs/reviews/project-consistency-20261119/` | Consistency CSV/JSON/REPORT |
| `docs/reviews/quality-check-20261119-full/` | Surface CSV/JSON/REPORT |
| `tools/_qa_report.txt` | Latest structural QA text report |

## Recommended follow-ups (optional)

1. Fix compare.html `story-compare.js` stamp → `STORY_COMPARE_JS_VERSION` (or allowlist the current stamp) so structural QA is clean.
2. Add a short DE Help section for author directory pages.
3. Hardware Listen spot-check on iPhone (regression guard for the Turkish-TTS fix already shipped at `96a21ac1`).
