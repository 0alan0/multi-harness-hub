# Mainstream AI Harness Paths & Schema Reference

Tool paths and schemas evolve across releases. **Always run a read-only discovery scan on the user's machine first** and adapt mappings to actual detected paths.

## 1. Common Harness Configuration Map

| Harness | Rules (Global) | Skills Directory | MCP Config Path & Schema | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Antigravity** | `~/.gemini/GEMINI.md` | Natively scans `~/.agents/skills`<br>(legacy links may exist in `~/.gemini/config/skills`) | `~/.gemini/config/mcp_config.json`<br>JSON top-level key `mcpServers` | Lazy-loads MCP tools by default, ideal for tool-rich Memory MCPs; audit `~/.gemini/config/skills` to avoid overlap with `~/.agents/skills` |
| **Codex** | `~/.codex/AGENTS.md` | `~/.codex/skills` | `~/.codex/config.toml`<br>TOML sections `[mcp_servers.<name>]` | Replace only `[mcp_servers.*]` sections while preserving built-in protected servers (e.g., `node_repl`) and all other settings; validate with `tomllib.loads` before writing |
| **OpenCode** | `instructions` field in `~/.config/opencode/opencode.json` (e.g., `["./my-preferences.md"]`) | `~/.config/opencode/skills` | `~/.config/opencode/opencode.json`<br>JSON top-level key `mcp` | Format: `{"type": "local", "command": ["cmd", "arg1"], "environment": {...}, "enabled": true}` or `{"type": "remote", "url": "...", "headers": {...}, "enabled": true}` |
| **Claude Code** | `~/.claude/CLAUDE.md` | `~/.claude/skills` | `~/.claude.json`<br>JSON top-level key `mcpServers` | `~/.claude.json` stores auth and runtime state; update only the `mcpServers` key |
| **WorkBuddy** | `~/.workbuddy/SOUL.md` | `~/.workbuddy/skills` | `~/.workbuddy/mcp.json`<br>JSON top-level key `mcpServers` | Also inspect `buddy-skill-store/` for potential duplicates |
| **Hermes** | `~/.hermes/SOUL.md` | `~/.hermes/skills`<br>(`config.yaml` also supports `skills.external_dirs`) | `~/.hermes/config.yaml`<br>YAML top-level key `mcp_servers` | Once `~/.hermes/skills` links to the hub, remove overlapping directories from `skills.external_dirs` |
| **Trae** | `~/.trae/user_rules/ai-hub-global.md` | `~/.trae/skills` | `%APPDATA%/Trae/User/mcp.json` (Windows)<br>JSON top-level key `mcpServers` | Standard `mcpServers` JSON format; HTTP servers use `type: "http"` |
| **DeepSeek Harness** | `~/.dsh/AGENTS.md` (also reads `~/.agents/AGENTS.md`) | Natively scans `~/.agents/skills` and `~/.dsh/skills` | `~/.dsh/profiles/desktop/cordis.patch.yml`<br>Cordis `- insert:` list containing per-server rows (`name: '@deepseek-ai/dsh-mcp-manager/server'`) | Since `~/.agents/skills` already links to `~/.ai-hub/skills`, do not create a duplicate `~/.dsh/skills` link; new rows **must** be wrapped under `- insert:` (bare `- id:` only overrides existing bundle entries); preserve any non-hub rows appended by DSH's Connectors UI; each row uses `serverName` + `transport: stdio` or `streamable-http` (do **not** set `enabled` inside row config) and supports `toolLoading: on-demand` |
| **Closed Desktop Apps** (e.g., proprietary desktop chat apps) | Usually no local file-based rules | No local `skills/` folder | No local `mcp.json` | Report honestly when no local config interface exists; do not fabricate dummy paths |

## 2. Unified Memory Backend Comparison

| Dimension | `mcp-server-memory` (Official Lightweight) | `mempalace` (Local Dual-Engine Memory) |
| :--- | :--- | :--- |
| **Storage Engine** | Single flat JSONL file (`memory.json`) | ChromaDB (semantic vector search) + SQLite (temporal knowledge graph) |
| **Search & Structure** | Substring keyword matching only; flat entity graph | Semantic search + Wing/Room hierarchy + deduplication + fact invalidation (`kg_invalidate`) + diary |
| **Multi-Tool Concurrency** | Full-file overwrite in memory; concurrent writes across harnesses risk data loss | Database-backed persistence; safe for single-user multi-harness workflows |
| **Recommendation** | Suitable only for lightweight, single-tool setups | **Recommended default for multi-harness setups**; link `~/.mempalace` to `~/.ai-hub/memory/mempalace` to lock a single database path |

> **Key Rule**: Mount **only one** primary Memory MCP across all harnesses. Running two Memory MCPs simultaneously splits memory and confuses agents on where to read/write.
