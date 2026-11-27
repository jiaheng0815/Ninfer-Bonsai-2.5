# Ninfer Bonsai 2.5

Ternary Bonsai 2.5 27B on the NInfer inference engine.

- GitHub: <https://github.com/jiaheng0815/Ninfer-Bonsai-2.5>
- Base model: [PrismML/Ternary-Bonsai-2.5-27B-GGUF](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF)
- Upstream architecture: Qwen3.8-27B
- Quantization: PQ2_0, 2.125 bits per weight
- Context: 262,144 tokens
- License: Apache-2.0

> **Current snapshot scope:** the local `v1.0.0.0` tag is a source-only snapshot. The
> repository contains code, scripts, and documentation. It does not contain the
> GGUF, model template, `.ninfer` artifacts, the ignored local `guide/` packer,
> or Windows build outputs. There are no Hugging Face or ModelScope model
> repositories for this snapshot yet.
>
> Documentation reviewed: **2026-11-27**.

This repository packages Bonsai 2.5 as an NInfer v2 artifact compatible with the
Blackwell `sm_120a` engine in this tree. The target text weights, output head,
and Hadamard sign table come from Bonsai 2.5. Compatible frontend, vision tower,
and MTP resources are borrowed from the validated template because the current
NInfer v2 loader does not consume the newer v3 auxiliary bundles.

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
| Full 262k capacity | 447.4 to 490.6 MiB free VRAM across recorded runs |
| Smoke test | `27 * 3 -> 81`, finish `stop` |
| MTP smoke test | 3/3 accepted drafts |
| MMLU 5-shot | 76.59% micro / 77.71% macro on 14,042 test questions |

The full validation record, long-context measurements, and evaluation limits
are in [docs/BENCHMARKS.md](docs/BENCHMARKS.md).

## Requirements

| Item | Requirement |
|---|---|
| GPU | NVIDIA Blackwell `sm_120a`; RTX 5060 Ti 16 GB is the validated target |
| System | Windows 10/11 64-bit |
| Runtime | About 16 GB VRAM for the full 262k profile |
| Source build | Visual Studio 2022 Build Tools, CUDA 13.3, CMake, Ninja |
| Python | 3.10+ and [conversion/requirements.txt](conversion/requirements.txt) |

External files are supplied through environment variables rather than
machine-specific paths:

| Variable | Purpose |
|---|---|
| `NINFER_GGUF` | Ternary Bonsai 2.5 PQ2_0 GGUF input |
| `NINFER_PACK` | External `pack.py` path |
| `NINFER_SRC` | Optional external artifact-container library directory |
| `NINFER_VERIFY` | Optional external four-part verification script directory |
| `NINFER_ARTIFACT` | Optional benchmark artifact override |
| `NINFER_SERVE_EXE` | Optional benchmark executable override |

## Quick start

### Existing verified checkout

```powershell
# Run from the repository root.
$Repo = (Get-Location).Path
launch\launch_windows.bat
```

Wait for this line before opening a client:

```text
listening on http://127.0.0.1:8080 | model bonsai2.5-27b
```

The launch window owns the process. Closing it stops the server. After a reboot,
start the server again with the launcher or use `launch\serve_detached.bat`.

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

The OpenAI-compatible base URL is `http://127.0.0.1:8080/v1`. The model ID is
`bonsai2.5-27b`. Authentication is disabled, so a dummy API key may be supplied
by clients that require one.

### Fresh clone

A fresh clone needs the excluded assets and build outputs before the launcher
can run:

1. Install the conversion dependencies.
2. Build `build\b1\apps\ninfer-serve.exe` with `engine\build_windows.bat`.
3. Obtain a compatible `models\template\model.ninfer` template.
4. Obtain the external packer locally, typically as
   `guide\tools\pack.py`.
5. Create `artifacts\bonsai2.5-27b-pruned.ninfer` as described below.

Follow [docs/BONSAI25_DEPLOYMENT.md](docs/BONSAI25_DEPLOYMENT.md) for the full
sequence. The `guide/` directory is intentionally ignored by Git.

## Entry points

| Purpose | Command |
|---|---|
| Full context and vision | `launch\launch_windows.bat` |
| Text and code-agent profile | `launch\launch_chat_agent.bat` |
| Background server | `launch\serve_detached.bat` |
| Stop the server | `launch\stop_server.bat` |
| Terminal chat | `launch\chat.bat` |
| Lightweight coding agent | `python launch\agent.py` |
| Perplexity check | `launch\run_ppl.bat` |
| Claude Code switch | `launch\switch-claude-code.ps1 -Mode ninfer` |

