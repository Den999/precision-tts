"""Pluggable voice and recogniser. Nothing here knows about numbers.

Voice (env PTTS_TTS):
  mlx   local neural voice through mlx-audio (Apple Silicon). PTTS_MODEL = HF repo or local folder,
        optional PTTS_REF_AUDIO + PTTS_REF_TEXT to clone a reference voice.
  say   the built-in macOS voice (no install, good for a first run): PTTS_SAY_VOICE, default by language.
  http  any server with POST {text, lang, out} -> wav file: PTTS_TTS_URL.
  cmd   any command line TTS: PTTS_TTS_CMD with {text} and {out}, e.g. 'piper -m ru.onnx -f {out} <<< {text}'.
Default: http if PTTS_TTS_URL is set, else mlx if mlx-audio is installed, else say.

Recogniser: whisper.cpp (`whisper-cli`), model file from PTTS_WHISPER_MODEL
(default ~/.cache/precision-tts/ggml-large-v3-turbo.bin). It never sees the expected text.
"""
import json, os, shlex, shutil, subprocess, sys, urllib.error, urllib.request

FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
WHISPER = shutil.which("whisper-cli") or "/opt/homebrew/bin/whisper-cli"
WHISPER_MODEL = os.path.expanduser(os.environ.get("PTTS_WHISPER_MODEL", "~/.cache/precision-tts/ggml-large-v3-turbo.bin"))
_mlx = {}


def backend():
    b = os.environ.get("PTTS_TTS")
    if b:
        return b
    if os.environ.get("PTTS_TTS_URL"):
        return "http"
    try:
        import mlx_audio  # noqa: F401
        return "mlx"
    except Exception:
        return "say"


def _tts_mlx(text, wav, lang):
    import numpy as np
    from mlx_audio.audio_io import write as audio_write
    from mlx_audio.tts.utils import load_model
    if "model" not in _mlx:
        _mlx["model"] = load_model(model_path=os.path.expanduser(
            os.environ.get("PTTS_MODEL", "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit")))
    kw = {}
    ref = os.environ.get("PTTS_REF_AUDIO")
    if ref:
        kw = {"ref_audio": os.path.expanduser(ref), "ref_text": os.environ.get("PTTS_REF_TEXT", "")}
    audio, rate = [], 24000
    for r in _mlx["model"].generate(text=text, lang_code=lang, verbose=False, **kw):
        if r.audio.size:
            audio.append(np.array(r.audio))
            rate = r.sample_rate
    audio.append(np.zeros(int(rate * 0.25), dtype=np.float32))
    audio_write(wav, np.concatenate(audio), rate, format="wav")


def _tts_say(text, wav, lang):
    aiff = wav[:-4] + ".aiff"
    from .lang import get
    subprocess.run(["say", "-v", os.environ.get("PTTS_SAY_VOICE") or get(lang).say_voice, "-o", aiff, text], check=True)
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", aiff, "-ar", "24000", "-ac", "1", wav], check=True)
    os.remove(aiff)


def _tts_http(text, wav, lang):
    req = urllib.request.Request(os.environ["PTTS_TTS_URL"],
                                 data=json.dumps({"text": text, "lang": lang, "out": wav}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=900).read()
    except urllib.error.HTTPError as e:
        sys.exit("TTS server: %s" % e.read().decode()[:300])


def _tts_cmd(text, wav, lang):
    cmd = os.environ["PTTS_TTS_CMD"].replace("{text}", shlex.quote(text)).replace("{out}", shlex.quote(wav))
    subprocess.run(cmd, shell=True, check=True)


def tts(text, wav, lang="ru"):
    """Speak ready words into a wav file. The text must already contain no digits."""
    wav = os.path.abspath(wav)
    {"mlx": _tts_mlx, "say": _tts_say, "http": _tts_http, "cmd": _tts_cmd}[backend()](text, wav, lang)
    return wav


def asr(audio, lang="ru"):
    """What a listener hears, as text."""
    if not os.path.exists(WHISPER_MODEL):
        sys.exit("Whisper model not found: %s (run ./run.sh once, or set PTTS_WHISPER_MODEL)" % WHISPER_MODEL)
    w16 = os.path.splitext(os.path.abspath(audio))[0] + ".16k.wav"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", audio, "-ar", "16000", "-ac", "1", w16], check=True)
    r = subprocess.run([WHISPER, "-m", WHISPER_MODEL, "-l", lang, "-nt", "-np", "-f", w16], capture_output=True, text=True)
    os.remove(w16)
    return " ".join(r.stdout.split())
