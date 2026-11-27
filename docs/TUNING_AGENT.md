# TUNING_AGENT · 262k 全上下文下的「代码 agent + 日常对话」最优档

> 对象：`artifacts/bonsai2.5-27b-pruned.ninfer`（裁剪词表制品）
> 机器：RTX 5060 Ti 16 GB + 32 GB RAM，Windows 11
> 实测日期：2026年10月23日 · 脚本 `bench/effort_bench.py`、`bench/effort_quality.py`、`bench/agent_path_bench.py`
> 前置：[TUNING.md](TUNING.md) 解决的是「262k 能不能跑满」，本文解决的是「跑满之后为什么不跟手」。
> 文档核对：**2026年11月27日**；当前模型 ID 为 `bonsai2.5-27b`。

---

## 零、一句话结论

**262k 全上下文不变的前提下，跟手与否几乎不由引擎吞吐决定，而由三件事决定：显存余量、思考预算、会话连续性。**

| 结论 | 实测依据 |
|---|---|
| **关掉 `--vision`，free 从 407 → 850 MiB** | 权重 7.62→7.35 GiB，runtime 6.51→6.43 GiB |
| **free < 400 MiB 时缓存命中延迟恶化 20 倍** | 407 MiB → 命中 TTFT 1.30 s；343 MiB → 25.85 s |
| **`reasoning_effort` 默认 `xhigh` 是 agent 的主要杀手** | `max_tokens 4096` 时思考吃满，返回**空内容** |
| **引擎层 `--default-thinking-budget 1024` 能兜住** | 三档思考全部 `1,024/1,024` 收尾，均正常出内容 |
| **跨会话前缀复用做不到（单并发）** | 同 system、不同 user：`cache 0`，每次冷启动 84 s |
| **同会话续聊极快** | 49,592 token prompt 命中 99.9%，TTFT 0.87 s / 总 1.3 s |

---

## 一、推荐启动命令（主力档：日常对话 + 代码 agent）

与 TUNING.md 的唯一差别是**去掉 `--vision`，加上思考预算**：

日常直接双击 `launch\launch_chat_agent.bat`。需要手动复跑同一配置时，用
以下 PowerShell 命令：

```powershell
build\b1\apps\ninfer-serve.exe artifacts\bonsai2.5-27b-pruned.ninfer `
  --host 127.0.0.1 --port 8080 --model-id bonsai2.5-27b `
  --max-context 262144 --kv-capacity 262144 --kv-dtype nvfp4 `
  --prefill-chunk 8192 --max-concurrency 1 `
  --spec mtp --draft-tokens 3 --lm-head-draft `
  --device-state-slots 1 --host-state-slots 0 --host-kv-mib 0 `
  --max-private-continuations 1 --max-shared-prefixes 0 `
  --default-thinking-budget 1024 `
  --cors
```

启动后确认：

```
capacity | KV 262,144 tokens, nvfp4, explicit | pages 4,096/4,096 | runtime 6.43 GiB | free 850~926 MiB
```

**free 目标 ≥ 800 MiB**（旧档 400 MiB 是「不崩」的下限，不是「跟手」的下限）。

需要看图时再启动视觉档（`launch\launch_windows.bat` 原样），free 会回落到 ~407 MiB，
视觉请求本身可用，但**别在同一次会话里跑重 agent 任务**。

## 二、为什么关 `--vision` 是净收益

| 配置 | 权重 | runtime | free | 冷启动 49.5k prefill | 缓存命中 |
|---|---|---|---|---|---|
| vision（TUNING 原样）| 7.62 GiB | 6.51 GiB | **406.9 MiB** | 86.9 s | **1.30 s** |
| vision + slots2 + priv4/shared4 | 7.62 GiB | 6.65 GiB | **343.1 MiB** | 115.0 s | **25.85 s** ⚠️ |
| **无 vision（推荐）** | 7.35 GiB | 6.43 GiB | **850.0 MiB** | 87.3 s | **1.31 s** |
| 无 vision + priv4/shared4 | 7.35 GiB | 6.43 GiB | 824.6 MiB | 84.3 s | 1.39 s |

