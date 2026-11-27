# Bonsai 2.5 artifacts

Large `.ninfer` files are intentionally excluded from Git.

The current source snapshot is source-only. A fresh clone therefore has no
artifact files until the conversion steps below are completed. Documentation
reviewed: **2026-11-27**.

## Local artifacts

| File | Size | Description |
|---|---:|---|
| `bonsai2.5-27b.ninfer` | 8,306,927,628 bytes | Full 248,320-token vocabulary; SHA-256 `180d8e99d59ba924e8daf2c342fbf70391072f23bdd19b3dfd99c7825c1f3ab9` |
| `bonsai2.5-27b-pruned.ninfer` | 8,191,600,396 bytes | Default 208,030-token vocabulary; SHA-256 `d18a20b869c77e9adaa8858010f736549e225d4b5f3befd0a904752e0c013ac6` |
| `pruned/` | about 12 MB | Pruned tokenizer resources and token remap |

Default model ID: `bonsai2.5-27b`

The engine source is compiled for the pruned 208,030-token domain. Use the
pruned artifact with the launchers in this repository. The full-vocabulary
artifact is retained as conversion input and does not match the default
compiler-domain binding.

## Source

| Item | Value |
|---|---|
| Upstream repository | `prism-ml/Ternary-Bonsai-2.5-27B-GGUF` |
| GGUF file | `Ternary-Bonsai-2.5-27B-PQ2_0.gguf` |
| GGUF size | 7,253,354,848 bytes |
| GGUF SHA-256 | `103a11c94324029d8bae3f8152f30bba414730064cfb77438f8589db72e1aa85` |
| Quantization | PQ2_0 / 2.125 bits per weight |
| Architecture | Qwen3.8-27B |
| Native context | 262,144 tokens |
| Template source | `wei231/ternary-bonsai-3080-sm86-ninfer`; local path `models/template/model.ninfer` |
| Template SHA-256 | `83ab6624531c5d92b2df52f0fe18e9ceeafc3dc03a8d63a9fe6a5452a55a55a4` |

The template file and the `guide/tools/pack.py` packer are not tracked by this
repository. Supply them locally before running the build commands.

## Build

```powershell
$env:REPO = (Get-Location).Path
if (-not $env:NINFER_GGUF) {
  throw 'Set NINFER_GGUF to the Ternary Bonsai 2.5 PQ2_0 GGUF file'
}
$env:GGUF = $env:NINFER_GGUF

python "$env:REPO\guide\tools\pack.py" check `
  --gguf "$env:GGUF" `
  --template "$env:REPO\models\template\model.ninfer"

python "$env:REPO\guide\tools\pack.py" build `
  "$env:REPO\artifacts\bonsai2.5-27b.ninfer" `
  --gguf "$env:GGUF" `
  --template "$env:REPO\models\template\model.ninfer"

python "$env:REPO\conversion\prune_vocab.py" `
  --artifact "$env:REPO\artifacts\bonsai2.5-27b.ninfer" `
  --out-dir "$env:REPO\artifacts\pruned"

python "$env:REPO\conversion\rebuild_artifact.py" `
  --artifact "$env:REPO\artifacts\bonsai2.5-27b.ninfer" `
  --pruned "$env:REPO\artifacts\pruned" `
  --out "$env:REPO\artifacts\bonsai2.5-27b-pruned.ninfer"

python "$env:REPO\conversion\verify\check_pruned_artifact.py" `
  --src "$env:REPO\artifacts\bonsai2.5-27b.ninfer" `
  --dst "$env:REPO\artifacts\bonsai2.5-27b-pruned.ninfer" `
  --pruned "$env:REPO\artifacts\pruned"
```
