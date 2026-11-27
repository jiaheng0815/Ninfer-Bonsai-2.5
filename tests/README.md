# tests — 端到端验证（需服务在跑）

| 脚本 | 覆盖 |
|---|---|
| `e2e-structured.ps1` | 约束解码在 Chat / Responses / Messages 三个协议表面的行为，覆盖对象、枚举、常量、数组边界、正则和递归 schema |
| `e2e-strict-tool.ps1` | 工具 `strict:true` 的参数约束 |

```powershell
# 先起服务（launch\launch_windows.bat），再：
pwsh -File tests\e2e-structured.ps1
pwsh -File tests\e2e-strict-tool.ps1
```

两个脚本都直接访问 `http://127.0.0.1:8080`，模型 ID 固定为
`bonsai2.5-27b`。服务未启动时脚本会直接报连接失败，不会自行拉取模型。

当前 schema 约束器不执行正则反向引用，例如 `(ab)\1` 和 `(a*)\1`。
`e2e-structured.ps1` 会把这两类用例标记为 `SKIP`，其他结构化输出与严格工具
检查按实际 HTTP 结果计数。

制品级与在线功能的验证脚本在 `conversion/verify/`（不需要引擎特性，只需要
服务）。完整脚本清单见 [conversion/README.md](../conversion/README.md)。

文档核对：**2026-11-27**。
