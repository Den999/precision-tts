"""Deterministic Russian text normaliser for speech: every number, date, time, sum, percent, phone or code
becomes exact words in the right case and gender. normalize(text) -> (spoken text, list of what was replaced).

mode="words"  normal reading; mode="digits" reads plain integers digit by digit (the last-resort fallback).
"""
import re
from .ru_numbers import (CASES, CI, Noun, masc, fem, indecl, agree, cardinal, digits, ordinal, decimal, SCALES,
                        MONTH_GEN)

try:
    import pymorphy3
    MORPH = pymorphy3.MorphAnalyzer()
except Exception:                                    # works without it, with cruder case guesses
    MORPH = None

SP = "[   ]"
INT = r"(?:\d{1,3}(?:%s\d{3})+(?!\d)|\d+)" % SP
DEC = INT + r"(?:[.,]\d+)?"
SIGN = r"(?:(?<![\w.,])[−–-](?=\d))?"
SCALE_ABBR = {"тыс": 1, "млн": 2, "млрд": 3, "трлн": 4}
SCALE_RX = r"(?:тыс\.?|млн\.?|млрд\.?|трлн\.?)"

RUB = Noun(("рубль", "рубля", "рублю", "рубль", "рублём", "рубле"),
           ("рубли", "рублей", "рублям", "рубли", "рублями", "рублях"))
KOP = fem("копейк", "копеек", "и")
CUR = {}
for _keys, _pair in ((("€", "EUR", "евро"), (indecl("евро"), masc("цент"))),
                     (("$", "USD"), (masc("доллар"), masc("цент"))),
                     (("₽", "руб.", "руб", "р.", "RUB"), (RUB, KOP)),
                     (("£", "GBP"), (masc("фунт"), masc("пенс")))):
    for _k in _keys:
        CUR[_k] = _pair
PERCENT = masc("процент")
UNITS = {"мкг": (masc("микрограмм"), ""), "мг": (masc("миллиграмм"), ""), "г": (masc("грамм"), ""),
         "кг": (masc("килограмм"), ""), "т": (fem("тонн", "тонн"), ""), "мм": (masc("миллиметр"), ""),
         "см": (masc("сантиметр"), ""), "м": (masc("метр"), ""), "км": (masc("километр"), ""),
         "км/ч": (masc("километр"), " в час"), "мл": (masc("миллилитр"), ""), "л": (masc("литр"), ""),
         "мин": (fem("минут", "минут"), ""), "сек": (fem("секунд", "секунд"), ""), "ч": (masc("час"), ""),
         "шт": (fem("штук", "штук", "и"), ""), "гб": (masc("гигабайт"), ""), "мб": (masc("мегабайт"), "")}
HOUR, MINUTE, SECOND, DEGREE = masc("час"), fem("минут", "минут"), fem("секунд", "секунд"), masc("градус")

GEN = set("без до от из у около более менее больше меньше свыше порядка после для кроме вместо против среди "
          "старше младше дороже дешевле выше ниже течение размере количестве объёме объеме возрасте протяжении "
          "районе позднее раньше позже начиная".split())
DAT = set("к ко благодаря согласно вопреки".split())
INS = set("над перед между".split())
PREP = set("о об обо при".split())
_CASE = {"nomn": "nom", "gent": "gen", "gen2": "gen", "datv": "dat", "accs": "acc", "acc2": "acc", "ablt": "ins",
         "loct": "prep", "loc2": "prep"}
_GENDER = {"masc": "m", "femn": "f", "neut": "n"}


_LAST = [None]


def prev_word(text, pos):
    m = re.search(r"([А-Яа-яЁёA-Za-z]+)[\s«\"(]*$", text[:pos])
    return m.group(1).lower() if m else ""


def next_word(text, pos):
    m = re.match(r"\s*([А-Яа-яЁё]+)", text[pos:])
    return m.group(1).lower() if m else ""


