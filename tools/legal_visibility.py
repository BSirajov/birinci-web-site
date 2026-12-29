# -*- coding: utf-8 -*-
"""Hide legal information in the production publish tree; keep it in development."""
from __future__ import annotations

import json
import re
from pathlib import Path

from legal_meta import ABOUT_LEGAL_GROUP_TITLE, ABOUT_LEGAL_NESTED_FILES, FOOTER_LEGAL_LABEL_FALLBACKS
from publish_policy import locale_shows_legal, show_legal_enabled

ROOT = Path(__file__).resolve().parents[1]
LANGS = ("az", "de", "en", "ky", "ru")
LEGAL_PAGE_FILES = ABOUT_LEGAL_NESTED_FILES
LEGAL_NAV_IDS = ("privacy", "terms", "cookies", "imprint")
DEV_MARKER_TEXT = "hidden in production"
DEV_MARKER_HTML = (
    f'<span class="dev-prod-hidden" data-dev-prod-hidden="legal">{DEV_MARKER_TEXT}</span>'
)
DEV_BANNER_HTML = (
    '<p class="dev-prod-hidden-banner" data-dev-prod-hidden="legal" role="note">'
    f"{DEV_MARKER_TEXT}</p>"
)

FOOTER_PUBLIC_NAV = {
    "az": "Rəy və saytın xəritəsi",
    "de": "Feedback und Seitenübersicht",
    "en": "Feedback and sitemap",
    "ky": "Пикир жана сайт картасы",
    "ru": "Отзывы и карта сайта",
}

SITEMAP_PUBLIC_DESCRIPTION = {
    "az": "Birİnci-nin bütün açıq səhifələri — ibrətamiz hekayələr, kəşflər, haqqımızda, rəy və bələdçi — bir yerdə.",
    "de": "Eine Übersicht aller öffentlichen Birİnci-Seiten — Weisheitsgeschichten, Entdeckungen, Über uns, Feedback und Hilfe.",
    "en": "A map of every live Birİnci page — wisdom stories, discoveries, about, feedback, and help — in one place.",
    "ky": "Birİnciнин бардык ачык барактары — үлгүлүү аңгемелер, ачылыштар, биз жөнүндө, пикир жана жардам — бир жерде.",
    "ru": "Карта всех открытых страниц Birİnci — нравоучительные рассказы, открытия, о нас, отзывы и справка.",
}

FEEDBACK_PUBLIC_NOTICE = {
    "az": (
        "Bu forma adınızı, e-poçtunuzu və mesajınızı sayt komandasına göndərir. "
        "Komanda mesajı oxuyur və saytı yaxşılaşdırmaq üçün istifadə edir. "
        "Mesaj satılmır. Tam məlumat səhifəsi bu canlı saytda yayımlanmayıb. "
        "Bunu başa düşdüyünüzü təsdiqləmək üçün xananı işarələyin."
    ),
    "de": (
        "Dieses Formular sendet deinen Namen, deine E-Mail-Adresse und deine Nachricht "
        "an das Website-Team. Das Team liest die Nachricht und nutzt sie, um die Website "
        "zu verbessern. Die Nachricht wird nicht verkauft. Eine ausführlichere Seite zur "
        "Datennutzung ist auf dieser Live-Website nicht veröffentlicht. Setze das Häkchen, "
        "um zu bestätigen, dass du das verstanden hast."
    ),
    "en": (
        "This form sends your name, email and message to the site team so they can read it "
        "and improve the site. The message is not sold. A fuller data-use page is not "
        "published on this live site. Tick the box to confirm you understand."
    ),
    "ky": (
        "Бул форма атыңызды, электрондук почтаңызды жана кабарыңызды сайт командасына жөнөтөт. "
        "Команда кабарды окуп, сайтты жакшыртуу үчүн колдонот. Кабар сатылбайт. "
        "Маалыматты колдонуу боюнча толук барак бул жандуу сайтта жарыяланган эмес. "
        "Муну түшүнгөнүңүздү ырастоо үчүн кутучаны белгилеңиз."
    ),
    "ru": (
        "Эта форма отправляет ваше имя, адрес почты и сообщение команде сайта. "
        "Команда читает сообщение и использует его, чтобы улучшить сайт. Сообщение не продаётся. "
        "Более полная страница об использовании данных на этом живом сайте не опубликована. "
        "Отметьте пункт, чтобы подтвердить, что вы это понимаете."
    ),
}

FEEDBACK_PUBLIC_REQUIRED = {
    "az": "Davam etmək üçün formadakı bildirişi təsdiqləyin.",
    "de": "Bitte bestätige vor dem Senden den Hinweis im Formular.",
    "en": "Please confirm the notice on the form before sending.",
    "ky": "Жөнөтүүдөн мурун формадагы билдирүүнү ырастаңыз.",
    "ru": "Подтвердите уведомление на форме перед отправкой.",
}

