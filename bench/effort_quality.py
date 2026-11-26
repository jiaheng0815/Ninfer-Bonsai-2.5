"""Compare answer quality between reasoning_effort levels on the same prompts.

Dumps full content to logs/effort-quality.md so a human can diff the answers.
"""
from __future__ import annotations

import json
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
BASE = "http://127.0.0.1:8080/v1/chat/completions"
MODEL = "bonsai2.5-27b"

CASES = {
    "chat-rewrite": "帮我把这句话改得更口语一点：本项目采用三重量化方案以降低显存占用。",
    "chat-why-ssd": "用两句话说明为什么 SSD 比机械硬盘快。",
    "code-ipv4": "写一个 Python 函数，判断一个字符串是不是合法的 IPv4 地址，要求处理边界情况。",
    "code-review": "这段代码有什么问题？\n```python\ndef get_user(id):\n    return db.query('SELECT * FROM users WHERE id=' + id)\n```",
    "code-refactor": "把下面这段代码重构成带类型注解、有错误处理的版本：\n```python\ndef load(p):\n    f = open(p)\n    d = json.load(f)\n    return d['items']\n```",
}
EFFORTS = ["none", "medium", "xhigh"]


def call(prompt: str, effort: str, max_tokens: int = 4096) -> dict:
    body = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.3,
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
    wall = time.perf_counter() - t0
    msg = (out.get("choices") or [{}])[0].get("message") or {}
    u = out.get("usage") or {}
    return {
        "wall": round(wall, 2),
        "content": msg.get("content") or "",
        "reasoning": msg.get("reasoning_content") or "",
        "out_tok": u.get("completion_tokens") or 0,
        "think_tok": (u.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0,
        "finish": (out.get("choices") or [{}])[0].get("finish_reason"),
    }


def main() -> int:
    lines = ["# reasoning_effort 输出质量对照\n"]
    for name, prompt in CASES.items():
        lines.append(f"\n## {name}\n\n**prompt**：{prompt}\n")
        for effort in EFFORTS:
            r = call(prompt, effort)
            print(f"{name:14} {effort:7} wall {r['wall']:6.2f}s "
                  f"out {r['out_tok']:5} think {r['think_tok']:5} finish {r['finish']}")
            lines.append(
                f"\n### {effort}  ({r['wall']}s · {r['out_tok']} tok · "
                f"think {r['think_tok']} · {r['finish']})\n\n"
                f"```\n{r['content'].strip()}\n```\n"
            )
    with open("logs/effort-quality.md", "w", encoding="utf-8") as f:
        f.write("".join(lines))
    print("\nwrote logs/effort-quality.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
