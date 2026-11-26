"""Measure the Claude-Code-shaped agent path: big system prompt + tool loop.

Reports cold-start TTFT, cache-hit TTFT, and per-turn latency for a
reasoning_effort level, so we can tell whether the "first turn is slow"
complaint is prefill-bound (fixable by caching) or decode-bound (not).

Usage:
    python bench/agent_path_bench.py --effort none
    python bench/agent_path_bench.py --effort medium
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
BASE = "http://127.0.0.1:8080/v1/chat/completions"
ROOT = pathlib.Path(__file__).resolve().parent.parent

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "Bash",
            "description": "Run a shell command on the local machine and return its output.",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string", "description": "The command to run"}},
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "Read",
            "description": "Read a text file from disk and return its contents.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "Absolute file path"}},
                "required": ["path"],
            },
        },
    },
]

# Mimic the shape of a coding agent's system prompt: long, stable, tool-heavy.
SYSTEM_TEMPLATE = """You are a coding agent operating on a Windows workstation.
You have access to Bash and Read tools. Work step by step.
Never fabricate file contents; always read before editing.
When you are done, answer in the user's language, concisely.

# Project reference material
{body}
"""


def build_system_prompt(target_chars: int = 90_000) -> str:
    """Concatenate real project docs until we hit the target size.

    Repeating real prose (rather than lorem ipsum) keeps tokenisation
    representative of what Claude Code actually sends.
    """
    chunks: list[str] = []
    total = 0
    docs = sorted((ROOT / "docs").glob("*.md"))
    if not docs:
        raise SystemExit("no docs/*.md found to build a system prompt from")
    while total < target_chars:
        for doc in docs:
            text = doc.read_text(encoding="utf-8", errors="replace")
            chunks.append(f"\n## {doc.name}\n{text}\n")
            total += len(text)
            if total >= target_chars:
                break
    return SYSTEM_TEMPLATE.format(body="".join(chunks))


def call(messages: list, effort: str, max_tokens: int = 8192) -> tuple[dict, float, dict]:
    body = {
        "model": "bonsai2.5-27b",
        "messages": messages,
        "tools": TOOLS,
        "max_tokens": max_tokens,
        "temperature": 0,
        "reasoning_effort": effort,
    }
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        BASE, data=data,
        headers={"Content-Type": "application/json", "Authorization": "Bearer local"},
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    t0 = time.perf_counter()
    with opener.open(req, timeout=1800) as r:
        out = json.loads(r.read().decode("utf-8"))
    return out, time.perf_counter() - t0, body


def report(tag: str, resp: dict, wall: float) -> dict:
    u = resp.get("usage") or {}
    ch = (resp.get("choices") or [{}])[0]
    msg = ch.get("message") or {}
    calls = msg.get("tool_calls") or []
    out_tok = u.get("completion_tokens") or 0
    think = (u.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0
    print(f"  {tag:14} wall {wall:6.2f}s | prompt {u.get('prompt_tokens'):>6} "
          f"(cached {u.get('prompt_tokens_details', {}).get('cached_tokens', 0):>6}) "
          f"| out {out_tok:>4} (think {think:>4}) | tps {out_tok/wall:5.1f} "
          f"| finish {ch.get('finish_reason'):<10} | tools {[c['function']['name'] for c in calls]}")
    return {
        "tag": tag, "wall": wall, "out": out_tok, "think": think,
        "prompt": u.get("prompt_tokens"), "tools": [c["function"]["name"] for c in calls],
        "finish": ch.get("finish_reason"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--effort", default="none")
    ap.add_argument("--system-chars", type=int, default=90_000)
    args = ap.parse_args()

    system = build_system_prompt(args.system_chars)
    print(f"system prompt: {len(system):,} chars")

    # Turn 1 (cold): forces a full prefill of the system prompt.
    task = "用 Bash 列出 D:\\ai-ninfer\\artifacts 目录下的文件名，不要做别的。"
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": task}]
    r1, w1, _ = call(msgs, args.effort)
    s1 = report("turn1-cold", r1, w1)

    calls = ((r1.get("choices") or [{}])[0].get("message") or {}).get("tool_calls") or []
    if not calls:
        print("  !! no tool call on turn 1; stopping")
        return 1
    tool_call = calls[0]
    tool_out = "bonsai2.5-27b-pruned.ninfer\nbonsai2.5-27b-pruned.ninfer"

    # Turn 2: same system prompt + history -> should hit prefix cache.
    msgs += [
        {"role": "assistant", "content": None, "tool_calls": calls},
        {"role": "tool", "tool_call_id": tool_call["id"], "content": tool_out},
    ]
    r2, w2, _ = call(msgs, args.effort)
    s2 = report("turn2-cached", r2, w2)

    # Turn 3: one more round, growing context.
    calls2 = ((r2.get("choices") or [{}])[0].get("message") or {}).get("tool_calls") or []
    if calls2:
        msgs += [
            {"role": "assistant", "content": None, "tool_calls": calls2},
            {"role": "tool", "tool_call_id": calls2[0]["id"],
             "content": "# TUNING\n\n262k best params..."},
        ]
        r3, w3, _ = call(msgs, args.effort)
        s3 = report("turn3-cached", r3, w3)
    else:
        s3 = None

    # Follow-up question reusing the identical prefix (simulates a new user turn).
    msgs4 = [{"role": "system", "content": system},
             {"role": "user", "content": "这份文档里 prefill-chunk 的推荐值是多少？一句话回答。"}]
    r4, w4, _ = call(msgs4, args.effort, max_tokens=1024)
    s4 = report("newturn-cached", r4, w4)

    total = w1 + w2 + (s3["wall"] if s3 else 0)
    print(f"\n  AGENT TOTAL (3 turns): {total:.2f}s | "
          f"cold share {w1/total*100:.0f}%")
    print(f"  cache hit after warmup: turn2 {w2*1000:.0f} ms, "
          f"new-turn {w4*1000:.0f} ms")
    print("JSON " + json.dumps([s1, s2, s3, s4], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
