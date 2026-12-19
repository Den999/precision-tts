"""Run from the repo root: python tests/test_numbers.py   (no audio needed, a few seconds)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import random
from precision_tts.lang.ru_numbers import CASES, cardinal, ordinal, decimal, values
from precision_tts.lang.ru_rules import normalize

random.seed(7)
n = bad = 0
for k in (2, 3, 4, 6, 9, 12, 15):                       # number -> words -> number, every case and gender
    for _ in range(4000):
        x = random.randint(0, 10 ** k)
        for g in "mfn":
            for c in CASES:
                n += 1
                bad += values(cardinal(x, g, c)) != [str(x)]
for x in range(3000):
    for g in ("m", "f", "n", "pl"):
        for c in CASES:
            n += 1
            bad += values(ordinal(x, g, c)) != [str(x)]
for _ in range(30000):
    i, k = random.randint(0, 10 ** 6), random.randint(1, 6)
    f = str(random.randint(0, 10 ** k - 1)).zfill(k)
    n += 1
    dictated = len(f) > 3 or (len(f) == 3 and f[0] == "0")
    bad += values(decimal(str(i), f, random.choice(CASES))) != ([str(i)] + list(f) if dictated else ["%d.%s" % (i, f)])
print("round trip: %d checks, %d wrong" % (n, bad))

GOLD = {
    "Пришло более 237 000 человек.": "Пришло более двухсот тридцати семи тысяч человек.",
    "Он ушёл с 21 стола.": "Он ушёл с двадцати одного стола.",
    "Счёт на 17 849,35 € оплачен.": "Счёт на семнадцать тысяч восемьсот сорок девять евро тридцать пять центов оплачен.",
    "Встреча состоится 04.03.2027 в 17:45.": "Встреча состоится четвёртого марта две тысячи двадцать седьмого года в семнадцать часов сорок пять минут.",
    "Прибыль упала на −12,75% за квартал.": "Прибыль упала на минус двенадцать целых семьдесят пять сотых процента за квартал.",
    "Доля составила 7/13 от общего числа.": "Доля составила семь тринадцатых от общего числа.",
    "Доза препарата 0,025 мг в сутки.": "Доза препарата ноль запятая ноль два пять миллиграмма в сутки.",
    "Номер партии 00084721.": "Номер партии ноль ноль ноль, восемь четыре семь, два один.",
    "Сдать отчёт нужно к 1 января 2027 года.": "Сдать отчёт нужно к первому января две тысячи двадцать седьмого года.",
    "Статья о 5 городах и 21 стране.": "Статья о пяти городах и двадцати одной стране.",
    "Он владеет 3 компаниями.": "Он владеет тремя компаниями.",
    "Отчёт за 3 квартал 2026 года.": "Отчёт за третий квартал две тысячи двадцать шестого года.",
    "Число Авогадро равно 6,022 × 10²³.": "Число Авогадро равно шесть запятая ноль два два умножить на десять в двадцать третьей степени.",
    "Бюджет вырос до $2,5 млн.": "Бюджет вырос до двух целых пяти десятых миллиона долларов.",
    "Мы работаем с 2020 по 2025 год.": "Мы работаем с две тысячи двадцатого по две тысячи двадцать пятый год.",
    "Заказ № 1045 на 1 500 руб. доставлен.": "Заказ номер тысяча сорок пять на тысячу пятьсот рублей доставлен.",
}
wrong = [(s, normalize(s)[0]) for s, w in GOLD.items() if normalize(s)[0] != w]
for s, got in wrong:
    print("GOLD FAIL:", s, "->", got)
print("gold: %d phrases, %d wrong" % (len(GOLD), len(wrong)))
sys.exit(1 if bad or wrong else 0)
