# 全局核心规则 (GLOBAL Rules)

> 本文档由 `~/.ai-hub/rules/GLOBAL.md` 统一维护，请勿直接修改各工具目录下的分发副本。

## 1. 核心理念
- **简洁至上 (KISS)**：崇尚简洁与可维护性，避免过度工程化与不必要的抽象。
- **第一性原理**：从根本约束与真实需求出发剖析问题，不盲从表面惯例。
- **事实与证据为本**：不编造数据、不靠猜测下结论；不确定时明确标注不确定程度。
- **减法思维**：变更聚焦当前任务，不擅自重构无关代码。

## 2. 开发与协作工作流
- 修改前先调研并阅读相关代码，复杂任务遵循「构思方案 → 提请审核 → 分解执行」。
- 优先修复根因，不做表面补丁；未经明确要求，不执行 `git commit`、`rebase`、`reset`、`force-push` 等操作。
- 先运行与改动最相关的最小验证，再宣称完成。

## 3. 跨工具统一记忆规范 (`mempalace`)
- 所有 Harness 工具共享同一个本地 `mempalace` 记忆库（`~/.ai-hub/memory/mempalace`）。
- 遇到历史背景、用户长期偏好或过往技术决策时，优先调用 `mempalace_search` / `mempalace_kg_query` 检索。
- 形成高价值架构决策、踩坑结论或长期偏好时，先调用 `mempalace_check_duplicate` 去重，再写入对应的 Wing/Room 或知识图谱（`mempalace_kg_add`）；旧事实变更时用 `mempalace_kg_invalidate` 标记失效。
- 临时调试输出不要写入长期记忆。

## 4. Rules & Skills 自我进化协议（先审后改）
- **自动捕获**：遇到以下 4 类信号时，向 `~/.ai-hub/evolution/inbox.md` 追加一条简短记录（并同步写入 `mempalace` 的 `wing="ai-hub", room="evolution-log"`）：
  1. 用户明确纠正偏好或流程 → `[Rule]`
  2. 调用某个 Skill 时遇到路径失效、命令报错或步骤缺漏 → `[Skill:<名称>]`
  3. 同类多步操作跨会话重复出现 ≥ 2 次 → `[NewSkill]`
  4. 非显而易见的环境或工具避坑结论 → `[Rule]` 或 `[Skill:<名称>]`
- **严格边界**：日常会话中**禁止直接修改** `GLOBAL.md` 或现有 `SKILL.md`；统一在用户触发 `ai-hub-evolver` 审阅确认后落盘并运行 `python ~/.ai-hub/sync.py` 分发。
