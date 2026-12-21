---
name: ai-hub-evolver
description: "This skill should be used when reviewing and evolving global rules (GLOBAL.md) and shared skills in ~/.ai-hub from evolution/inbox.md and recent mempalace learnings using a human-in-the-loop workflow."
---

# `.ai-hub` Rules & Skills 自我进化流程

遵循**「全部先审后改」**与**「减法优先」**原则，将日常捕获的经验安全提炼为全局规则与技能更新。

## 1. 采集信号（只读）
1. 读取 `~/.ai-hub/evolution/inbox.md`。
2. 调用 `mempalace_search` / `mempalace_kg_query` 检索 `wing="ai-hub"`（重点 `room="evolution-log"`）中尚未归档的近期经验。
3. 读取当前 `~/.ai-hub/rules/GLOBAL.md` 及涉及到的 `~/.ai-hub/skills/<name>/SKILL.md`。

## 2. 筛选与提炼（减法优先）
- 剔除仅针对单次临时任务的一次性噪音。
- 与现有规则重叠时优先**合并改写旧条目**，保持 `GLOBAL.md` 精简（建议 ≤ 120 行）。
- 按归属分类：跨工具通用原则进 `rules/GLOBAL.md`，单一工具特性进 `rules/overrides/<tool>.md`，特定技能问题进 `skills/<name>/SKILL.md`，高频重复工作流提议新建 Skill。

## 3. 呈报 Diff 提案（必须等待确认）
严禁未经用户批准直接修改 `GLOBAL.md` 或任何 `SKILL.md`。向用户展示清晰的改动清单（目标文件、变更类型、原因/证据、精简 Diff）以及建议丢弃的噪音条目。

## 4. 批准后落盘、同步与归档
1. 写入已批准的规则或技能修改；若修改了 `SKILL.md`，校验 YAML Frontmatter 语法合法。
2. 运行 `python ~/.ai-hub/sync.py` 分发到全部已接入 Harness。
3. 将本次变更摘要追加到 `~/.ai-hub/evolution/changelog.md`，清空 `inbox.md` 中已处理条目，并在 `mempalace` 中将已过期事实标记失效（`mempalace_kg_invalidate`）。
