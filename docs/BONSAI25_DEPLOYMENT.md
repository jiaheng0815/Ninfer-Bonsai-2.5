# Ternary Bonsai 2.5 27B on NInfer

This document records the conversion and validation path used for the default
NInfer v2 artifact in this repository.

Documentation reviewed: **2026-11-27**.

The current source snapshot is source-only. This repository does not track the GGUF,
the `.ninfer` artifacts, `models/template/model.ninfer`, `build/`, or the local
`guide/` packer.

## Target

| Item | Value |
|---|---|
| Model | Ternary Bonsai 2.5 27B |
| Upstream | `prism-ml/Ternary-Bonsai-2.5-27B-GGUF` |
| Source file | `Ternary-Bonsai-2.5-27B-PQ2_0.gguf` |
| Architecture | Qwen3.8-27B |
| Quantization | PQ2_0 |
| Context | 262,144 tokens |
| Default model ID | `bonsai2.5-27b` |

## Prerequisites

Complete these prerequisites once before starting the conversion:

1. Install Python 3.10+ and run
   `python -m pip install -r conversion\requirements.txt`.
2. Build the patched engine with `engine\build_windows.bat`.
3. Obtain a compatible `groupwise-int` template and place it at
   `models\template\model.ninfer`.
4. Obtain the external packer from the ModelScope guide and record its path as
   `$Pack`.

The local `guide/` directory is ignored by Git and is not part of a fresh
clone.

## 1. Download and verify

```powershell
if (-not $env:NINFER_GGUF) {
  throw 'Set NINFER_GGUF to a writable path for Ternary-Bonsai-2.5-27B-PQ2_0.gguf'
}
$env:GGUF = $env:NINFER_GGUF

python conversion\parallel_dl.py `
  --url "https://hf-mirror.com/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/resolve/main/Ternary-Bonsai-2.5-27B-PQ2_0.gguf?download=true" `
  --out $env:GGUF `
  --size 7253354848 `
  --sha256 103a11c94324029d8bae3f8152f30bba414730064cfb77438f8589db72e1aa85 `
  --conn 12 --chunk-mb 32
```

The recorded download completed with the expected SHA-256.

Set the reusable paths for the remaining steps:

```powershell
$Pack = "<path-to-guide>\tools\pack.py"
$Template = "models\template\model.ninfer"
```

## 2. Validate the GGUF

```powershell
python $Pack check `
  --gguf $env:GGUF `
  --template $Template
```

The check covered all eight ternary `(shape, geometry)` combinations and six
representative tensors. Every sampled tensor passed byte round-trip, decode
equality, finite positive scales, and plausible zero density.

## 3. Build the full artifact

```powershell
python $Pack build artifacts\bonsai2.5-27b.ninfer `
  --gguf $env:GGUF `
  --template $Template
```

Result:

```text
8,306,927,628 bytes
7,189,880,844 bytes of Bonsai 2.5 text weights
1126 objects
```

The NInfer v2 target uses the compatible template for vision, frontend, and MTP
resources. The target text tensors, token embedding, output head, norms, and
Hadamard sign vectors are produced from Bonsai 2.5.

## 4. Prune the vocabulary

```powershell
python conversion\prune_vocab.py `
  --artifact artifacts\bonsai2.5-27b.ninfer `
  --out-dir artifacts\pruned

python conversion\rebuild_artifact.py `
  --artifact artifacts\bonsai2.5-27b.ninfer `
  --pruned artifacts\pruned `
  --out artifacts\bonsai2.5-27b-pruned.ninfer
```

The pruner keeps 208,030 tokens: ASCII, symbols, CJK text, partial UTF-8 byte
fallbacks, special tokens, and tokens required by the draft-head shortlist.
Tokenizer self-check passed on Chinese, English, code, mixed text, Cyrillic,
Japanese, and emoji samples.

## 5. Verify the pruned artifact

```powershell
python conversion\verify\check_pruned_artifact.py `
  --src artifacts\bonsai2.5-27b.ninfer `
  --dst artifacts\bonsai2.5-27b-pruned.ninfer `
  --pruned artifacts\pruned
```

Result:

```text
1126 objects, names and order identical
embedding/output head: all 208,030 rows byte-exact
draft head: preserved
draft token IDs: 131,072 unique remapped IDs
frontend resources: expected size and hashes
ALL CHECKS PASSED
```

## 6. Runtime validation

Environment: Windows 11, RTX 5060 Ti 16 GB, engine built for `sm_120a`.

```powershell
launch\launch_windows.bat
```

Observed startup:

```text
weights ready      4.1 s
engine ready       8.5 s
KV                 262,144 tokens / nvfp4
free VRAM          447.4 to 490.6 MiB across recorded runs
model              bonsai2.5-27b
```

Smoke request:

```json
{
  "model": "bonsai2.5-27b",
  "messages": [{"role": "user", "content": "只回复计算结果：27*3 等于多少？"}],
  "max_tokens": 128,
  "temperature": 0,
  "reasoning_effort": "none"
}
```

Response: `81`, finish reason `stop`, 63.5 decode tok/s, MTP 3/3 accepted.

## 7. Run the release checks

With the service still running:

```powershell
pwsh -File tests\e2e-structured.ps1
pwsh -File tests\e2e-strict-tool.ps1
python conversion\verify\check_pruned_serving.py --model bonsai2.5-27b
```

The full MMLU result is recorded in
[`eval/mmlu/MMLU报告.md`](../eval/mmlu/MMLU报告.md). Current benchmark and
long-context evidence is summarized in [BENCHMARKS.md](BENCHMARKS.md).
