#!/usr/bin/env python3
"""Run the Bonsai 2.5 reasoning benchmark against a local NInfer server."""

from __future__ import annotations

import argparse
import json
import statistics
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "bonsai25_bench.jsonl"

PROMPTS = [
    ("math1", "A train travels 120 km in 1.5 hours, then 90 km in 1 hour. What is the average speed for the whole journey? Give just the number."),
    ("math2", "How many integers between 1 and 1000 are divisible by neither 3 nor 5?"),
    ("logic1", "Three boxes are labelled 'Apples', 'Oranges', 'Mixed', but all labels are wrong. You may take one fruit from one box. Which box do you pick from and why? Answer briefly."),
    ("logic2", "If it takes 5 machines 5 minutes to make 5 widgets, how long would it take 100 machines to make 100 widgets? Answer in one word."),
    ("code1", "Write a Python one-liner that reverses the words in a sentence. Output only the code."),
    ("zh1", "用三句话解释三重量化及其节省显存的原因。"),
    ("zh2", "水池有甲乙两根进水管和一根出水管。甲管单独注满需6小时，乙管需8小时，出水管放空需12小时。三管同时打开，多久注满？"),
    ("reason1", "Is it possible for a barber who shaves all and only those men who do not shave themselves to exist? Explain in 2 sentences."),
]

SYSTEM = "Answer in the user's language. Be precise."


def call(base: str, model: str, prompt: str, max_tokens: int,
         temperature: float, effort: str) -> tuple[dict, float]:
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "reasoning_effort": effort,
    }
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(
        base.rstrip("/") + "/v1/chat/completions",
        data=data,
        headers={"Content-Type": "application/json", "Authorization": "Bearer local"},
    )
    started = time.perf_counter()
    with opener.open(req, timeout=1800) as response:
        result = json.loads(response.read().decode("utf-8"))
    return result, time.perf_counter() - started


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", default="bonsai25")
    parser.add_argument("--base", default="http://127.0.0.1:8080")
    parser.add_argument("--model", default="bonsai2.5-27b")
    parser.add_argument("--max-tokens", type=int, default=8192)
    parser.add_argument("--temperature", type=float, default=1.0)
    parser.add_argument("--effort", default="xhigh")
    parser.add_argument("--only", default="", help="Comma-separated prompt keys")
    args = parser.parse_args()

    wanted = {item for item in args.only.split(",") if item}
    rows = []
    for key, prompt in PROMPTS:
        if wanted and key not in wanted:
            continue
        try:
            response, wall = call(
                args.base, args.model, prompt, args.max_tokens,
                args.temperature, args.effort,
            )
        except Exception as exc:
            print(f"[{key}] FAILED: {exc}")
            continue

        usage = response.get("usage") or {}
        details = usage.get("completion_tokens_details") or {}
        timings = response.get("timings") or {}
        choice = (response.get("choices") or [{}])[0]
        message = choice.get("message") or {}
        row = {
            "label": args.label,
            "key": key,
            "model": args.model,
            "reasoning_tokens": details.get("reasoning_tokens"),
            "completion_tokens": usage.get("completion_tokens"),
            "prompt_tokens": usage.get("prompt_tokens"),
            "wall_s": round(wall, 2),
            "decode_tps": timings.get("predicted_per_second"),
            "answer": (message.get("content") or "").strip()[:400],
            "thinking_chars": len(message.get("reasoning_content") or ""),
        }
        rows.append(row)
        print(
            f"[{key}] reasoning={row['reasoning_tokens']} "
            f"completion={row['completion_tokens']} wall={row['wall_s']}s "
            f"answer={row['answer'][:60]!r}"
        )

    if not rows:
        return 1

    with RESULTS.open("a", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    measured = [row for row in rows if row.get("reasoning_tokens") is not None]
    if measured:
        print(
            f"\n=== {args.label}: n={len(measured)} "
            f"reasoning mean={statistics.mean(row['reasoning_tokens'] for row in measured):.0f} "
            f"median={statistics.median(row['reasoning_tokens'] for row in measured):.0f} ==="
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
