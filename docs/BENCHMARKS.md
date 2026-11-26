# Bonsai 2.5 validation results

This page contains only measurements taken on the current
`bonsai2.5-27b-pruned.ninfer` artifact.

Environment:

| Item | Value |
|---|---|
| OS | Windows 11 |
| GPU | NVIDIA RTX 5060 Ti 16 GB |
| Engine | NInfer `sm_120a` |
| Context | 262,144 tokens |
| KV | nvfp4 |
| Prefill chunk | 8192 |
| MTP drafts | 3 |

## Conversion and artifact checks

| Check | Result |
|---|---|
| Upstream GGUF SHA-256 | PASS |
| PQ2_0 geometry and byte round trip | PASS |
| Producer shape and payload-size checks | PASS |
| Pruned object names and order | PASS |
| Embedding and output-head row remap | PASS |
| Draft-head token remap | PASS |
| Pruned artifact verification | ALL CHECKS PASSED |

## Startup

| Metric | Result |
|---|---:|
| Weight load | 4.1 s |
| Engine readiness including CUDA graphs and warmup | 8.5 s |
| Weight footprint | 7.62 GiB |
| Runtime reservation at 262k | 6.51 GiB |
| Free VRAM at 262k | 447.4 MiB |

## Smoke inference

Prompt: `只回复计算结果：27*3 等于多少？`

| Metric | Result |
|---|---:|
| Answer | `81` |
| Finish reason | `stop` |
| Prompt tokens | 25 |
| Completion tokens | 3 |
| Decode | 63.5 tok/s |
| MTP acceptance | 3/3 |

## Full benchmarks

PPL, MMLU, long-context retrieval, and vision quality tables will be added only
after they are rerun against this exact Bonsai 2.5 artifact.

Known NInfer schema limitation: regex backreferences such as `(ab)\1` and
`(a*)\1` are not enforced by the current schema constraint engine. The e2e
suite reports these as skipped cases instead of passes.

Existing scripts can be run as follows:

```powershell
python bench\bonsai25_bench.py --model bonsai2.5-27b
launch\run_ppl.bat
```