def noun_info(word):
    """(set of cases the word can be, gender) for the noun right after a number."""
    if not word:
        return set(), "m"
    if MORPH:
        ps = [p for p in MORPH.parse(word) if "NOUN" in p.tag and p.score > 0.05]
        if not ps:
            return set(), "m"
        return ({_CASE[p.tag.case] for p in ps if p.tag.case in _CASE},
                _GENDER.get(ps[0].tag.gender, "m"))
    cases = {"ins"} if re.search(r"(ами|ями|ом|ем|ой|ью)$", word) else {"prep"} if re.search(r"(ах|ях)$", word) \
        else {"dat"} if re.search(r"(ам|ям)$", word) else set()
    return cases, "f" if re.search(r"[аяь]$", word) else "n" if re.search(r"[ое]$", word) else "m"


def context(text, start, end, own_noun=False):
    """Case and gender for the number at text[start:end]: from the word before it and the noun after it."""
    p = prev_word(text, start)
    cases, gender = (set(), "m") if own_noun else noun_info(next_word(text, end))
    if p in GEN or p.startswith("достиг"):
        case = "gen"
    elif p in DAT:
        case = "dat"
    elif p in INS:
        case = "ins"
    elif p in PREP:
        case = "prep"
    elif p in ("в", "во", "на"):
        case = "prep" if cases and cases <= {"prep", "dat"} and "prep" in cases else "acc"
    elif p in ("с", "со"):
        case = "ins" if "ins" in cases and "gen" not in cases else "gen"
    elif p in ("за", "под"):
        case = "ins" if cases == {"ins"} else "acc"
    elif p == "по":
        case = "dat" if cases == {"dat"} else "nom"
    elif p in ("и", "или", "либо", "а") and _LAST[0] and (own_noun or _LAST[0] in cases):
        case = _LAST[0]                                   # «о 5 городах и 21 стране»: same case as the number before
    else:
        case = "dat" if cases == {"dat"} else "ins" if cases == {"ins"} else "prep" if cases == {"prep"} else "nom"
    _LAST[0] = case
    return case, gender


def split_num(s):
    s = re.sub(SP, "", s)
    if "," in s or "." in s:
        a, b = re.split(r"[.,]", s, 1)
        return a, b
    return s, None


def number_words(ip, fr, gender, case, mode):
    if fr is not None:
        if mode == "digits":
            return digits(ip) + " запятая " + digits(fr)
        return decimal(ip, fr, case)
    if mode == "digits" or len(ip) > 15:
        return digits(ip)
    return cardinal(int(ip), gender, case)


def counted(ip, fr, scale, noun, case, mode, tail=""):
    """Number + its own noun: «пять миллионов долларов», «двенадцать целых пять десятых процента»."""
    if scale:
        sc = SCALES[scale]
        if fr is None:
            w = "%s %s" % (number_words(ip, None, sc.gender, case, mode), agree(int(ip), case, sc))
            if int(ip) == 1 and mode != "digits":
                w = agree(1, case, sc)
        else:
            w = "%s %s" % (number_words(ip, fr, "f", case, mode), sc.sg[1])
        return "%s %s%s" % (w, noun.pl[1], tail) if noun else w
    if fr is not None:
        return "%s %s%s" % (number_words(ip, fr, "f", case, mode), noun.sg[1], tail)
    return "%s %s%s" % (number_words(ip, None, noun.gender, case, mode), agree(int(ip), case, noun), tail)


def minus(sign):
    return "минус " if sign and sign != "+" else ""


# ---- handlers: each gets the match and returns the spoken words, or None to decline --------------------------------
def h_phone(m, text, mode):
    out = []
    for g in re.findall(r"\d+", m.group(0)):
        z = len(g) - len(g.lstrip("0"))
        rest = g[z:]
        w = ["ноль"] * z
        while rest:
            n = 3 if len(rest) in (3, 5) or len(rest) > 6 else 2 if len(rest) > 3 else len(rest)
            chunk, rest = rest[:n], rest[n:]
            zz = len(chunk) - len(chunk.lstrip("0"))
            w += ["ноль"] * zz + ([cardinal(int(chunk))] if chunk.strip("0") else [])
        out.append(" ".join(w))
    return "плюс " + ", ".join(out)


