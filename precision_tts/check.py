"""Did the listener hear the numbers we meant? Compares values, not texts."""
import re

from .normalize import normalize
from .ru_numbers import values, flat


_THOUSANDS = re.compile(r"(?<![\d,.])\d{1,3}(?:,\d{3}){2,}(?![\d,])")


def _clean(heard):
    """A recogniser may write 2,345,678 with English thousands commas: two or more groups cannot be a decimal."""
    heard = re.sub(r"\bполутор[аы]\b|\bполтор[аы]\b", "1,5", heard, flags=re.I)   # a correct reading of 1,5
    return _THOUSANDS.sub(lambda m: m.group(0).replace(",", ""), heard)


def compare(expected_spoken, heard, digit_mode=False):
    exp, got = values(expected_spoken), values(normalize(_clean(heard))[0])
    if exp == got:
        return "exact", exp, got
    fe, fg = flat(exp), flat(got)
    # the recogniser may glue «семь тринадцатых» into «7,13»: fine when we expected whole numbers only;
    # an expected decimal must still be heard as that decimal (0,025 is not 0025), except in digit-by-digit mode
    if fe == fg or (("." not in fe or digit_mode) and fe.replace(".", "") == fg.replace(".", "")):
        return "same digits", exp, got
    return "MISMATCH", exp, got