两点值得注意：

1. **缓存命中延迟对余量极度敏感**。第三行只比第一行少 64 MiB 余量，命中延迟从 1.30 s
   变成 25.85 s —— 因为越线后 WDDM 开始换页，命中反而比重新算还慢（prefill 掉到 1.7 tok/s）。
   所以「free 够不够」的判据不是 400 MiB 会不会崩，而是**有没有到 800 MiB 这个跟手区**。
2. **`--max-shared-prefixes` 是负优化**（在 `--max-concurrency 1` 下）。多花 25 MiB，
   但跨会话前缀**依然 0 命中**（见 §4），纯亏。

## 三、思考预算：`xhigh` 会把 agent 输出吃空

同一条代码题（写 IPv4 校验函数），`max_tokens 4096`、`temperature 0.3`：

| 配置 | wall | thinking | content | finish | 结果 |
|---|---|---|---|---|---|
| `none`（无预算）| 21.5 s | 0 | 2,037 tok | stop | ✅ 完整实现 + 22 条测试 |
| `xhigh`（无预算）| 36.7 s | **4,096** | **0** | **length** | ❌ 空内容 |
| `medium`（无预算）| 36.9 s | **4,096** | **0** | **length** | ❌ 空内容 |
| `xhigh` + budget 1024 | 23.2 s | 1,024 | 2,164 tok | stop | ✅ |
| `medium` + budget 1024 | 32.8 s | 1,024 | 3,293 tok | stop | ✅ |
| `low` + budget 1024 | 37.1 s | 1,024 | 3,736 tok | stop | ✅ |

**这是「agent 突然不出东西」的头号原因**：思考 token 与正文共享 `max_tokens`，
`xhigh` 在代码题上思考 4k 起步，正好把额度吃光。引擎日志会写 `output limit`，客户端只看到空回复。

`--default-thinking-budget 1024` 是引擎层保险丝：无论客户端发 `low/medium/xhigh`，
思考都被截在 1024 并正常收尾。代价是复杂推理的思考深度受限 —— 需要深推理时改预算重启。

> **别把上表当成「xhigh 一定空」**：它成立的前提是 `max_tokens` 偏小。
> Claude Code 实际发 `maxOutputTokens = 32000`，叠加 `budget 1024` 后 `xhigh` 不会空
> （实测见 §6 真实链路）。风险集中在**自己写脚本、把 `max_tokens` 设成 4096 以下**的场景。

### 日常对话的档位选择

`max_tokens 2048`、两条中文短问，取各档最后一次（含预热）：

| effort | 平均 wall | 首字（prose）| 平均 thinking | 说明 |
|---|---|---|---|---|
| **`none`** | 2.86 s | **73 ms** | 0 | 立刻见字，最适合闲聊 |
| `low` | 3.51 s | 2,252 ms | 165 | 先静默想 2 秒 |
| `medium` | 3.48 s | 2,340 ms | 182 | 同上 |
| `xhigh` | 1.96 s | 1,380 ms | 94 | 本组样本偏短，不作强弱结论 |

短问答上 `low/medium/xhigh` 的差异主要是**采样随机性**（思考长度波动 60~310 tok），
不要据此判定档位优劣。**唯一确定的是 `none` 的首字延迟比其它档低 20~30 倍**。

## 四、agent 链路：冷启动 84 s，之后 1.3 s

`bench/agent_path_bench.py`：49,515 token 系统提示（用本仓 docs 拼成，模拟 Claude Code 规模）+ 2 个工具。

| 阶段 | prompt | 缓存 | wall | 说明 |
|---|---|---|---|---|
| turn1 冷启动 | 49,515 | 0 | **84~87 s** | prefill ≈ 590 tok/s |
| turn2 续聊 | 49,592 | 49,549（99.9%，private endpoint）| **1.31 s** | TTFT 0.87 s |
| 新会话（同 system、换 user）| 49,510 | **0** | **84~86 s** | 前缀复用未发生 |

