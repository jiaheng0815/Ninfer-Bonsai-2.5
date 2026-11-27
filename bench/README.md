# Benchmarks

All default model IDs and artifact paths target `bonsai2.5-27b`. These scripts
run against an existing NInfer build and artifact; they do not build either one.
Documentation reviewed: **2026-11-27**.

| Requirement | Default |
|---|---|
| Server executable | `build/b1/apps/ninfer-serve.exe` |
| Artifact | `artifacts/bonsai2.5-27b-pruned.ninfer` |
| Base URL | `http://127.0.0.1:8080/v1` |
| Model ID | `bonsai2.5-27b` |

| Script | Purpose |
|---|---|
| `bonsai25_bench.py` | Reasoning, completion, and latency sample |
| `bench.py` | Warmup, prefill, decode, and process-lifetime measurements |
| `effort_bench.py` | `none`, `low`, `medium`, and `xhigh` latency matrix |
| `effort_quality.py` | Repeatable quality comparison across thinking budgets |
| `agent_path_bench.py` | Cold start, cache hit, and cross-session agent path |
| `depth_test.py` | Long-context prefill and decode |
| `prefix_test.py` | Prefix-cache behavior |
| `agent_bench.py` | Multi-turn tool-call path |
| `analyze.py` | Summarize benchmark logs |
| `sweep*.sh` | Tuning sweeps for chunk, draft, state, and KV variants |

Run the Bonsai 2.5 prompt suite:

```powershell
launch\serve_detached.bat
python bench\bonsai25_bench.py --model bonsai2.5-27b --effort none
launch\stop_server.bat
```

The thinking-effort and agent measurements referenced by
[`docs/TUNING_AGENT.md`](../docs/TUNING_AGENT.md) use:

```powershell
python bench\effort_bench.py --repeat 2 --max-tokens 2048
python bench\effort_quality.py
python bench\agent_path_bench.py --effort none --system-chars 90000
```

Artifact and executable overrides can be set before running a script:

```powershell
$Repo = (Get-Location).Path
$env:NINFER_ARTIFACT = Join-Path $Repo 'artifacts\bonsai2.5-27b-pruned.ninfer'
$env:NINFER_SERVE_EXE = Join-Path $Repo 'build\b1\apps\ninfer-serve.exe'
```

`bench.py`, `depth_test.py`, and `prefix_test.py` start their own server on
port 8099. Confirm that port is free first. `bonsai25_bench.py`,
`effort_bench.py`, `effort_quality.py`, and `agent_path_bench.py` call an
existing server on port 8080. The `sweep*.sh` helpers target Bash and have not
been validated as the supported Windows workflow. They derive the repository
root from their own location and honor `NINFER_TUNE_LOGDIR`, `NINFER_ARTIFACT`,
and `NINFER_ORIGINAL_ARTIFACT`.

The full MMLU evaluation lives under [`eval/mmlu/`](../eval/mmlu/). Its current
summary uses 57 subjects and all 14,042 test questions.
