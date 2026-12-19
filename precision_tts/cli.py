"""python -m precision_tts <command>

  words "текст"                      only the text step: numbers -> exact words (no audio)
  speak "текст" -o out/demo          rules -> voice -> recogniser -> value check -> retry ladder -> final.mp3
  check audio.wav "исходный текст"   audio from ANY TTS: were the numbers heard right? (exit 1 if not)
  bench bench/cases_ru.txt -o out/b  every line twice: raw digits to the voice vs the full pipeline
  score out/b/bench.json [--md]      re-score a bench run without new audio
"""
import argparse, json, os, subprocess, sys, time

from .backends import tts, asr, backend, FFMPEG
from .check import compare
from .lang import LANGS, detect, get


def pick(a, text):
    return detect(text) if a.lang == "auto" else a.lang


def speak_sentence(src, base, log, lang="ru"):
    """Returns the wav to use. Ladder: normal -> again -> careful -> digit by digit -> NOT VERIFIED."""
    L = get(lang)
    spoken, spans = L.normalize(src)
    rec = {"src": src, "spoken": spoken, "numbers": [s["src"] for s in spans], "attempts": []}
    log.append(rec)
    if not L.values(spoken):
        wav = base + "_a1.wav"
        tts(spoken, wav, lang)
        rec.update(status="no numbers", wav=wav)
        return wav
    ladder = [("normal", spoken), ("again", spoken), ("careful", L.careful(spoken)),
              ("digits", L.normalize(src, mode="digits")[0])]
    for i, (how, text) in enumerate(ladder, 1):
        wav = "%s_a%d.wav" % (base, i)
        t = time.time()
        tts(text, wav, lang)
        t_tts = time.time() - t
        t = time.time()
        heard = asr(wav, lang)
        verdict, exp, got = compare(text, heard, how == "digits", lang)
        rec["attempts"].append({"how": how, "text": text, "heard": heard, "verdict": verdict, "expected": exp,
                                "got": got, "tts_s": round(t_tts, 1), "asr_s": round(time.time() - t, 1)})
        print("  [%s] %s | heard: %s" % (verdict, how, heard), flush=True)
        if verdict != "MISMATCH":
            rec.update(status="verified" if i == 1 else "verified after %s" % how, wav=wav)
            return wav
    rec.update(status="NOT VERIFIED", wav=base + "_a1.wav")
    return rec["wav"]


def concat(wavs, out):
    lst = out + ".txt"
    with open(lst, "w") as f:
        f.writelines("file '%s'\n" % os.path.abspath(w) for w in wavs)
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:a", "libmp3lame",
                    "-b:a", "128k", out], check=True)
    os.remove(lst)


def cmd_words(a):
    text = open(a.file, encoding="utf-8").read() if a.file else a.text or sys.stdin.read()
    print(get(pick(a, text)).normalize(text, "digits" if a.digits else "words")[0])


def cmd_speak(a):
    os.makedirs(a.out, exist_ok=True)
    text = open(a.file, encoding="utf-8").read() if a.file else a.text
    lang = pick(a, text)
    print("voice backend: %s, language: %s" % (backend(), lang), flush=True)
    log, wavs = [], []
    for n, s in enumerate(get(lang).split_sentences(text), 1):
        print("%d. %s" % (n, s), flush=True)
        wavs.append(speak_sentence(s, os.path.join(a.out, "s%02d" % n), log, lang))
    concat(wavs, os.path.join(a.out, "final.mp3"))
    json.dump(log, open(os.path.join(a.out, "report.json"), "w"), ensure_ascii=False, indent=1)
    bad = [r for r in log if r["status"] == "NOT VERIFIED"]
    print("done: %d sentences, %d not verified -> %s" % (len(log), len(bad), os.path.join(a.out, "final.mp3")))
    sys.exit(1 if bad else 0)