**结论：同一条 messages 序列往下续，前缀缓存非常有效（1.3 s）；换一个问题就重新付 84 s。**

原因在引擎的缓存语义：`private endpoint` 绑定的是「同一个 continuation」。
`--max-private-continuations 4 --max-shared-prefixes 4` 实测**无法**让新会话复用同一 system 前缀
（日志仍是 `cache 0`），所以这条路走不通，别再花显存试。

### 由此得出的使用纪律

1. **保持会话常驻**。交互式 `claude` / 常开的聊天客户端 → 只有第一轮贵。
   每次 `claude -p` 新开进程 = 每次都 84 s。
2. **系统提示越小越跟手**。prefill 约 590 tok/s，**每减 10k token 省约 17 秒**。
   MCP 工具、冗长 CLAUDE.md、大段规则都是首轮成本。
3. **首轮慢不要归咎于解码**。解码实测 88~104 tok/s，瓶颈 100% 在预填充。

## 五、两套请求参数（客户端侧）

引擎参数只能兜底，真正的体感差异在这里。

### 日常对话

```json
{
  "model": "bonsai2.5-27b",
  "reasoning_effort": "none",
  "max_tokens": 1024,
  "temperature": 0.7,
  "top_p": 0.9,
  "stream": true
}
```

预期：首字 60~90 ms，短问答 1~3 s 说完。

### 代码 agent

```json
{
  "model": "bonsai2.5-27b",
  "reasoning_effort": "low",
  "max_tokens": 8192,
  "temperature": 0,
  "tools": [ ... ],
  "stream": true
}
```

- `max_tokens` **不要低于 4096**；低于此值 + 高档思考 = 空回复。
- `temperature 0` 让工具调用稳定；`--tolerant-tool-calls` 可再加一层容错（默认未开）。
- 工具定义尽量精简：它会永久计入每一轮的前缀。

### 复杂推理（数学 / 长链逻辑）

```json
{"reasoning_effort": "medium", "max_tokens": 16384}
```

配合把引擎重启成 `--default-thinking-budget 4096`（或去掉该参数），否则思考被 1024 截断。

## 六、Claude Code 开箱配置

`launch\switch-claude-code.ps1` + `.bat` 负责在**云端端点**和**本地 NInfer** 之间来回切，
只改 `env` 里 Anthropic 相关的 10 项和顶层 `model`，权限 / hooks / spinner / 插件原样保留。

```powershell
# 帮助
launch\switch-claude-code.ps1 --help

# 看现在指向哪（只读，不改文件）
launch\switch-claude-code.ps1 -Mode status

# 切到本地（自动备份原配置）
launch\switch-claude-code.ps1 -Mode ninfer -Effort low

# 切回云端（从最新备份还原）
launch\switch-claude-code.ps1 -Mode restore
```

> **执行策略**：本机 `CurrentUser` 已设为 **`Bypass`**——任何 `.ps1` 都直接执行，
> 不检查来源、不弹确认，带 `ZoneId=3`（Internet 标记）的脚本同样放行。
> `.bat` 是等价的便利入口（内部仍带单次 `-ExecutionPolicy Bypass`）。
>
> 代价是执行策略这层防护没有了：下载的 `.ps1` 会无提示运行。Defender 仍在，但别随手双击
> 来源不明的脚本。要收回只需（不需要管理员）：
> `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`

### 关键取值与理由

