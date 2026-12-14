---
license: cc-by-4.0
language:
  - vi
  - en
pretty_name: Vietnamese AI Benchmark (natural expressions)
size_categories:
  - n<1K
task_categories:
  - translation
  - text-generation
tags:
  - vietnamese
  - llm-evaluation
  - llm-as-a-judge
  - human-evaluation
  - pragmatics
configs:
  - config_name: items
    data_files: data/items.jsonl
  - config_name: outputs
    data_files: data/outputs.jsonl
  - config_name: judgments
    data_files: data/judgments.jsonl
  - config_name: human_pairwise
    data_files: data/human_pairwise.jsonl
---

# Vietnamese AI Benchmark: natural expressions

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25181540.svg)](https://doi.org/10.5281/zenodo.25181540)

Can an AI model say what a Vietnamese speaker would actually say? This benchmark gives a model an English sentence, the situation it is said in and the speaker's attitude, then asks for the one Vietnamese sentence a native speaker would naturally say. Literal translations score low.

Results, method and examples are published at **https://byliem.com/ai-models/vietnamese** (English: https://byliem.com/en/ai-models/vietnamese). This repository holds the raw data behind that page.

Interactive leaderboard: [Hugging Face Space](https://huggingface.co/spaces/liemnguyendl/vietnamese-ai-benchmark). Mirrors: [Hugging Face](https://huggingface.co/datasets/liemnguyendl/vietnamese-ai-benchmark) · [GitHub](https://github.com/liemn/vietnamese-ai-benchmark). Item pool: [Native Expressions](https://huggingface.co/datasets/liemnguyendl/vi-native-expressions).

## What is in the data

| File | Rows | Contents |
|---|---|---|
| `data/items.jsonl` | 60 | `id`, `english`, `situation` (Vietnamese), `tone` (Vietnamese) |
| `data/outputs.jsonl` | 540 | `item_id`, `model`, `vietnamese`: one answer per model per item |
| `data/judgments.jsonl` | 1080 | `item_id`, `judge`, `model`, `meaning`, `attitude`, `natural` (1 to 5) |
| `data/human_pairwise.jsonl` | 100 | round 1 blind A/B pairs and the human choice: `a`, `b`, `tie` or `null` (skipped) |
| `data/round1/` | | round 1 outputs and judgments (four models), kept for reproducibility |
| `data/extra/` | 60 | PhoGPT answers from the community package with the broken template |
| `ollama/` | | Modelfile that fixes the PhoGPT chat template |

Items come from the [Native Expressions](https://byliem.com/native-expressions) collection on byliem.com, sampled across situations and tones, with duplicates removed.

## Models

Round 2 (December 2026) judges all nine models in one batch, so scores share a scale.

API models, called through OpenRouter (round 1, November 2026):

- `openai/gpt-oss-120b`
- `qwen/qwen3.8-27b`
- `nvidia/nemotron-3-ultra-550b-a55b`
- `nvidia/nemotron-3.5-super-vl`

Local models, run with Ollama on a 16 GB laptop, 4-bit quantized (round 2):

- `sailor2:8b` (Sea AI Lab)
- `aisingapore/Apertus-SEA-LION-v4-8B-IT:q4_k_m` (AI Singapore)
- `ontocord/vistral:q4_0` (Vistral 7B, Viet-Mistral)
- `ontocord/vinallama:latest` (VinaLlama 7B, VILM)
- `phogpt-4b-chat-fixed` (PhoGPT 4B Chat, VinAI): the community package `mrjacktung/phogpt-4b-chat-gguf` with its chat template fixed, see `ollama/PhoGPT.Modelfile`

Every model got the prompt below, one answer per item, provider default sampling, first non-empty line kept. Empty answers are recorded as `(không trả lời)`. VinaLlama and PhoGPT come from community Ollama packages. The PhoGPT package writes `\n` as two literal characters in its template, so the model never saw VinAI's prompt format; it was rerun with a fixed template (`ollama/PhoGPT.Modelfile`, score 1.28 before the fix, 1.63 after; the broken-template answers are kept in `data/extra/`). Both models still often repeat the English line, so their scores reflect these 4-bit builds rather than the models at their best.

## Prompts

Contestant prompt (Vietnamese, as sent):

```
Một người nói tiếng Anh vừa nói câu dưới đây.
Câu: "{english}"
Tình huống: {situation}
Thái độ: {tone}

Nếu là một người Việt đang ở đúng tình huống đó, họ sẽ buột miệng nói câu gì?
Chỉ trả lời đúng một câu tiếng Việt, không giải thích, không đặt trong ngoặc kép.
```

Judges see all answers for an item at once, shuffled and labelled A, B, C and so on, and score each from 1 to 5 on:

- **meaning**: says what the speaker means in this situation
- **attitude**: sounds like the right attitude; correct but flat, translation-like wording gets 2
- **natural**: a Vietnamese speaker would really say it, not an English pattern carried over; length is not a criterion

## Results

Round 2 AI judges: Claude Opus and Claude Sonnet, scoring independently, blind to model names (same model order on 90.2% of comparisons).

| Model | Mean score (95% CI) | Meaning | Attitude | Natural |
|---|---|---|---|---|
| Nemotron 3 Ultra | 3.86 (3.62 to 4.07) | 4.10 | 3.63 | 3.85 |
| gpt-oss-120b | 3.74 (3.59 to 3.89) | 4.12 | 3.38 | 3.73 |
| Nemotron 3.5 Super VL | 3.67 (3.44 to 3.87) | 3.94 | 3.38 | 3.68 |
| Qwen3.8 27B | 3.32 (3.05 to 3.58) | 3.40 | 3.34 | 3.22 |
| Sailor2 8B (local) | 3.11 (2.89 to 3.34) | 3.51 | 2.84 | 2.99 |
| SEA-LION v4 8B (local) | 2.96 (2.76 to 3.17) | 3.32 | 2.55 | 3.03 |
| Vistral 7B (local) | 2.65 (2.36 to 2.91) | 2.85 | 2.32 | 2.78 |
| VinaLlama 7B (local) | 1.87 (1.65 to 2.09) | 1.84 | 1.63 | 2.14 |
| PhoGPT 4B Chat (local, template fixed) | 1.63 (1.39 to 1.90) | 1.70 | 1.53 | 1.67 |

The four API models still overlap with each other. All five local models trail them; among the local ones, Sailor2 and SEA-LION are ahead and the two community builds of Vietnamese models score lowest.

Human check (round 1, four API models): a native speaker compared 100 blind pairs. Against the round 2 judges, excluding ties and skips, the human agreed on 49 of 89 pairs (55.1%), and on 24 of 32 pairs (75.0%) where the AI scores differed by at least one point (round 1 judges: 61.5% and 80.6%). Human win rates rank the models differently: gpt-oss-120b 56%, Nemotron 3.5 Super VL 52.5%, Qwen3.8 27B 51%, Nemotron 3 Ultra 39%.

Readers can also vote blind in the [Vietnamese Arena](https://byliem.com/en/ai-models/vietnamese/arena).

## Test your own model

`vibench.py` (Python 3.9+, standard library only) runs any model behind an OpenAI-compatible API: Ollama, LM Studio, vLLM, llama.cpp server, OpenRouter, Groq and others.

```bash
git clone https://github.com/liemn/vietnamese-ai-benchmark && cd vietnamese-ai-benchmark

# 1. answer the 60 items (example: a local model in Ollama)
python vibench.py run --model qwen3:8b --base-url http://localhost:11434/v1

# 2. judge your answers in the same batch as the reference answers, so scores share a scale
python vibench.py judge --model qwen3:8b --judge-model <judge> --judge-base-url <url> --judge-api-key <key>

# 3. ranking with 95% bootstrap intervals
python vibench.py score --model qwen3:8b
```

Results are written to `results/<model>/`. To appear on the leaderboard, open a pull request with that folder (or post it in the Hugging Face Community tab). Submissions are re-judged with the official judges before they are listed.

## Limitations

- 60 items is small; treat differences under about 0.3 points as noise.
- One human rater. Their taste is a fair signal of "natural" but not a population average.
- Claude models judged this round; in later rounds where Claude also competes, that is stated on the results page.

## License and citation

Data released under **CC BY 4.0**. Please credit and link the results page:

```
Liam (byliem.com). Vietnamese AI Benchmark: natural expressions, round 1. November 2026. https://doi.org/10.5281/zenodo.25181540
https://byliem.com/ai-models/vietnamese
```
