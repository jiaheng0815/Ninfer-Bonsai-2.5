"""Measure how reasoning_effort affects latency for chat vs code-agent style prompts.

Runs against a live local NInfer server. Streaming, so TTFT is the real
first-visible-token latency (thinking tokens arrive as reasoning_content deltas,
so we also record first-*content* latency = time until the user sees prose).

Usage:
    python bench/effort_bench.py [--model bonsai2.5-27b] [--repeat 2]
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
BASE = "http://127.0.0.1:8080/v1/chat/completions"

CHAT_PROMPTS = [
    "用两句话说明为什么 SSD 比机械硬盘快。",
    "帮我把这句话改得更口语一点：本项目采用三重量化方案以降低显存占用。",
]
CODE_PROMPTS = [
    "写一个 Python 函数，判断一个字符串是不是合法的 IPv4 地址，要求处理边界情况。",
    "这段代码有什么问题？\n```python\ndef get_user(id):\n    return db.query('SELECT * FROM users WHERE id=' + id)\n```",
]
EFFORTS = ["none", "low", "medium", "xhigh"]


def stream_once(prompt: str, effort: str, model: str, max_tokens: int) -> dict:
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.7,
        "reasoning_effort": effort,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        BASE, data=data,
        headers={"Content-Type": "application/json", "Authorization": "Bearer local"},
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    t0 = time.perf_counter()
    ttft = None          # first token of any kind
    first_content = None  # first visible prose token
    thinking_chars = 0
    content_chars = 0
    usage: dict = {}
    finish = ""

    with opener.open(req, timeout=1800) as r:
        for raw in r:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if payload == "[DONE]":
                break
            try:
                evt = json.loads(payload)
            except json.JSONDecodeError:
                continue
            if evt.get("usage"):
                usage = evt["usage"]
            for ch in evt.get("choices") or []:
                delta = ch.get("delta") or {}
                now = time.perf_counter()
                if delta.get("reasoning_content"):
                    if ttft is None:
                        ttft = now - t0
                    thinking_chars += len(delta["reasoning_content"])
                if delta.get("content"):
                    if ttft is None:
                        ttft = now - t0
                    if first_content is None:
                        first_content = now - t0
                    content_chars += len(delta["content"])
                if ch.get("finish_reason"):
                    finish = ch["finish_reason"]

    wall = time.perf_counter() - t0
    out_tok = usage.get("completion_tokens") or 0
    think_tok = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0
    return {
        "effort": effort,
        "wall_s": round(wall, 2),
        "ttft_ms": round((ttft or 0) * 1000),
        "content_ms": round((first_content or wall) * 1000),
        "out_tok": out_tok,
        "think_tok": think_tok,
        "content_tok": max(out_tok - think_tok, 0),
        "tps": round(out_tok / wall, 1) if wall > 0 else 0,
        "think_chars": thinking_chars,
        "content_chars": content_chars,
        "finish": finish,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="bonsai2.5-27b")
    ap.add_argument("--repeat", type=int, default=2)
    ap.add_argument("--max-tokens", type=int, default=2048)
    args = ap.parse_args()

    # warmup: absorb CUDA graph capture / allocator warmup
    stream_once("你好", "none", args.model, 16)

    for family, prompts in (("CHAT", CHAT_PROMPTS), ("CODE", CODE_PROMPTS)):
        print(f"\n===== {family} (max_tokens={args.max_tokens})")
        print(f"{'effort':7} {'prompt':6} {'wall_s':>7} {'ttft_ms':>8} {'prose_ms':>9} "
              f"{'out_tok':>8} {'think':>6} {'tps':>6} {'finish':>12}")
        agg: dict[str, list[dict]] = {}
        for effort in EFFORTS:
            for i, prompt in enumerate(prompts):
                runs = [stream_once(prompt, effort, args.model, args.max_tokens)
                        for _ in range(args.repeat)]
                best = runs[-1]  # last run = warmest
                agg.setdefault(effort, []).append(best)
                print(f"{effort:7} {'p'+str(i+1):6} {best['wall_s']:7.2f} {best['ttft_ms']:8} "
                      f"{best['content_ms']:9} {best['out_tok']:8} {best['think_tok']:6} "
                      f"{best['tps']:6.1f} {best['finish']:>12}")
        print(f"{'--':7} {'avg':6}")
        for effort in EFFORTS:
            rs = agg[effort]
            print(f"{effort:7} {'':6} {statistics.mean(r['wall_s'] for r in rs):7.2f} "
                  f"{statistics.mean(r['ttft_ms'] for r in rs):8.0f} "
                  f"{statistics.mean(r['content_ms'] for r in rs):9.0f} "
                  f"{statistics.mean(r['out_tok'] for r in rs):8.0f} "
                  f"{statistics.mean(r['think_tok'] for r in rs):6.0f} "
                  f"{statistics.mean(r['tps'] for r in rs):6.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
