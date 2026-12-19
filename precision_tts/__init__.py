"""Precision TTS: numbers are computed by rules, a neural voice only pronounces ready words,
a speech recogniser checks that the listener heard the same values."""
from .normalize import normalize, split_sentences
from .ru_numbers import cardinal, ordinal, decimal, values
from .check import compare

__all__ = ["normalize", "split_sentences", "cardinal", "ordinal", "decimal", "values", "compare"]
__version__ = "0.1.0"
