"""Russian number words, both directions.

forward:  cardinal(2345678, 'm', 'gen') -> «двух миллионов трёхсот сорока пяти тысяч шестисот семидесяти восьми»
inverse:  values("... два миллиона триста ...") -> ['2345678']  (used to check what a speech recogniser heard)

Everything here is table-driven and deterministic: no model decides what a number means.
"""
import re

CASES = ("nom", "gen", "dat", "acc", "ins", "prep")
CI = {c: i for i, c in enumerate(CASES)}


class Noun:
    def __init__(self, sg, pl, gender="m"):
        self.sg, self.pl, self.gender = sg, pl, gender


def masc(stem, plgen=None, gender="m"):
    return Noun((stem, stem + "а", stem + "у", stem, stem + "ом", stem + "е"),
                (stem + "ы", plgen or stem + "ов", stem + "ам", stem + "ы", stem + "ами", stem + "ах"), gender)


def fem(stem, plgen, i="ы"):
    return Noun((stem + "а", stem + i, stem + "е", stem + "у", stem + "ой", stem + "е"),
                (stem + i, plgen, stem + "ам", stem + i, stem + "ами", stem + "ах"), "f")


def indecl(word, gender="m"):
    return Noun((word,) * 6, (word,) * 6, gender)


def agree(n, case, noun):
    """Form of a noun after an integer: 1 рубль, 2 рубля, 5 рублей, (о) 5 рублях."""
    n = abs(int(n)) % 100
    d = n % 10
    one = d == 1 and n != 11
    if case in ("nom", "acc"):
        if one:
            return noun.sg[CI[case]]
        if 2 <= d <= 4 and not 12 <= n <= 14:
            return noun.sg[1]
        return noun.pl[1]
    return noun.sg[CI[case]] if one else noun.pl[CI[case]]


def _soft(w):
    return (w, w[:-1] + "и", w[:-1] + "и", w, w[:-1] + "ью", w[:-1] + "и")


ONE = {"m": ("один", "одного", "одному", "один", "одним", "одном"),
       "f": ("одна", "одной", "одной", "одну", "одной", "одной"),
       "n": ("одно", "одного", "одному", "одно", "одним", "одном")}
TWO = {"m": ("два", "двух", "двум", "два", "двумя", "двух"),
       "f": ("две", "двух", "двум", "две", "двумя", "двух")}
TWO["n"] = TWO["m"]
UNITS = {0: ("ноль", "ноля", "нолю", "ноль", "нолём", "ноле"),
         3: ("три", "трёх", "трём", "три", "тремя", "трёх"),
         4: ("четыре", "четырёх", "четырём", "четыре", "четырьмя", "четырёх"),
         8: ("восемь", "восьми", "восьми", "восемь", "восемью", "восьми")}
for _n, _w in {5: "пять", 6: "шесть", 7: "семь", 9: "девять", 10: "десять", 11: "одиннадцать", 12: "двенадцать",
               13: "тринадцать", 14: "четырнадцать", 15: "пятнадцать", 16: "шестнадцать", 17: "семнадцать",
               18: "восемнадцать", 19: "девятнадцать"}.items():
    UNITS[_n] = _soft(_w)
TENS = {20: _soft("двадцать"), 30: _soft("тридцать"),
        40: ("сорок", "сорока", "сорока", "сорок", "сорока", "сорока"),
        90: ("девяносто", "девяноста", "девяноста", "девяносто", "девяноста", "девяноста")}
HUNDREDS = {100: ("сто", "ста", "ста", "сто", "ста", "ста"),
            200: ("двести", "двухсот", "двумстам", "двести", "двумястами", "двухстах"),
            300: ("триста", "трёхсот", "трёмстам", "триста", "тремястами", "трёхстах"),
            400: ("четыреста", "четырёхсот", "четырёмстам", "четыреста", "четырьмястами", "четырёхстах")}
for _d, (_x, _xi, _xu) in {5: ("пять", "пяти", "пятью"), 6: ("шесть", "шести", "шестью"), 7: ("семь", "семи", "семью"),
                           8: ("восемь", "восьми", "восемью"), 9: ("девять", "девяти", "девятью")}.items():
    if _d != 9:
        TENS[_d * 10] = (_x + "десят", _xi + "десяти", _xi + "десяти", _x + "десят", _xu + "десятью", _xi + "десяти")
    HUNDREDS[_d * 100] = (_x + "сот", _xi + "сот", _xi + "стам", _x + "сот", _xu + "стами", _xi + "стах")

SCALES = [None,
          Noun(("тысяча", "тысячи", "тысяче", "тысячу", "тысячей", "тысяче"),
               ("тысячи", "тысяч", "тысячам", "тысячи", "тысячами", "тысячах"), "f"),
          masc("миллион"), masc("миллиард"), masc("триллион")]
MAX_CARDINAL = 10 ** 15 - 1


