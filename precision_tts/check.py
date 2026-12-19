"""Did the listener hear the numbers we meant? Compares values, not texts."""
import re

from .lang import get

_THOUSANDS = re.compile(r"(?<![\d,.])\d{1,3}(?:,\d{3}){2,}(?![\d,])")


def compare(expected_spoken, heard, digit_mode=False, lang="ru"):
    L = get(lang)
    if lang != "en":      # a recogniser may write 2,345,678 with English commas: 2+ groups cannot be a decimal
        heard = _THOUSANDS.sub(lambda m: m.group(0).replace(",", ""), heard)
    exp, got = L.values(expected_spoken), L.values(L.normalize(L.clean_heard(heard))[0])
    if exp == got:
        return "exact", exp, got
    fe, fg = L.flat(exp), L.flat(got)
    # the recogniser may glue «семь тринадцатых» into «7,13» or 17:45 into 1745: fine when we expected whole
    # numbers only; an expected decimal must still be heard as that decimal, except in digit-by-digit mode
    if fe == fg or (("." not in fe or digit_mode) and fe.replace(".", "") == fg.replace(".", "")):
        return "same digits", exp, got
    return "MISMATCH", exp, got
