# Ninfer Bonsai 2.5

Ternary Bonsai 2.5 27B on the NInfer inference engine.

- GitHub: <https://github.com/jiaheng0815/Ninfer-Bonsai-2.5>
- Base model: [PrismML/Ternary-Bonsai-2.5-27B-GGUF](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF)
- Upstream architecture: Qwen3.8-27B
- Quantization: PQ2_0, 2.125 bits per weight
- Context: 262,144 tokens
- License: Apache-2.0

The initial release is published on GitHub only. Hugging Face and ModelScope
artifacts will be added in a later step, so this repository contains no links to
not-yet-created model repositories.

This repository packages Bonsai 2.5 as an NInfer v2 artifact compatible with the
existing Blackwell `sm_120a` engine in this tree. The target text weights,
output head, and Hadamard sign table come from Bonsai 2.5. Compatible frontend,
vision tower, and MTP resources are borrowed from the validated template because
the current NInfer v2 loader does not consume the newer v3 auxiliary bundles.

## Current status

Validated on Windows 11 with an NVIDIA RTX 5060 Ti 16 GB:

| Check | Result |
|---|---|
| Upstream GGUF size | 7,253,354,848 bytes |
| Upstream SHA-256 | `103a11c94324029d8bae3f8152f30bba414730064cfb77438f8589db72e1aa85` |
| Pruned artifact | `artifacts/bonsai2.5-27b-pruned.ninfer` |
| Artifact size | 8,191,600,396 bytes |
| Artifact SHA-256 | `d18a20b869c77e9adaa8858010f736549e225d4b5f3befd0a904752e0c013ac6` |
| Weight load | 4.1 s |
| Full 262k capacity | 447.4 MiB free VRAM |
| Smoke test | `27 * 3 -> 81`, finish `stop` |
| MTP smoke test | 3/3 accepted drafts |

## Quick start

```powershell
cd D:\ai-ninfer
launch\launch_windows.bat
```

The service starts at `http://127.0.0.1:8080/v1` with model ID
`bonsai2.5-27b`.

```powershell
curl.exe http://127.0.0.1:8080/v1/models

$body = @{
  model = 'bonsai2.5-27b'
  messages = @(@{ role = 'user'; content = '用一句话解释三重量化。' })
  max_tokens = 512
  reasoning_effort = 'none'
} | ConvertTo-Json -Depth 10

curl.exe http://127.0.0.1:8080/v1/chat/completions `
  -H "Content-Type: application/json" -d $body
```

Other entry points:

| Purpose | Command |
|---|---|
| Full context and vision | `launch\launch_windows.bat` |
| Text/code-agent profile | `launch\launch_chat_agent.bat` |
| Background server | `launch\serve_detached.bat` |
| Terminal chat | `launch\chat.bat` |
| Coding agent | `launch\launch_chat_agent.bat` |
| Claude Code switch | `launch\switch-claude-code.ps1 -Mode ninfer` |

## Artifacts

Large model files are ignored by Git.

| File | Size | Purpose |
|---|---:|---|
| `artifacts/bonsai2.5-27b.ninfer` | 7.736 GiB | Full 248,320-token vocabulary |
| `artifacts/bonsai2.5-27b-pruned.ninfer` | 7.629 GiB | Default pruned artifact, 208,030 tokens |
| `artifacts/pruned/` | about 12 MB | Pruned tokenizer resources and remap table |
| `models/template/model.ninfer` | 7.736 GiB | Local conversion template, not committed |

## Reproduce

Download the official PQ2_0 GGUF:

```powershell
python conversion\parallel_dl.py `
  --url "https://hf-mirror.com/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/resolve/main/Ternary-Bonsai-2.5-27B-PQ2_0.gguf?download=true" `
  --out "E:\models\prism-ml\Ternary-Bonsai-2.5-27B-GGUF\Ternary-Bonsai-2.5-27B-PQ2_0.gguf" `
  --size 7253354848 `
  --sha256 103a11c94324029d8bae3f8152f30bba414730064cfb77438f8589db72e1aa85 `
  --conn 12 --chunk-mb 32
```

Validate and build the engine-compatible artifact:

```powershell
python guide\tools\pack.py check `
  --gguf "E:\models\prism-ml\Ternary-Bonsai-2.5-27B-GGUF\Ternary-Bonsai-2.5-27B-PQ2_0.gguf" `
  --template "models\template\model.ninfer"

python guide\tools\pack.py build "artifacts\bonsai2.5-27b.ninfer" `
  --gguf "E:\models\prism-ml\Ternary-Bonsai-2.5-27B-GGUF\Ternary-Bonsai-2.5-27B-PQ2_0.gguf" `
  --template "models\template\model.ninfer"
```

Prune and verify:

```powershell
python conversion\prune_vocab.py `
  --artifact "artifacts\bonsai2.5-27b.ninfer" `
  --out-dir "artifacts\pruned"

python conversion\rebuild_artifact.py `
  --artifact "artifacts\bonsai2.5-27b.ninfer" `
  --pruned "artifacts\pruned" `
  --out "artifacts\bonsai2.5-27b-pruned.ninfer"

python conversion\verify\check_pruned_artifact.py `
  --src "artifacts\bonsai2.5-27b.ninfer" `
  --dst "artifacts\bonsai2.5-27b-pruned.ninfer" `
  --pruned "artifacts\pruned"
```

## Documentation

- [docs/BONSAI25_DEPLOYMENT.md](docs/BONSAI25_DEPLOYMENT.md): end-to-end conversion and validation
- [docs/CONVERSION_GUIDE.md](docs/CONVERSION_GUIDE.md): artifact conversion
- [docs/USAGE.md](docs/USAGE.md): API, clients, vision, and troubleshooting
- [docs/TUNING.md](docs/TUNING.md): 262k memory and launch settings
- [docs/TUNING_AGENT.md](docs/TUNING_AGENT.md): coding-agent profile
- [docs/VOCAB_PRUNE.md](docs/VOCAB_PRUNE.md): 248,320 to 208,030 token pruning
- [docs/BENCHMARKS.md](docs/BENCHMARKS.md): current 2.5 validation record
- [engine/README.md](engine/README.md): engine patches and build notes

## Layout

```text
artifacts/      Local .ninfer artifacts and conversion notes
bin/            llama.cpp-flavoured launcher
conversion/     Download, prune, rebuild, and verification tools
docs/           Deployment and usage documentation
engine/         Engine patch and build notes
guide/          Local NInfer artifact packer reference
launch/         Windows launchers and clients
src/cranebw/    Patched NInfer source
tests/          End-to-end API checks
```
