# NOTICE

Ninfer Bonsai 2.5 is derived from NInfer and provides the source, conversion
tooling, launch scripts, and validation records for an NInfer artifact built
from Ternary Bonsai 2.5 27B.

The local `v1.0.0.0` source snapshot is source-only. It does not include model weights,
the GGUF source file, the `.ninfer` artifact, the model template, or the ignored
local `guide/` packer. Any locally generated artifact remains subject to the
upstream model and template terms identified below.

## Project

- Name: Ninfer Bonsai 2.5
- Source: <https://github.com/jiaheng0815/Ninfer-Bonsai-2.5>
- License: Apache-2.0

## Upstream components

| Component | Source | License |
|---|---|---|
| Ternary Bonsai 2.5 27B | <https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF> | Apache-2.0 |
| Qwen3.8-27B architecture and resources | <https://huggingface.co/Qwen/Qwen3.8-27B> | Apache-2.0 |
| NInfer engine base | <https://github.com/CraneBW/ninfer-ternary-bonsai-ada> | Apache-2.0 |
| Ambolio v1.0.8 engine work | Ambolio/ninfer-4090-windows | Apache-2.0 |
| Artifact packer reference | <https://www.modelscope.cn/models/shensanshu/ninfer-ada-ternary> | Apache-2.0 |
| Compatible NInfer v2 template | <https://huggingface.co/wei231/ternary-bonsai-3080-sm86-ninfer> | See upstream model card |

The model weights are not committed to this repository. The `.ninfer` artifacts
are generated locally from the official Bonsai 2.5 PQ2_0 GGUF and the compatible
NInfer v2 template.

## License

This project and artifacts produced by its tooling retain the applicable
upstream obligations. See [LICENSE](LICENSE) for the project license and review
the upstream model and template terms before redistributing an artifact.
