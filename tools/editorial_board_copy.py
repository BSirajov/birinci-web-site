# -*- coding: utf-8 -*-
"""Localized copy for About → Editorial Board pages."""
from __future__ import annotations

EDITORIAL_BOARD_PAGE = "about/editorial-board.html"

# Nav / page chrome (titles, leads). Editor rows stay language-specific below.
EDITORIAL_BOARD_UI: dict[str, dict[str, str]] = {
    "az": {
        "nav_item": "Redaksiya heyəti",
        "page_title": "Redaksiya heyəti",
        "page_description": "Birİnci saytının hər dil nəşri üçün məsul redaktorlar.",
        "lead": "Hər dil nəşrinin məsul redaktoru aşağıda göstərilir.",
        # Panel facts from the list only: five editions; each has an editor; EN is “…”.
        "panel_title": "Qısa baxış",
        "panel_body": (
            "Siyahıda beş dil nəşri var; hər birinin məsul redaktoru göstərilir. "
            "İngilis dili redaktoru hələ adlandırılmayıb (…)."
        ),
        # First-column header matches navbar lang_switcher_label; cells show flag + AZ/DE/…
        "code_column": "Dil",
        "lang_column": "Dil",
        "editor_column": "Məsul redaktor",
    },
    "de": {
        "nav_item": "Redaktionsteam",
        "page_title": "Redaktionsteam",
        "page_description": "Verantwortliche Redakteure für jede Sprachausgabe von Birİnci.",
        "lead": "Für jede Sprachausgabe ist eine verantwortliche Redakteurin bzw. ein verantwortlicher Redakteur benannt.",
        "panel_title": "Kurzüberblick",
        "panel_body": (
            "Die Liste nennt fünf Sprachausgaben; für jede ist eine verantwortliche Redaktion angegeben. "
            "Für Englisch steht noch kein Name (…)."
        ),
        "code_column": "Sprache",
        "lang_column": "Sprache",
        "editor_column": "Verantwortliche Redaktion",
    },
    "en": {
        "nav_item": "Editorial Board",
        "page_title": "Editorial Board",
        "page_description": "Responsible editors for each language edition of Birİnci.",
        "lead": "Each language edition has a responsible editor listed below.",
        "panel_title": "At a glance",
        "panel_body": (
            "The list covers five language editions; each has a responsible editor. "
            "The English edition editor is not yet named (…)."
        ),
        "code_column": "Language",
        "lang_column": "Language",
        "editor_column": "Responsible editor",
    },
    "ky": {
        "nav_item": "Редакциялык кеңеш",
        "page_title": "Редакциялык кеңеш",
        "page_description": "Birİnci сайтынын ар бир тил басылышы үчүн жооптуу редакторлор.",
        "lead": "Ар бир тил басылышынын жооптуу редактору төмөндө көрсөтүлгөн.",
        "panel_title": "Кыскача сереп",
        "panel_body": (
            "Тизмеде беш тил басылышы бар; ар биринин жооптуу редактору көрсөтүлгөн. "
            "Англис тилинин редактору азырынча аталган эмес (…)."
        ),
        "code_column": "Тил",
        "lang_column": "Тил",
        "editor_column": "Жооптуу редактор",
    },
    "ru": {
        "nav_item": "Редакционная коллегия",
        "page_title": "Редакционная коллегия",
        "page_description": "Ответственные редакторы языковых версий сайта Birİnci.",
        "lead": "Для каждой языковой версии указан ответственный редактор.",
        "panel_title": "Кратко",
        "panel_body": (
            "В списке пять языковых версий; у каждой указан ответственный редактор. "
            "Редактор английской версии пока не назван (…)."
        ),
        "code_column": "Язык",
        "lang_column": "Язык",
        "editor_column": "Ответственный редактор",
    },
}

# One row per live edition. Default table order matches the navbar selector:
# sorted(LIVE_LANGS) → az, de, en, ky, ru (see ensure_lang_switcher_dropdown).
EDITORIAL_BOARD_EDITORS: dict[str, list[dict[str, str]]] = {
    "az": [
        {"code": "az", "language": "Azərbaycan dili", "name": "Etibar Siracsoy"},
        {"code": "de", "language": "Alman dili", "name": "Franz Qruber"},
        {"code": "en", "language": "İngilis dili", "name": "…"},
        {"code": "ky", "language": "Qırğız dili", "name": "Mira Turdaliyeva"},
        {"code": "ru", "language": "Rus dili", "name": "Eldar Əhədov"},
    ],
    "de": [
        {"code": "az", "language": "Aserbaidschanisch", "name": "Etibar Siracsoy"},
        {"code": "de", "language": "Deutsch", "name": "Franz Gruber"},
        {"code": "en", "language": "Englisch", "name": "…"},
        {"code": "ky", "language": "Kirgisisch", "name": "Mira Turdaliyeva"},
        {"code": "ru", "language": "Russisch", "name": "Eldar Ahadov"},
    ],
    "en": [
        {"code": "az", "language": "Azerbaijani", "name": "Etibar Siracsoy"},
        {"code": "de", "language": "German", "name": "Franz Gruber"},
        {"code": "en", "language": "English", "name": "…"},
        {"code": "ky", "language": "Kyrgyz", "name": "Mira Turdaliyeva"},
        {"code": "ru", "language": "Russian", "name": "Eldar Ahadov"},
    ],
    "ky": [
        {"code": "az", "language": "Азербайжан тили", "name": "Этибар Сиражсой"},
        {"code": "de", "language": "Немис тили", "name": "Франц Грубер"},
        {"code": "en", "language": "Англис тили", "name": "…"},
        {"code": "ky", "language": "Кыргыз тили", "name": "Мира Турдалиева"},
        {"code": "ru", "language": "Орус тили", "name": "Элдар Ахадов"},
    ],
    "ru": [
        {"code": "az", "language": "Азербайджанский язык", "name": "Этибар Сираджсой"},
        {"code": "de", "language": "Немецкий язык", "name": "Франц Грубер"},
        {"code": "en", "language": "Английский язык", "name": "…"},
        {"code": "ky", "language": "Киргизский язык", "name": "Мира Турдалиева"},
        {"code": "ru", "language": "Русский язык", "name": "Эльдар Ахадов"},
    ],
}


def ui_for(lang: str) -> dict[str, str]:
    return dict(EDITORIAL_BOARD_UI.get(lang) or EDITORIAL_BOARD_UI["en"])


def editors_for(lang: str, *, order: tuple[str, ...] | list[str] | None = None) -> list[dict[str, str]]:
    """Return board rows in navbar selector order (sorted live lang codes)."""
    rows = EDITORIAL_BOARD_EDITORS.get(lang) or EDITORIAL_BOARD_EDITORS["en"]
    by_code = {str(row["code"]): dict(row) for row in rows if row.get("code")}
    codes = tuple(order) if order is not None else tuple(sorted(by_code))
    return [by_code[code] for code in codes if code in by_code]
