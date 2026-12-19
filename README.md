# Precision TTS

Local text-to-speech that re-listens to every number it says. English, Spanish and Russian.

Neural voices sound great and still say the wrong amount. This repo splits the job in three:

1. **Rules write the words.** Numbers, money, dates, time, percents, decimals, phone numbers, codes, units and ordinals are turned into exact words by deterministic code, per language.
2. **A neural voice only pronounces.** It never sees a digit. Any TTS works; the default is Qwen3-TTS through mlx-audio on a Mac.
3. **A recogniser checks the values.** Whisper hears the audio with no hint, the heard text is parsed back into numbers, and the numbers are compared with the source by value, not by wording. On a mismatch the sentence is spoken again, then slower, then digit by digit. If nothing passes, it is marked `NOT VERIFIED` instead of being shipped silently.

Built by Daniil Parokonnyy at [D2D Studio](https://d2d.studio).

## Before and after

Same local voice model in every row (Qwen3-TTS 1.7B Base, 8-bit), judged by Whisper large-v3-turbo on values. "Raw" means the voice gets the text with digits.

| Language | Phrases | Raw model | Rules, first attempt | Rules + check + retries |
|---|---|---|---|---|
| English | [25](bench/cases_en.txt) | 22 | 24 | 25 |
| Spanish | [25](bench/cases_es.txt) | 16 | 23 | 24, 1 marked not verified |
| Russian | [30](bench/cases_ru.txt) | 17 | 30 | 30 |

What the raw model said (full tables in [bench/](bench/)):

| Text | Heard without rules |
|---|---|
| The loan is £12,400.50 at 4.75% | «£12,450 at 4.75%» |
| Revenue reached 999,999,999,999 dollars | «999,099 secles $999,999» |
| La dosis es de 0,025 mg al día | «0,25 mg al día» |
| El número de lote es 00084721 | «184721» |
| La temperatura bajó a −3 °C | «3 grados» |
| Компания заработала 2 345 678 долларов | «245,607, зёть 8 долларов» |
| Бюджет вырос до $2,5 млн | «2,25 миллиона» |

The one Spanish phrase that stayed unverified is a phone number with seven zeros in a row: the recogniser heard one zero fewer on every attempt, so the pipeline says so instead of guessing.

Listen: [samples/](samples/) has pairs `*_raw_model.mp3` and `*_with_rules.mp3`.

**These are small tests, not a proof.** 25 to 30 phrases per language, one run, one judge. English and Spanish ran with the model's default voice, Russian with a cloned Russian voice. To claim 99.9 % you need about 3000 phrases with no error. Send a phrase that breaks it (an issue with the text is enough) and it goes into the test set.

A side finding: a voice cloned from a speaker of another language reads digits far worse. With a Russian reference voice the same model got 6 of 25 English and 5 of 25 Spanish phrases right on raw digits. Words written by rules were much less affected in English (24 of 25).

## Run it

macOS, one command:

```bash
./run.sh
```

It needs `ffmpeg` and `whisper-cli` (`brew install ffmpeg whisper-cpp`), makes a local `.venv`, downloads the Whisper model once (1.6 GB), runs the offline tests and speaks [bench/demo_en.txt](bench/demo_en.txt) into `out/demo/final.mp3` with a `report.json` of what was heard for every sentence.

The first run uses the built-in macOS voice, so nothing else has to be installed. For the neural voice on Apple Silicon:

```bash
PTTS_NEURAL=1 ./run.sh "The invoice for €17,849.35 was paid on 2027-03-04."
```

Other commands (`--lang en|es|ru`, guessed from the text by default):

```bash
.venv/bin/python -m precision_tts words "El préstamo es de 12.400,50 £ al 4,75 %"   # text step only
.venv/bin/python -m precision_tts check audio.wav "the source text with digits"      # audio from ANY TTS, exit 1 on a wrong number
./run.sh bench es                                                                     # raw model vs pipeline on a language
.venv/bin/python tests/test_lang.py && .venv/bin/python tests/test_ru.py              # offline round-trip tests
```

`check` is useful on its own: point it at audio from any engine and it tells you whether the numbers survived.

### Languages

| | What the rules know |
|---|---|
| English, Spanish | cardinals from [num2words](https://github.com/savoirfairelinux/num2words); money with cents, percents, decimals, ISO dates, time, phones, codes with leading zeros, ordinals, ranges, common units, K/M/B |
| Russian | all of the above plus full case and gender agreement from context («более двухсот тридцати семи тысяч человек», «с двадцать одного стола»), scientific notation, text dates |

A language is a module in [precision_tts/lang/](precision_tts/lang/) with two functions: numbers to words, and words back to numbers for the check. A language is listed here only after its bench was run with a recogniser, so German or French are not claimed yet.

### Your own voice engine

| `PTTS_TTS` | What speaks |
|---|---|
| `mlx` | mlx-audio model: `PTTS_MODEL` (default `mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit`), optional `PTTS_REF_AUDIO` + `PTTS_REF_TEXT` to clone a voice |
| `say` | built-in macOS voice (`PTTS_SAY_VOICE`, default by language) |
| `http` | your server: `PTTS_TTS_URL`, POST `{text, lang, out}` writes a wav |
| `cmd` | any command: `PTTS_TTS_CMD` with `{text}` and `{out}` |

## How the check works

Comparing texts fails: "fifteen hundred" and "1,500" are the same number, and a recogniser writes numbers its own way. So both sides are reduced to values. The words that went to the voice and the recogniser's text both go through the same inverse parser:

```
The invoice for €17,849.35 was paid on 2027-03-04.
expected  ['17849', '35', 'M3', '4', '2027']
heard     ['17849', '35', 'M3', '4', '2027']   ->  exact
```

The recogniser never gets the expected text as a hint, so it cannot "hear" what it was told.

Some readings are chosen because they can be verified. «0,025» in Russian is read digit by digit after the comma: three recognisers heard the textbook reading as 0,0025, 0,0025 and 0,25.

## How cloud voices do on the same phrases

Russian set only, 19 Dec 2026, one run each, the engine gets the text with digits, same automatic judge:

| Voice | Passed the value check |
|---|---|
| Qwen3-TTS 1.7B local, raw | 17 / 30 |
| ChatGPT "Read aloud" (web, default voice) | 23 / 30 |
| ElevenLabs v4 (via fal.ai) | 26 / 30 |
| Gemini 3.8 Flash TTS (via fal.ai) | 26 / 30 |
| xAI TTS v1 (via fal.ai) | 26 / 30 |
| This pipeline on local Qwen3-TTS | 30 / 30 |

Read these as a lower bound for the cloud voices, not a ranking. The judge is weak on a few phrases («0,025», a phone number full of zeros, «17:45:08» written back as 17.45.08, twelve nines in a row), so some of the misses are the recogniser's. Misses that look real, because the heard number is a different plain number:

- ChatGPT: «17 849,35 €» heard as 17 849 350 euros, «22 книги» as 23 (two Whisper models agree).
- ChatGPT and Gemini: «6,022 × 10²³» heard as 6,22; ElevenLabs as 6,0022.
- xAI: «1 500 руб.» heard as 5000 rubles.

Nobody has verified these by ear at scale, and nothing was measured on the OpenAI API voices. Raw results: [bench/vendors/](bench/vendors/). Reproduce the fal.ai part with `FAL_KEY=... python bench/vendors/run_fal.py out/vendors` (a few cents).

The point is not that one vendor is worse. A voice that reads digits by itself gives you no way to know which sentence went wrong; a value check does.

## What already exists

This is a combination of known parts, and the parts deserve credit:

- Text normalisers: [num2words](https://github.com/savoirfairelinux/num2words) (used here), and for Russian [rutextnorm](https://pypi.org/project/rutextnorm/), [RUNorm](https://huggingface.co/saarus72/russian_text_normalizer), [NeMo text processing](https://github.com/NVIDIA/NeMo-text-processing). They produce words and do not check the sound.
- TTS QA through ASR: [ttsproof](https://github.com/Mormolykos/ttsproof) (compares words, English-first, no regeneration).
- Best-of-N with ASR verification against silence, cut-offs and loops: [arXiv 2606.18323](https://arxiv.org/abs/2606.18323).
- Vendors mostly leave it to the user: ElevenLabs advises writing numbers as words; Sber SaluteSpeech lets you set the case by hand in SSML.

What I did not find elsewhere in one open tool: comparison by numeric value across languages, Russian case and gender from context, a retry ladder with an honest "not verified", and a measured before/after. If you know one, open an issue and I will link it.

## Limits

- Three languages. English and Spanish rules are simpler than the Russian ones: no years read as "twenty twenty-seven", Spanish gender only for common nouns, no numeric dates like 03/04/2027 (ambiguous).
- The judge is one recogniser. It can be wrong in both directions, and an ASR round trip can hide errors that depend on context. Whisper miscounts long runs of the same digit (a phone number with seven zeros), so such sentences often end as `NOT VERIFIED` in English and Spanish even when the audio is right.
- The check covers numbers, not stress, names or intonation.
- Russian case is guessed from the preposition and the next noun (pymorphy3). Rare constructions will be wrong; the words are still a valid number, only the grammar suffers.
- «полтора» in the source text, Roman numerals and long alphanumeric codes are not handled yet.
- About 1.5x the audio length in compute on an M-series Mac for the neural voice plus the check.

## For voice teams

The OpenAI community thread on gpt-realtime shows 100007 spoken as 10007 with a correct transcript. The value-check loop here is model-agnostic and MIT. If you work on a voice product, at OpenAI or anywhere else, and want to run it against your cases, I would be glad to help.

## Licence

MIT. The Qwen3-TTS weights are Apache-2.0 and are downloaded from their own repository, not included here.
