# Multi-Harness Hub (`multi-harness-hub`)

> **One Source of Truth (`~/.ai-hub`) for all your AI coding harnesses — with cross-tool sync, deduplication, unified Memory (`mempalace`), and human-in-the-loop self-evolution.**

An open-source **Agent Skill** for power users running multiple AI coding harnesses (**Antigravity, Codex, OpenCode, Claude Code, WorkBuddy, Hermes, Trae, DeepSeek Harness**, and similar CLI/IDE agents). It guides an AI agent to safely consolidate fragmented `Skills`, `Rules`, `MCP Servers`, `Agents`, and `Memory` into a single `~/.ai-hub` directory with a human-in-the-loop self-evolution workflow.

---

## Why Use This?

Running multiple AI coding harnesses quickly leads to four recurring problems:
1. **Fragmented Skills**: The same skill gets copied across 4–5 tool folders, causing version drift and hidden duplicate loading.
2. **Duplicated Rules**: `GEMINI.md`, `AGENTS.md`, `CLAUDE.md`, `SOUL.md`, and `my-preferences.md` diverge over time; updating one preference requires editing six files.
3. **Incompatible MCP Schemas**: Different tools use JSON `mcpServers`, JSON `mcp` (OpenCode), TOML `[mcp_servers]` (Codex), or YAML `mcp_servers` (Hermes).
4. **Siloed Memory**: Architecture decisions and debugging lessons learned in one harness are invisible when switching to another.

---

## Layered Sharing Architecture

Instead of blindly symlinking everything, each asset type uses the sharing mechanism suited to its format compatibility and read/write model:

```mermaid
flowchart LR
    Hub["~/.ai-hub (SSOT + Git)"]
    Hub -->|"Junction (Win) / Symlink (POSIX)<br/>Instant sync"| Skills["Per-tool skills/"]
    Hub -->|"GLOBAL.md + overrides/<tool>.md"| Rules["GEMINI.md / AGENTS.md / CLAUDE.md / SOUL.md"]
    Hub -->|"servers.json + .env -> sync.py partial merge"| MCP["JSON / TOML / YAML MCP configs"]
    Hub -->|"Unified local mempalace"| Memory["Shared vector + temporal KG memory"]
    Skills -->|"inbox.md -> ai-hub-evolver -> human review"| Hub
```

| Asset Type | Sharing Mechanism | Key Benefit |
| :--- | :--- | :--- |
| **Skills** | Windows Directory Junction (`mklink /J`, no admin required) / macOS & Linux Symlink (`ln -s`) | Edit once, take effect across all harnesses immediately |
| **Rules** | Single `GLOBAL.md` + optional `overrides/<tool>.md` rendering | 95% shared rules while keeping per-tool overrides clean |
| **MCP Servers** | Single `servers.json` (`targets` tags) + `.env` secret extraction + `sync.py` partial merge | Preserves unrelated tool settings; secrets stay out of Git |
| **Memory** | Single local `mempalace` backend (ChromaDB vectors + SQLite temporal KG) | Cross-tool semantic search, Wing/Room isolation, fact invalidation |
| **Self-Evolution** | Log signals to `evolution/inbox.md` -> `ai-hub-evolver` proposes diffs -> human approval -> sync | Continuously improves rules & skills without bloat or drift |

---

## Quick Start

### 1. Clone into any Agent Skills directory

```bash
git clone https://github.com/0alan0/multi-harness-hub.git ~/.agents/skills/multi-harness-hub
```

> Windows PowerShell:
> ```powershell
> git clone https://github.com/0alan0/multi-harness-hub.git "$env:USERPROFILE\.agents\skills\multi-harness-hub"
> ```

### 2. Invoke in your AI harness

In Antigravity, Codex, OpenCode, Claude Code, or any Agent Skills-compatible harness, prompt:

> "Use the `multi-harness-hub` skill to scan all AI harnesses on my machine (read-only first), then help me build a unified `~/.ai-hub` config center with shared memory and human-in-the-loop self-evolution."

The agent will follow a safe, verifiable workflow: **Read-only discovery -> Plan approval -> Full backup -> Deduplication & consolidation -> Linking & sync -> Full validation**.

---

## Repository Structure

```text
multi-harness-hub/
├── SKILL.md                           # Core workflow instructions for AI agents
├── README.md                          # Project documentation
├── LICENSE                            # MIT License
├── references/
│   ├── harness-schemas.md             # Paths, MCP schemas, and Memory backend comparison
│   └── troubleshooting.md             # Battle-tested Windows/cross-platform pitfalls & fixes
├── scripts/
│   ├── sync_template.py               # Cross-platform idempotent sync script (--dry-run)
│   └── validate_skills.py             # Recursive SKILL.md YAML frontmatter & duplicate audit
└── assets/
    └── templates/
        ├── GLOBAL.md                  # Unified global rules template (with mempalace & evolution)
        ├── ai-hub-evolver-SKILL.md    # Companion self-evolution skill template
        ├── inbox.md                   # Evolution signal queue template
        └── gitignore.txt              # Security-first .gitignore template
```

---

## Battle-Tested Pitfalls Handled Out of the Box

Documented in `references/troubleshooting.md` and handled directly in the bundled scripts:
- **Windows symlink permissions**: Uses `mklink /J` (Directory Junction) so no administrator privilege is needed.
- **Windows special file removal**: Handles reserved device filenames (e.g., `nul`) and read-only `.git/objects/pack/*.idx` files cleanly during cleanup.
- **Strict YAML frontmatter validation**: `validate_skills.py` checks every top-level and nested `SKILL.md` for missing frontmatter, unquoted colons in `description`, or missing `name`/`description`.
- **Hidden secondary overlap audits**: Catches duplicate loading from secondary paths (`~/.gemini/config/skills`, Hermes `skills.external_dirs`) and suffixed variants (`foo` vs `foo__skillhub`).
- **Windows `mempalace` UTF-8 & ChromaDB fixes**: Injects `PYTHONUTF8=1` and `PYTHONIOENCODING=utf-8` to prevent stdio surrogate encoding errors on non-ASCII text, and initializes the ChromaDB `mempalace_drawers` collection.
- **Non-destructive partial merges**: Supports `--only <tool>` targeted sync, protects Codex built-in MCPs (e.g., `node_repl`), preserves UI-added rows in DeepSeek Harness `cordis.patch.yml`, and auto-backs up before patching.

---

## License

[MIT](./LICENSE)
