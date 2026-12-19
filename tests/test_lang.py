"""English and Spanish without audio: python tests/test_lang.py
1. round trip: number -> words -> number, for whole numbers, decimals and digit strings
2. gold: phrases whose values must come out exactly"""
import os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from precision_tts import get, compare

GOLD = {
    "en": [("The company made $2,345,678 in 2025.", ["2345678", "2025"]),
           ("Invoice for €17,849.35 was paid on 2027-03-04 at 17:45.", ["17849", "35", "M3", "4", "2027", "17", "45"]),
           ("Profit fell by −12.75% in Q3.", ["-", "12.75", "3"]),
           ("Dose 0.025 mg, stored from −3 to 8 °C.", ["0.025", "-", "3", "8"]),
           ("Discount 10-15% until December 31.", ["10", "15", "M12", "31"]),
           ("It is on the 21st floor, batch 00731.", ["21", "0", "0", "7", "3", "1"]),
           ("Revenue reached 999,999,999,999 dollars.", ["999999999999"]),
           ("Price is $1,001, not $2,000.", ["1001", "2000"])],
    "es": [("La empresa ganó 2.345.678 $ en 2025.", ["2345678", "2025"]),
           ("La factura de 17.849,35 € se pagó el 2027-03-04 a las 17:45.", ["17849", "35", "4", "M3", "2027", "17", "45"]),
           ("El beneficio cayó un −12,75 % en el trimestre.", ["-", "12.75"]),
           ("Dosis 0,025 mg, entre −3 y 8 °C.", ["0.025", "-", "3", "8"]),
           ("Descuento del 10-15 % hasta el 31 de diciembre.", ["10", "15", "31", "M12"]),
           ("Cuesta 21 € y el otro 1 €, o 21 £ en 1 h.", ["21", "1", "21", "1"]),
           ("Los ingresos llegaron a 999.999.999.999 euros.", ["999999999999"]),
           ("Hay una casa y un perro, y 1.001 libros.", ["1001"])],
}
random.seed(7)
nums = list(range(0, 2001)) + [10 ** k for k in range(4, 13)] + [random.randrange(10 ** random.randrange(4, 13)) for _ in range(20000)]
total = wrong = 0
for code in ("en", "es"):
    L = get(code)
    for n in nums:
        total += 1
        if L.values(L.w(n)) != [str(n)]:
            wrong += 1
            if wrong < 6: print("ROUND", code, n, L.w(n), L.values(L.w(n)))
    for _ in range(3000):
        a, b = random.randrange(10 ** 6), "%0*d" % (random.randrange(1, 5), random.randrange(10 ** 3))
        src = "%d%s%s" % (a, L.c["dec"], b)
        total += 1
        if L.values(L.normalize(src)[0]) != ["%d.%s" % (a, b)]:
            wrong += 1
            if wrong < 6: print("DEC", code, src, L.normalize(src)[0], L.values(L.normalize(src)[0]))
print("round trip: %d checks, %d wrong" % (total, wrong))
bad = 0
for code, cases in GOLD.items():
    L = get(code)
    for src, want in cases:
        spoken = L.normalize(src)[0]
        got = L.values(spoken)
        again = compare(spoken, src, lang=code)[0]            # a recogniser that writes the digits back
        if got != want or again != "exact" or any(ch.isdigit() for ch in spoken):
            bad += 1
            print("GOLD", code, src, "\n   ", spoken, "\n   ", got, again)
print("gold: %d phrases, %d wrong" % (sum(map(len, GOLD.values())), bad))
sys.exit(1 if wrong or bad else 0)
