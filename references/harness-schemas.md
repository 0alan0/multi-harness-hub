# 主流 AI Harness 配置路径与 Schema 参考

不同工具的配置路径与格式会随版本演进，**动手前务必先只读扫描用户本机实际目录**，再以扫描结果为准调整映射。

## 1. 常见 Harness 配置映射表

| 工具 | Rules（全局规则） | Skills 目录 | MCP 配置文件与格式 | 特殊注意点 |
| :--- | :--- | :--- | :--- | :--- |
| **Antigravity** | `~/.gemini/GEMINI.md` | 原生扫描 `~/.agents/skills`<br>（旧链接可能在 `~/.gemini/config/skills`） | `~/.gemini/config/mcp_config.json`<br>JSON 顶层键 `mcpServers` | MCP 工具默认懒加载（Lazy），适合挂载工具数较多的 Memory MCP；检查 `~/.gemini/config/skills` 避免与 `~/.agents/skills` 重复 |
| **Codex** | `~/.codex/AGENTS.md` | `~/.codex/skills` | `~/.codex/config.toml`<br>TOML 节 `[mcp_servers.<name>]` | 仅替换 `[mcp_servers.*]` 节，完整保留其他配置；写前用 `tomllib.loads` 校验 |
| **OpenCode** | `~/.config/opencode/opencode.json` 中的 `instructions`（如 `["./my-preferences.md"]`） | `~/.config/opencode/skills` | `~/.config/opencode/opencode.json`<br>JSON 顶层键 `mcp` | MCP 格式为 `{"type": "local", "command": ["cmd", "arg1"], "environment": {...}, "enabled": true}` 或 `{"type": "remote", "url": "...", "headers": {...}, "enabled": true}` |
| **Claude Code** | `~/.claude/CLAUDE.md` | `~/.claude/skills` | `~/.claude.json`<br>JSON 顶层键 `mcpServers` | `~/.claude.json` 含登录与状态字段，务必只更新 `mcpServers` 节点 |
| **WorkBuddy** | `~/.workbuddy/SOUL.md` | `~/.workbuddy/skills` | `~/.workbuddy/mcp.json`<br>JSON 顶层键 `mcpServers` | 另有 `buddy-skill-store/`，去重时顺手检查是否重叠 |
| **Hermes** | `~/.hermes/SOUL.md` | `~/.hermes/skills`<br>（`config.yaml` 另有 `skills.external_dirs`） | `~/.hermes/config.yaml`<br>YAML 顶层键 `mcp_servers` | 若 `~/.hermes/skills` 已链接到中心库，需清理 `skills.external_dirs` 中重叠的外部目录，防止重复加载 |
| **封闭桌面端**（如千问桌面端等） | 通常不开放本地文件级规则目录 | 无本地 `skills/` 目录 | 无本地 `mcp.json` | 扫描确认无本地配置文件后如实告知用户，不硬造无效路径 |

## 2. 统一 Memory 后端选型参考

| 维度 | `mcp-server-memory`（官方轻量版） | `mempalace`（本地双引擎记忆宫殿） |
| :--- | :--- | :--- |
| **底层存储** | 单文件纯文本 JSONL（`memory.json`） | ChromaDB（向量语义检索）+ SQLite（时序知识图谱） |
| **检索与组织** | 仅简单子串匹配、扁平图结构 | 语义检索 + Wing/Room 分层 + 去重 + 事实失效（`kg_invalidate`）+ 日记 |
| **多工具并发** | 全量读写覆写，多开 Harness 易互相覆盖 | 数据库级持久化，单人切换多工具安全 |
| **适用建议** | 仅适合极轻度、单工具、追求零依赖场景 | **多 Harness 共享首选**；配合 `~/.mempalace` 链接到 `~/.ai-hub/memory/mempalace` 锁死唯一数据路径 |

> **关键原则**：所有工具只挂载**一个**主 Memory MCP，避免同时开启两套记忆导致 Agent 决策分裂。
