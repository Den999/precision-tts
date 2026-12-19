#!/bin/bash
# One command: ./run.sh            -> sets up a local venv, runs the offline tests, speaks the demo with checks
#              ./run.sh "any text"  -> speaks your text (language guessed, or PTTS_LANG=en|es|ru)
#              ./run.sh bench en    -> raw model vs pipeline on bench/cases_en.txt (en, es, ru)
# First run with no neural voice installed uses the built-in macOS voice, so it works at once.
# For the neural voice (Apple Silicon): pip install mlx-audio inside .venv, or PTTS_NEURAL=1 ./run.sh
set -e
cd "$(dirname "$0")"
for t in ffmpeg whisper-cli; do
  command -v $t >/dev/null || { echo "Missing $t. Install: brew install ffmpeg whisper-cpp"; exit 1; }
done
if [ ! -d .venv ]; then
  PY=$(command -v python3.12 || command -v python3.11 || command -v python3)
  "$PY" -m venv .venv
  .venv/bin/pip -q install --upgrade pip
  .venv/bin/pip -q install num2words pymorphy3
fi
if [ -n "$PTTS_NEURAL" ] && ! .venv/bin/python -c "import mlx_audio" 2>/dev/null; then
  .venv/bin/pip -q install mlx-audio
fi
M="${PTTS_WHISPER_MODEL:-$HOME/.cache/precision-tts/ggml-large-v3-turbo.bin}"
if [ ! -f "$M" ]; then
  echo "Downloading the Whisper model (1.6 GB, once) to $M"
  mkdir -p "$(dirname "$M")"
  curl -L --fail -C - -o "$M" https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo.bin
fi
export PTTS_WHISPER_MODEL="$M"
.venv/bin/python tests/test_lang.py
.venv/bin/python tests/test_ru.py
L="${PTTS_LANG:-auto}"
case "$1" in
  "")    .venv/bin/python -m precision_tts speak -f bench/demo_en.txt -o out/demo --lang en ;;
  bench) .venv/bin/python -m precision_tts bench "bench/cases_${2:-en}.txt" -o "out/bench_${2:-en}" --lang "${2:-en}" ;;
  *)     .venv/bin/python -m precision_tts speak "$1" -o out/speak --lang "$L" ;;
esac