FEEDBACK_PUBLIC_CHECKBOX = {
    "az": "Mesajımın sayt komandası tərəfindən oxunacağını və saytı yaxşılaşdırmaq üçün istifadə olunacağını başa düşürəm",
    "de": "Ich verstehe, dass das Website-Team meine Nachricht liest und sie zur Verbesserung der Website verwendet",
    "en": "I understand that the site team will read my message and use it to improve the site",
    "ky": "Сайт командасы кабарымды окуп, сайтты жакшыртуу үчүн колдонорун түшүнөм",
    "ru": "Я понимаю, что команда сайта прочитает моё сообщение и использует его, чтобы улучшить сайт",
}

MANUAL_PUBLIC_FEEDBACK = {
    "az": "Aşağıdakı bildirişi oxuyun. Mesajınızın sayt komandası tərəfindən oxunacağını başa düşdüyünüzü təsdiqləmək üçün müvafiq xananı işarələyin. Sonra «Rəyi göndər» düyməsinə basın və təsdiq bildirişini gözləyin.",
    "de": "Lies den Hinweis unter dem Formular. Setze dann das Häkchen im Pflichtfeld, um zu bestätigen, dass du verstanden hast, dass das Website-Team deine Nachricht liest. Sende dann das Feedback ab und warte auf das Ergebnis.",
    "en": "Read the notice on the form and tick the required box confirming that you understand the site team will read the message. Then select “Send feedback” and wait for the result.",
    "ky": "Формадагы билдирүүнү окуңуз. Сайт командасы кабарыңызды окурун түшүнгөнүңүздү ырастоо үчүн милдеттүү кутучаны белгилеңиз. Андан соң пикирди жөнөтүү баскычын басып, жыйынтыкты күтүңүз.",
    "ru": "Прочитайте уведомление на форме и отметьте обязательный пункт, подтверждающий, что вы понимаете: команда сайта прочитает сообщение. Затем нажмите кнопку отправки отзыва и дождитесь результата.",
}

MANUAL_PUBLIC_FOOTER_CAPTION = {
    "az": "Səhifənin aşağı hissəsində əlaqə, rəy və sayt xəritəsi keçidləri.",
    "de": "Die Fußzeile verlinkt Kontakt, Feedback und Seitenübersicht.",
    "en": "The footer links to contact, feedback and the sitemap.",
    "ky": "Төмөнкү бөлүктө байланыш, пикир жана сайт картасынын шилтемелери бар.",
    "ru": "В нижней части страницы доступны контакты, отзывы и карта сайта.",
}

TEXT_SUFFIXES = frozenset({".html", ".htm", ".xml", ".txt", ".js", ".json", ".css"})
_I18N_PREFIX = "window.__BIRINCI_I18N__ = "
_SEARCH_PREFIX = "window.__BIRINCI_SEARCH__ = "
_LEGAL_FILE_RE = re.compile(
    r"(?:^|/)(?:" + "|".join(re.escape(name) for name in LEGAL_PAGE_FILES) + r")(?:$|[?#\"'])",
    re.I,
)
_LEGAL_HREF_RE = re.compile(
    r"""href=["'][^"']*(?:"""
    + "|".join(re.escape(Path(name).stem) for name in LEGAL_PAGE_FILES)
    + r""")\.html[^"']*["']""",
    re.I,
)
_FOOTER_NAV_RE = re.compile(
    r'(<nav class="footer-legal"[^>]*aria-label=")([^"]*)(")',
    re.I,
)
_PRIVACY_BLOCK_RE = re.compile(
    r'(<div class="field-group field-group--privacy">)(.*?)(</div>\s*</div>)',
    re.S,
)
_ROBOTS_DISALLOW = tuple(
    f"Disallow: /{lang}/{name}" for lang in LANGS for name in LEGAL_PAGE_FILES
)


def legal_leak_markers() -> tuple[str, ...]:
    markers: list[str] = [Path(name).name for name in LEGAL_PAGE_FILES]
    markers.append(DEV_MARKER_TEXT)
    for lang in LANGS:
        labels = FOOTER_LEGAL_LABEL_FALLBACKS.get(lang) or {}
        for key in (
            "footer_privacy",
            "footer_terms",
            "footer_cookies",
            "footer_imprint",
            "footer_legal_nav",
            "legal_crumb",
            "nav_legal_group",
        ):
            value = str(labels.get(key) or "").strip()
            if value:
                markers.append(value)
        group = ABOUT_LEGAL_GROUP_TITLE.get(lang)
        if group:
            markers.append(group)
    # Unique, longest first so scans report the most specific phrase.
    unique = []
    seen = set()
    for marker in sorted(set(markers), key=lambda item: (-len(item), item)):
        if marker not in seen:
            seen.add(marker)
            unique.append(marker)
    return tuple(unique)


def _marker_span() -> str:
    return DEV_MARKER_HTML


def _already_marked(html: str, needle: str) -> bool:
    idx = html.find(needle)
    if idx < 0:
        return False
    window = html[idx : idx + len(needle) + 180]
    return "dev-prod-hidden" in window