def date_case(text, start, end):
    p = prev_word(text, start)
    if p in DAT:
        return "dat"
    if p == "на" or p in ("сегодня", "завтра", "вчера", "было", "будет", "дата", "число", "это"):
        return "nom"
    before, after = text[:start].strip(), text[end:].strip(" .!?")
    if not before and (not after or re.match(r"[—–-]|это\b", after)):
        return "nom"
    return "gen"


def date_words(d, mo, y, case):
    w = "%s %s" % (ordinal(d, "n", case), MONTH_GEN[mo - 1])
    if y is not None:
        w += " %s года" % ordinal(y, "m", "gen")
    return w


def h_date_num(m, text, mode):
    if m.group("iso"):
        y, mo, d = int(m.group("y1")), int(m.group("m1")), int(m.group("d1"))
    else:
        d, mo, y = int(m.group("d2")), int(m.group("m2")), int(m.group("y2"))
        if y < 100:
            y += 2000
    if not (1 <= d <= 31 and 1 <= mo <= 12):
        return None
    return date_words(d, mo, y, date_case(text, m.start(), m.end()))


def h_date_text(m, text, mode):
    d = int(m.group(1))
    if not 1 <= d <= 31:
        return None
    y = int(m.group(3)) if m.group(3) else None
    return date_words(d, MONTH_GEN.index(m.group(2).lower()) + 1, y, date_case(text, m.start(), m.end()))


def h_time(m, text, mode):
    p = prev_word(text, m.start())
    case = "dat" if p in DAT else "gen" if p in GEN or p in ("с", "со") else "acc"
    h, mi, s = int(m.group(1)), int(m.group(2)), m.group(3)
    w = "%s %s" % (cardinal(h, "m", case), agree(h, case, HOUR))
    if mi or s:
        w += " %s %s" % (cardinal(mi, "f", case), agree(mi, case, MINUTE))
    else:
        w += " ровно"
    if s:
        w += " %s %s" % (cardinal(int(s), "f", case), agree(int(s), case, SECOND))
    return w


YEAR_FORMS = {"год": "nom", "года": "gen", "годом": "ins", "годе": "prep"}


def h_year(m, text, mode):
    y, word = int(m.group(1)), m.group(2).lower()
    if not 1000 <= y <= 2999:
        return None
    p = prev_word(text, m.start())
    tail = ""
    if word == "г.":
        case = "prep" if p in ("в", "во", "о", "об") else "dat" if p in DAT else "gen" if p in GEN or p in (
            "с", "со") else "nom"
        word = {"prep": "году", "dat": "году", "gen": "года", "nom": "год"}[case]
        rest = text[m.end():].lstrip()
        tail = "." if not rest or rest[0].isupper() else ""
    elif word == "году":
        case = "dat" if p in DAT or p == "по" else "prep"
    else:
        case = YEAR_FORMS[word]
        if case == "nom" and p in ("в", "во", "на", "за", "через"):
            case = "acc"
    return "%s %s%s" % (ordinal(y, "m", case), word, tail)


def h_year_span(m, text, mode):
    a, b = int(m.group(1)), int(m.group(2))
    if not (1000 <= a <= 2999 and 1000 <= b <= 2999):
        return None
    w = "с %s по %s" % (ordinal(a, "m", "gen"), ordinal(b, "m", "acc"))
    return w + (" год" if m.group(3) else "")


_SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")


def h_sci(m, text, mode):
    e = int((m.group("e1") or m.group("e2").translate(_SUP)).replace("−", "-").replace("–", "-"))
    w = "десять в %s%s степени" % ("минус " if e < 0 else "", ordinal(abs(e), "f", "prep"))
    if m.group("num"):
        ip, fr = split_num(m.group("num"))
        w = "%s%s умножить на %s" % (minus(m.group("sign")), number_words(ip, fr, "m", "nom", mode), w)
    return w