Start only one server per GPU. If startup reports a pinned-host memory failure,
an earlier `ninfer-serve.exe` is usually still running. Use
`launch\stop_server.bat` before starting another profile.

## Artifacts

Large model files are ignored by Git.

| File | Size | SHA-256 / purpose |
|---|---:|---|
| `artifacts/bonsai2.5-27b.ninfer` | 8,306,927,628 bytes | `180d8e99d59ba924e8daf2c342fbf70391072f23bdd19b3dfd99c7825c1f3ab9`; full 248,320-token vocabulary |
| `artifacts/bonsai2.5-27b-pruned.ninfer` | 8,191,600,396 bytes | `d18a20b869c77e9adaa8858010f736549e225d4b5f3befd0a904752e0c013ac6`; default 208,030-token vocabulary |
| `artifacts/pruned/` | about 12 MB | Pruned tokenizer resources and token remap |
| `models/template/model.ninfer` | 8,306,927,628 bytes locally | Conversion template; ignored by Git |

See [artifacts/README.md](artifacts/README.md) for the artifact inventory.

## Reproduce the artifact

Install the Python dependencies:

```powershell
python -m pip install -r conversion\requirements.txt
```

Download the official PQ2_0 GGUF:

```powershell
if (-not $env:NINFER_GGUF) {
  throw 'Set NINFER_GGUF to a writable path for Ternary-Bonsai-2.5-27B-PQ2_0.gguf'
}

python conversion\parallel_dl.py `
  --url "https://hf-mirror.com/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/resolve/main/Ternary-Bonsai-2.5-27B-PQ2_0.gguf?download=true" `
  --out $env:NINFER_GGUF `
  --size 7253354848 `
  --sha256 103a11c94324029d8bae3f8152f30bba414730064cfb77438f8589db72e1aa85 `
  --conn 12 --chunk-mb 32
```

Validate and build the engine-compatible artifact. `$Pack` points to the
external `pack.py`; it is not present in a fresh clone:

```powershell
$Gguf = $env:NINFER_GGUF
$Pack = "<path-to-guide>\tools\pack.py"
$Template = "models\template\model.ninfer"

python $Pack check --gguf $Gguf --template $Template
python $Pack build "artifacts\bonsai2.5-27b.ninfer" --gguf $Gguf --template $Template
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

Start with the [documentation index](docs/README.md).

| Document | Purpose |
|---|---|
| [docs/BONSAI25_DEPLOYMENT.md](docs/BONSAI25_DEPLOYMENT.md) | End-to-end conversion and runtime validation |
| [docs/ENGINE_BUILD.md](docs/ENGINE_BUILD.md) | Blackwell engine build and patch overview |
| [docs/CONVERSION_GUIDE.md](docs/CONVERSION_GUIDE.md) | GGUF to `.ninfer` conversion details |
| [docs/VOCAB_PRUNE.md](docs/VOCAB_PRUNE.md) | 248,320 to 208,030 token pruning and verification |
| [docs/USAGE.md](docs/USAGE.md) | API, clients, vision, Claude Code, and troubleshooting |
| [docs/TUNING.md](docs/TUNING.md) | 262k context and launch settings |
| [docs/TUNING_AGENT.md](docs/TUNING_AGENT.md) | Agent profile, thinking budgets, and cache behavior |
| [docs/BENCHMARKS.md](docs/BENCHMARKS.md) | Startup, latency, long-context, and MMLU results |
| [bench/README.md](bench/README.md) | Reproducible benchmark entry points |
| [tests/README.md](tests/README.md) | Structured-output and strict-tool API checks |
| [conversion/README.md](conversion/README.md) | Conversion and verification scripts |
| [engine/README.md](engine/README.md) | Engine patches and build notes |
| [src/cranebw/docs/README.md](src/cranebw/docs/README.md) | Vendored upstream engine reference |

## Layout

```text
README.md          Project entry point and current release scope
artifacts/         Local .ninfer artifacts and conversion notes
bench/             Benchmark and tuning scripts
bin/               llama.cpp-style launcher
build/             Local compiler output, ignored by Git
conversion/        Download, prune, rebuild, and verification tools
docs/              Project documentation
engine/            Engine patch, build script, and change notes
eval/              Perplexity sample and full MMLU evaluation record
guide/             Optional local packer reference, ignored by Git
launch/            Windows launchers, chat client, agent, and switches
models/            Local template, ignored by Git
src/cranebw/       Patched NInfer engine source and vendored upstream docs
tests/             End-to-end API checks
```

The source under `src/cranebw/` retains upstream documentation for engine
internals. Top-level documents and launcher help define the supported Bonsai
2.5 product profile.
