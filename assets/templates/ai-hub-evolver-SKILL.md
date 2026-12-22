---
name: ai-hub-evolver
description: "This skill should be used when reviewing and evolving global rules (GLOBAL.md) and shared skills in ~/.ai-hub from evolution/inbox.md and recent mempalace learnings using a human-in-the-loop workflow."
---

# `.ai-hub` Rules & Skills Self-Evolution Workflow

Distill captured operational signals into lean, high-signal updates to global rules and shared skills under a strict **human-in-the-loop** and **subtractive** discipline.

## 1. Collect Signals (Read-Only)
1. Read `~/.ai-hub/evolution/inbox.md`.
2. Query `mempalace_search` / `mempalace_kg_query` under `wing="ai-hub"` (especially `room="evolution-log"`) for unarchived learnings.
3. Read the current `~/.ai-hub/rules/GLOBAL.md` and any referenced `~/.ai-hub/skills/<name>/SKILL.md`.

## 2. Filter & Consolidate (Subtractive First)
- Discard one-off task noise that should not become a permanent rule.
- Merge overlapping rules by tightening existing bullets instead of endlessly appending (keep `GLOBAL.md` under ~120 lines).
- Route each surviving item cleanly: cross-tool principles -> `rules/GLOBAL.md`, single-tool quirks -> `rules/overrides/<tool>.md`, domain fixes -> `skills/<name>/SKILL.md`, repeated multi-step workflows -> propose a new Skill.

## 3. Present Diff Proposals (Require Approval)
Never modify `GLOBAL.md` or any `SKILL.md` without explicit user approval. Present a concise proposal list containing target file, change type, rationale/evidence, and a compact diff, plus a short list of discarded noise items.

## 4. Apply, Sync & Archive After Approval
1. Write approved edits to `~/.ai-hub/rules/` or `~/.ai-hub/skills/`; validate YAML frontmatter on any modified `SKILL.md`.
2. Run `python ~/.ai-hub/sync.py` to propagate updates across all connected harnesses.
3. Append a summary to `~/.ai-hub/evolution/changelog.md`, clear processed entries from `inbox.md`, and invalidate superseded facts in `mempalace` (`mempalace_kg_invalidate`).
