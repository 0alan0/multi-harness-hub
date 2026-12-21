# 跨工具整合实战避坑清单

以下坑点均在真实 Windows / 多 Harness 落地过程中实测遇到，执行迁移与校验时务必逐项规避。

## 1. Windows 链接权限：优先用目录联接（Junction）而非符号链接
- **现象**：Windows 普通用户执行 `mklink /D` 创建目录符号链接常报权限不足。
- **解法**：目录统一使用 `mklink /J <link> <target>`（不需要管理员权限，且对 Node/Python/Go 工具透明）；macOS / Linux 使用 `ln -s`。

## 2. Windows 保留文件名与 `.git` 只读文件导致删除/复制失败
- **现象**：
  - 某些第三方技能目录中可能误含名为 `nul`、`con`、`aux` 的文件，导致 `shutil.copytree` 报 `[WinError 87]`；
  - 第三方技能自带的 `.git/objects/pack/*.idx` 带只读属性，导致 `shutil.rmtree` 报 `[WinError 5] 拒绝访问`。
- **解法**：
  - `copytree` 时通过 `ignore` 回调过滤 Windows 保留设备名；
  - 删除旧目录时给 `shutil.rmtree` 提供 `onexc` 回调，先 `os.chmod(path, stat.S_IWRITE)` 清除只读位，必要时使用长路径前缀 `\\?\` 删除保留文件名。

## 3. 合并 Skill 后报 `invalid frontmatter format`
- **现象**：合并多个工具的 Skills 后，严格校验的 Harness（如 Antigravity）会因个别旧 Skill 报错：
  - 缺少开头 `--- ... ---` YAML Frontmatter；
  - `description:` 的值包含未加引号的冒号（如 `Triggers include: ...`）触发 YAML `mapping values are not allowed here`；
  - 缺少必填字段 `name` 或 `description`。
- **解法**：迁移后运行 `scripts/validate_skills.py` 对所有顶层与嵌套 `SKILL.md` 做全量 YAML 校验，补齐缺失头部并对含冒号的 `description` 加双引号转义。

## 4. 隐性重复加载排查（“以为去重了，其实没有”）
- 同名目录合并后，还必须检查 3 类隐性重叠：
  1. **第二加载路径**：如 Antigravity 的 `~/.gemini/config/skills` 旧链接与 `~/.agents/skills` 重叠；Hermes 的 `config.yaml` 中 `skills.external_dirs` 与 `~/.hermes/skills` 重叠；
  2. **不同目录名但同功能**：如 `github` 与 `github__skillhub`、`humanizer` 与 `humanizer__skillhub`；合并前比对文件数与体积，保留更完整的一份，旧份移入 `.backups/`；
  3. **同名 MCP 重复或新旧并存**：如同时存在 `Memory`（旧 `mcp-server-memory`）和 `mempalace`。

## 5. Windows 下 `mempalace` 中文乱码与 ChromaDB 未初始化
- **现象 A**：调用 `mempalace_add_drawer` 传入中文时报错 `'utf-8' codec can't encode character '\udc9a': surrogates not allowed`。
  - **根因**：Windows 下子进程默认 stdio 编码为 GBK，中文经过 MCP 管道被错误解码。
  - **解法**：在所有工具的 `mempalace` MCP 配置中强制注入环境变量：
    ```json
    "env": {
      "PYTHONUTF8": "1",
      "PYTHONIOENCODING": "utf-8"
    }
    ```
- **现象 B**：`mempalace_status` 返回 `No palace found`（虽然 `mempalace_kg_add` 可用）。
  - **根因**：SQLite 知识图谱会自动建库，但 ChromaDB 向量集合尚未初始化。
  - **解法**：用 `chromadb.PersistentClient(path="~/.mempalace/palace").get_or_create_collection("mempalace_drawers")` 初始化集合后再次调用 `mempalace_status` 确认。

## 6. 敏感密钥与 Git 版本控制安全
- 切勿将明文 API Key / Token 写入 `servers.json` 或提交到 Git：
  - 抽取至 `~/.ai-hub/mcp/.env`（加入 `.gitignore`），`servers.json` 中使用 `${ENV_VAR}` 占位符，由同步脚本在生成各工具配置时展开；
  - `.gitignore` 必须同时屏蔽 `mcp/.env`、`.backups/`、`memory/`（二进制数据库）以及自带独立 `.git` 的第三方上游技能目录；
  - 首次 `git commit` 前用 `git diff --cached --name-only` 强制校验 0 个敏感文件进入暂存区。
