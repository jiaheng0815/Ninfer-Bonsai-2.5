# Bonsai 2.5 artifacts

Large `.ninfer` files are intentionally excluded from Git.

## Local artifacts

| File | Size | Description |
|---|---:|---|
| `bonsai2.5-27b.ninfer` | 8,306,927,628 bytes | Full 248,320-token vocabulary |
| `bonsai2.5-27b-pruned.ninfer` | 8,191,600,396 bytes | Default 208,030-token vocabulary |
| `pruned/` | about 12 MB | Pruned tokenizer resources and token remap |

Default model ID: `bonsai2.5-27b`

Default artifact SHA-256:

`d18a20b869c77e9adaa8858010f736549e225d4b5f3befd0a904752e0c013ac6`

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

## Build

```powershell
$env:REPO = "D:\ai-ninfer"
$env:GGUF = "E:\models\prism-ml\Ternary-Bonsai-2.5-27B-GGUF\Ternary-Bonsai-2.5-27B-PQ2_0.gguf"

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