def h_money(m, text, mode):
    cur = m.group("c1") or m.group("c2")
    major, minor = CUR.get(cur) or CUR.get(cur.lower()) or CUR[cur.upper()]
    ip, fr = split_num(m.group("n1") or m.group("n2"))
    sc = m.group("s1") or m.group("s2")
    scale = SCALE_ABBR[sc.rstrip(".")] if sc else None
    case, _ = context(text, m.start(), m.end(), own_noun=True)
    pre = minus(m.group("sign"))
    if not scale and fr is not None and len(fr) == 2 and mode != "digits":
        w = counted(ip, None, None, major, case, mode)
        if int(fr):
            w += " " + counted(fr.lstrip("0") or "0", None, None, minor, case, mode)
        return pre + w
    return pre + counted(ip, fr, scale, major, case, mode)


def h_percent(m, text, mode):
    ip, fr = split_num(m.group("num"))
    case, _ = context(text, m.start(), m.end(), own_noun=True)
    return minus(m.group("sign")) + counted(ip, fr, None, PERCENT, case, mode)


def h_temp(m, text, mode):
    ip, fr = split_num(m.group("num"))
    case, _ = context(text, m.start(), m.end(), own_noun=True)
    return minus(m.group("sign")) + counted(ip, fr, None, DEGREE, case, mode,
                                            " Цельсия" if m.group("c") else "")


def h_unit(m, text, mode):
    ip, fr = split_num(m.group("num"))
    noun, tail = UNITS[m.group("u").rstrip(".").lower()]
    sc = m.group("s")
    case, _ = context(text, m.start(), m.end(), own_noun=True)
    return minus(m.group("sign")) + counted(ip, fr, SCALE_ABBR[sc.rstrip(".")] if sc else None, noun, case, mode, tail)


def h_scaled(m, text, mode):
    ip, fr = split_num(m.group("num"))
    case, _ = context(text, m.start(), m.end(), own_noun=True)
    return minus(m.group("sign")) + counted(ip, fr, SCALE_ABBR[m.group("s").rstrip(".")], None, case, mode)


_SUFFIX = {"й": ("m", "nom"), "ый": ("m", "nom"), "я": ("f", "nom"), "ая": ("f", "nom"), "е": ("n", "nom"),
           "ое": ("n", "nom"), "го": ("m", "gen"), "ого": ("m", "gen"), "му": ("m", "dat"), "ому": ("m", "dat"),
           "м": ("m", "prep"), "ом": ("m", "prep"), "ым": ("m", "ins"), "ю": ("f", "acc"), "ую": ("f", "acc"),
           "ой": ("f", "gen"), "х": ("pl", "gen"), "ых": ("pl", "gen"), "ые": ("pl", "nom")}


def h_ordinal(m, text, mode):
    g, c = _SUFFIX[m.group(2).lower()]
    return ordinal(int(m.group(1)), g, c)


def h_fraction(m, text, mode):
    a, b = int(m.group(1)), int(m.group(2))
    if b < 2 or a == 0:
        return None
    one = a % 10 == 1 and a % 100 != 11
    return "%s %s" % (cardinal(a, "f"), ordinal(b, "f", "nom") if one else ordinal(b, "pl", "gen"))


def h_version(m, text, mode):
    return " точка ".join(digits(p) if p[0] == "0" and len(p) > 1 else cardinal(int(p)) for p in m.group(0).split("."))


def h_code(m, text, mode):
    return digits(m.group(0))


def h_no(m, text, mode):
    s = m.group(1)
    return "номер " + (digits(s) if s[0] == "0" or len(s) > 6 else cardinal(int(s)))


ORDINAL_NOUNS = set("квартал полугодие этаж класс век глава том сезон тур раунд".split())
NOT_ORDINAL = set("утра вечера дня ночи раза".split())


