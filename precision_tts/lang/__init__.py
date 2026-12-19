"""One interface per language. A language provides:
  normalize(text, mode="words"|"digits") -> (spoken, spans)   numbers -> exact words
  values(text) -> list of str                                   words -> numbers (the inverse, used by the check)
  flat(values), careful(spoken), clean_heard(heard), split_sentences(text), code, whisper, say_voice
Add a language: a module here with these names, registered in LANGS, plus tests and a bench file.
A language is listed in the README only after its bench was run with a recogniser."""
import re

LANGS = ("ru", "en", "es")
_cache = {}


def get(code):
    if code not in _cache:
        if code == "ru":
            from . import ru as mod
        elif code in ("en", "es"):
            from .n2w import Lang
            mod = Lang(code)
        else:
            raise SystemExit("language %r is not supported yet (have: %s)" % (code, ", ".join(LANGS)))
        _cache[code] = mod
    return _cache[code]


_ES = re.compile(r"[ñ¿¡áéíóú]|\b(el|la|los|las|de|del|que|por|para|con|una|es|en|y)\b", re.I)
_EN = re.compile(r"\b(the|of|and|is|was|to|in|for|on|by|at|with)\b", re.I)


def detect(text):
    """Cheap guess for --lang auto: Cyrillic -> ru, else Spanish or English by common words."""
    if re.search(r"[а-яё]", text, re.I):
        return "ru"
    return "es" if len(_ES.findall(text)) > len(_EN.findall(text)) else "en"
