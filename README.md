# Precision TTS

Local Russian text-to-speech that re-listens to every number it says.

Neural voices sound great and still say the wrong amount. This repo splits the job in three:

1. **Rules write the words.** Numbers, money, dates, time, percents, fractions, phone numbers, units and ordinals are turned into exact Russian words by deterministic code, with the right case and gender («более двухсот тридцати семи тысяч человек», «с двадцать одного стола»).
2. **A neural voice only pronounces.** It never sees a digit. Any TTS works; the default is Qwen3-TTS through mlx-audio on a Mac.
3. **A recogniser checks the values.** Whisper hears the audio with no hint, the heard text is parsed back into numbers, and the numbers are compared with the source by value, not by wording. On a mismatch the sentence is spoken again, then slower, then digit by digit. If nothing passes, it is marked `NOT VERIFIED` instead of being shipped silently.

Built by Daniil Parokonnyy at [D2D Studio](https://d2d.studio).

## Before and after

30 Russian phrases ([bench/cases_ru.txt](bench/cases_ru.txt)), same voice model (Qwen3-TTS 1.7B, 8-bit, local), judged by Whisper large-v3-turbo on values:

| | Numbers heard right |
|---|---|
| The voice model reads the digits itself | 17 / 30 |
| Rules write the words, first attempt | 30 / 30 |
| Rules + check + retry ladder | 30 / 30 |

What the raw model said (full table: [bench/results-qwen3-2026-12-19.md](bench/results-qwen3-2026-12-19.md)):

| Text | Heard without rules |
|---|---|
| Компания заработала 2 345 678 долларов | «245,607, зёть 8 долларов» |
| Встреча состоится 04.03.2027 в 17:45 | «0,4,03,27 в 1,7,4,5» |
| Бюджет вырос до $2,5 млн | «2,25 миллиона» |
| Пришло более 237 000 человек | «237 ноль человек» |
| Температура опустилась до −3 °C | «3 деграда Сельсия» |
| Он пробежал 42,195 км за 2 ч 5 мин | «42 1905 км за 205 мин» |

Listen: [samples/](samples/) has three of these phrases as `*_raw_model.mp3` and `*_with_rules.mp3`, plus a short report read by the pipeline.

**This is a small test, not a proof.** 30 phrases, one run, one judge. To claim 99.9 % you need about 3000 phrases with no error. Send a phrase that breaks it (an issue with the text is enough) and it goes into the test set.

## Run it

macOS, one command:

```bash
./run.sh
```

It needs `ffmpeg` and `whisper-cli` (`brew install ffmpeg whisper-cpp`), makes a local `.venv`, downloads the Whisper model once (1.6 GB), runs the offline tests and speaks [bench/demo_ru.txt](bench/demo_ru.txt) into `out/demo/final.mp3` with a `report.json` of what was heard for every sentence.

The first run uses the built-in macOS voice, so nothing else has to be installed. For the neural voice on Apple Silicon:

```bash
PTTS_NEURAL=1 ./run.sh "Счёт на 17 849,35 € оплачен до 31.12.2026."
```

Other commands:

```bash
.venv/bin/python -m precision_tts words "К 3 кварталу выручка 1 250 300,75 ₽"   # text step only
.venv/bin/python -m precision_tts check audio.wav "исходный текст с цифрами"     # audio from ANY TTS, exit 1 on a wrong number
./run.sh bench                                                                    # raw model vs pipeline on the 30 phrases
.venv/bin/python tests/test_numbers.py                                            # 606 000 round-trip checks, no audio
```

`check` is useful on its own: point it at audio from any engine and it tells you whether the numbers survived.

### Your own voice engine

| `PTTS_TTS` | What speaks |
|---|---|
| `mlx` | mlx-audio model: `PTTS_MODEL` (default `mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit`), optional `PTTS_REF_AUDIO` + `PTTS_REF_TEXT` to clone a voice |
| `say` | built-in macOS voice (`PTTS_SAY_VOICE`, default Milena) |
| `http` | your server: `PTTS_TTS_URL`, POST `{text, lang, out}` writes a wav |
| `cmd` | any command: `PTTS_TTS_CMD` with `{text}` and `{out}` |

## How the check works

Comparing texts fails: «тысяча пятьсот» and «1500» are the same number, and a recogniser writes numbers its own way. So both sides are reduced to values. The words that went to the voice and the recogniser's text both go through the same inverse parser:

```
Счёт на 17 849,35 € оплачен до 31.12.2026.
expected  ['17849', '35', '31', 'M12', '2026']
heard     ['17849', '35', '31', 'M12', '2026']   ->  exact
```

The recogniser never gets the expected text as a hint, so it cannot "hear" what it was told.

Some readings are chosen because they can be verified. «0,025» is read as «ноль запятая ноль два пять»: three recognisers heard «ноль целых двадцать пять тысячных» as 0,0025, 0,0025 and 0,25.

## How cloud voices do on the same phrases

19 Dec 2026, one run each, the engine gets the text with digits, same automatic judge:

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

- Russian text normalisers: [rutextnorm](https://pypi.org/project/rutextnorm/), [RUNorm](https://huggingface.co/saarus72/russian_text_normalizer), [NeMo text processing](https://github.com/NVIDIA/NeMo-text-processing). They produce words and do not check the sound.
- TTS QA through ASR: [ttsproof](https://github.com/Mormolykos/ttsproof) (compares words, English-first, no regeneration).
- Best-of-N with ASR verification against silence, cut-offs and loops: [arXiv 2606.18323](https://arxiv.org/abs/2606.18323).
- Vendors mostly leave it to the user: ElevenLabs advises writing numbers as words; Sber SaluteSpeech lets you set the case by hand in SSML.

What I did not find elsewhere in one open tool: Russian case and gender from context, comparison by numeric value, a retry ladder with an honest "not verified", and a measured before/after. If you know one, open an issue and I will link it.

## Limits

- Russian only. English would need its own rules (NeMo is a good base).
- The judge is one recogniser. It can be wrong in both directions, and an ASR round trip can hide errors that depend on context.
- The check covers numbers, not stress, names or intonation.
- Case is guessed from the preposition and the next noun (pymorphy3). Rare constructions will be wrong; the words are still a valid number, only the grammar suffers.
- «полтора» in the source text, Roman numerals and long alphanumeric codes are not handled yet.
- About 1.5x the audio length in compute on an M-series Mac for the neural voice plus the check.

## For voice teams

The OpenAI community thread on gpt-realtime shows 100007 spoken as 10007 with a correct transcript. The value-check loop here is model-agnostic and MIT. If you work on a voice product, at OpenAI or anywhere else, and want to run it against your cases, I would be glad to help.

## Licence

MIT. The Qwen3-TTS weights are Apache-2.0 and are downloaded from their own repository, not included here.
