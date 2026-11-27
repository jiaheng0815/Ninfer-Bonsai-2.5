# Bonsai 2.5 documentation

This index routes each task to the current project document. The supported
profile for snapshot `1.0.0.0` uses model ID `bonsai2.5-27b`, a 262,144-token
context, `nvfp4` KV, and the Blackwell `sm_120a` engine.

Documentation reviewed: **2026-11-27**.

## Start here

| Goal | Document |
|---|---|
| Understand this snapshot and its limitations | [Project README](../README.md) |
| Build and validate the complete local path | [Bonsai 2.5 deployment](BONSAI25_DEPLOYMENT.md) |
| Run the service or call the API | [Usage](USAGE.md) |
| Fix startup, memory, or client errors | [Usage troubleshooting](USAGE.md#5-排错) |

This source snapshot contains no packaged model. It does not track GGUF files, `.ninfer`
artifacts, `models/template/model.ninfer`, `build/`, or the local `guide/`
packer. See [the artifact notes](../artifacts/README.md) before following a
conversion command.

## Build and convert

| Document | Purpose |
|---|---|
| [Engine build](ENGINE_BUILD.md) | Blackwell compile steps, patch scope, and runtime outputs |
| [Conversion guide](CONVERSION_GUIDE.md) | GGUF validation, packing, and independent artifact checks |
| [Vocabulary pruning](VOCAB_PRUNE.md) | 248,320 to 208,030 token reduction, row remap, and limits |
| [Conversion tools](../conversion/README.md) | Download, prune, rebuild, and verification scripts |
| [Artifact inventory](../artifacts/README.md) | Validated sizes, hashes, paths, and source identity |

## Run and tune

| Document | Purpose |
|---|---|
| [Usage](USAGE.md) | Launchers, OpenAI/Anthropic APIs, vision, Claude Code, and troubleshooting |
| [262k tuning](TUNING.md) | Memory safety, prefill chunking, spec decoding, and long-context limits |
| [Agent tuning](TUNING_AGENT.md) | Thinking budgets, prompt caching, Claude Code, and the lightweight agent |
| [Benchmark scripts](../bench/README.md) | Reproducible latency, effort, depth, prefix, and agent runs |
| [API tests](../tests/README.md) | Structured output and strict-tool end-to-end checks |

## Results

| Document | Evidence |
|---|---|
| [Benchmarks](BENCHMARKS.md) | Startup, smoke inference, MTP, 131k long context, and MMLU summary |
| [MMLU report](../eval/mmlu/MMLU报告.md) | Full 14,042-question, 57-subject evaluation |
| [Engine change notes](../engine/README.md) | Patch groups, build outputs, and validation entry points |

## Vendored upstream references

The complete patched NInfer source and its original reference material live
under [`src/cranebw/`](../src/cranebw/). Start at the
[upstream documentation index](../src/cranebw/docs/README.md).

Those files describe the base engine, Qwen target packages, and upstream
benchmarks. They are useful for engine internals, but they are not the product
contract for Bonsai 2.5. Use this index and [Usage](USAGE.md) for the supported
model ID, launchers, memory profile, and API behavior.
