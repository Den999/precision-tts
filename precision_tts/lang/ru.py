"""Russian: full case and gender agreement, context from the preposition and the next noun (pymorphy3)."""
import re

from .ru_rules import normalize, split_sentences
from .ru_numbers import values, flat, LEX

code, whisper, say_voice = "ru", "ru", "Milena"
_SCALE_WORD = re.compile(r"\b((?:тысяч|миллион|миллиард|триллион)[а-яё]*) (?=([а-яё]+))")


def careful(spoken):
    """Same words, with a small pause after «тысяч», «миллионов» inside a long number."""
    return _SCALE_WORD.sub(lambda m: m.group(1) + (", " if m.group(2).replace("ё", "е") in LEX else " "), spoken)


def clean_heard(heard):
    return re.sub(r"\bполутор[аы]\b|\bполтор[аы]\b", "1,5", heard, flags=re.I)   # a correct reading of 1,5