def _insert_after(html: str, needle: str, extra: str) -> str:
    if needle not in html or _already_marked(html, needle):
        return html
    return html.replace(needle, needle + extra, 1)


def ensure_dev_legal_markers(html: str) -> str:
    """Add development-only notes that legal items are hidden in production."""
    if not locale_shows_legal():
        return html
    marker = _marker_span()
    # Rebuild notes from a clean slate so a greedy earlier pass cannot leave
    # “hidden in production” beside unrelated links.
    html = re.sub(
        r'\s*<span class="dev-prod-hidden"[^>]*>.*?</span>',
        "",
        html,
        flags=re.I | re.S,
    )
    # Footer and other plain legal links. Skip the feedback consent label;
    # that label gets one marker of its own.
    for filename in LEGAL_PAGE_FILES:
        html = re.sub(
            rf'(<a href="[^"]*{re.escape(filename)}"[^>]*>(?:(?!</a>).)*</a>)(?!\s*<span class="dev-prod-hidden")',
            lambda m: m.group(0)
            if "dev-prod-hidden" in m.group(1)
            or "nav-dropdown-link" in m.group(1)
            or 'privacyconfirm' in html[max(0, m.start() - 180) : m.start()]
            else f"{m.group(1)} {marker}",
            html,
            flags=re.I | re.S,
        )
    # Nested About → Legal page titles.
    html = re.sub(
        r'(<a class="nav-dropdown-link" href="[^"]*(?:privacy-notice|terms-of-use|cookie-policy|legal-notice)\.html"[^>]*>(?:(?!</a>).)*<span class="nav-dropdown-link-title">)([^<]+)(</span>)',
        lambda m: m.group(0)
        if "dev-prod-hidden" in m.group(0)
        else f"{m.group(1)}{m.group(2)} {marker}{m.group(3)}",
        html,
        flags=re.I,
    )
    # Nested About → Legal group title.
    html = re.sub(
        r'(<div class="nav-dropdown--nested[^"]*"[^>]*data-nav-legal-group[\s\S]*?'
        r'<span class="nav-dropdown-link-title">)([^<]+)(</span>)'
        r'(?:\s*<span class="dev-prod-hidden"[^>]*>.*?</span>)*',
        lambda m: f"{m.group(1)}{m.group(2)}{m.group(3)} {marker}",
        html,
        count=1,
    )
    # Sitemap legal chip and section title.
    html = re.sub(
        r'(<a class="sitemap-jump__chip sitemap-jump__chip--legal"[^>]*>(?:(?!</a>).)*</a>)(?!\s*<span class="dev-prod-hidden")',
        rf"\1 {marker}",
        html,
        flags=re.I | re.S,
    )
    html = re.sub(
        r'(<h2 id="sitemap-legal-title">)(.*?)(</h2>)',
        lambda m: m.group(0)
        if "dev-prod-hidden" in m.group(0)
        else f"{m.group(1)}{m.group(2)} {marker}{m.group(3)}",
        html,
        count=1,
        flags=re.S,
    )
    # Feedback form privacy link. Keep one marker after the label.
    def _mark_privacy_label(match: re.Match[str]) -> str:
        inner = re.sub(
            r'\s*<span class="dev-prod-hidden"[^>]*>.*?</span>',
            "",
            match.group(2),
            flags=re.S,
        )
        return f"{match.group(1)}{inner}{match.group(3)} {marker}"

    html = re.sub(
        r'(<label class="field-label" for="privacyconfirm">)(.*?)(</label>)(?:\s*<span class="dev-prod-hidden"[^>]*>.*?</span>)?',
        _mark_privacy_label,
        html,
        count=1,
        flags=re.I | re.S,
    )
    # User-manual paragraphs that describe legal pages.
    for phrase in (
        "Hüquqi səhifələr:",
        "The legal pages explain",
        "Die rechtlichen Seiten",
        "Правовые страницы посвящены",
        "Укуктук барактар",
    ):
        if phrase in html:
            html = html.replace(f"{marker} {phrase}", phrase)
            html = html.replace(phrase, f"{marker} {phrase}", 1)
    # Do not mark Feedback or Sitemap footer links.
    html = re.sub(
        r'(<a href="[^"]*(?:feedback|sitemap)\.html"[^>]*>(?:(?!</a>).)*</a>)\s*'
        r'<span class="dev-prod-hidden"[^>]*>.*?</span>',
        r"\1",
        html,
        flags=re.I | re.S,
    )
    html = re.sub(
        r'(<span class="dev-prod-hidden"[^>]*>hidden in production</span>)'
        r'(?:\s*<span class="dev-prod-hidden"[^>]*>hidden in production</span>)+',
        r"\1",
        html,
    )
    # Banner on the legal pages themselves.
    page_match = re.search(r'data-lang-page="([^"]+)"', html)
    page_name = page_match.group(1) if page_match else ""
    if page_name in LEGAL_PAGE_FILES and "dev-prod-hidden-banner" not in html:
        html = re.sub(
            r'(<main\b[^>]*>)',
            rf"\1\n  {DEV_BANNER_HTML}",
            html,
            count=1,
            flags=re.I,
        )
    return html


