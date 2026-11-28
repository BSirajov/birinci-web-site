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
        "lang_column": "Dil",
        "editor_column": "Məsul redaktor",
    },
    "de": {
        "nav_item": "Redaktionsteam",
        "page_title": "Redaktionsteam",
        "page_description": "Verantwortliche Redakteure für jede Sprachausgabe von Birİnci.",
        "lead": "Für jede Sprachausgabe ist eine verantwortliche Redakteurin bzw. ein verantwortlicher Redakteur benannt.",
        "lang_column": "Sprache",
        "editor_column": "Verantwortliche Redaktion",
    },
    "en": {
        "nav_item": "Editorial Board",
        "page_title": "Editorial Board",
        "page_description": "Responsible editors for each language edition of Birİnci.",
        "lead": "Each language edition has a responsible editor listed below.",
        "lang_column": "Language",
        "editor_column": "Responsible editor",
    },
    "ky": {
        "nav_item": "Редакциялык кеңеш",
        "page_title": "Редакциялык кеңеш",
        "page_description": "Birİnci сайтынын ар бир тил басылышы үчүн жооптуу редакторлор.",
        "lead": "Ар бир тил басылышынын жооптуу редактору төмөндө көрсөтүлгөн.",
        "lang_column": "Тил",
        "editor_column": "Жооптуу редактор",
    },
    "ru": {
        "nav_item": "Редакционная коллегия",
        "page_title": "Редакционная коллегия",
        "page_description": "Ответственные редакторы языковых версий сайта Birİnci.",
        "lead": "Для каждой языковой версии указан ответственный редактор.",
        "lang_column": "Язык",
        "editor_column": "Ответственный редактор",
    },
}

# Alphabetical by localized language name; spellings follow the locale alphabet rules.
EDITORIAL_BOARD_EDITORS: dict[str, list[dict[str, str]]] = {
    "az": [
        {"language": "Alman dili", "name": "Franz Qruber"},
        {"language": "Azərbaycan dili", "name": "Etibar Siracsoy"},
        {"language": "İngilis dili", "name": "…"},
        {"language": "Qırğız dili", "name": "Mira Turdaliyeva"},
        {"language": "Rus dili", "name": "Eldar Əhədov"},
    ],
    "de": [
        {"language": "Aserbaidschanisch", "name": "Etibar Siracsoy"},
        {"language": "Deutsch", "name": "Franz Gruber"},
        {"language": "Englisch", "name": "…"},
        {"language": "Kirgisisch", "name": "Mira Turdaliyeva"},
        {"language": "Russisch", "name": "Eldar Ahadov"},
    ],
    "en": [
        {"language": "Azerbaijani", "name": "Etibar Siracsoy"},
        {"language": "English", "name": "…"},
        {"language": "German", "name": "Franz Gruber"},
        {"language": "Kyrgyz", "name": "Mira Turdaliyeva"},
        {"language": "Russian", "name": "Eldar Ahadov"},
    ],
    "ky": [
        {"language": "Азербайжан тили", "name": "Этибар Сиражсой"},
        {"language": "Англис тили", "name": "…"},
        {"language": "Кыргыз тили", "name": "Мира Турдалиева"},
        {"language": "Немис тили", "name": "Франц Грубер"},
        {"language": "Орус тили", "name": "Элдар Ахадов"},
    ],
    "ru": [
        {"language": "Азербайджанский язык", "name": "Этибар Сираджсой"},
        {"language": "Английский язык", "name": "…"},
        {"language": "Киргизский язык", "name": "Мира Турдалиева"},
        {"language": "Немецкий язык", "name": "Франц Грубер"},
        {"language": "Русский язык", "name": "Эльдар Ахадов"},
    ],
}


def ui_for(lang: str) -> dict[str, str]:
    return dict(EDITORIAL_BOARD_UI.get(lang) or EDITORIAL_BOARD_UI["en"])


def editors_for(lang: str) -> list[dict[str, str]]:
    rows = EDITORIAL_BOARD_EDITORS.get(lang) or EDITORIAL_BOARD_EDITORS["en"]
    return [dict(row) for row in rows]