| 项 | 取值 | 为什么 |
|---|---|---|
| `ANTHROPIC_BASE_URL` | `http://127.0.0.1:8080` | 引擎默认端口 |
| 所有模型槽位 | `bonsai2.5-27b` | 任一槽位留旧模型名 → `model_not_found` |
| `CLAUDE_CODE_EFFORT_LEVEL` | **`low`**（不是 `xhigh`）| 见 §3：`xhigh` + 小 `max_tokens` 会返回空内容 |
| `CLAUDE_CODE_AUTO_COMPACT_WINDOW` | `200000` | 引擎只有 262,144，留压缩余量 |
| `NO_PROXY` | `127.0.0.1,localhost` | 否则被系统代理拦走 |

`effort` 选 `low` 而不是 `none`：agent 的工具调用链仍需要一点思考，
而 `low` 配合 `--default-thinking-budget 1024` 在实测里输出最长（3,736 tok）。

### 已知的两个坑（沿用旧结论，仍然有效）

1. **`claude -p` 默认文本输出会 400**：Claude Code 非交互 + 文本输出时发
   `thinking.display="omitted"`，NInfer 拒绝。改用
   `claude -p "..." --output-format json --verbose`（或 `stream-json`）。
2. **首轮 TTFT 慢是预填充，不是解码**：系统提示 27.8k ≈ 47 s，49.5k ≈ 85 s；
   同一会话第二轮起命中缓存降到 1.3 s。**别每次新开会话**。

### 真实链路实测（2026-10-23，Claude Code 2.1.296）

配置：`effort=xhigh` + 引擎 `--default-thinking-budget 1024` + 无 vision。
任务：用 Bash 列出 `artifacts` 目录。

| 请求 | 场景 | prompt | 引擎缓存 | TTFT | 总耗时 |
|---|---|---|---|---|---|
| req#5 | `claude -p` 首轮 | 25,658 | **0** | 41.9 s | 47.8 s |
| req#6 | 同任务工具返回后 | 26,117 | 26,050（99.7%，private endpoint）| **353 ms** | **1.1 s** |
| req#7 | `claude -p --resume` | 25,610 | **0** | 41.2 s | 55.1 s |

三个结论：

1. **`xhigh` 是安全的**：Claude Code 实际发 `maxOutputTokens = 32000`、34 个工具定义，
   远大于思考预算，不会出现空回复。引擎日志确认 `thinking 331/1,024`、`965/1,024`。
   代价是 xhigh 被 `budget 1024` 压平，**等于「低配 xhigh」**，想吃满需调大或去掉该参数。
2. **同一次 `claude -p` 内的工具往返极快**：353 ms TTFT、1.1 s 完成 —— 缓存完全生效。
3. **`--resume` 不命中缓存**：跨进程重建 messages 后前缀对不上，`cache 0`，又付 41 s。
   所以 **`claude -p` 每调用一次就是一次 40 s+ 的冷启动**。

> 想享受缓存，用**交互式 `claude`**（同一进程多轮），不要用 `claude -p` 反复开新会话。
> Claude Code 自己报的 `cache_read_input_tokens` 在首轮可能显示非 0，以引擎日志的
> `cache N (x%, private endpoint)` 为准。

## 七、质量抽查（`none` 会不会变笨）

同一批题，`temperature 0.3`，人工比对 `logs/effort-quality.md`：

| 题目 | `none` | `medium` / `xhigh` |
|---|---|---|
| 口语化改写 | 4 种说法 + 修改思路，226 tok | 1~2 种，152~424 tok |
| SSD 为什么快 | 两句话，准确，39 tok | 更啰嗦，112~168 tok |
| IPv4 校验 | 完整实现 + 22 条测试 + 边界表 | 无预算时**空**；有预算时可用 |
| SQL 注入 review | 最详尽（629 tok，含 ORM 方案）| 389~659 tok，略简 |
| 代码重构 | 342 tok，类型注解 + 异常链齐全 | 1262 tok，更细但慢 3 倍 |

**在这 5 个样例上，`none` 没有可见的质量损失**，代码类甚至更完整（因为额度没被思考挤占）。
但这是 5 条样本，**不能推广成「永远不需要思考」**：数学、多步逻辑仍建议给预算内思考
（本仓 `bench/bonsai25_bench.jsonl` 里 math/logic 题思考 100~300 tok 是有收益的）。