def apply_dev_legal_markers(root: Path | None = None) -> int:
    base = root or ROOT
    changed = 0
    paths = [base / "index.html"]
    for lang in LANGS:
        lang_root = base / lang
        if lang_root.is_dir():
            paths.extend(sorted(lang_root.rglob("*.html")))
    for path in paths:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        updated = ensure_dev_legal_markers(text)
        if updated != text:
            path.write_text(updated, encoding="utf-8", newline="\n")
            changed += 1
    return changed


def _remove_balanced_div(html: str, attr: str) -> str:
    needle = html.find(attr)
    if needle < 0:
        return html
    start = html.rfind("<div", 0, needle)
    if start < 0:
        return html
    i = start
    depth = 0
    while i < len(html):
        next_open = html.find("<div", i)
        next_close = html.find("</div>", i)
        if next_close < 0:
            break
        if next_open != -1 and next_open < next_close:
            depth += 1
            i = next_open + 4
            continue
        depth -= 1
        i = next_close + 6
        if depth == 0:
            return html[:start] + html[i:]
    return html


def _strip_legal_anchors(html: str) -> str:
    html = re.sub(
        r"\s*<li>\s*<a\b[^>]*href=\"[^\"]*(?:privacy-notice|terms-of-use|cookie-policy|legal-notice)\.html\"[^>]*>(?:(?!</a>).)*</a>"
        r"(?:\s*<span class=\"dev-prod-hidden\"[^>]*>.*?</span>)?\s*</li>",
        "",
        html,
        flags=re.I | re.S,
    )
    html = re.sub(
        r"\s*<a\b[^>]*href=\"[^\"]*(?:privacy-notice|terms-of-use|cookie-policy|legal-notice)\.html\"[^>]*>(?:(?!</a>).)*</a>"
        r"(?:\s*<span class=\"dev-prod-hidden\"[^>]*>.*?</span>)?",
        "",
        html,
        flags=re.I | re.S,
    )
    return html


def hide_legal_html(html: str, *, lang: str = "", rel_path: str = "") -> str:
    html = _remove_balanced_div(html, "data-nav-legal-group")
    html = re.sub(
        r'\s*<a class="sitemap-jump__chip sitemap-jump__chip--legal"[^>]*>.*?</a>'
        r'(?:\s*<span class="dev-prod-hidden"[^>]*>.*?</span>)?',
        "",
        html,
        flags=re.I | re.S,
    )
    html = re.sub(
        r'[ \t]*<section class="sitemap-section sitemap-section--legal"[^>]*>.*?</section>\n?',
        "",
        html,
        flags=re.I | re.S,
    )
    html = _strip_legal_anchors(html)
    html = re.sub(
        r'\s*<span class="dev-prod-hidden"[^>]*>.*?</span>',
        "",
        html,
        flags=re.I | re.S,
    )
    html = re.sub(
        r'\s*<p class="dev-prod-hidden-banner"[^>]*>.*?</p>',
        "",
        html,
        flags=re.I | re.S,
    )
    public_nav = FOOTER_PUBLIC_NAV.get(lang) or FOOTER_PUBLIC_NAV["en"]
    html = _FOOTER_NAV_RE.sub(rf"\1{public_nav}\3", html)
    if 'id="root-entry-i18n"' in html:
        html = hide_legal_root_i18n(html, lang=lang)
    if rel_path.endswith("feedback.html") or 'data-lang-page="feedback.html"' in html:
        html = hide_legal_feedback_form(html, lang=lang or _lang_from_rel(rel_path))
    if rel_path.endswith("user-manual.html") or 'data-lang-page="user-manual.html"' in html:
        html = hide_legal_manual(html, lang=lang or _lang_from_rel(rel_path))
    if 'page-sitemap' in html or rel_path.endswith("sitemap.html"):
        html = hide_legal_sitemap_copy(html, lang=lang or _lang_from_rel(rel_path))
    return html


def _lang_from_rel(rel_path: str) -> str:
    parts = Path(str(rel_path).replace("\\", "/")).parts
    if parts and parts[0] in LANGS:
        return parts[0]
    return "az"


