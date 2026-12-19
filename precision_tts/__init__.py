"""Precision TTS: numbers are computed by rules, a neural voice only pronounces ready words,
a speech recogniser checks that the listener heard the same values."""
from .check import compare
from .lang import LANGS, detect, get

__all__ = ["compare", "get", "detect", "LANGS", "normalize"]
__version__ = "0.2.0"


def normalize(text, lang="auto", mode="words"):
    """Numbers -> exact words. Returns (spoken, spans)."""
    return get(detect(text) if lang == "auto" else lang).normalize(text, mode)
