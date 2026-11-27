# Bonsai 2.5 validation results

This page contains only measurements taken on the current
`bonsai2.5-27b-pruned.ninfer` artifact.

Documentation reviewed: **2026-11-27**.

| Artifact | Value |
|---|---|
| Path | `artifacts/bonsai2.5-27b-pruned.ninfer` |
| Size | 8,191,600,396 bytes |
| SHA-256 | `d18a20b869c77e9adaa8858010f736549e225d4b5f3befd0a904752e0c013ac6` |

Historical tuning logs under `logs/tune/` were recorded before the public model
ID was finalized and may print `bonsai2-27b`. That is a log label, not a
supported current model ID. Clients and launchers must use `bonsai2.5-27b`.
The tuning runs are dated 2026-10-09, the MMLU report is dated 2026-10-10, and
the latest API smoke log is dated 2026-11-26.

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
| Engine ready including CUDA graphs | 6.4 to 8.5 s across recorded runs |
| Warmup | 1.0 s |
| Weight footprint | 7.62 GiB |
| Runtime reservation at 262k | 6.51 GiB |
| Free VRAM at 262k | 447.4 MiB in the release run; 490.6 MiB in the latest API log |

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

## Long context

The current tuning logs include the following 131k-token measurements at
`nvfp4`, prefill chunk 8192, MTP K=3, and 262,144-token capacity:

| Case | Result |
|---|---:|
| 131,289-token prefill | 271.6 s |
| Prefill throughput | 483.6 tok/s |
| Follow-up prefix hit | 131,282 / 131,316 tokens |
| Cached TTFT | 825 ms |
| Decode at 131k depth | 82.2 tok/s |
| 15,259-token second request | 79.3 ms TTFT |

Source: `logs/tune/depth-131k.log` and `logs/tune/prefix-final.log`. See
[TUNING.md](TUNING.md) for the parameter sweep and memory tradeoffs.

## MMLU

The complete 5-shot MMLU run covers all 14,042 test questions across 57
subjects:

| Metric | Result |
|---|---:|
| Correct | 10,755 / 14,042 |
| Micro accuracy | 76.59% |
| Macro accuracy | 77.71% |
| Unparsed answers | 110 (0.8%, counted as wrong) |
| Mean time per question | 1.27 s |
| Mean prompt | 755 tokens |

Source: [`eval/mmlu/MMLU报告.md`](../eval/mmlu/MMLU报告.md) and
[`eval/mmlu/summary.json`](../eval/mmlu/summary.json). The test requests
answer-letter output without thinking so that the result is comparable to the
standard MMLU protocol.

## Claims awaiting a release rerun

This release record does not yet contain a new PPL table, a new
144,975-token retrieval run, or a new visual quality suite tied to the artifact
hash above. Those older observations remain useful as historical context, but
they are not repeated here as current-release evidence.

Known NInfer schema limitation: regex backreferences such as `(ab)\1` and
`(a*)\1` are not enforced by the current schema constraint engine. The e2e
suite reports these as skipped cases instead of passes.

Reproduce the smoke and benchmark paths:

```powershell
python bench\bonsai25_bench.py --model bonsai2.5-27b
python bench\effort_bench.py --repeat 2 --max-tokens 2048
python bench\depth_test.py --label depth-131k --system-tokens 78000
launch\run_ppl.bat
```