def hide_legal_feedback_form(html: str, *, lang: str) -> str:
    notice = FEEDBACK_PUBLIC_NOTICE.get(lang) or FEEDBACK_PUBLIC_NOTICE["en"]
    checkbox = FEEDBACK_PUBLIC_CHECKBOX.get(lang) or FEEDBACK_PUBLIC_CHECKBOX["en"]
    replacement = (
        '<div class="field-group field-group--privacy">\n'
        f'<p class="feedback-data-notice">{notice}</p>\n'
        '<div class="opt-item opt-item-privacy-confirm">\n'
        '<input type="checkbox" id="privacyconfirm" name="privacyconfirm" value="yes" required />\n'
        f'<label class="field-label" for="privacyconfirm">{checkbox}</label>\n'
        "</div>\n"
        "</div>"
    )
    if 'id="privacyconfirm"' not in html:
        return html
    updated, n = _PRIVACY_BLOCK_RE.subn(replacement, html, count=1)
    if n:
        return updated
    html = re.sub(
        r'(<label class="field-label" for="privacyconfirm">).*?(</label>)',
        rf"\1{checkbox}\2",
        html,
        count=1,
        flags=re.S,
    )
    if "feedback-data-notice" not in html:
        html = html.replace(
            '<div class="field-group field-group--privacy">',
            f'<div class="field-group field-group--privacy">\n<p class="feedback-data-notice">{notice}</p>',
            1,
        )
    return html


def hide_legal_manual(html: str, *, lang: str) -> str:
    replacements = {
        "az": [
            (
                "Məxfilik bildirişini oxuyun. Mesajınızdan necə istifadə olunacağını başa düşdüyünüzü təsdiqləmək üçün müvafiq xananı işarələyin.",
                "Aşağıdakı bildirişi oxuyun. Mesajınızın sayt komandası tərəfindən oxunacağını başa düşdüyünüzü təsdiqləmək üçün müvafiq xananı işarələyin.",
            ),
            (
                "məxfilik bildirişinin oxunduğunun təsdiqi",
                "mesajın oxunacağının təsdiqi",
            ),
            (
                "Əlavə fayl, məxfilik təsdiqi və göndərmə düyməsi.",
                "Əlavə fayl, təsdiq xanası və göndərmə düyməsi.",
            ),
        ],
        "en": [
            (
                "Read the Privacy notice and tick the required box confirming that you understand how the message will be used.",
                "Read the notice on the form and tick the required box confirming that you understand the site team will read the message.",
            ),
            ("privacy confirmation", "the confirmation box"),
            (
                "Attachment selection, privacy confirmation and the submit button.",
                "Attachment selection, the confirmation box and the submit button.",
            ),
        ],
        "de": [
            (
                "Lies den Datenschutzhinweis. Setze dann das Häkchen im Pflichtfeld, um zu bestätigen, dass du die beschriebene Verwendung deiner Nachricht verstanden hast.",
                "Lies den Hinweis unter dem Formular. Setze dann das Häkchen im Pflichtfeld, um zu bestätigen, dass du verstanden hast, dass das Website-Team deine Nachricht liest.",
            ),
            ("Datenschutzbestätigung", "Bestätigung"),
            (
                "Dateiauswahl, Datenschutzbestätigung und Schaltfläche zum Absenden.",
                "Dateiauswahl, Bestätigung und Schaltfläche zum Absenden.",
            ),
        ],
        "ru": [
            (
                "Прочитайте уведомление о конфиденциальности и отметьте обязательный пункт, подтверждающий, что вы понимаете, как будет использовано ваше сообщение.",
                "Прочитайте уведомление на форме и отметьте обязательный пункт, подтверждающий, что вы понимаете: команда сайта прочитает сообщение.",
            ),
            (
                "подтверждение конфиденциальности",
                "подтверждение на форме",
            ),
            (
                "Выбор файла, подтверждение конфиденциальности и кнопка отправки.",
                "Выбор файла, подтверждение на форме и кнопка отправки.",
            ),
        ],
        "ky": [
            (
                "Купуялык билдирүүсүн окуңуз. Пикириңиз кандай колдонуларын түшүнгөнүңүздү ырастоо үчүн милдеттүү кутучаны белгилеңиз.",
                "Формадагы билдирүүнү окуңуз. Сайт командасы кабарыңызды окурун түшүнгөнүңүздү ырастоо үчүн милдеттүү кутучаны белгилеңиз.",
            ),
            ("купуялыкты ырастоо", "формадагы ырастоо"),
            (
                "Файл тандоо, купуялыкты ырастоо жана жөнөтүү баскычы.",
                "Файл тандоо, формадагы ырастоо жана жөнөтүү баскычы.",
            ),
        ],
    }
    for old, new in replacements.get(lang, ()):
        html = html.replace(old, new)
    html = re.sub(
        r"<p data-search-text>\s*(?:Hüquqi səhifələr:|The legal pages explain|Die rechtlichen Seiten|Правовые страницы посвящены|Укуктук барактар).*?</p>",
        "",
        html,
        flags=re.S,
    )
    about_rewrites = {
        "az": (
            "«Haqqımızda» menyusundan saytın məramı və hüquqi məlumatlarla tanış ola bilərsiniz.",
            "«Haqqımızda» menyusundan saytın məramı ilə tanış ola bilərsiniz.",
        ),
        "en": (
            "The About us menu leads to the mission and legal information pages.",
            "The About us menu leads to the mission pages.",
        ),
        "de": (
            "Über das Menü „Über uns“ erreichst du die Mission und die rechtlichen Informationen.",
            "Über das Menü „Über uns“ erreichst du die Missionsseite.",
        ),
        "ru": (
            "Через меню «О нас» можно открыть страницы о миссии сайта и правовую информацию.",
            "Через меню «О нас» можно открыть страницы о миссии сайта.",
        ),
        "ky": (
            "«Биз жөнүндө» менюсунан миссия жана укуктук маалымат барактарын ача аласыз.",
            "«Биз жөнүндө» менюсунан миссия барагын ача аласыз.",
        ),
    }
    pair = about_rewrites.get(lang)
    if pair:
        html = html.replace(pair[0], pair[1])
    caption = MANUAL_PUBLIC_FOOTER_CAPTION.get(lang)
    if caption:
        html = re.sub(
            r'(<img[^>]*footer\.webp[^>]*alt=")[^"]*(")',
            rf"\1{caption}\2",
            html,
            count=1,
        )
        def _rewrite_footer_caption(match: re.Match[str]) -> str:
            prefix = ""
            for marker in (
                "Şəkil 14. ",
                "Abb. 14. ",
                "Fig. 14. ",
                "Figure 14. ",
                "Рис. 14. ",
                "Рисунок 14. ",
                "Сүрөт 14. ",
            ):
                if match.group(2).startswith(marker):
                    prefix = marker
                    break
            return f"{match.group(1)}{prefix}{caption}{match.group(3)}"

        html = re.sub(
            r'(footer\.webp[\s\S]*?<figcaption data-search-text>)([^<]*)(</figcaption>)',
            _rewrite_footer_caption,
            html,
            count=1,
        )
    footer_body = {
        "az": (
            "Səhifənin aşağı hissəsində əlaqə, rəy, hüquqi məlumat və sayt xəritəsi keçidləri yerləşir.",
            "Səhifənin aşağı hissəsində əlaqə, rəy və sayt xəritəsi keçidləri yerləşir.",
        ),
        "de": (
            "Die Fußzeile enthält Kontakt, Feedback, rechtliche Hinweise und die Seitenübersicht",
            "Die Fußzeile enthält Kontakt, Feedback und die Seitenübersicht",
        ),
        "en": (
            "The footer contains contact, feedback, legal and sitemap links",
            "The footer contains contact, feedback and sitemap links",
        ),
        "ky": (
            "Төмөнкү бөлүктө байланыш, пикир, укуктук маалымат жана сайт картасынын шилтемелери бар",
            "Төмөнкү бөлүктө байланыш, пикир жана сайт картасынын шилтемелери бар",
        ),
        "ru": (
            "В нижней части страницы находятся контакты, отзывы, правовые ссылки и карта сайта",
            "В нижней части страницы находятся контакты, отзывы и карта сайта",
        ),
    }
    pair = footer_body.get(lang)
    if pair:
        html = html.replace(pair[0], pair[1])
    return html


