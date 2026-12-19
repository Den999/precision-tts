"""English and Spanish on top of num2words: cardinals come from the library, the reading of money, dates,
time, percents, decimals, phones, codes, ordinals and units is decided here, and so is the inverse parser."""
import re

from num2words import num2words

SP = "[   ]"
CFG = {
    "en": dict(
        whisper="en", say_voice="Samantha", dec=".", thou=",", point="point", minus="minus", percent="percent",
        rng="to", over="over", and_=("and",), oh="oh", oclock="o'clock", degrees="degrees",
        scales={"K": "thousand", "M": "million", "B": "billion"},
        scale_words={"thousand": 10**3, "million": 10**6, "billion": 10**9, "trillion": 10**12},
        money={"$": ("dollar", "dollars", "cent", "cents"), "€": ("euro", "euros", "cent", "cents"),
               "£": ("pound", "pounds", "penny", "pence")},
        units={"km/h": "kilometres per hour", "km": "kilometres", "kg": "kilograms", "mg": "milligrams",
               "ml": "millilitres", "cm": "centimetres", "mm": "millimetres", "g": "grams", "m": "metres",
               "l": "litres", "h": "hours", "min": "minutes"},
        months="january february march april may june july august september october november december".split(),
        ord_rx=r"(?<![\w.,])(\d+)(?:st|nd|rd|th)\b",
        date=lambda d, m, y: "%s %s, %s" % (m, d, y)),
    "es": dict(
        whisper="es", say_voice="Mónica", dec=",", thou=".", point="coma", minus="menos", percent="por ciento",
        rng="a", over="sobre", and_=("y",), oh="cero", oclock="en punto", degrees="grados",
        scales={"K": "mil", "M": "millones", "B": "mil millones"},
        scale_words={"mil": 10**3, "millón": 10**6, "millon": 10**6, "millones": 10**6, "billón": 10**12,
                     "billon": 10**12, "billones": 10**12},
        money={"$": ("dólar", "dólares", "centavo", "centavos"), "€": ("euro", "euros", "céntimo", "céntimos"),
               "£": ("libra", "libras", "penique", "peniques")},
        units={"km/h": "kilómetros por hora", "km": "kilómetros", "kg": "kilogramos", "mg": "miligramos",
               "ml": "mililitros", "cm": "centímetros", "mm": "milímetros", "g": "gramos", "m": "metros",
               "l": "litros", "h": "horas", "min": "minutos"},
        months="enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(),
        ord_rx=r"(?<![\w.,])(\d+)\.?[ºª°](?![CF])",
        date=lambda d, m, y: "%s de %s de %s" % (d, m, y)),
}
ES_ORD = "primero segundo tercero cuarto quinto sexto séptimo octavo noveno décimo".split()