def cmd_check(a):
    lang = pick(a, a.text)
    spoken = get(lang).normalize(a.text)[0]
    heard = asr(a.audio, lang)
    verdict, exp, got = compare(spoken, heard, lang=lang)
    print("%s\n  expected: %s\n  heard:    %s\n  text:     %s" % (verdict, exp, got, heard))
    sys.exit(1 if verdict == "MISMATCH" else 0)


def cmd_bench(a):
    os.makedirs(a.out, exist_ok=True)
    rows = []
    lines = [l.strip() for l in open(a.file, encoding="utf-8") if l.strip()]
    lang = pick(a, " ".join(lines))
    for n, src in enumerate(lines, 1):
        print("%d. %s" % (n, src), flush=True)
        spoken = get(lang).normalize(src)[0]
        row = {"src": src, "spoken": spoken, "lang": lang}
        raw = os.path.join(a.out, "c%02d_raw.wav" % n)           # the voice model reads the digits by itself
        tts(src, raw, lang)
        heard = asr(raw, lang)
        verdict, exp, got = compare(spoken, heard, lang=lang)
        row["raw"] = {"heard": heard, "verdict": verdict, "expected": exp, "got": got}
        print("  raw model: [%s] %s" % (verdict, heard), flush=True)
        log = []
        speak_sentence(src, os.path.join(a.out, "c%02d_p" % n), log, lang)
        row["pipeline"] = log[0]
        rows.append(row)
        json.dump(rows, open(os.path.join(a.out, "bench.json"), "w"), ensure_ascii=False, indent=1)
    cmd_score(argparse.Namespace(file=os.path.join(a.out, "bench.json"), md=False))


def cmd_score(a):
    rows = json.load(open(a.file, encoding="utf-8"))
    lang = rows[0].get("lang", "ru")
    ok = lambda e, h: compare(e, h, lang=lang)[0] != "MISMATCH"
    raw = [ok(r["spoken"], r["raw"]["heard"]) for r in rows]
    first = [ok(r["pipeline"]["attempts"][0]["text"], r["pipeline"]["attempts"][0]["heard"]) for r in rows]
    final = [any(ok(x["text"], x["heard"]) for x in r["pipeline"]["attempts"]) for r in rows]
    n = len(rows)
    print("phrases: %d\nraw model reads the digits:      %d/%d\nrules + model, first attempt:    %d/%d\n"
          "rules + check + retry ladder:    %d/%d" % (n, sum(raw), n, sum(first), n, sum(final), n))
    if a.md:
        print("\n| # | Phrase | Raw model | Heard without rules | With rules |\n|---|---|---|---|---|")
        for i, r in enumerate(rows):
            print("| %d | %s | %s | %s | %s |" % (i + 1, r["src"], "ok" if raw[i] else "WRONG",
                                               r["raw"]["heard"].replace("|", "/"), "ok" if first[i] else "WRONG"))


def main():
    ap = argparse.ArgumentParser(prog="precision_tts", description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("words"); p.add_argument("text", nargs="?"); p.add_argument("-f", "--file"); p.add_argument("--digits", action="store_true"); p.set_defaults(fn=cmd_words)
    p = sub.add_parser("speak"); p.add_argument("text", nargs="?"); p.add_argument("-f", "--file"); p.add_argument("-o", "--out", default="out/demo"); p.set_defaults(fn=cmd_speak)
    p = sub.add_parser("check"); p.add_argument("audio"); p.add_argument("text"); p.set_defaults(fn=cmd_check)
    p = sub.add_parser("bench"); p.add_argument("file"); p.add_argument("-o", "--out", default="out/bench"); p.set_defaults(fn=cmd_bench)
    p = sub.add_parser("score"); p.add_argument("file"); p.add_argument("--md", action="store_true"); p.set_defaults(fn=cmd_score)
    for sp in sub.choices.values():
        sp.add_argument("--lang", default="auto", choices=("auto",) + LANGS, help="default: guess from the text")
    a = ap.parse_args()
    a.fn(a)