def hide_legal_sitemap_copy(html: str, *, lang: str) -> str:
    desc = SITEMAP_PUBLIC_DESCRIPTION.get(lang)
    if not desc:
        return html
    html = re.sub(
        r'(<meta\s+name="description"\s+content=")[^"]*(")',
        rf"\1{desc}\2",
        html,
        count=1,
        flags=re.I,
    )
    html = re.sub(
        r'(<meta\s+property="og:description"\s+content=")[^"]*(")',
        rf"\1{desc}\2",
        html,
        count=1,
        flags=re.I,
    )
    html = re.sub(
        r'(<meta\s+name="twitter:description"\s+content=")[^"]*(")',
        rf"\1{desc}\2",
        html,
        count=1,
        flags=re.I,
    )
    return html


def hide_legal_root_i18n(html: str, *, lang: str = "") -> str:
    match = re.search(
        r'(<script type="application/json" id="root-entry-i18n">)(.*?)(</script>)',
        html,
        flags=re.S,
    )
    if not match:
        return html
    try:
        data = json.loads(match.group(2))
    except json.JSONDecodeError:
        return html
    for code, entry in data.items():
        if not isinstance(entry, dict):
            continue
        entry["footer_legal_label"] = FOOTER_PUBLIC_NAV.get(code) or FOOTER_PUBLIC_NAV["en"]
        menu = entry.get("about_menu")
        if isinstance(menu, list):
            entry["about_menu"] = [
                item
                for item in menu
                if not (isinstance(item, dict) and item.get("id") in LEGAL_NAV_IDS)
            ]
        entry.pop("about_legal", None)
        sitemap = entry.get("sitemap")
        ui = entry.get("ui")
        desc = SITEMAP_PUBLIC_DESCRIPTION.get(code)
        if desc and isinstance(ui, dict) and isinstance(ui.get("sitemap"), dict):
            ui["sitemap"]["page_description"] = desc
            ui["sitemap"].pop("legal_section", None)
            ui["sitemap"].pop("legal_lead", None)
        if isinstance(sitemap, dict) and desc:
            pass
        for key in (
            "footer_privacy",
            "footer_terms",
            "footer_cookies",
            "footer_imprint",
            "legal_crumb",
            "nav_legal_group",
        ):
            if isinstance(ui, dict):
                ui.pop(key, None)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return html[: match.start(2)] + payload + html[match.end(2) :]


