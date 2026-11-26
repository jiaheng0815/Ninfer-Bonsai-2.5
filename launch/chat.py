#!/usr/bin/env python3
"""Terminal chat client for the local NInfer server (OpenAI-compatible).

Multi-turn, with prefix caching on the server side: each turn only pays for the new
suffix.  Reasoning comes back in `reasoning_content` -- this client prints it dim and
separately from the answer, because the model thinks before it answers and a client
that only renders `content` looks frozen for a while.

Commands: /clear  /think  /effort X  /stats  /max N  /temp F  /exit

`/effort` takes none|low|medium|xhigh.  Default is `none`: for everyday chat the
model then starts answering immediately instead of thinking silently for 1-3 s
first.  Measured trade-offs are in docs/TUNING_AGENT.md -- notably, a high
effort level combined with a small max_tokens can spend the whole budget on
thinking and return an empty answer.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8080/v1"
# 模型名可用命令行参数或环境变量覆盖，默认 Bonsai 2.5
MODEL = os.environ.get("NINFER_MODEL") or (sys.argv[1] if len(sys.argv) > 1 else "bonsai2.5-27b")
DIM = "\033[2m"
OFF = "\033[0m"


EFFORTS = ("none", "low", "medium", "xhigh")


def call(messages: list[dict], max_tokens: int, temperature: float | None,
         effort: str = "none") -> tuple[dict, float]:
    body = {"model": MODEL, "messages": messages, "max_tokens": max_tokens,
            "reasoning_effort": effort}
    if temperature is not None:
        body["temperature"] = temperature
    req = urllib.request.Request(
        f"{BASE}/chat/completions",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=1800) as r:
            return json.loads(r.read().decode("utf-8")), time.perf_counter() - started
    except urllib.error.URLError as e:
        raise SystemExit(f"cannot reach {BASE} ({e}). Start the server first: start-server.cmd")


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    history: list[dict] = []
    max_tokens = 2048
    temperature: float | None = 1.0
    effort = "none"
    show_thinking = True

    print(f"NInfer chat -> {BASE} | model {MODEL}")
    print("commands: /clear /think /effort X /stats /max N /temp F /exit\n")

    while True:
        try:
            user = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not user:
            continue
        if user in ("/exit", "/quit"):
            return 0
        if user == "/clear":
            history.clear()
            print("(history cleared)")
            continue
        if user == "/think":
            show_thinking = not show_thinking
            print(f"(thinking shown: {show_thinking})")
            continue
        if user.startswith("/max "):
            max_tokens = int(user.split()[1])
            print(f"(max_tokens={max_tokens})")
            continue
        if user.startswith("/effort"):
            parts = user.split()
            if len(parts) < 2:
                print(f"(effort={effort}; choose from {', '.join(EFFORTS)})")
                continue
            want = parts[1].lower()
            if want not in EFFORTS:
                print(f"(unknown effort {want!r}; choose from {', '.join(EFFORTS)})")
                continue
            effort = want
            note = ""
            if effort != "none" and max_tokens < 4096:
                note = ("  [warn] high effort + small max_tokens can return an empty "
                        "answer; raise it with /max 8192")
            print(f"(effort={effort}){note}")
            continue
        if user.startswith("/temp "):
            temperature = float(user.split()[1])
            print(f"(temperature={temperature})")
            continue
        if user == "/stats":
            print(f"(turns={len(history)}, max_tokens={max_tokens}, "
                  f"temperature={temperature}, effort={effort})")
            continue

        history.append({"role": "user", "content": user})
        data, wall = call(history, max_tokens, temperature, effort)
        msg = data["choices"][0]["message"]
        content = msg.get("content") or ""
        thinking = msg.get("reasoning_content") or ""
        if show_thinking and thinking:
            print(f"{DIM}[thinking] {thinking.strip()}{OFF}")
        if not content.strip():
            finish = data["choices"][0].get("finish_reason")
            print(f"bot> {DIM}(empty answer -- finish={finish}; "
                  f"raise max_tokens or lower effort){OFF}")
        else:
            print(f"bot> {content.strip()}")
        t = data.get("timings") or {}
        usage = data.get("usage") or {}
        print(f"     {wall:.2f}s wall | "
              f"{usage.get('completion_tokens', t.get('predicted_n'))} tok | "
              f"decode {t.get('predicted_per_second', 0):.1f} t/s | "
              f"prefill {t.get('prompt_per_second', 0):.1f} t/s "
              f"({t.get('prompt_n', 0)} tok, cached {t.get('cache_n', 0)}) | "
              f"MTP {t.get('draft_n_accepted', 0)}/{t.get('draft_n', 0)}")
        history.append({"role": "assistant", "content": content})


if __name__ == "__main__":
    raise SystemExit(main())
