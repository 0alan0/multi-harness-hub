---
name: multi-harness-hub
description: "This skill should be used when users run multiple AI coding harnesses (such as Antigravity, Codex, OpenCode, Claude Code, WorkBuddy, Hermes, Trae, DeepSeek Harness, or similar CLI/IDE agents) and want to unify Skills, Rules, MCP servers, Agents, and Memory into a single source of truth (~/.ai-hub) with cross-tool sync, deduplication, and human-in-the-loop self-evolution."
---

# Multi-Harness Unified Hub (`~/.ai-hub`)

Consolidate fragmented AI harness configurations into a single source of truth (`~/.ai-hub`) using a layered sharing strategy matched to each asset's format compatibility and read/write characteristics.

## Core Architecture (Layered Sharing)

Do not symlink every config indiscriminately. Match the sharing mechanism to the asset type:

1. **Skills → Directory Link** (Windows Junction `mklink /J` without admin rights; macOS/Linux `ln -s`). Edits apply instantly to all tools.
2. **Rules → Single Source + Optional Overrides**. Render `rules/GLOBAL.md` + `rules/overrides/<tool>.md` to each tool's rule file.
3. **MCP Servers → Unified Manifest + Partial Merge**. Maintain one `mcp/servers.json` (with per-tool `targets` tags and `${ENV_VAR}` secret placeholders from `mcp/.env`), then compile and merge only the MCP node into each tool's native JSON/TOML/YAML config without touching unrelated settings.
4. **Agents → Prefer Skills or Template Rendering**. Convert pure workflow personas into Skills for maximum portability; keep subagent templates only when context isolation is required.
5. **Memory → Unified Local MCP Service**. Never symlink proprietary memory files across tools. Route all MCP-capable harnesses to one shared Memory MCP (recommended: `mempalace`) pointed at `~/.ai-hub/memory/`.

## End-to-End Setup Workflow

Follow these steps in order. Never modify existing configs before completing backup and user confirmation.

### Step 1: Read-Only Discovery
1. Scan the user's home directory, `~/.config`, and platform app data directories to detect installed harnesses, rule files, `skills/` directories, MCP configs, and memory stores.
2. Consult `references/harness-schemas.md` for known paths, MCP schemas, and closed-desktop boundaries (report honestly if a desktop app exposes no local config files).
3. Summarize the current state (skill counts, duplicate skills, duplicate MCPs, fragmented rules/memory) and confirm with the user:
   - Which tools to include;
   - Hub location (default `~/.ai-hub`);
   - Unified Memory backend (`mempalace` vs lightweight `mcp-server-memory`);
   - Self-evolution permission mode (recommended: human-in-the-loop `inbox.md` → review → apply).

### Step 2: Full Backup
Before moving or linking anything, copy all target rule files, MCP config files, memory directories, and per-tool `skills/` folders into `~/.ai-hub/.backups/<timestamp>/`.
- On Windows, filter reserved filenames (`nul`, `con`, `aux`, etc.) during copy and clear read-only attributes on `.git` pack files before deleting old directories (see `references/troubleshooting.md`).

### Step 3: Consolidate Assets into `~/.ai-hub`
Create this directory layout:
```text
~/.ai-hub/
├── rules/
│   ├── GLOBAL.md              # Start from assets/templates/GLOBAL.md
│   └── overrides/             # Tool-specific addenda (optional)
├── skills/                    # Deduplicated skills (keep newest mtime on name collision)
├── agents/                    # Reusable subagent prompts (optional)
├── mcp/
│   ├── servers.json           # Unified MCP list with "targets": ["all"] or [tool...]
│   └── .env                   # Extracted API keys/tokens (never commit)
├── memory/                    # Shared memory data (e.g., mempalace/)
├── evolution/
│   ├── inbox.md               # Copy from assets/templates/inbox.md
│   └── changelog.md           # Evolution audit trail
├── sync.py                    # Customize from scripts/sync_template.py
└── .gitignore                 # Copy from assets/templates/gitignore.txt
```
1. Merge and deduplicate `skills/` across tools into `~/.ai-hub/skills/`.
2. Move existing `.mempalace` data into `~/.ai-hub/memory/mempalace` and link `~/.mempalace` back to it.
3. Distill existing tool rules into `rules/GLOBAL.md` and move tool-specific rules into `rules/overrides/<tool>.md`.
4. Extract sensitive environment variables (`KEY`, `TOKEN`, `SECRET`, `PAT`, `PASSWORD`) into `mcp/.env` and replace them with `${VAR}` placeholders in `mcp/servers.json`.
5. For `mempalace` on Windows, include `"env": {"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}` in `servers.json` to prevent stdio UTF-8 surrogate errors on non-ASCII text.

### Step 4: Configure Self-Evolution (Optional but Recommended)
1. Copy `assets/templates/ai-hub-evolver-SKILL.md` to `~/.ai-hub/skills/ai-hub-evolver/SKILL.md`.
2. Ensure `rules/GLOBAL.md` includes the self-evolution protocol instructing harnesses to log corrections, skill friction, repeated workflows, and non-obvious pitfalls to `~/.ai-hub/evolution/inbox.md` (and `mempalace` `wing="ai-hub", room="evolution-log"`) without directly editing `GLOBAL.md` or `SKILL.md` during normal sessions.

### Step 5: Sync, Deduplicate Secondary Paths, and Validate
1. Copy `scripts/sync_template.py` to `~/.ai-hub/sync.py`, adapt target paths to the user's detected tools, test with `--dry-run`, then execute.
2. Audit and clean hidden secondary overlap paths (see `references/troubleshooting.md`):
   - Secondary skill folders (e.g., `~/.gemini/config/skills`, Hermes `skills.external_dirs`);
   - Same-purpose skills with suffix variants (e.g., `foo` vs `foo__skillhub`);
   - Legacy memory MCPs left alongside `mempalace`.
3. Run `scripts/validate_skills.py ~/.ai-hub/skills` to verify every `SKILL.md` (top-level and nested) has valid YAML frontmatter (`name` and `description`, with colons properly quoted).
4. Verify syntax of all generated JSON, TOML, and YAML configs and confirm zero unexpanded `${...}` placeholders.
5. Smoke-test `mempalace` (`mempalace_status`, `mempalace_kg_add`, `mempalace_add_drawer`); initialize the ChromaDB `mempalace_drawers` collection if `No palace found` is returned.
6. Initialize local Git in `~/.ai-hub` after verifying `mcp/.env`, `.backups/`, `memory/`, and nested third-party `.git` skill repos are excluded by `.gitignore`.