def hide_legal_i18n(js: str, *, lang: str = "") -> str:
    if not js.startswith(_I18N_PREFIX):
        return js
    raw = js[len(_I18N_PREFIX) :].strip()
    if raw.endswith(";"):
        raw = raw[:-1]
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return js
    ui = data.get("ui")
    code = str(data.get("lang") or lang or "en")
    if isinstance(ui, dict):
        ui["footer_legal_nav"] = FOOTER_PUBLIC_NAV.get(code) or FOOTER_PUBLIC_NAV["en"]
        for key in (
            "footer_privacy",
            "footer_terms",
            "footer_cookies",
            "footer_imprint",
            "legal_crumb",
            "nav_legal_group",
        ):
            ui.pop(key, None)
        sitemap = ui.get("sitemap")
        if isinstance(sitemap, dict):
            desc = SITEMAP_PUBLIC_DESCRIPTION.get(code)
            if desc:
                sitemap["page_description"] = desc
            sitemap.pop("legal_section", None)
            sitemap.pop("legal_lead", None)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return f"{_I18N_PREFIX}{payload};\n"


def hide_legal_search_index(js: str) -> str:
    if not js.startswith(_SEARCH_PREFIX):
        return js
    raw = js[len(_SEARCH_PREFIX) :].strip()
    if raw.endswith(";"):
        raw = raw[:-1]
    try:
        entries = json.loads(raw)
    except json.JSONDecodeError:
        return js
    if not isinstance(entries, list):
        return js
    filtered = []
    changed = False
    for item in entries:
        blob = json.dumps(item, ensure_ascii=False)
        if any(Path(name).stem in blob for name in LEGAL_PAGE_FILES):
            changed = True
            continue
        filtered.append(item)
    if not changed:
        return js
    payload = json.dumps(filtered, ensure_ascii=False, separators=(",", ":"))
    return f"{_SEARCH_PREFIX}{payload};\n"


def hide_legal_js(js: str) -> str:
    """Neutralize legal page filenames in a published JS copy.

    Source files used for local development keep the real filenames. Production
    hide must rewrite every published script the leak check can flag, including
    the root language switcher in assets/root-home.js.
    """
    for name in LEGAL_PAGE_FILES:
        js = js.replace(f'"{name}"', '"#"')
        js = js.replace(f"'{name}'", "'#'")
        # The leak check searches for the filename anywhere in the published
        # copy, not only as a quoted literal.
        js = js.replace(name, "#")
    return js


def hide_legal_site_js(js: str) -> str:
    return hide_legal_js(js)


def hide_legal_feedback_js(js: str) -> str:
    replacements = {
        "Davam etmək üçün məxfilik bildirişini təsdiq edin.": FEEDBACK_PUBLIC_REQUIRED["az"],
        "Bitte bestätige vor dem Senden, dass du den Datenschutzhinweis gelesen hast.": FEEDBACK_PUBLIC_REQUIRED["de"],
        "Please confirm the privacy notice before sending.": FEEDBACK_PUBLIC_REQUIRED["en"],
        "Подтвердите, что ознакомились с уведомлением о конфиденциальности.": FEEDBACK_PUBLIC_REQUIRED["ru"],
        "Купуялык билдирүүсүн окуганыңызды ырастаңыз.": FEEDBACK_PUBLIC_REQUIRED["ky"],
    }
    for old, new in replacements.items():
        js = js.replace(old, new)
    return js


def hide_legal_sitemap_xml(xml: str) -> str:
    def _drop(match: re.Match[str]) -> str:
        block = match.group(0)
        if any(name in block for name in LEGAL_PAGE_FILES):
            return ""
        return block

    return re.sub(r"\s*<url>.*?</url>", _drop, xml, flags=re.S)


def hide_legal_robots(text: str) -> str:
    lines = [line.rstrip() for line in text.splitlines()]
    existing = set(lines)
    insert_at = 0
    for i, line in enumerate(lines):
        if line.lower().startswith("user-agent:"):
            insert_at = i + 1
            break
    extra = [rule for rule in _ROBOTS_DISALLOW if rule not in existing]
    if extra:
        lines[insert_at:insert_at] = extra
    if not lines or lines[-1] != "":
        return "\n".join(lines) + "\n"
    return "\n".join(lines) + "\n"


