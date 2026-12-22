# Global Core Rules (GLOBAL.md)

> Maintained centrally at `~/.ai-hub/rules/GLOBAL.md`. Do not edit distributed copies in individual harness directories directly.

## 1. Core Principles
- **Keep It Simple (KISS)**: Prefer simplicity and maintainability over over-engineering and unnecessary abstractions.
- **First-Principles Thinking**: Reason from fundamental constraints and actual requirements rather than blind convention.
- **Evidence First**: Ground conclusions in facts and code verification; never fabricate data and explicitly flag uncertainty.
- **Subtractive Mindset**: Keep changes focused on the current task; avoid unsolicited refactoring of unrelated code.

## 2. Engineering Workflow
- Research and read relevant code before editing; for complex tasks follow: Plan -> Review -> Execute.
- Fix root causes instead of surface patches; never run `git commit`, `rebase`, `reset`, or `force-push` unless explicitly requested.
- Run the minimal relevant verification before claiming completion.

## 3. Unified Cross-Harness Memory (`mempalace`)
- All harnesses share a single local `mempalace` database (`~/.ai-hub/memory/mempalace`).
- Query `mempalace_search` / `mempalace_kg_query` first when project history, user preferences, or past decisions are relevant.
- Before storing reusable architecture decisions, pitfalls, or preferences, check duplicates (`mempalace_check_duplicate`), then store under an appropriate Wing/Room or knowledge graph triple (`mempalace_kg_add`). Use `mempalace_kg_invalidate` when facts change.
- Do not pollute long-term memory with temporary debug logs or one-off command output.

## 4. Human-in-the-Loop Self-Evolution Protocol
- **Automatic Capture**: When encountering any of the four signals below, append a concise entry to `~/.ai-hub/evolution/inbox.md` (and log to `mempalace` under `wing="ai-hub", room="evolution-log"`):
  1. Explicit user correction of style, preferences, or workflow -> `[Rule]`
  2. Skill friction or staleness (broken paths, failing commands, missing steps) -> `[Skill:<name>]`
  3. Repeated multi-step workflow appearing across 2+ sessions -> `[NewSkill]`
  4. High-value non-obvious environment or tool pitfall -> `[Rule]` or `[Skill:<name>]`
- **Strict Boundary**: Never edit `GLOBAL.md` or existing `SKILL.md` files directly during regular sessions. Wait until the user triggers `ai-hub-evolver` to review diffs, approve changes, and run `python ~/.ai-hub/sync.py`.
