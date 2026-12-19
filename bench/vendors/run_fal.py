"""Raw cloud voices on the same phrases: each engine gets the text with digits, we check what is heard.
Usage: FAL_KEY=... python bench/vendors/run_fal.py out/vendors      (needs whisper-cli, see README)
Costs a few cents: 30 short phrases per engine."""
import json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, ".")
from precision_tts import normalize, compare
from precision_tts.backends import asr

ENGINES = {
    "elevenlabs-v4": ("elevenlabs/tts/eleven-v4", lambda t: {"text": t, "language_code": "ru"}),
    "gemini-3.8-flash-tts": ("google/gemini-3.8-flash-tts", lambda t: {"prompt": t}),
    "xai-tts-v1": ("xai/tts/v1", lambda t: {"text": t}),
}
OUT = sys.argv[1]
KEY = os.environ["FAL_KEY"]
src = [l.strip() for l in open("bench/cases_ru.txt", encoding="utf-8") if l.strip()]


def synth(job):
    name, i, text = job
    path = os.path.join(OUT, name, "c%02d" % i)
    done = [f for f in os.listdir(os.path.dirname(path)) if f.startswith("c%02d." % i)]
    if done:
        return os.path.join(OUT, name, done[0])
    ep, body = ENGINES[name]
    req = urllib.request.Request("https://fal.run/" + ep, data=json.dumps(body(text)).encode(),
                                 headers={"Authorization": "Key " + KEY, "Content-Type": "application/json"})
    try:
        url = json.load(urllib.request.urlopen(req, timeout=180))["audio"]["url"]
        ext = os.path.splitext(url.split("?")[0])[1] or ".mp3"
        urllib.request.urlretrieve(url, path + ext)
        return path + ext
    except Exception as e:
        return "ERR %s" % (getattr(e, "read", lambda: b"")().decode()[:200] or e)


res = {}
for name in ENGINES:
    os.makedirs(os.path.join(OUT, name), exist_ok=True)
    with ThreadPoolExecutor(4) as ex:
        files = list(ex.map(synth, [(name, i, s) for i, s in enumerate(src, 1)]))
    rows = []
    for s, f in zip(src, files):
        if f.startswith("ERR"):
            rows.append({"src": s, "error": f}); continue
        heard = asr(f)
        v, exp, got = compare(normalize(s)[0], heard)
        rows.append({"src": s, "heard": heard, "verdict": v, "expected": exp, "got": got})
    res[name] = rows
    ok = sum(r.get("verdict") in ("exact", "same digits") for r in rows)
    print("%-22s %d/%d heard right, %d request errors" % (name, ok, len(rows), sum("error" in r for r in rows)), flush=True)
    json.dump(res, open(os.path.join(OUT, "vendors.json"), "w"), ensure_ascii=False, indent=1)
