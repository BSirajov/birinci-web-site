"""Rebuild reviewed story content using tracked page layouts and DOCX sources.

The manifest owns category membership, image paths and stable routes; Word owns
story text. Existing tracked HTML pages are layout templates. No recovered
bytecode, undocumented category module or media rewriting is required.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import html as escape
import json
from pathlib import Path
import re
from urllib.parse import unquote

from docx import Document
from lxml import html
from PIL import Image
from normalize_runtime_html import normalize as normalize_html

from chrome_restore import pin_asset_versions
from story_note_markup import MORAL, strip_moral_label
from story_source_policy import APHORISM_STEMS, is_generic_story_notice, is_german_editorial_review, is_story_collection
from unpublished_stories import UNPUBLISHED_STEMS
from story_routes import routes_script

ROOT = Path(__file__).resolve().parents[1]
LEGACY_NOTICES = {
    "Hekayələr internetdən toplanıb və süni intellekt vasitəsilə işlənib. Bütün illüstrasiyalar süni intellektlə yaradılıb.",
    "Stories collected from the internet and processed by AI. All illustrations are AI-generated.",
    "Истории собраны из интернета и обработаны с помощью ИИ. Все иллюстрации созданы ИИ.",
    "Истории собраны в интернете и обработаны с помощью ИИ. Все иллюстрации созданы ИИ.",
    "Аңгемелер интернеттен чогултулуп, жасалма интеллекттин жардамы менен иштелип чыккан. Бардык сүрөттөр жасалма интеллект аркылуу түзүлгөн.",
    "Geschichten aus dem Internet gesammelt und mithilfe von KI bearbeitet. Alle Illustrationen sind KI-generiert.",
}
POEMS = set(json.loads((ROOT / 'tools/poem-translations.json').read_text(encoding='utf-8')))


def normalize(text):
    return " ".join(text.split())


def read_story(path, lang, stem, approved_title, keep_urls=False, preserve_breaks=False, credit_display=None):
    # Poems keep blank Word paragraphs as stanza breaks; prose stories drop them.
    if stem in POEMS:
        paragraphs = [p.text.rstrip() for p in Document(path).paragraphs]
        while paragraphs and not paragraphs[0].strip():
            paragraphs.pop(0)
        while paragraphs and not paragraphs[-1].strip():
            paragraphs.pop()
    else:
        paragraphs = [p.text.strip() for p in Document(path).paragraphs if p.text.strip()]
    if len(paragraphs) < 2:
        raise ValueError(f"Empty story: {path}")
    title = normalize(paragraphs[0])
    # AZ reviewed display capitalization is intentionally distinct from Word.
    az_case = lambda value: value.replace('İ', 'i').replace('I', 'ı').lower()
    if lang == "az" and az_case(title) == az_case(approved_title):
        title = approved_title
    body = []
    for p in paragraphs[1:]:
        if stem in POEMS and not p.strip():
            # Keep interior blank lines between stanzas.
            if body and body[-1] != "":
                body.append("")
            continue
        if (normalize(p) in LEGACY_NOTICES or is_generic_story_notice(p)
                or (not keep_urls and re.fullmatch(r"https?://\S+", p))
                or p.casefold() in {"top of form", "bottom of form"}):
            continue
        if body and re.fullmatch(r"(?:İbrət|Nəticə|Moral|Lesson|Мораль|Урок|Сабак|Lehre):", body[-1], re.I):
            body[-1] += " " + p
        else:
            keep_break = preserve_breaks is True or (isinstance(preserve_breaks, list) and len(body) in preserve_breaks)
            body.append(p if keep_break else normalize(p))
    while body and body[-1] == "":
        body.pop()
    # Drop a blank line immediately before the poem author/source line.
    if stem in POEMS and len(body) >= 2 and body[-2] == "":
        body.pop(-2)
    if not any(MORAL.match(p) for p in body) and stem not in POEMS and stem not in APHORISM_STEMS:
        raise ValueError(f"Missing moral: {path}")
    if credit_display:
        for i, p in enumerate(body):
            if p in credit_display:
                body[i] = credit_display[p]
    return title, body


def paragraph_markup(paragraphs, stem):
    parts, after_moral = [], False
    for i, text in enumerate(paragraphs):
        # Poem stanza break: keep a visible blank line between verses.
        if stem in POEMS and not str(text).strip():
            parts.append('<p class="story__stanza-break" aria-hidden="true"><br /></p>')
            continue
        moral = bool(MORAL.match(text))
        source = after_moral or (stem in POEMS and i == len(paragraphs) - 1)
        cls = ' class="story__moral"' if moral else ' class="story__source"' if source else ''
        if moral:
            text = strip_moral_label(text)
            after_moral = True
        value = escape.escape(text).replace("\n", "<br />")
        parts.append(f"<p{cls}>{value}</p>")
    return "\n".join(parts)


def patch_page(text, stories):
    seen = set()

    def article(match):
        markup = match.group()
        opening = markup.split(">", 1)[0]
        ident = re.search(r'\bid="([^"]+)"', opening)
        if not ident or ident[1] not in stories:
            return markup
        stem = ident[1]
        story = stories[stem]
        node = html.fromstring(markup)
        titles = node.xpath('.//*[contains(concat(" ", normalize-space(@class), " "), " story__title ")]')
        bodies = node.xpath('.//*[contains(concat(" ", normalize-space(@class), " "), " story__text ")]')
        if len(titles) != 1 or len(bodies) != 1:
            raise ValueError(f"Ambiguous story template: {stem}")
        titles[0].text = story['title']
        # Reviewed accessibility labels belong to the story identifier, not an
        # old template heading. Keep explicit visual descriptions in the manifest.
        if story.get('imageAlt'):
            for image in node.xpath('.//img'):
                image.set('alt', story['imageAlt'])
        if story.get('imageOpenLabel'):
            for button in node.xpath('.//button[contains(concat(" ", normalize-space(@class), " "), " story__figure-open ")]'):
                button.set('aria-label', story['imageOpenLabel'])
        if node.get('data-title') is not None:
            node.set('data-title', story['title'])
        body = bodies[0]
        for child in list(body):
            body.remove(child)
        body.text = None
        for fragment in html.fragments_fromstring(paragraph_markup(story['paragraphs'], stem)):
            body.append(fragment)
        if story.get('_imageSize'):
            for image in node.xpath('.//img'):
                src = image.get('src') or image.get('data-src') or ''
                if '/illustrations/' in src.lower():
                    image.set('width', str(story['_imageSize'][0]))
                    image.set('height', str(story['_imageSize'][1]))
                    preview = re.sub(r'wisdom-stories/.*', f'assets/story-previews/{stem}.webp?v=20261110auditfixes', src)
                    image.set('data-preview', preview)
        seen.add(stem)
        return html.tostring(node, encoding='unicode', method='html', with_tail=False)

    text = re.sub(r'<article\b[^>]*>.*?</article>', article, text, flags=re.S | re.I)
    return pin_asset_versions(text), seen


def patch_story_links(text, stories):
    """Refresh story links by stable ID, without replacing words in prose."""
    def link(match):
        markup = match.group()
        opening = markup.split('>', 1)[0]
        href = re.search(r'\bhref="([^"]*)"', opening)
        if not href or '#' not in href[1]:
            return markup
        stem = unquote(href[1].rsplit('#', 1)[1])
        if stem not in stories:
            return markup
        story = stories[stem]
        node = html.fromstring(markup)
        titles = node.xpath('.//*[contains(concat(" ", normalize-space(@class), " "), " card-title ")]')
        if titles:
            for title in titles:
                title.text = story['title']
            blurb = story.get('previewText') or story['paragraphs'][0]
            for desc in node.xpath('.//*[contains(concat(" ", normalize-space(@class), " "), " card-desc ")]'):
                desc.text = blurb
            node.set('data-title', story['title'])
            node.set('data-blurb', blurb)
        elif len(node) == 0 and (node.text or '').strip():
            node.text = story['title']
        else:
            return markup
        return html.tostring(node, encoding='unicode', method='html', with_tail=False)

    return re.sub(r'<a\b[^>]*>.*?</a>', link, text, flags=re.S | re.I)


def plan_build(root, langs):
    manifest = json.loads((root / 'tools/story-build-manifest.json').read_text(encoding='utf-8'))
    writes = {}
    counts = {}
    for lang in langs:
        catalog = deepcopy(manifest[lang])
        registered = {s['source'] for c in catalog['categories'] for s in c['stories']}
        active = {
            p.relative_to(root).as_posix() for p in (root / lang / 'wisdom-stories').rglob('*.docx')
            if not is_story_collection(p) and not is_german_editorial_review(p) and not p.name.startswith('~$')
            and p.stem not in UNPUBLISHED_STEMS
            and not any(v.lower() in {'backup', '_backups', '_reviews', 'archive'} for v in p.parts)
        }
        if active != registered:
            raise ValueError(f"Source manifest mismatch in {lang}: unregistered={sorted(active - registered)}, missing={sorted(registered - active)}")
        locale = json.loads((root / 'tools/locales' / f'{lang}.json').read_text(encoding='utf-8'))
        stories = {}
        search = []
        for category in catalog['categories']:
            for story in category['stories']:
                stem = story['stem']
                if stem in UNPUBLISHED_STEMS or stem in stories:
                    raise ValueError(f"Unpublished or duplicate story: {lang}/{stem}")
                story.pop('fullFrame', None)
                source = (root / story.pop('source')).resolve()
                if not source.is_relative_to(root.resolve()):
                    raise ValueError(f"Source outside project: {source}")
                title, paragraphs = read_story(source, lang, stem, story['title'],
                                               story.pop('keepSourceUrls', False),
                                               story.pop('preserveLineBreaks', False),
                                               story.pop('creditDisplay', None))
                story.update(title=title, paragraphs=paragraphs)
                story.setdefault('imageAlt', locale['ui']['illustration_alt'].format(title=title))
                story.setdefault('imageOpenLabel', locale['ui']['enlarge_image'].format(title=title))
                image = root / lang / unquote(story.get('image') or f"wisdom-stories/illustrations/{story.get('imageStem') or stem}.webp")
                if not image.is_file():
                    raise FileNotFoundError(image)
                with Image.open(image) as opened:
                    story['_imageSize'] = opened.size
                stories[stem] = story
                search.append(dict(title=title, stem=stem, category=category['title'], slug=category['slug'],
                                   href=story.get('href') or f"categories/{category['slug']}.html#{stem}",
                                   hay=' '.join([title, category['title'], *[strip_moral_label(p) for p in paragraphs]]).lower()))
            category['count'] = len(category['stories'])
        counts[lang] = len(stories)
        seen = set()
        for path in (root / lang).rglob('*.html'):
            if any(p in {'wisdom-stories', 'discovery-articles', '_reviews', '_backups', 'Archive'} for p in path.relative_to(root).parts):
                continue
            text = path.read_text(encoding='utf-8')
            text = patch_story_links(text, stories)
            updated, page_stems = patch_page(text, stories)
            seen.update(page_stems)
            writes[path] = normalize_html(updated)
        if seen != set(stories):
            raise ValueError(f"Missing story page templates: {lang}: {sorted(set(stories) - seen)}")
        for story in stories.values():
            story['imageWidth'], story['imageHeight'] = story.pop('_imageSize')
            # Keep the moral marker as internal structure for both JS renderers.
            # Each renderer strips it from visible text, just like paragraph_markup.
        writes[root / lang / 'assets/stories-data.js'] = 'window.__BIRINCI_STORIES__ = ' + json.dumps(catalog, ensure_ascii=False, separators=(',', ':')) + ';\n'
        writes[root / lang / 'assets/search-index.js'] = 'window.__BIRINCI_SEARCH__ = ' + json.dumps(search, ensure_ascii=False, separators=(',', ':')) + ';\n'
    for path in root.glob('*.html'):
        writes[path] = normalize_html(pin_asset_versions(path.read_text(encoding='utf-8')))
    writes[root / "assets/story-routes.js"] = routes_script(manifest)
    return writes, counts


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lang', choices=['all', 'az', 'de', 'en', 'ky', 'ru'], default='all')
    parser.add_argument('--check', action='store_true', help='Validate sources and templates without writing files')
    args = parser.parse_args(argv)
    langs = ['az', 'de', 'en', 'ky', 'ru'] if args.lang == 'all' else [args.lang]
    writes, counts = plan_build(ROOT, langs)
    if not args.check:
        from dev_story_edit_server import _atomic_write_text
        for path, text in writes.items():
            if not path.exists() or path.read_text(encoding='utf-8') != text:
                _atomic_write_text(path, text)
        from chrome_restore import write_lang_i18n_from_locale
        for lang in langs:
            write_lang_i18n_from_locale(lang)
        # build_reviewed_site regenerates stories-data.js from the manifest and
        # drops hasAudio. Re-link from on-disk MP3s so Listen uses recordings
        # instead of browser TTS (iOS falls back to Turkish for az-AZ).
        from generate_story_audio import link_story_audio

        for lang in langs:
            if lang not in ("az", "de", "en", "ru"):
                continue
            marked, pages = link_story_audio(lang)
            print(f"{lang}: linked hasAudio={marked} category_pages={pages}")
    print(('Validated' if args.check else 'Built') + ' reviewed site: ' + json.dumps(counts))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
