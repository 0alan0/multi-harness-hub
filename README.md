# Multi-Harness Hub (`multi-harness-hub`)

> **One Source of Truth (`~/.ai-hub`) for all your AI coding harnesses — with cross-tool sync, deduplication, unified Memory (`mempalace`), and human-in-the-loop self-evolution.**

一个面向多 AI 编程工具重度用户的开源 **Agent Skill**。如果你同时使用 **Antigravity、Codex、OpenCode、Claude Code、WorkBuddy、Hermes** 等多个 Harness 工具，这个技能可以指导 AI 帮你安全、自动化地将分散在各处的 `Skills`、`Rules`、`MCP Servers`、`Agents` 与 `Memory` 统一收口到唯一的中心目录 `~/.ai-hub`，并建立「先审后改」的自我进化闭环。

---

## 核心解决什么问题？

同时使用多个 AI 编程工具时，很快会遇到 4 大痛点：
1. **Skills 严重碎片化**：同一个技能在 4~5 个工具目录里各存一份，版本漂移且存在隐性重复加载。
2. **Rules 多头维护**：`GEMINI.md`、`AGENTS.md`、`CLAUDE.md`、`SOUL.md`、`my-preferences.md` 各自写一套，改一条习惯要改 6 处。
3. **MCP 重复配置且 Schema 割裂**：有的用 JSON `mcpServers`，有的用 JSON `mcp`（OpenCode），有的用 TOML `[mcp_servers]`（Codex），有的用 YAML（Hermes）。
4. **Memory 各自孤立**：在 A 工具里踩过的坑、定下的架构决策，切到 B 工具完全不知道。

---

## 分层共享架构（第一性原理设计）

不搞一刀切的全量软链接，按 5 类资产的格式兼容性与读写特性分层处理：

```mermaid
flowchart LR
    Hub["~/.ai-hub (SSOT + Git)"]
    Hub -->|"Junction (Win) / Symlink (POSIX)<br/>实时生效"| Skills["各工具 skills/"]
    Hub -->|"GLOBAL.md + overrides/<tool>.md"| Rules["GEMINI.md / AGENTS.md / CLAUDE.md / SOUL.md"]
    Hub -->|"servers.json + .env → sync.py 局部合并"| MCP["JSON / TOML / YAML MCP 配置"]
    Hub -->|"统一指向本地 mempalace"| Memory["跨工具共享向量+时序知识图谱"]
    Skills -->|"inbox.md → ai-hub-evolver → 审阅确认"| Hub
```

| 资产类型 | 共享方式 | 核心优势 |
| :--- | :--- | :--- |
| **Skills** | Windows 目录联接（`mklink /J`，无需管理员权限）/ macOS & Linux 符号链接 | 改一次全工具实时生效，零同步延迟 |
| **Rules** | 单一 `GLOBAL.md` + 可选 `overrides/<tool>.md` 渲染 | 95% 规则统一，保留少量工具专属微调空间 |
| **MCP** | 统一 `servers.json`（`targets` 标签过滤）+ `.env` 密钥抽离 + `sync.py` 局部合并 | 绝不破坏目标工具的其他配置项，密钥不入 Git |
| **Memory** | 统一挂载本地 `mempalace`（ChromaDB 向量 + SQLite 时序图谱） | 跨工具语义检索、Wing/Room 分区、支持事实失效 |
| **自我进化** | 日常自动记录线索至 `evolution/inbox.md` → `ai-hub-evolver` 提炼 Diff → 人工确认后落盘同步 | 持续越用越顺手，同时防止规则膨胀或被单次特例污染 |

---

## 快速安装与使用

### 方式 1：直接 Clone 到任意工具的 `skills/` 目录（推荐）

```bash
git clone https://github.com/0alan0/multi-harness-hub.git ~/.agents/skills/multi-harness-hub
```

> Windows PowerShell 用户：
> ```powershell
> git clone https://github.com/0alan0/multi-harness-hub.git "$env:USERPROFILE\.agents\skills\multi-harness-hub"
> ```

### 方式 2：直接向 AI 发出指令

安装完成后，在 Antigravity / Codex / OpenCode / Claude Code 等任意支持 Agent Skills 的工具中直接说：

> 「使用 `multi-harness-hub` 技能，先只读扫描我电脑上所有 AI Harness 工具的配置，再帮我搭建统一的 `~/.ai-hub` 配置中心、统一 Memory，并开启先审后改的自我进化机制。」

AI 将严格按 **只读盘点 → 确认方案 → 全量备份 → 合并去重 → 链接同步 → 全量校验** 的安全流程帮你落地。

---

## 仓库目录结构

```text
multi-harness-hub/
├── SKILL.md                           # 核心工作流指令（供 AI Agent 读取执行）
├── README.md                          # 项目说明文档
├── LICENSE                            # MIT 开源协议
├── references/
│   ├── harness-schemas.md             # 主流 Harness 配置路径、MCP Schema 与 Memory 选型对比
│   └── troubleshooting.md             # 实战避坑指南（Windows 编码/权限/保留文件名/隐性重叠排查）
├── scripts/
│   ├── sync_template.py               # 跨平台幂等同步脚本模板（支持 --dry-run）
│   └── validate_skills.py             # 全量 SKILL.md Frontmatter 校验与重复家族检测脚本
└── assets/
    └── templates/
        ├── GLOBAL.md                  # 通用全局规则模板（含 mempalace 与自我进化协议）
        ├── ai-hub-evolver-SKILL.md    # 配套自我进化技能模板
        ├── inbox.md                   # 进化线索队列模板
        └── gitignore.txt              # 安全 .gitignore 模板
```

---

## 内置实战避坑经验

本技能已将真实多工具整合过程中踩过的关键坑点固化在 `references/troubleshooting.md` 和脚本中：
- **Windows 权限**：自动使用 `mklink /J`（目录联接）替代需要管理员权限的 `mklink /D`。
- **Windows 特殊文件删除**：自动处理第三方技能包里的保留文件名（如 `nul`）及 `.git/objects/pack/*.idx` 只读文件删除报错。
- **Frontmatter 严格校验**：提供 `validate_skills.py` 一键扫描所有顶层与嵌套 `SKILL.md` 的 YAML 头部（缺失头部、含未转义冒号、缺少 `name`/`description`）。
- **隐性二次路径去重**：专门排查 `~/.gemini/config/skills`、Hermes `skills.external_dirs`、`foo` vs `foo__skillhub` 等容易漏网的重复加载源。
- **Windows `mempalace` 中文修复**：自动注入 `PYTHONUTF8=1` 与 `PYTHONIOENCODING=utf-8`，根治 Windows stdio 管道传中文报 `surrogates not allowed` 的问题，并检查初始化 ChromaDB 向量集合。

---

## License

[MIT](./LICENSE)
