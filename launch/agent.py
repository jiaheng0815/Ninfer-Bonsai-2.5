#!/usr/bin/env python3
"""Minimal coding agent for the local NInfer server.

Why this exists
---------------
Claude Code sends a ~22,600-token system prompt on *every* request (built-in tool
schemas + behaviour rules + environment dump).  On a 16 GB card prefill runs at
~632 tok/s, i.e. ~1.6 ms per token, so that fixed block costs ~36 s before the
model reads a single word of your question.

This client sends ~600 tokens instead: four small tool schemas and a short rule
block.  First turn lands in 1-3 s, each later turn costs only the new tokens.

Trade-off: no subagents, no MCP, no TodoWrite.  Just read / write / edit / run.

Usage
-----
    python agent.py                       # interactive
    python agent.py "fix the failing test"  # one-shot
    python agent.py --shell bash          # use Git Bash instead of cmd

Commands in interactive mode: /clear  /stats  /exit
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = os.environ.get("NINFER_BASE", "http://127.0.0.1:8080/v1")
MODEL = os.environ.get("NINFER_MODEL", "bonsai2.5-27b")

# Keep this short -- every token here is paid on every single request.
SYSTEM_PROMPT = """You are a coding assistant on Windows ({shell} shell). Use the tools to inspect and change files.

Rules:
- Read a file before you edit it.
- Use Edit for small changes, Write only for new files.
- Never invent file contents; if you need to know, read.
- Keep replies short. Say what you changed.
- If a command fails, read the error before retrying.