def hide_legal(tree: Path) -> int:
    """Remove legal pages and every public reference from a publish tree."""
    edited = 0
    for lang in LANGS:
        for name in LEGAL_PAGE_FILES:
            path = tree / lang / name
            if path.is_file():
                path.unlink()
                edited += 1
    for path in sorted(tree.rglob("*.html")):
        rel = path.relative_to(tree).as_posix()
        lang = _lang_from_rel(rel)
        text = path.read_text(encoding="utf-8")
        updated = hide_legal_html(text, lang=lang, rel_path=rel)
        if updated != text:
            path.write_text(updated, encoding="utf-8", newline="\n")
            edited += 1
    for path in sorted(tree.rglob("i18n.js")):
        text = path.read_text(encoding="utf-8")
        updated = hide_legal_i18n(text)
        if updated != text:
            path.write_text(updated, encoding="utf-8", newline="\n")
            edited += 1
    for path in sorted(tree.rglob("search-index.js")):
        text = path.read_text(encoding="utf-8")
        updated = hide_legal_search_index(text)
        if updated != text:
            path.write_text(updated, encoding="utf-8", newline="\n")
            edited += 1
    # Published JS (site.js, root-home.js, and any later copy of the root
    # language switcher) must not keep hidden legal filenames. Source trees
    # stay unchanged; only the publish tree is rewritten.
    for path in sorted(tree.rglob("*.js")):
        text = path.read_text(encoding="utf-8")
        updated = hide_legal_js(text)
        if updated != text:
            path.write_text(updated, encoding="utf-8", newline="\n")
            edited += 1
    feedback_js = tree / "assets" / "feedback-form.js"
    if feedback_js.is_file():
        text = feedback_js.read_text(encoding="utf-8")
        updated = hide_legal_feedback_js(text)
        if updated != text:
            feedback_js.write_text(updated, encoding="utf-8", newline="\n")
            edited += 1
    sitemap = tree / "sitemap.xml"
    if sitemap.is_file():
        text = sitemap.read_text(encoding="utf-8")
        updated = hide_legal_sitemap_xml(text)
        if updated != text:
            sitemap.write_text(updated, encoding="utf-8")
            edited += 1
    robots = tree / "robots.txt"
    if robots.is_file():
        text = robots.read_text(encoding="utf-8")
        updated = hide_legal_robots(text)
        if updated != text:
            robots.write_text(updated, encoding="utf-8")
            edited += 1
    for path in sorted(tree.rglob("*.css")):
        text = path.read_text(encoding="utf-8")
        updated = hide_legal_css(text)
        if updated != text:
            path.write_text(updated, encoding="utf-8", newline="\n")
            edited += 1
    return edited


def hide_legal_css(css: str) -> str:
    # Shared assets/site.css stays byte-stable for Site QA. Legal UI is omitted
    # from production HTML; unused .dev-prod-hidden rules are layout, not pages.
    replacements = {
        "/* Shared intro-style hero for Feedback + Legal Information pages. */":
            "/* Shared intro-style hero for the feedback page. */",
        "/* Scoped DAAB-like legal article chrome. Does not restyle site header/nav/footer. */":
            "/* Scoped article chrome for the feedback page. */",
        "/* Legal column lives outside the stories home gutter so crumbs line up with it. */":
            "/* Article column lives outside the stories home gutter so crumbs line up with it. */",
    }
    for old, new in replacements.items():
        css = css.replace(old, new)
    return css


def find_legal_leaks(tree: Path) -> list[tuple[str, str]]:
    leaks: list[tuple[str, str]] = []
    markers = legal_leak_markers()
    for path in sorted(tree.rglob("*")):
        rel = path.relative_to(tree).as_posix()
        if path.is_dir():
            continue
        if path.name in LEGAL_PAGE_FILES:
            leaks.append((rel, path.name))
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        # robots.txt and .htaccess name the hidden addresses on purpose.
        if path.name in {"robots.txt", ".htaccess"}:
            continue
        # CSS class names such as page-legal / legal-page.css are layout, not pages.
        if path.suffix.lower() == ".css":
            text = path.read_text(encoding="utf-8", errors="ignore")
            for name in LEGAL_PAGE_FILES:
                if name in text:
                    leaks.append((rel, name))
                    break
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        lowered = text.lower()
        for marker in markers:
            haystack = lowered if marker.isascii() else text
            needle = marker.lower() if marker.isascii() else marker
            if needle in haystack:
                leaks.append((rel, marker))
                break
    return leaks


def legal_htaccess_rules() -> str:
    names = "|".join(Path(name).stem for name in LEGAL_PAGE_FILES)
    langs = "|".join(LANGS)
    return (
        "\n# Hidden legal addresses must 404 even if a leftover file appears.\n"
        "<IfModule mod_rewrite.c>\n"
        "  RewriteEngine On\n"
        f"  RewriteRule ^(?:{langs})/(?:{names})\\.html$ - [R=404,L]\n"
        "</IfModule>\n"
        "<IfModule mod_headers.c>\n"
        f'  <FilesMatch "^(?:{names})\\.html$">\n'
        '    Header set X-Robots-Tag "noindex, nofollow"\n'
        "  </FilesMatch>\n"
        "</IfModule>\n"
    )


def publish_shows_legal(*, flag: bool | None = None) -> bool:
    return show_legal_enabled(flag=flag)