class Lang:
    def __init__(self, code):
        self.code = code
        c = self.c = CFG[code]
        self.whisper, self.say_voice = c["whisper"], c["say_voice"]
        thou = "[%s  ]" % re.escape(c["thou"])
        self.INT = r"(?:\d{1,3}(?:%s\d{3})+(?!\d)|\d{1,3}(?: \d{3}){2,}(?!\d)|\d+)" % thou
        self.NUM = self.INT + r"(?:%s\d+)?" % re.escape(c["dec"])
        n, cur = self.NUM, "[$€£]"
        scale = r"(?:\s?(?P<%%s>[KMB]\b|%s))?" % "|".join(r"\s%s\b" % w for w in c["scale_words"])
        units = "|".join(re.escape(u) for u in c["units"])
        self.rx = re.compile("|".join([
            r"(?P<phone>\+\d[\d \-()]{6,}\d)",
            r"(?P<iso>\b(?P<y>\d{4})-(?P<mo>\d{2})-(?P<d>\d{2})\b)",
            r"(?P<time>\b(?P<hh>\d{1,2}):(?P<mm>\d{2})(?::(?P<ss>\d{2}))?\b)",
            r"(?P<ver>\b%s\d+(?:\.\d+){2,}\b)" % (r"(?!\d{1,3}(?:\.\d{3})+\b)" if code == "es" else ""),
            r"(?P<money1>(?P<c1>%s)\s?(?P<n1>%s)%s)" % (cur, n, scale % "s1"),
            r"(?P<money2>(?P<n2>%s)%s\s?(?P<c2>%s))" % (n, scale % "s2", cur),
            r"(?P<range>(?P<ra>%s)\s?[–—-]\s?(?P<rb>%s)(?P<rp>\s?%%)?(?=[\s.,;]|$))" % (n, n),
            r"(?P<pct>(?P<np>%s)\s?%%)" % n,
            r"(?P<temp>(?P<nt>%s)\s?°\s?(?P<cf>[CF])\b)" % n,
            r"(?P<ord>%s)" % c["ord_rx"],
            r"(?P<frac>(?<![\w/])(?P<fa>\d+)/(?P<fb>\d+)(?![\w/]))",
            r"(?P<unit>(?P<nu>%s)\s?(?P<u>%s)\b)" % (n, units),
            r"(?P<num>%s)" % n,
        ]))
        self._lex()

    # ---------- numbers -> words
    def w(self, n):
        s = num2words(int(n), lang=self.code).replace(",", "")
        return s.replace(" and ", " ") if self.code == "en" else s

    def digits(self, s):
        return " ".join(self.w(ch) for ch in s if ch.isdigit())

    def split(self, s):
        ip, _, fr = s.partition(self.c["dec"]) if self.c["dec"] in s else (s, "", "")
        return re.sub(r"\D", "", ip), fr

    def number(self, s, mode="words", noun=False):
        ip, fr = self.split(s)
        if mode == "digits":
            return self.digits(ip) + ((" %s %s" % (self.c["point"], self.digits(fr))) if fr else "")
        out = self.digits(ip) if len(ip) > 1 and ip[0] == "0" else self.w(ip)
        if fr:
            return "%s %s %s" % (out, self.c["point"], self.digits(fr))
        if noun and self.code == "es" and out.endswith("uno"):          # un euro, veintiún euros
            fem = isinstance(noun, str) and noun.split()[0].rstrip("s").endswith("a")
            out = out[:-3] + ("una" if fem else "ún" if out.endswith("veintiuno") else "un")
        return out

    def _sub(self, m, mode):
        c, g = self.c, m.groupdict()
        num = lambda s, noun=False: self.number(s, mode, noun)
        if g["phone"]:
            return ("plus " if self.code == "en" else "más ") + self.digits(g["phone"])
        if g["iso"]:
            month = c["months"][int(g["mo"]) - 1]
            return c["date"](num(str(int(g["d"]))), month.capitalize() if self.code == "en" else month, num(g["y"]))
        if g["time"]:
            parts = [num(str(int(g["hh"])))]
            for x in (g["mm"], g["ss"]):
                if x is None:
                    continue
                if x == "00" and x is g["mm"] and g["ss"] is None:
                    parts.append(c["oclock"])
                else:
                    parts.append(("%s %s" % (c["oh"], num(x[1]))) if x[0] == "0" else num(x))
            return " ".join(parts)
        if g["ver"]:
            return (" %s " % ("point" if self.code == "en" else "punto")).join(num(p) for p in g["ver"].split("."))
        if g["money1"] or g["money2"]:
            k = "1" if g["money1"] else "2"
            one, many, cent, cents = c["money"][g["c" + k]]
            ip, fr = self.split(g["n" + k])
            sc = g["s" + k]
            if sc:
                word = c["scales"].get(sc) or sc.strip()
                return "%s %s %s%s" % (num(g["n" + k]), word, "de " if self.code == "es" and word != "mil" else "", many)
            if fr and len(fr) <= 2 and mode != "digits":
                cc = (fr + "0")[:2]
                return "%s %s %s %s %s" % (num(ip, many), one if int(ip) == 1 else many, c["and_"][0],
                                           num(str(int(cc)), cents), cent if int(cc) == 1 else cents)
            return "%s %s" % (num(g["n" + k], many), one if ip.lstrip("0") == "1" and not fr else many)
        if g["range"]:
            return "%s %s %s%s" % (num(g["ra"]), c["rng"], num(g["rb"]), (" " + c["percent"]) if g["rp"] else "")
        if g["pct"]:
            return "%s %s" % (num(g["np"]), c["percent"])
        if g["temp"]:
            return "%s %s %s" % (num(g["nt"], True), c["degrees"], {"C": "Celsius", "F": "Fahrenheit"}[g["cf"]])
        if g["ord"]:
            n = int(re.match(r"\d+", g["ord"]).group(0))
            if mode == "digits":
                return self.digits(str(n))
            if self.code == "en":
                return num2words(n, lang="en", to="ordinal").replace(",", "").replace(" and ", " ")
            if not 1 <= n <= 10:
                return self.w(n)
            o = ES_ORD[n - 1]
            if g["ord"].endswith("ª"):
                return o[:-1] + "a"
            return o[:-1] if n in (1, 3) and re.match(r" [a-záéíóúñ]", m.string[m.end():m.end() + 2]) else o   # tercer piso
        if g["frac"]:
            return "%s %s %s" % (num(g["fa"]), c["over"], num(g["fb"]))
        if g["unit"]:
            u = c["units"][g["u"]]
            if self.split(g["nu"]) == ("1", ""):                           # one hour, una hora stays plural-free
                first, _, rest = u.partition(" ")
                u = first[:-1] + (" " + rest if rest else "")
            return "%s %s" % (num(g["nu"], u), u)
        return num(g["num"])

    def normalize(self, text, mode="words"):
        text = re.sub(r"(?<![\w.,])[−-](?=\s?\d)", self.c["minus"] + " ", text)
        text = re.sub(r"(?<=[A-Za-zÁÉÍÓÚÑáéíóúñ])(?=\d)", " ", text)       # Q3 -> Q 3
        spans = []

        def sub(m):
            out = self._sub(m, mode)
            spans.append({"src": m.group(0), "spoken": out})
            return out
        return re.sub(r"\s+", " ", self.rx.sub(sub, text)).strip(), spans

    def split_sentences(self, text):
        return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡\d])", " ".join(text.split())) if s.strip()]

    def careful(self, spoken):
        words = "|".join(self.c["scale_words"])
        return re.sub(r"\b(%s) (?=([a-záéíóúñ]+))" % words,
                      lambda m: m.group(1) + (", " if m.group(2) in self.LEX else " "), spoken)

    def clean_heard(self, heard):
        if self.code == "en":      # a recogniser may write an English decimal with a comma: 1,5 billion
            heard = re.sub(r"(?<![\d,.])(\d+),(\d{1,2})(?![\d,])", r"\1.\2", heard)
        return heard

    # ---------- words -> numbers
    def _lex(self):
        L = self.LEX = {}
        for n in list(range(0, 30)) + list(range(30, 100, 10)):
            L[self.w(n)] = n
        if self.code == "en":
            for n in list(range(1, 20)) + list(range(20, 100, 10)):
                L[num2words(n, lang="en", to="ordinal")] = n
            L.update({"hundred": "H", "hundredth": "H", "oh": 0, "thousandth": "S3", "millionth": "S6"})
        else:
            for n in range(100, 1000, 100):
                L[self.w(n)] = n
            L.update({"ciento": 100, "veintiún": 21, "veintiun": 21, "veintiuna": 21,
                      "primer": 1, "primera": 1, "tercer": 3})
            for i, o in enumerate(ES_ORD, 1):
                L[o] = i
                L[o[:-1] + "a"] = i
        for wd, v in self.c["scale_words"].items():
            L[wd] = "S%d" % (len(str(v)) - 1)
        for wd in list(L):                                              # accent-free spellings from a recogniser
            L.setdefault(_plain(wd), L[wd])
        self.MONTHS = {m: i for i, m in enumerate(self.c["months"], 1)}
        self.POINT = {self.c["point"], "point", "punto"} if self.code == "es" else {"point"}
        self.MINUS = {self.c["minus"]}
        # «un», «una» are also articles: they count as 1 only before a scale word or a counted noun
        self.ONE = {"un", "una"} if self.code == "es" else set()
        self.COUNTED = {x.split()[0] for x in self.c["units"].values()} | {"grado", "euro", "dólar", "dolar", "libra",
                        "céntimo", "centimo", "centavo", "penique", "kilómetro", "kilogramo", "litro", "metro",
                        "hora", "minuto", "gramo", "miligramo"} | set(self.c["scale_words"])

    def values(self, text):
        out, toks = [], re.findall(r"[a-záéíóúüñ']+|\d+", text.lower().replace("-", " "))
        st = {"total": 0, "cur": 0, "have": False, "closed": False}

        def flush():
            if st["have"]:
                out.append(str(st["total"] + st["cur"]))
            st.update(total=0, cur=0, have=False, closed=False)
        i = 0
        while i < len(toks):
            t = toks[i]
            i += 1
            v = self.LEX.get(t, self.LEX.get(_plain(t)))
            if t.isdigit():
                flush(); out.append(str(int(t))); continue
            if t in self.ONE:
                v = 1 if i < len(toks) and (toks[i] in self.COUNTED or toks[i].rstrip("s") in self.COUNTED) else None
            if t == "por" and i < len(toks) and toks[i] == "ciento":
                flush(); i += 1; continue
            if t in self.MONTHS:
                flush(); out.append("M%d" % self.MONTHS[t]); continue
            if t in self.MINUS:
                flush(); out.append("-"); continue
            if t in self.POINT and st["have"]:
                frac = ""
                while i < len(toks) and isinstance(self.LEX.get(toks[i]), int) and self.LEX[toks[i]] < 10:
                    frac += str(self.LEX[toks[i]]); i += 1
                if frac:
                    out.append("%d.%s" % (st["total"] + st["cur"], frac))
                    st.update(total=0, cur=0, have=False, closed=False)
                continue
            if v is None:
                if t in self.c["and_"] and st["have"] and not st["closed"]:
                    continue
                flush(); continue
            if v == "H":
                if st["have"] and 0 < st["cur"] < 10 and not st["closed"]:
                    st["cur"] *= 100
                else:
                    flush(); st.update(cur=100, have=True)
                continue
            if isinstance(v, str):                                      # scale word
                s = 10 ** int(v[1:])
                if st["closed"]:
                    flush()
                if st["have"] and st["total"] and st["total"] < s:
                    st["total"] = (st["total"] + st["cur"]) * s
                else:
                    st["total"] += (st["cur"] or 1) * s
                st.update(cur=0, have=True)
                continue
            cur = st["cur"]
            clash = (st["closed"] or v == 0 or (v < 10 and cur % 10) or (v < 10 and 10 <= cur % 100 < 20)
                     or (10 <= v < 100 and cur % 100) or (v >= 100 and cur % 1000))
            if st["have"] and clash:
                flush()
            st["cur"] += v
            st["have"] = True
            st["closed"] = v == 0
        flush()
        return out

    @staticmethod
    def flat(vals):
        return "".join(vals)


def _plain(w):
    return w.translate(str.maketrans("áéíóúü", "aeiouu"))
