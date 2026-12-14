---
license: cc-by-4.0
language:
  - vi
  - en
pretty_name: Vietnamese AI Benchmark (natural expressions, round 1)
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

# Vietnamese AI Benchmark: natural expressions (round 1)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25181540.svg)](https://doi.org/10.5281/zenodo.25181540)

Can an AI model say what a Vietnamese speaker would actually say? This benchmark gives a model an English sentence, the situation it is said in and the speaker's attitude, then asks for the one Vietnamese sentence a native speaker would naturally say. Literal translations score low.

Results, method and examples are published at **https://byliem.com/ai-models/vietnamese** (English: https://byliem.com/en/ai-models/vietnamese). This repository holds the raw data behind that page.

Interactive leaderboard: [Hugging Face Space](https://huggingface.co/spaces/liemnguyendl/vietnamese-ai-benchmark). Mirrors: [Hugging Face](https://huggingface.co/datasets/liemnguyendl/vietnamese-ai-benchmark) · [GitHub](https://github.com/liemn/vietnamese-ai-benchmark). Item pool: [Native Expressions](https://huggingface.co/datasets/liemnguyendl/vi-native-expressions).

## What is in the data

| File | Rows | Contents |
|---|---|---|
| `data/items.jsonl` | 60 | `id`, `english`, `situation` (Vietnamese), `tone` (Vietnamese) |
| `data/outputs.jsonl` | 240 | `item_id`, `model`, `vietnamese`: one answer per model per item |
| `data/judgments.jsonl` | 480 | `item_id`, `judge`, `model`, `meaning`, `attitude`, `natural` (1 to 5) |
| `data/human_pairwise.jsonl` | 100 | blind A/B pairs and the human choice: `a`, `b`, `tie` or `null` (skipped) |

Items come from the [Native Expressions](https://byliem.com/native-expressions) collection on byliem.com, sampled across situations and tones, with duplicates removed.

## Models (round 1, November 2026)

- `openai/gpt-oss-120b`
- `qwen/qwen3.8-27b`
- `nvidia/nemotron-3-ultra-550b-a55b`
- `nvidia/nemotron-3.5-super-vl`

All were called through OpenRouter with the prompt below, one answer per item, first non-empty line kept. One empty answer is recorded as `(không trả lời)`.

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

Judges see all answers for an item at once, shuffled and labelled A, B, C, D, and score each from 1 to 5 on:

- **meaning**: says what the speaker means in this situation
- **attitude**: sounds like the right attitude; correct but flat, translation-like wording gets 2
- **natural**: a Vietnamese speaker would really say it, not an English pattern carried over; length is not a criterion

## Results

AI judges: Claude Opus and Claude Sonnet, scoring independently (same model order on 80.5% of comparisons).

| Model | Mean score (95% CI) | Meaning | Attitude | Natural |
|---|---|---|---|---|
| Nemotron 3 Ultra | 3.61 (3.39 to 3.82) | 3.73 | 3.46 | 3.63 |
| Nemotron 3.5 Super VL | 3.37 (3.16 to 3.57) | 3.56 | 3.11 | 3.43 |
| gpt-oss-120b | 3.36 (3.21 to 3.53) | 3.67 | 3.05 | 3.37 |
| Qwen3.8 27B | 3.19 (2.92 to 3.44) | 3.18 | 3.23 | 3.16 |

Human check: a native speaker compared 100 blind pairs. Excluding ties and skips, the human agreed with the AI judges on 56 of 91 pairs (61.5%), and on 29 of 36 pairs (80.6%) where the AI scores differed by at least one point. Human win rates rank the models differently: gpt-oss-120b 56%, Nemotron 3.5 Super VL 52.5%, Qwen3.8 27B 51%, Nemotron 3 Ultra 39%.

The confidence intervals overlap and human and AI rankings disagree, so the honest summary is that no model in this round is clearly ahead.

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
