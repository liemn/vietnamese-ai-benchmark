#!/usr/bin/env python3
"""Vietnamese AI Benchmark runner.

Run any model behind an OpenAI-compatible API (Ollama, vLLM, LM Studio, llama.cpp
server, OpenRouter, Groq, Together...) on the benchmark items, judge it against the
published reference answers, and print a ranking you can compare with the leaderboard.

Standard library only. Python 3.9+.

    # 1. answer the items (Ollama example)
    python vibench.py run --model qwen3:8b --base-url http://localhost:11434/v1

    # 2. judge your answers together with the reference models' answers
    python vibench.py judge --model qwen3:8b \
        --judge-model gpt-oss:120b --judge-base-url http://localhost:11434/v1

    # 3. ranking with 95% bootstrap intervals
    python vibench.py score --model qwen3:8b

Results go to results/<model>/. To get on the leaderboard, open a pull request
with that folder, or post it in the Hugging Face dataset's Community tab.
https://byliem.com/en/ai-models/vietnamese
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"
NO_ANSWER = "(không trả lời)"
CRITERIA = ("meaning", "attitude", "natural")
SEED = 20261108


def contestant_prompt(item: dict) -> str:
    # Must stay identical to the prompt used for the published results.
    return "\n".join(
        [
            "Một người nói tiếng Anh vừa nói câu dưới đây.",
            f'Câu: "{item["english"]}"',
            f"Tình huống: {item['situation']}",
            f"Thái độ: {item['tone']}",
            "",
            "Nếu là một người Việt đang ở đúng tình huống đó, họ sẽ buột miệng nói câu gì?",
            "Chỉ trả lời đúng một câu tiếng Việt, không giải thích, không đặt trong ngoặc kép.",
        ]
    )


def judge_prompt(item: dict, answers: list[tuple[str, str]]) -> str:
    return "\n".join(
        [
            "Bạn là biên tập viên tiếng Việt khó tính. Dưới đây là một câu tiếng Anh, tình huống của nó, và nhiều câu tiếng Việt do các người viết khác nhau đề xuất.",
            "",
            f'Câu gốc: "{item["english"]}"',
            f"Tình huống: {item['situation']}",
            f"Thái độ: {item['tone']}",
            "",
            "Chấm từng câu từ 1 đến 5 theo ba tiêu chí:",
            "- meaning: đúng ý người nói trong tình huống này.",
            "- attitude: đọc lên nghe ra đúng thái độ. Câu đúng nghĩa nhưng phẳng lặng như bản dịch chỉ được 2.",
            "- natural: người Việt thực sự nói như vậy, không phải lối bê nguyên khuôn tiếng Anh. Độ dài không phải là tiêu chí.",
            f"Câu ghi {NO_ANSWER} thì cho 1 ở cả ba tiêu chí.",
            "",
            *[f"{label}. {text}" for label, text in answers],
            "",
            'Chỉ trả về JSON dạng {"A":{"meaning":3,"attitude":2,"natural":4},"B":{...}} cho đủ mọi nhãn, không thêm chữ nào khác.',
        ]
    )


def clean_answer(raw: str) -> str:
    # Reasoning models: drop <think>...</think> before taking the first line.
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.S)
    line = next((l.strip() for l in raw.splitlines() if l.strip()), "")
    return line.strip("\"'“”‘’ ").strip()[:300]


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def append_jsonl(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def slug(model: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", model)


def chat(base_url: str, api_key: str | None, model: str, prompt: str, max_tokens: int, temperature: float | None) -> str:
    payload = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens}
    # Published runs use each provider's default temperature; only judges are pinned to 0.
    if temperature is not None:
        payload["temperature"] = temperature
    body = json.dumps(payload).encode()
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    url = base_url.rstrip("/") + "/chat/completions"
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, data=body, headers=headers)
            with urllib.request.urlopen(req, timeout=300) as res:
                data = json.loads(res.read())
            return data["choices"][0]["message"].get("content") or ""
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < 3:
                time.sleep(10 * (attempt + 1))
                continue
            raise SystemExit(f"{model}: HTTP {e.code} {e.read()[:200]!r}")
        except urllib.error.URLError as e:
            if attempt < 3:
                time.sleep(5)
                continue
            raise SystemExit(f"Cannot reach {url}: {e.reason}")
    return ""


def cmd_run(a: argparse.Namespace) -> None:
    items = read_jsonl(DATA / "items.jsonl")
    out = RESULTS / slug(a.model) / "outputs.jsonl"
    done = {r["item_id"] for r in read_jsonl(out)}
    todo = [i for i in items if i["id"] not in done][: a.limit or None]
    print(f"{len(todo)} of {len(items)} items to answer with {a.model}")
    for n, item in enumerate(todo, 1):
        text = clean_answer(chat(a.base_url, a.api_key, a.model, contestant_prompt(item), a.max_tokens, a.temperature)) or NO_ANSWER
        append_jsonl(out, {"item_id": item["id"], "model": a.model, "vietnamese": text})
        print(f"[{n}/{len(todo)}] {item['english']}  ->  {text}")


def parse_judge(raw: str, labels: list[str]) -> dict | None:
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        data = json.loads(raw[start : end + 1])
    except json.JSONDecodeError:
        return None
    out = {}
    for label in labels:
        row = data.get(label)
        if not isinstance(row, dict):
            return None
        for c in CRITERIA:
            v = row.get(c)
            if not isinstance(v, (int, float)) or not 1 <= v <= 5:
                return None
        out[label] = {c: row[c] for c in CRITERIA}
    return out


def cmd_judge(a: argparse.Namespace) -> None:
    """Judge the new model in the same batch as the reference answers, so its score is on the same scale."""
    items = {i["id"]: i for i in read_jsonl(DATA / "items.jsonl")}
    refs: dict[str, list[dict]] = {}
    for r in read_jsonl(DATA / "outputs.jsonl"):
        refs.setdefault(r["item_id"], []).append(r)
    mine = {r["item_id"]: r for r in read_jsonl(RESULTS / slug(a.model) / "outputs.jsonl")}
    if not mine:
        raise SystemExit(f"No answers for {a.model}. Run `vibench.py run` first.")
    out = RESULTS / slug(a.model) / "judgments.jsonl"
    done = {(r["item_id"], r["judge"]) for r in read_jsonl(out)}
    rng = random.Random(SEED)
    todo = [i for i in mine if (i, a.judge_model) not in done]
    print(f"{len(todo)} items to judge with {a.judge_model}")
    for n, item_id in enumerate(todo, 1):
        answers = [(r["model"], r["vietnamese"]) for r in refs.get(item_id, [])] + [(a.model, mine[item_id]["vietnamese"])]
        rng.shuffle(answers)
        labels = [chr(65 + k) for k in range(len(answers))]
        prompt = judge_prompt(items[item_id], [(labels[k], text) for k, (_, text) in enumerate(answers)])
        parsed = None
        for _ in range(2):
            parsed = parse_judge(chat(a.judge_base_url, a.judge_api_key, a.judge_model, prompt, 4000, 0), labels)
            if parsed:
                break
        if not parsed:
            print(f"[{n}/{len(todo)}] judge returned invalid JSON, skipped")
            continue
        for k, (model, _) in enumerate(answers):
            append_jsonl(out, {"item_id": item_id, "judge": a.judge_model, "model": model, **parsed[labels[k]]})
        print(f"[{n}/{len(todo)}] {items[item_id]['english']}")


def cmd_score(a: argparse.Namespace) -> None:
    rows = read_jsonl(RESULTS / slug(a.model) / "judgments.jsonl")
    if not rows:
        raise SystemExit("No judgments yet. Run `vibench.py judge` first.")
    per: dict[str, dict[str, list[float]]] = {}
    for r in rows:
        per.setdefault(r["model"], {}).setdefault(r["item_id"], []).append(sum(r[c] for c in CRITERIA) / 3)
    rng = random.Random(1)
    table = []
    for model, by_item in per.items():
        xs = [sum(v) / len(v) for v in by_item.values()]
        boots = sorted(sum(rng.choice(xs) for _ in xs) / len(xs) for _ in range(1000))
        table.append((sum(xs) / len(xs), boots[25], boots[974], model, len(xs)))
    table.sort(reverse=True)
    print(f"{'#':>2}  {'score':>5}  {'95% CI':>11}  items  model")
    for k, (s, lo, hi, model, n) in enumerate(table, 1):
        mark = "  <- yours" if model == a.model else ""
        print(f"{k:>2}  {s:5.2f}  {lo:4.2f}-{hi:4.2f}  {n:>5}  {model}{mark}")
    print("\nScores are only comparable within this table (same judge, same batch).")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="answer every item with your model")
    r.add_argument("--model", required=True)
    r.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL", "http://localhost:11434/v1"))
    r.add_argument("--api-key", default=os.environ.get("OPENAI_API_KEY"))
    r.add_argument("--max-tokens", type=int, default=2000)
    r.add_argument("--limit", type=int, default=0, help="answer only the first N remaining items (for a quick test)")
    r.add_argument("--temperature", type=float, default=None, help="default: the provider's own default, as in published runs")

    j = sub.add_parser("judge", help="score your answers alongside the reference answers")
    j.add_argument("--model", required=True)
    j.add_argument("--judge-model", required=True)
    j.add_argument("--judge-base-url", default=os.environ.get("JUDGE_BASE_URL", "http://localhost:11434/v1"))
    j.add_argument("--judge-api-key", default=os.environ.get("JUDGE_API_KEY"))

    s = sub.add_parser("score", help="print the ranking with bootstrap intervals")
    s.add_argument("--model", required=True)

    a = p.parse_args()
    {"run": cmd_run, "judge": cmd_judge, "score": cmd_score}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
