# Multi-Harness Consolidation Troubleshooting Guide

All pitfalls below were encountered and verified in real Windows / multi-harness setups. Check each item during migration and verification.

## 1. Windows Link Permissions: Use Junctions (`mklink /J`) Instead of Symlinks
- **Symptom**: Running `mklink /D` without elevated privileges fails with permission denied on Windows.
- **Fix**: Use directory junctions (`mklink /J <link> <target>`), which require no administrator privileges and work transparently with Node, Python, and Go tools. Use `ln -s` on macOS/Linux.

## 2. Windows Reserved Filenames & Read-Only `.git` Files Break Copy/Delete
- **Symptom**:
  - Third-party skill directories occasionally contain Windows reserved filenames (`nul`, `con`, `aux`), causing `shutil.copytree` to fail with `[WinError 87]`.
  - Embedded `.git/objects/pack/*.idx` files carry read-only attributes, causing `shutil.rmtree` to fail with `[WinError 5] Access is denied`.
- **Fix**:
  - Pass an `ignore` callback to `shutil.copytree` to skip Windows reserved device names.
  - Pass an `onexc` handler to `shutil.rmtree` that runs `os.chmod(path, stat.S_IWRITE)` before retrying deletion, falling back to the `\\?\` extended-length path prefix for reserved filenames.

## 3. `invalid frontmatter format` Errors After Merging Skills
- **Symptom**: Stricter harnesses (e.g., Antigravity) fail to load certain merged skills due to:
  - Missing opening `--- ... ---` YAML frontmatter;
  - Unquoted colons inside `description:` (e.g., `Triggers include: ...`) causing YAML `mapping values are not allowed here`;
  - Missing required `name` or `description` fields.
- **Fix**: Run `scripts/validate_skills.py` across all top-level and nested `SKILL.md` files. Add missing frontmatter headers and wrap descriptions containing colons in double quotes.

## 4. Hidden Secondary Overlap Audits ("Deduplicated on Paper, Still Duplicated at Runtime")
After merging identical directory names, check three hidden duplication sources:
1. **Secondary scan paths**: Legacy links in `~/.gemini/config/skills` overlapping `~/.agents/skills`, or Hermes `config.yaml` `skills.external_dirs` overlapping `~/.hermes/skills`.
2. **Suffixed variants of the same skill**: e.g., `github` vs `github__skillhub`, `humanizer` vs `humanizer__skillhub`. Compare file counts and sizes, keep the more complete copy, and move the older copy to `.backups/`.
3. **Legacy Memory MCPs**: Ensure old `Memory` (`mcp-server-memory`) entries are removed once `mempalace` is enabled globally.

## 5. Windows `mempalace` Non-ASCII Surrogate Errors & Uninitialized ChromaDB
- **Symptom A**: Calling `mempalace_add_drawer` with non-ASCII text fails with `'utf-8' codec can't encode character '\udc9a': surrogates not allowed`.
  - **Root Cause**: Python subprocesses on Windows default to a legacy codepage (e.g., GBK) on stdio pipes, corrupting UTF-8 JSON-RPC payloads into lone surrogates.
  - **Fix**: Inject UTF-8 environment variables in `mcp/servers.json` for `mempalace`:
    ```json
    "env": {
      "PYTHONUTF8": "1",
      "PYTHONIOENCODING": "utf-8"
    }
    ```
- **Symptom B**: `mempalace_status` returns `No palace found` even though `mempalace_kg_add` succeeds.
  - **Root Cause**: The SQLite knowledge graph auto-initializes, but the ChromaDB vector collection does not exist yet.
  - **Fix**: Initialize it once via `chromadb.PersistentClient(path="~/.mempalace/palace").get_or_create_collection("mempalace_drawers")` and re-verify with `mempalace_status`.

## 6. Secret Isolation & Git Safety
- Never commit plaintext API keys or tokens into `servers.json` or Git history:
  - Store secrets in `~/.ai-hub/mcp/.env` (gitignored) and reference them via `${ENV_VAR}` placeholders in `servers.json`;
  - Exclude `mcp/.env`, `.backups/`, `memory/` (binary DBs), and third-party skills with nested `.git` folders in `.gitignore`;
  - Before the initial commit, verify with `git diff --cached --name-only` that zero sensitive files are staged.
