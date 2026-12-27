"""Replaces characters the game fonts cannot draw (see docs/LANGUAGES.md#character-set)."""
import unicodedata

from files import FONT_EXTRA

COMMON = {"«": '"', "»": '"', "º": "o", "ª": "a", "°": "o"}


def fix(language: str, text: str) -> str:
    if language == "de":
        return text
    for a, b in COMMON.items():
        text = text.replace(a, b)
    out = []
    for c in text:
        if c.isascii() or c in FONT_EXTRA:
            out.append(c)
        else:
            base = unicodedata.normalize("NFD", c)[0]
            out.append(base if base.isascii() else c)
    return "".join(out)