cwd: {cwd}
"""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "Bash",
            "description": "Run a shell command. Returns stdout and stderr.",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string", "description": "Command line to run"}},
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "Read",
            "description": "Read a UTF-8 text file. Returns numbered lines.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path"},
                    "offset": {"type": "integer", "description": "First line (1-based)"},
                    "limit": {"type": "integer", "description": "Max lines, default 400"},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "Write",
            "description": "Create or overwrite a file with the given content.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path"},
                    "content": {"type": "string", "description": "Full file content"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "Edit",
            "description": "Replace one exact occurrence of old_string with new_string in a file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path"},
                    "old_string": {"type": "string", "description": "Exact text to replace; must be unique"},
                    "new_string": {"type": "string", "description": "Replacement text"},
                },
                "required": ["path", "old_string", "new_string"],
            },
        },
    },
]

# Refuse the handful of commands that can destroy a machine.  This is a guard
# rail, not a sandbox: it stops accidents, not a determined operator.
DANGEROUS = [
    r"\brm\s+-[a-z]*r[a-z]*f|\brm\s+-[a-z]*f[a-z]*r",
    r"\bdel\s+/[sq]\b",
    r"\brd\s+/s\b",
    r"\bformat\s+[a-z]:",
    r"\bdiskpart\b",
    r"\bmkfs\b",
    r"\bdd\s+if=",
    r"\bshutdown\b",
    r"\breg\s+delete\b",
    r"\bRemove-Item\b.*-Recurse",
]

MAX_TOOL_OUTPUT = 8000      # chars handed back to the model
MAX_READ_LINES = 400


def _shorten(text: str, limit: int = MAX_TOOL_OUTPUT) -> str:
    if len(text) <= limit:
        return text
    head = text[: limit // 2]
    tail = text[-limit // 2 :]
    return f"{head}\n\n... [{len(text) - limit} chars truncated] ...\n\n{tail}"


def tool_bash(command: str, shell: str) -> str:
    for pattern in DANGEROUS:
        if re.search(pattern, command, re.IGNORECASE):
            return f"REFUSED: command matches destructive pattern /{pattern}/. Not executed."
    argv = ["cmd", "/c", command] if shell == "cmd" else ["bash", "-lc", command]
    try:
        proc = subprocess.run(
            argv, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=180, cwd=os.getcwd(),
        )
    except subprocess.TimeoutExpired:
        return "ERROR: command timed out after 180 s"
    except FileNotFoundError as exc:
        return f"ERROR: shell not available ({exc})"
    parts = []
    if proc.stdout.strip():
        parts.append(proc.stdout.rstrip())
    if proc.stderr.strip():
        parts.append("[stderr]\n" + proc.stderr.rstrip())
    body = "\n".join(parts) or "(no output)"
    return _shorten(f"{body}\n[exit {proc.returncode}]")


def tool_read(path: str, offset: int = 1, limit: int = MAX_READ_LINES) -> str:
    p = Path(path)
    if not p.exists():
        return f"ERROR: no such file: {path}"
    if p.is_dir():
        return f"ERROR: {path} is a directory"
    try:
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as exc:
        return f"ERROR: cannot read {path}: {exc}"
    offset = max(1, int(offset or 1))
    limit = min(max(1, int(limit or MAX_READ_LINES)), MAX_READ_LINES)
    window = lines[offset - 1 : offset - 1 + limit]
    if not window:
        return f"ERROR: offset {offset} is past end of file ({len(lines)} lines)"
    out = "\n".join(f"{offset + i:5d}  {line}" for i, line in enumerate(window))
    if len(lines) > offset - 1 + limit:
        out += f"\n... [{len(lines) - (offset - 1 + limit)} more lines]"
    return _shorten(out)


def tool_write(path: str, content: str) -> str:
    p = Path(path)
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    except OSError as exc:
        return f"ERROR: cannot write {path}: {exc}"
    return f"Wrote {len(content)} chars to {path}"


def tool_edit(path: str, old_string: str, new_string: str) -> str:
    p = Path(path)
    if not p.exists():
        return f"ERROR: no such file: {path}"
    try:
        text = p.read_text(encoding="utf-8")
    except OSError as exc:
        return f"ERROR: cannot read {path}: {exc}"
    count = text.count(old_string)
    if count == 0:
        return "ERROR: old_string not found. Read the file and copy the text exactly."
    if count > 1:
        return f"ERROR: old_string appears {count} times; add surrounding context to make it unique."
    try:
        p.write_text(text.replace(old_string, new_string, 1), encoding="utf-8")
    except OSError as exc:
        return f"ERROR: cannot write {path}: {exc}"
    return f"Edited {path} (+{len(new_string)} / -{len(old_string)} chars)"


def run_tool(name: str, raw_args: str, shell: str) -> str:
    try:
        args = json.loads(raw_args or "{}")
    except json.JSONDecodeError as exc:
        return f"ERROR: malformed arguments JSON: {exc}"
    if not isinstance(args, dict):
        return "ERROR: arguments must be a JSON object"
    try:
        if name == "Bash":
            return tool_bash(args.get("command", ""), shell)
        if name == "Read":
            return tool_read(args.get("path", ""), args.get("offset", 1), args.get("limit", MAX_READ_LINES))
        if name == "Write":
            return tool_write(args.get("path", ""), args.get("content", ""))
        if name == "Edit":
            return tool_edit(args.get("path", ""), args.get("old_string", ""), args.get("new_string", ""))
    except Exception as exc:  # noqa: BLE001 - tool errors must never kill the loop
        return f"ERROR: {type(exc).__name__}: {exc}"
    return f"ERROR: unknown tool {name!r}"


def stream_turn(messages: list, shell: str, show_reasoning: bool) -> tuple[dict, dict]:
    """One model call, streamed. Returns (assistant_message, stats)."""
    body = {
        "model": MODEL,
        "messages": messages,
        "tools": TOOLS,
        "tool_choice": "auto",
        "max_tokens": 8192,
        "temperature": 0.2,
        "reasoning_effort": "none",
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    req = urllib.request.Request(
        f"{BASE}/chat/completions",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer local"},
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    started = time.perf_counter()
    ttft = None
    text_parts: list[str] = []
    calls: dict[int, dict] = {}
    usage: dict = {}
    finish = ""

    try:
        with opener.open(req, timeout=1800) as resp:
            for raw in resp:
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
                for choice in evt.get("choices") or []:
                    delta = choice.get("delta") or {}
                    if delta.get("content"):
                        if ttft is None:
                            ttft = time.perf_counter() - started
                        text_parts.append(delta["content"])
                        print(delta["content"], end="", flush=True)
                    if show_reasoning and delta.get("reasoning_content"):
                        print(delta["reasoning_content"], end="", flush=True)
                    for tc in delta.get("tool_calls") or []:
                        idx = tc.get("index", 0)
                        slot = calls.setdefault(idx, {"id": "", "name": "", "arguments": ""})
                        if tc.get("id"):
                            slot["id"] = tc["id"]
                        fn = tc.get("function") or {}
                        if fn.get("name"):
                            slot["name"] = fn["name"]
                        if fn.get("arguments"):
                            slot["arguments"] += fn["arguments"]
                    if choice.get("finish_reason"):
                        finish = choice["finish_reason"]
    except urllib.error.URLError as exc:
        raise SystemExit(f"cannot reach {BASE} ({exc}). Start the engine first.")

    wall = time.perf_counter() - started
    message: dict = {"role": "assistant", "content": "".join(text_parts) or None}
    if calls:
        message["tool_calls"] = [
            {
                "id": slot["id"] or f"call_{i}",
                "type": "function",
                "function": {"name": slot["name"], "arguments": slot["arguments"] or "{}"},
            }
            for i, slot in sorted(calls.items())
        ]
    stats = {
        "wall": wall,
        "ttft_ms": round((ttft or wall) * 1000),
        "out": usage.get("completion_tokens") or 0,
        "prompt": usage.get("prompt_tokens") or 0,
        "cached": (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0,
        "finish": finish,
    }
    return message, stats


def report(stats: dict) -> None:
    speed = stats["out"] / stats["wall"] if stats["wall"] > 0 else 0
    cache = stats["cached"]
    cache_note = f", cache {cache:,}" if cache else ""
    print(
        f"\n  [{stats['wall']:.2f}s | ttft {stats['ttft_ms']} ms | "
        f"{stats['out']} tok @ {speed:.1f} t/s | prompt {stats['prompt']:,}{cache_note}"
        f"{' | ' + stats['finish'] if stats['finish'] else ''}]"
    )


def agent_loop(messages: list, shell: str, show_reasoning: bool, max_steps: int = 12) -> None:
    for _ in range(max_steps):
        message, stats = stream_turn(messages, shell, show_reasoning)
        report(stats)
        messages.append(message)

        calls = message.get("tool_calls") or []
        if not calls:
            return
        for call in calls:
            name = call["function"]["name"]
            args = call["function"]["arguments"]
            preview = args if len(args) <= 160 else args[:160] + "..."
            print(f"  -> {name} {preview}")
            result = run_tool(name, args, shell)
            print(f"  <- {result.splitlines()[0][:160] if result else '(empty)'}")
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})
    print("  [stopped: reached max tool steps]")


def main() -> int:
    global MODEL, BASE

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    ap = argparse.ArgumentParser(description="Minimal coding agent for NInfer (~600 token system prompt).")
    ap.add_argument("task", nargs="*", help="one-shot task; omit for interactive mode")
    ap.add_argument("--shell", choices=["cmd", "bash"], default="cmd", help="shell used by Bash (default: cmd)")
    ap.add_argument("--think", action="store_true", help="print reasoning_content as it streams")
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--base", default=BASE)
    args = ap.parse_args()

    MODEL, BASE = args.model, args.base

    system = SYSTEM_PROMPT.format(shell=args.shell, cwd=os.getcwd())
    messages: list[dict] = [{"role": "system", "content": system}]

    if args.task:
        messages.append({"role": "user", "content": " ".join(args.task)})
        agent_loop(messages, args.shell, args.think)
        return 0

    print(f"agent -> {BASE} | model {MODEL} | shell {args.shell}")
    print(f"system prompt ~{len(system) // 3} tok | commands: /clear /stats /exit\n")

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
            messages = [{"role": "system", "content": system}]
            print("(history cleared)")
            continue
        if user == "/stats":
            approx = sum(len(str(m.get("content") or "")) for m in messages) // 3
            print(f"(turns={len(messages) - 1}, ~{approx:,} tok of history)")
            continue

        messages.append({"role": "user", "content": user})
        agent_loop(messages, args.shell, args.think)
        print()


if __name__ == "__main__":
    raise SystemExit(main())
