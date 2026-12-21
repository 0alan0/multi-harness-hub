#!/usr/bin/env python3
"""
全量校验技能目录下所有 SKILL.md 的 YAML Frontmatter 合法性，
并检测同前缀重复家族（如 foo 与 foo__skillhub）。
用法: python validate_skills.py [skills_dir]
"""

import re
import sys
from pathlib import Path

import yaml


def main() -> int:
    skills_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else (Path.home() / ".ai-hub" / "skills")
    if not skills_dir.exists():
        print(f"目录不存在: {skills_dir}")
        return 1

    top_dirs = sorted(d for d in skills_dir.iterdir() if d.is_dir())
    bad = []
    total = 0

    for md in sorted(skills_dir.rglob("SKILL.md")):
        total += 1
        raw = md.read_text(encoding="utf-8", errors="replace").lstrip("\ufeff")
        m = re.match(r"^---\r?\n(.*?)\r?\n---(?:\r?\n|$)", raw, re.S)
        if not m:
            bad.append((str(md.relative_to(skills_dir)), "缺少合法的 --- YAML frontmatter ---"))
            continue
        try:
            fm = yaml.safe_load(m.group(1))
            if not isinstance(fm, dict) or not fm.get("name") or not fm.get("description"):
                bad.append((str(md.relative_to(skills_dir)), "缺少必填字段 name 或 description"))
        except Exception as e:
            bad.append((str(md.relative_to(skills_dir)), f"YAML 语法错误: {str(e).splitlines()[0]}"))

    print(f"校验完成：顶层技能目录 {len(top_dirs)} 个，共 {total} 个 SKILL.md，异常 {len(bad)} 个")
    for rel, reason in bad:
        print(f"  [BAD] {rel}: {reason}")

    # 检查同前缀重复家族（例如 foo 与 foo__skillhub）
    families: dict[str, list[str]] = {}
    for d in top_dirs:
        base = d.name.split("__")[0].lower()
        families.setdefault(base, []).append(d.name)
    dups = {k: v for k, v in families.items() if len(v) > 1}
    if dups:
        print(f"\n发现 {len(dups)} 组疑似同功能重复目录：")
        for base, names in sorted(dups.items()):
            print(f"  [{base}]: {names}")

    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