## 八、复现

```powershell
# 档位 × 场景的延迟矩阵（约 6 分钟）
python bench\effort_bench.py --repeat 2 --max-tokens 2048

# 输出质量对照，写到 logs\effort-quality.md
python bench\effort_quality.py

# agent 链路：冷启动 / 缓存命中 / 跨会话
python bench\agent_path_bench.py --effort none --system-chars 90000
```

## 九、已知边界（不要踩）

| 项 | 事实 |
|---|---|
| 跨会话前缀复用 | 单并发下不可用，加槽无效，只能靠保持会话 |
| `--vision` 与重 agent | 视觉档 free 仅 ~407 MiB，缓存命中可能掉到 25 s 级 |
| `xhigh` + 小 `max_tokens` | 必然空回复，不是模型坏了 |
| `--draft-tokens 4/5` | 掉到 11 tok/s，见 TUNING §3 |
| `--kv-capacity auto` | 262k 下起不来，见 TUNING §5 |
| `--max-concurrency 1` | 多并发会分摊 KV，262k 拉不满 |

## 十、轻量 agent 客户端（`launch/agent.py`）

**动机**：预填充实测严格线性 —— **632 tok/s，即 1.6 ms/token**，没有第二个瓶颈。
Claude Code 每次请求固定带 **22,581 token** 系统提示（内置工具 + 行为规则 + 环境信息），
这就是 36 秒的来源；`--strict-mcp-config` 只再省 3,077 token / 5.8 秒，剩下的砍不掉。

所以要让 agent 真的跟手，只能**换一个系统提示小的客户端**。

| 指标 | Claude Code | `agent.py` |
|---|---|---|
| 系统提示 | 25,658（含 MCP）/ 22,581（禁 MCP）| **722** |
| 首轮 TTFT | 41.9 s / 36.1 s | **1.7 s** |
| 读文件并总结（2 轮）| ~43 s | **3.1 s** |
| 写+编辑+读+总结（4 轮）| — | **4.4 s** |
| 逐轮缓存命中 | 26,050（同会话）| 787 → 884 → 955 |

### 用法

```powershell
python launch\agent.py                            # 交互模式
python launch\agent.py "修一下失败的测试"          # 单次任务
python launch\agent.py --shell bash "看下 git 状态" # 用 Git Bash 而非 cmd
python launch\agent.py --think "解释这个报错"       # 显示 reasoning_content
```

交互命令：`/clear` `/stats` `/exit`。模型/端点可用 `--model` / `--base` 或环境变量
`NINFER_MODEL` / `NINFER_BASE` 覆盖。

### 工具与安全

只有 4 个工具：`Bash` / `Read` / `Write` / `Edit`，够覆盖读代码-改代码-跑命令。

- `Bash` 内置危险命令拦截（`rm -rf` / `del /S` / `rd /s` / `format` / `diskpart` /
  `mkfs` / `dd if=` / `shutdown` / `reg delete`）。**这是护栏，不是沙箱** —— 防手滑，不防故意。
- `Edit` 要求 `old_string` 唯一匹配；出现 0 次或多次都报错并提示补上下文，不会瞎改。
- 工具输出截断到 8,000 字符（头尾各半），防止一次读大文件把上下文撑爆。
- `Read` 单次最多 400 行，可用 `offset` / `limit` 翻页。

### 取舍（诚实版）

放弃：subagent、MCP、`TodoWrite`、Claude Code 的多文件重构编排、`--resume` 会话管理。
保留：多轮工具调用循环、流式输出、逐轮前缀缓存、精确字符串替换。

日常「读代码 / 改一处 / 跑个命令 / 问个问题」用它；需要复杂多文件工程时切回 Claude Code
（`switch-claude-code.ps1 -Mode ninfer`）。两者共用同一个引擎，不用重启。
