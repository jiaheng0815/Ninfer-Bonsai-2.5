# conversion — 制品转换与验证工具

把官方 GGUF 打成 NInfer `.ninfer` 制品，并做**词表裁剪**与**逐字节验证**。
完整流程见 [docs/CONVERSION_GUIDE.md](../docs/CONVERSION_GUIDE.md)。

当前 `v1.0.0.0` 快照只含**源码与文档**：GGUF、`.ninfer`、模型模板、`build/` 和
本地 `guide/` 参考包都不入库。复现前先准备模板与外部 `pack.py`，并完成
引擎构建。文档核对：**2026-11-27**。

## 文件

| 文件 | 作用 |
|---|---|
| `prune_vocab.py` | **词表裁剪**：剔除中英文以外的语言，产出重映射词表 + `vocab_map.json` |
| `rebuild_artifact.py` | 按新词表**逐字节重建**制品（纯行 gather，零解量化） |
| `probe_bonsai25.py` | Bonsai 2.5/基线 GGUF 结构比对（tensor 表 / tokenizer / chat template 逐字节） |
| `parallel_dl.py` | 并行 range 下载器（走代理、断点续传、SHA256 校验） |
| `frontend_hashes.py` | 打印制品 frontend 资源哈希（比对裁剪一致性用） |
| `speed_probe.py` | 官方站 / 代理带宽探针（多连接 range）|
| `verify/` | 验证脚本（见下） |

## verify/

| 脚本 | 判据 |
|---|---|
| `check_row_gather.py` | 行 gather 逻辑预演（写 8 GB 之前）|
| `check_vocab_prune.py` | 裁剪前后 tokenizer 对同一文本的分词数不变 |
| `check_tokenizer_loss.py` | 真实语料上的**原始**分词损失（zh/en）|
| `check_pure_corpus_loss.py` | 分离「纯中英文 / 含外语」段落的分词损失 |
| `check_pruned_artifact.py` | 重建制品的**逐字节**审计（全量行 + 抽样张量）|
| `check_pruned_serving.py` | 在线功能（中英/代码/结构化输出/已删语言）|
| `inspect_dropped_hits.py` | 定位语料里被删 token 的命中位置（判断是否误删）|
| `probe_ninfer_thinking.py` | 探测服务端接受的 thinking 开关 |

## 依赖

```bash
python -m pip install -r requirements.txt
```

脚本按自身位置解析仓库根目录：`REPO_SRC` 默认 `<repo>\src\cranebw`，
`GUIDE_TOOLS` 默认 `<repo>\conversion`，`CORPORA_ROOT` 默认
`<repo>\src\cranebw\eval\corpora\perplexity-1m\data`。独立包内可用环境变量覆盖：

| 变量 | 作用 |
|---|---|
| `NINFER_SRC` | `.ninfer` 容器库所在目录（独立包指向 `ninfer-tools`）|
| `NINFER_CONVERSION` | `prune_vocab.py` / `rebuild_artifact.py` 所在目录 |
| `NINFER_CORPORA` | 分词损失语料根目录 |

制品路径用命令行参数传入（默认值也是仓库相对路径）。

> **不在本目录的两类脚本**：
> - `pack.py`（GGUF → `.ninfer` 打包器）来自魔搭指南 `shensanshu/ninfer-ada-ternary`；
>   仓库不附带发布包或 `ninfer-tools`，打包器与容器库都需从指南或本地参考副本获取。
> - 四件套验证（`check_payload_order / check_signs / check_row_order / check_assembly`）
>   来自指南的 `tools/verify/`，本机参考副本在 `guide/tools/verify/`（`guide/` 不入库）。
> 本目录的 `verify/` 只覆盖**词表裁剪**相关的审计与在线验证。

当前默认制品是 `artifacts/bonsai2.5-27b-pruned.ninfer`，模型 ID 为
`bonsai2.5-27b`。精确大小、SHA-256 和模板来源见
[artifacts/README.md](../artifacts/README.md)。
