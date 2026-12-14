"""Language selection for the application; database identifiers never change."""

import locale
import os

from .english_data import EN_DATA
from .english_ui import EN_UI

_language = "ru"
_LOOKUP = {**EN_DATA, **EN_UI}


def configure(language):
    global _language
    if language not in {"ru", "en"}:
        raise ValueError("Unsupported language")
    _language = language


def native_language(language):
    """Ask in-process gettext catalogs to match the selected UI language."""
    configure(language)
    os.environ["LANGUAGE"] = language
    try:
        # Force GNU gettext to invalidate its translation cache. Do not change
        # LC_NUMERIC, which controls native number parsing in some environments.
        locale.setlocale(locale.LC_MESSAGES, "C")
        locale.setlocale(locale.LC_MESSAGES, "")
        if locale.setlocale(locale.LC_MESSAGES) in ("C", "POSIX"):
            locale.setlocale(locale.LC_MESSAGES, "C.UTF-8")
    except locale.Error:
        pass


def en():
    return _language == "en"


def tr(message, *args):
    text = _LOOKUP.get(message, message) if en() else message
    return text.format(*args) if args else text


def local(ru, english):
    return english if en() else ru
