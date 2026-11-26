# Benchmarks

All default model IDs and artifact paths target `bonsai2.5-27b`.

| Script | Purpose |
|---|---|
| `bonsai25_bench.py` | Reasoning, completion, and latency sample |
| `bench.py` | Warmup, prefill, decode, and process-lifetime measurements |
| `depth_test.py` | Long-context prefill and decode |
| `prefix_test.py` | Prefix-cache behavior |
| `agent_bench.py` | Multi-turn tool-call path |
| `analyze.py` | Summarize benchmark logs |

Run the Bonsai 2.5 prompt suite:

```powershell
launch\serve_detached.bat
python bench\bonsai25_bench.py --model bonsai2.5-27b --effort none
launch\stop_server.bat
```

Artifact and executable overrides:

```powershell
$env:NINFER_ARTIFACT = "D:\ai-ninfer\artifacts\bonsai2.5-27b-pruned.ninfer"
$env:NINFER_SERVE_EXE = "D:\ai-ninfer\build\b1\apps\ninfer-serve.exe"
```