def _under_1000(n, gender, case):
    i, out = CI[case], []
    if n >= 100:
        out.append(HUNDREDS[n // 100 * 100][i])
        n %= 100
    if n >= 20:
        out.append(TENS[n // 10 * 10][i])
        n %= 10
    if n == 1:
        out.append(ONE[gender][i])
    elif n == 2:
        out.append(TWO[gender][i])
    elif n:
        out.append(UNITS[n][i])
    return out


def cardinal(n, gender="m", case="nom"):
    n = int(n)
    if n == 0:
        return UNITS[0][CI[case]]
    if n > MAX_CARDINAL:
        return digits(str(n))
    groups = []
    while n:
        groups.append(n % 1000)
        n //= 1000
    out = []
    for k in range(len(groups) - 1, -1, -1):
        g = groups[k]
        if not g:
            continue
        if k == 0:
            out += _under_1000(g, gender, case)
        else:
            if g != 1:                                   # «тысяча», not «одна тысяча»
                out += _under_1000(g, SCALES[k].gender, case)
            out.append(agree(g, case, SCALES[k]))
    return " ".join(out)


def digits(s, group=3):
    """Digit by digit, in small comma-separated groups: «ноль ноль ноль, восемь четыре семь, два один»."""
    w = [UNITS[0][0] if c == "0" else cardinal(int(c)) for c in s if c.isdigit()]
    out = []
    while w:
        n = 2 if len(w) in (2, 4) else group
        out.append(" ".join(w[:n]))
        w = w[n:]
    return ", ".join(out)


# ---- ordinals -----------------------------------------------------------------------------------------------------
ORD = {0: "нулевой", 1: "первый", 2: "второй", 3: "третий", 4: "четвёртый", 5: "пятый", 6: "шестой", 7: "седьмой",
       8: "восьмой", 9: "девятый", 10: "десятый", 11: "одиннадцатый", 12: "двенадцатый", 13: "тринадцатый",
       14: "четырнадцатый", 15: "пятнадцатый", 16: "шестнадцатый", 17: "семнадцатый", 18: "восемнадцатый",
       19: "девятнадцатый", 20: "двадцатый", 30: "тридцатый", 40: "сороковой", 50: "пятидесятый",
       60: "шестидесятый", 70: "семидесятый", 80: "восьмидесятый", 90: "девяностый", 100: "сотый",
       200: "двухсотый", 300: "трёхсотый", 400: "четырёхсотый", 500: "пятисотый", 600: "шестисотый",
       700: "семисотый", 800: "восьмисотый", 900: "девятисотый", 1000: "тысячный", 2000: "двухтысячный",
       3000: "трёхтысячный", 4000: "четырёхтысячный", 5000: "пятитысячный", 6000: "шеститысячный",
       7000: "семитысячный", 8000: "восьмитысячный", 9000: "девятитысячный", 10000: "десятитысячный",
       100000: "стотысячный", 1000000: "миллионный"}
ADJ = {"m": ("ый", "ого", "ому", "ый", "ым", "ом"), "n": ("ое", "ого", "ому", "ое", "ым", "ом"),
       "f": ("ая", "ой", "ой", "ую", "ой", "ой"), "pl": ("ые", "ых", "ым", "ые", "ыми", "ых")}
THIRD = {"m": ("третий", "третьего", "третьему", "третий", "третьим", "третьем"),
         "n": ("третье", "третьего", "третьему", "третье", "третьим", "третьем"),
         "f": ("третья", "третьей", "третьей", "третью", "третьей", "третьей"),
         "pl": ("третьи", "третьих", "третьим", "третьи", "третьими", "третьих")}


def _ord_form(base, gender, case):
    i = CI[case]
    if base == "третий":
        return THIRD[gender][i]
    stem, end = base[:-2], ADJ[gender][i]
    if gender == "m" and case in ("nom", "acc"):
        return base
    return stem + end


def ordinal(n, gender="m", case="nom"):
    """2025 -> «две тысячи двадцать пятый»; gender m/f/n/pl."""
    n = int(n)
    if n in ORD:
        return _ord_form(ORD[n], gender, case)
    if n >= 1000000:
        return cardinal(n)
    if n >= 10000:
        return cardinal(n)
    for last in (n % 100 if n % 100 < 20 else n % 10, n % 100, n % 1000):
        if last and last in ORD:
            break
    head = cardinal(n - last)
    return (head + " " if n - last else "") + _ord_form(ORD[last], gender, case)


# ---- decimals -----------------------------------------------------------------------------------------------------
DENOM = {1: "десят", 2: "сот", 3: "тысячн", 4: "десятитысячн", 5: "стотысячн", 6: "миллионн"}
_FADJ_SG = ("ая", "ой", "ой", "ую", "ой", "ой")
_FADJ_PL = ("ых", "ых", "ым", "ых", "ыми", "ых")


def _fadj(stem, n, case):
    n = abs(int(n)) % 100
    return stem + (_FADJ_SG if n % 10 == 1 and n != 11 else _FADJ_PL)[CI[case]]


def decimal(int_part, frac, case="nom"):
    """('12', '75') -> «двенадцать целых семьдесят пять сотых»."""
    if len(frac) > 3 or (len(frac) == 3 and frac[0] == "0"):
        # dictation reading «ноль запятая ноль два пять»: three recognisers heard «двадцать пять тысячных» three
        # different ways, so the classic reading of such fractions cannot be checked; this one can
        return cardinal(int(int_part)) + " запятая " + digits(frac)
    i, f = int(int_part), int(frac)
    return "%s %s %s %s" % (cardinal(i, "f", case), _fadj("цел", i, case),
                            cardinal(f, "f", case), _fadj(DENOM[len(frac)], f, case))


# ---- inverse: words -> values -------------------------------------------------------------------------------------
MONTH_GEN = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября",
             "ноября", "декабря"]


def _e(w):
    return w.replace("ё", "е")


LEX = {}          # word -> (kind, value); kinds: u (0-19), t (tens), h (hundreds), s (scale), f (full ordinal ≥1000)
for _n, _forms in UNITS.items():
    for _w in _forms:
        LEX[_e(_w)] = ("u", _n)
for _g in ONE.values():
    for _w in _g:
        LEX[_e(_w)] = ("u", 1)
for _g in TWO.values():
    for _w in _g:
        LEX[_e(_w)] = ("u", 2)
for _n, _forms in TENS.items():
    for _w in _forms:
        LEX[_e(_w)] = ("t", _n)
for _n, _forms in HUNDREDS.items():
    for _w in _forms:
        LEX[_e(_w)] = ("h", _n)
for _k in range(1, 5):
    for _w in SCALES[_k].sg + SCALES[_k].pl:
        LEX[_e(_w)] = ("s", 1000 ** _k)
LEX["тысячью"] = ("s", 1000)
LEX["нуль"] = LEX["нуля"] = ("u", 0)
for _n in ORD:
    for _g in ("m", "n", "f", "pl"):
        for _c in CASES:
            _w = _e(_ord_form(ORD[_n], _g, _c))
            LEX.setdefault(_w, ("u" if _n < 20 else "t" if _n < 100 else "h" if _n < 1000 else "f", _n))
WHOLE = {_e("цел" + x) for x in _FADJ_SG + _FADJ_PL}
DENOM_VAL = {}
for _k, _stem in DENOM.items():
    for _x in _FADJ_SG + _FADJ_PL:
        DENOM_VAL[_e(_stem + _x)] = _k
MONTH_NOM = ["январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август", "сентябрь", "октябрь",
             "ноябрь", "декабрь"]
MONTH_LEX = {}
for _i in range(12):
    for _w in (MONTH_NOM[_i], MONTH_GEN[_i], MONTH_GEN[_i][:-1] + "е"):
        MONTH_LEX[_w] = "M%d" % (_i + 1)

_TOK = re.compile(r"[а-яёa-z]+|\d+(?:[.,]\d+)?")
_RANK = {"h": 3, "t": 2, "u": 1}


def values(text):
    """Every number said in the text, in order, as strings: ints '2345678', decimals '12.75', months 'M3', minus '-'."""
    out = []
    st = {"total": 0, "group": 0, "low": 9, "scale": 10 ** 18, "on": False, "whole": None}

    def cur():
        return st["total"] + st["group"]

    def flush():
        if st["on"]:
            if st["whole"] is not None:              # «N целых M» with no denominator heard: keep both
                out.append(str(st["whole"]))
                st["whole"] = None
            out.append(str(cur()))
        elif st["whole"] is not None:
            out.append(str(st["whole"]))
            st["whole"] = None
        st.update(total=0, group=0, low=9, scale=10 ** 18, on=False)

    for tok in _TOK.findall(_e(text.lower())):
        if tok[0].isdigit():
            flush()
            out.append(tok.replace(",", ".") if not tok.isdigit() else str(int(tok)) if len(tok) < 2 or tok[0] != "0"
                       else tok)
            continue
        if tok in WHOLE and st["on"]:
            st["whole"] = cur()
            st.update(total=0, group=0, low=9, scale=10 ** 18, on=False)
            continue
        if tok in DENOM_VAL and st["whole"] is not None and st["on"]:
            out.append("%d.%0*d" % (st["whole"], DENOM_VAL[tok], cur()))
            st["whole"] = None
            st.update(total=0, group=0, low=9, scale=10 ** 18, on=False)
            continue
        e = LEX.get(tok)
        if e is None:
            flush()
            if tok in MONTH_LEX:
                out.append(MONTH_LEX[tok])
            elif tok == "минус":
                out.append("-")
            continue
        kind, val = e
        if kind == "f":
            flush()
            out.append(str(val))
            continue
        if kind == "s":
            if st["on"] and val >= st["scale"]:
                flush()
            g = st["group"] or 1
            st["total"] += g * val
            st.update(group=0, low=9, scale=val, on=True)
            continue
        need = 2 if 10 <= val < 20 else _RANK[kind]      # a teen needs the tens and the units slot free
        if st["on"] and (st["low"] <= need or val == 0):
            flush()
        st["group"] += val
        st.update(low=0 if val == 0 else 1 if kind == "u" else _RANK[kind], on=True)   # nothing attaches to «ноль»
    flush()
    return out


def flat(vals):
    """Loose form for comparing: everything in a row, so «34 600» and «34600» count as the same thing (the decimal
    point stays, so 0,025 is not 0025)."""
    return "".join(vals)