def ordinal_before_noun(text, m, n):
    """«за 3 квартал», «на 5 этаже»: a singular noun that a cardinal cannot take means the number is an ordinal."""
    w = next_word(text, m.end())
    if not MORPH or not w or w in NOT_ORDINAL:
        return None
    ps = [p for p in MORPH.parse(w) if "NOUN" in p.tag and p.score > 0.05]
    if not ps or any(p.tag.number == "plur" for p in ps):
        return None
    cases = {_CASE[p.tag.case] for p in ps if p.tag.case in _CASE}
    listed = ps[0].normal_form in ORDINAL_NOUNS
    d, d2 = n % 10, n % 100
    if d == 1 and d2 != 11 and not listed:
        return None                                       # «21 стол» is a fine cardinal
    if 2 <= d <= 4 and not 12 <= d2 <= 14 and "gen" in cases and not listed:
        return None                                       # «2 стола» too
    p = prev_word(text, m.start())
    want = (["gen"] if p in GEN else ["dat"] if p in DAT else ["prep", "acc"] if p in ("в", "во", "на") else
            ["prep"] if p in PREP else ["acc", "ins"] if p in ("за", "под") else ["gen", "ins"] if p in ("с", "со")
            else ["ins"] if p in INS else ["nom", "acc", "gen", "prep", "dat", "ins"])
    case = next((c for c in want if c in cases), None)
    if not case:
        return None                                       # the noun does not belong to this number
    return ordinal(n, _GENDER.get(ps[0].tag.gender, "m"), case)


def h_generic(m, text, mode):
    ip, fr = split_num(m.group("num"))
    if fr is None and mode != "digits" and not m.group("sign") and len(ip) <= 4 and ip[0] != "0":
        w = ordinal_before_noun(text, m, int(ip))
        if w:
            return w
    case, gender = context(text, m.start(), m.end())
    if (fr is None and mode != "digits" and len(ip) == 4 and 1900 <= int(ip) <= 2100
            and prev_word(text, m.start()) in ("в", "во") and not next_word(text, m.end())):
        return ordinal(int(ip), "m", "prep")                       # «в 2025» = «в две тысячи двадцать пятом»
    return minus(m.group("sign")) + number_words(ip, fr, gender, case, mode)


MONTH_RX = "|".join(MONTH_GEN)
UNIT_RX = r"(?:мкг|мг|кг|км/ч|км|см|мм|мл|[Гг][Бб]|[Мм][Бб]|мин\.?|сек\.?|шт\.?|г|м|л|ч|т)"
CUR_RX = r"(?:€|\$|£|₽|руб\.|руб(?![а-яё])|р\.|USD|EUR|RUB|GBP|евро)"
B = r"(?<![\d.,])"            # a number must not start in the middle of another one
RULES = [(n, re.compile(rx), h) for n, rx, h in [
    ("phone", r"(?<![\w+])\+\d[\d  ()\-]{6,}\d", h_phone),
    ("date", B + r"(?:(?P<iso>(?P<y1>\d{4})-(?P<m1>\d{2})-(?P<d1>\d{2}))|(?P<d2>\d{1,2})[./](?P<m2>\d{1,2})[./]"
               r"(?P<y2>\d{4}|\d{2}))(?![\d])(?:\s?(?:года|г\.))?", h_date_num),
    ("time", B + r"([01]?\d|2[0-3]):([0-5]\d)(?::([0-5]\d))?(?![\d:])", h_time),
    ("date", B + r"(\d{1,2})(?:-?(?:го|е|му))?\s+(%s)(?![а-яё])(?:\s+(\d{4})(?:\s?(?:года|г\.))?)?" % MONTH_RX,
     h_date_text),
    ("years", r"(?<![а-яё])с\s+(\d{4})\s+по\s+(\d{4})(\s?(?:год(?![а-яё])|г\.|гг\.))?", h_year_span),
    ("year", B + r"(\d{4})(?:-(?:й|го|м|му|ом))?\s?(году|годом|годе|года|год|г\.)(?![а-яё])", h_year),
    ("sci", r"(?:(?P<sign>%s)%s(?P<num>%s)\s?[×xх·*]\s?)?10(?:\^\(?(?P<e1>[−–-]?\d+)\)?|(?P<e2>[⁻⁺]?[⁰¹²³⁴-⁹]+))"
            % (SIGN, B, DEC), h_sci),
    ("money", r"(?P<sign>%s)(?:(?P<c1>[$€£₽])\s?(?P<n1>%s)(?:\s?(?P<s1>%s))?|%s(?P<n2>%s)\s?(?:(?P<s2>%s)\s?)?"
              r"(?P<c2>%s))" % (SIGN, DEC, SCALE_RX, B, DEC, SCALE_RX, CUR_RX), h_money),
    ("percent", r"(?P<sign>%s)%s(?P<num>%s)\s?%%" % (SIGN, B, DEC), h_percent),
    ("temp", r"(?P<sign>(?:(?<![\w.,])[+−–-])?)%s(?P<num>%s)\s?°\s?(?P<c>[CС])?" % (B, DEC), h_temp),
    ("unit", r"(?P<sign>%s)%s(?P<num>%s)\s?(?:(?P<s>%s)\s?)?(?P<u>%s)(?![\w/])" % (SIGN, B, DEC, SCALE_RX, UNIT_RX),
     h_unit),
    ("scaled", r"(?P<sign>%s)%s(?P<num>%s)\s?(?P<s>%s)(?![а-яё])" % (SIGN, B, DEC, SCALE_RX), h_scaled),
    ("ordinal", B + r"(\d+)-(ого|ому|ый|ой|ая|ое|ую|ым|ом|ых|ые|го|му|й|я|е|м|ю|х)(?![а-яё])", h_ordinal),
    ("fraction", B + r"(\d{1,3})/(\d{1,3})(?![\d/])", h_fraction),
    ("version", B + r"\d+(?:\.\d+){2,}(?![\d])", h_version),
    ("number", r"№\s?(\d+)", h_no),
    ("code", B + r"0\d{2,}(?![\d.,]\d|\d)", h_code),
    ("number", r"(?P<sign>%s)%s(?P<num>%s)" % (SIGN, B, DEC), h_generic),
]]
_RANGE = re.compile(r"(?<![\w.,+−–/-])(\d+(?:,\d+)?)\s?[–—-]\s?(\d+(?:,\d+)?)(?![\d.,:/-]|\s?[–—-]\s?\d)")


