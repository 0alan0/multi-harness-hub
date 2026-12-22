#!/usr/bin/env python3
"""
Validate YAML frontmatter across all top-level and nested SKILL.md files,
and detect same-prefix duplicate skill families (e.g., foo vs foo__skillhub).
Usage: python validate_skills.py [skills_dir]
"""

import re
import sys
from pathlib import Path

import yaml


def main() -> int:
    skills_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else (Path.home() / ".ai-hub" / "skills")
    if not skills_dir.exists():
        print(f"Directory not found: {skills_dir}")
        return 1

    top_dirs = sorted(d for d in skills_dir.iterdir() if d.is_dir())
    bad = []
    total = 0

    for md in sorted(skills_dir.rglob("SKILL.md")):
        total += 1
        raw = md.read_text(encoding="utf-8", errors="replace").lstrip("\ufeff")
        m = re.match(r"^---\r?\n(.*?)\r?\n---(?:\r?\n|$)", raw, re.S)
        if not m:
            bad.append((str(md.relative_to(skills_dir)), "Missing valid --- YAML frontmatter ---"))
            continue
        try:
            fm = yaml.safe_load(m.group(1))
            if not isinstance(fm, dict) or not fm.get("name") or not fm.get("description"):
                bad.append((str(md.relative_to(skills_dir)), "Missing required field: name or description"))
        except Exception as e:
            bad.append((str(md.relative_to(skills_dir)), f"YAML parse error: {str(e).splitlines()[0]}"))

    print(f"Validation complete: {len(top_dirs)} top-level dirs, {total} SKILL.md files, {len(bad)} invalid")
    for rel, reason in bad:
        print(f"  [BAD] {rel}: {reason}")

    # Detect same-prefix duplicate families (e.g., foo vs foo__skillhub)
    families: dict[str, list[str]] = {}
    for d in top_dirs:
        base = d.name.split("__")[0].lower()
        families.setdefault(base, []).append(d.name)
    dups = {k: v for k, v in families.items() if len(v) > 1}
    if dups:
        print(f"\nDetected {len(dups)} potential duplicate skill families:")
        for base, names in sorted(dups.items()):
            print(f"  [{base}]: {names}")

    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