def _ranges(text):
    """«10–15 %» → «от 10 до 15 %» (or «10, 15» after a preposition), outside phone numbers."""
    phones = [m.span() for m in RULES[0][1].finditer(text)]

    def rep(m):
        if any(a <= m.start() < b for a, b in phones):
            return m.group(0)
        if float(m.group(1).replace(",", ".")) >= float(m.group(2).replace(",", ".")):
            return m.group(0)
        if prev_word(text, m.start()) in GEN | DAT | INS | PREP | {"в", "во", "на", "с", "со", "за", "по", "под"}:
            return "%s, %s" % (m.group(1), m.group(2))
        return "от %s до %s" % (m.group(1), m.group(2))
    return _RANGE.sub(rep, text)


def normalize(text, mode="words"):
    text = _ranges(text)
    _LAST[0] = None
    out, spans, pos = [], [], 0
    while True:
        cands = []
        for pr, (name, rx, h) in enumerate(RULES):
            start = pos
            while True:
                m = rx.search(text, start)
                if not m:
                    break
                w = h(m, text, mode)
                if w is not None:
                    cands.append((m.start(), pr, m, name, w))
                    break
                start = m.start() + 1
        if not cands:
            break
        _, _, m, name, w = min(cands, key=lambda c: (c[0], c[1]))
        rest = text[m.end():].lstrip()
        if m.group(0).endswith(".") and not w.endswith(".") and (not rest or rest[0].isupper()):
            w += "."                                      # «млн.» at the end of a sentence: keep the full stop
        out.append(text[pos:m.start()])
        out.append(w)
        spans.append({"src": m.group(0).strip(), "kind": name, "spoken": w})
        pos = m.end()
    out.append(text[pos:])
    spoken = re.sub(r"[ \t  ]+", " ", "".join(out))
    return re.sub(r" ([,.!?;:])", r"\1", spoken).strip(), spans


_ABBR = re.compile(r"(?:\b(?:стр|см|ул|им|т|е|д|п)\.)$")


def split_sentences(text):
    parts, cur = [], ""
    for piece in re.split(r"(?<=[.!?…])\s+(?=[A-ZА-ЯЁ«\"(\d+−-])|\n+", text.strip()):
        cur = (cur + " " + piece).strip() if cur else piece.strip()
        if not _ABBR.search(cur):
            parts.append(cur)
            cur = ""
    if cur:
        parts.append(cur)
    return [p for p in parts if p]
