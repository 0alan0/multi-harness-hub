#!/usr/bin/env python3
"""
Cross-platform multi-harness sync script template (copy to ~/.ai-hub/sync.py and customize).
Supports: Antigravity, Codex, OpenCode, Claude Code, WorkBuddy, Hermes, Trae, DeepSeek Harness (dsh).
- Skills & Memory: Windows Directory Junction (mklink /J) or POSIX Symlink (ln -s)
- Rules:  Rendered from rules/GLOBAL.md (+ optional rules/overrides/<tool>.md)
- MCP:    Partially merged from mcp/servers.json (+ mcp/.env) without clobbering unrelated settings,
          protected Codex built-ins (node_repl), or UI-added rows in DeepSeek Harness cordis.patch.yml.
"""

import argparse
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import tomllib
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

IS_WINDOWS = platform.system() == "Windows"
HOME = Path.home()
HUB = HOME / ".ai-hub"

SKILLS_SRC = HUB / "skills"
MEMORY_SRC = HUB / "memory" / "mempalace"
RULES_GLOBAL = HUB / "rules" / "GLOBAL.md"
RULES_OVERRIDES = HUB / "rules" / "overrides"
MCP_SERVERS_FILE = HUB / "mcp" / "servers.json"
MCP_ENV_FILE = HUB / "mcp" / ".env"
BACKUP_ROOT = HUB / ".backups"

# DeepSeek Harness (dsh) desktop profile patch layer
DSH_PATCH = HOME / ".dsh" / "profiles" / "desktop" / "cordis.patch.yml"
DSH_BLOCK_START = "# >>> ai-hub mcp start (managed by .ai-hub/sync.py, do not edit) >>>"
DSH_BLOCK_END = "# <<< ai-hub mcp end <<<"
DSH_SERVER_ROW_PLUGIN = "@deepseek-ai/dsh-mcp-manager/server"
DSH_ROW_ID_PREFIX = "mcp-server-aihub-"
DSH_SKILL_LINK = HOME / ".agents" / "skills"

# Adjust target paths to match the harnesses installed on the machine
SKILL_TARGETS = [
    HOME / ".agents" / "skills",
    HOME / ".codex" / "skills",
    HOME / ".config" / "opencode" / "skills",
    HOME / ".claude" / "skills",
    HOME / ".workbuddy" / "skills",
    HOME / ".hermes" / "skills",
    HOME / ".trae" / "skills",
]

RULE_TARGETS = {
    "antigravity": HOME / ".gemini" / "GEMINI.md",
    "codex":       HOME / ".codex" / "AGENTS.md",
    "opencode":    HOME / ".config" / "opencode" / "my-preferences.md",
    "claude":      HOME / ".claude" / "CLAUDE.md",
    "workbuddy":   HOME / ".workbuddy" / "SOUL.md",
    "hermes":      HOME / ".hermes" / "SOUL.md",
    "trae":        HOME / ".trae" / "user_rules" / "ai-hub-global.md",
    "deepseek":    HOME / ".dsh" / "AGENTS.md",
}

# Built-in Codex MCP servers managed dynamically by Codex itself (never overwrite or strip)
CODEX_PROTECTED_MCP = {"node_repl"}


def is_link_dir(path: Path) -> bool:
    if path.is_symlink():
        return True
    if IS_WINDOWS:
        try:
            return bool(os.lstat(path).st_file_attributes & 0x400)
        except OSError:
            return False
    return False


def _handle_remove_readonly(func, path, exc):
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except OSError:
        if IS_WINDOWS:
            long_p = "\\\\?\\" + str(Path(path).resolve())
            try:
                os.chmod(long_p, stat.S_IWRITE)
            except OSError:
                pass
            if os.path.isdir(long_p):
                os.rmdir(long_p)
            else:
                os.unlink(long_p)
        else:
            raise


def safe_remove_dir(path: Path) -> None:
    if is_link_dir(path):
        if IS_WINDOWS:
            subprocess.run(["cmd", "/c", "rmdir", str(path)], check=True, capture_output=True)
        else:
            path.unlink()
        return
    shutil.rmtree(path, onexc=_handle_remove_readonly)


def ensure_dir_link(link_path: Path, target_path: Path, dry_run: bool) -> str:
    target_real = target_path.resolve()
    if link_path.exists() or is_link_dir(link_path):
        if is_link_dir(link_path) and Path(os.path.realpath(link_path)) == target_real:
            return f"  [skip]   {link_path} already points to {target_real}"
        if dry_run:
            return f"  [dryrun] would replace {link_path} -> {target_real}"
        safe_remove_dir(link_path)
    elif dry_run:
        return f"  [dryrun] would link {link_path} -> {target_real}"

    link_path.parent.mkdir(parents=True, exist_ok=True)
    if IS_WINDOWS:
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link_path), str(target_real)],
            check=True,
            capture_output=True,
        )
    else:
        os.symlink(target_real, link_path, target_is_directory=True)
    return f"  [linked] {link_path} -> {target_real}"


def load_env(env_file: Path) -> dict[str, str]:
    env = dict(os.environ)
    if not env_file.exists():
        return env
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip()
    return env


def expand_placeholders(obj: Any, env: dict[str, str]) -> Any:
    if isinstance(obj, str):
        return re.sub(r"\$\{([A-Za-z0-9_]+)\}", lambda m: env.get(m.group(1), m.group(0)), obj)
    if isinstance(obj, list):
        return [expand_placeholders(x, env) for x in obj]
    if isinstance(obj, dict):
        return {k: expand_placeholders(v, env) for k, v in obj.items()}
    return obj


def get_servers_for_tool(all_servers: dict[str, dict], tool: str, env: dict[str, str]) -> dict[str, dict]:
    result = {}
    for name, raw_cfg in all_servers.items():
        targets = raw_cfg.get("targets", [])
        if "all" not in targets and tool not in targets:
            continue
        cfg = {k: v for k, v in raw_cfg.items() if k not in ("targets", "antigravity_http")}
        cfg = expand_placeholders(cfg, env)
        if raw_cfg.get("antigravity_http"):
            if tool == "antigravity":
                cfg["serverUrl"] = cfg.pop("url")
                cfg["type"] = "http"
                cfg.setdefault("disabled", False)
            elif tool == "trae":
                cfg.pop("cwd", None)
                cfg["type"] = "http"
            else:
                cfg.pop("cwd", None)
        result[name] = cfg
    return result


def sync_links(dry_run: bool, only: str) -> None:
    print("=== 1. Syncing Skills & Memory Links ===")
    if only in ("all", "deepseek") and MEMORY_SRC.exists():
        print(ensure_dir_link(HOME / ".mempalace", MEMORY_SRC, dry_run))
    for dst in SKILL_TARGETS:
        if only != "all" and dst != DSH_SKILL_LINK:
            continue
        if dst.parent.exists():
            print(ensure_dir_link(dst, SKILLS_SRC, dry_run))


def sync_rules(dry_run: bool, only: str) -> None:
    print("\n=== 2. Syncing Rules ===")
    base_text = RULES_GLOBAL.read_text(encoding="utf-8").strip()
    for tool, dst in RULE_TARGETS.items():
        if only not in ("all", tool):
            continue
        if not dst.parent.exists():
            continue
        override_file = RULES_OVERRIDES / f"{tool}.md"
        content = base_text
        if override_file.exists():
            extra = override_file.read_text(encoding="utf-8").strip()
            if extra:
                content = f"{base_text}\n\n---\n\n{extra}"
        content += "\n"
        if dry_run:
            print(f"  [dryrun] {tool:11s} -> {dst} ({len(content)} chars)")
        else:
            dst.write_text(content, encoding="utf-8")
            print(f"  [synced] {tool:11s} -> {dst}")


def toml_escape(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def render_codex_mcp_toml(servers: dict[str, dict]) -> str:
    lines = ["# >>> ai-hub mcp_servers start (managed by .ai-hub/sync.py) >>>"]
    for name, cfg in servers.items():
        if name in CODEX_PROTECTED_MCP:
            continue
        key = name if re.match(r"^[A-Za-z0-9_-]+$", name) else toml_escape(name)
        lines.append(f"[mcp_servers.{key}]")
        for field in ("command", "url", "cwd", "default_tools_approval_mode"):
            if field in cfg:
                lines.append(f"{field} = {toml_escape(str(cfg[field]))}")
        if "args" in cfg and isinstance(cfg["args"], list):
            arr = ", ".join(toml_escape(str(x)) for x in cfg["args"])
            lines.append(f"args = [{arr}]")
        for field in ("enabled", "startup_timeout_sec", "tool_timeout_sec"):
            if field in cfg:
                val = "true" if cfg[field] is True else ("false" if cfg[field] is False else str(cfg[field]))
                lines.append(f"{field} = {val}")
        if "env" in cfg and isinstance(cfg["env"], dict) and cfg["env"]:
            lines.append("")
            lines.append(f"[mcp_servers.{key}.env]")
            for ek, ev in cfg["env"].items():
                ek_fmt = ek if re.match(r"^[A-Za-z0-9_-]+$", ek) else toml_escape(ek)
                lines.append(f"{ek_fmt} = {toml_escape(str(ev))}")
        lines.append("")
    lines.append("# <<< ai-hub mcp_servers end <<<")
    return "\n".join(lines) + "\n"


def _is_protected_codex_section(sec: str) -> bool:
    for name in CODEX_PROTECTED_MCP:
        if sec == f"mcp_servers.{name}" or sec.startswith(f"mcp_servers.{name}."):
            return True
    return False


def strip_toml_mcp_sections(text: str) -> str:
    text = re.sub(r"# >>> ai-hub mcp_servers start.*?# <<< ai-hub mcp_servers end <<<\n?", "", text, flags=re.S)
    out, skipping = [], False
    for line in text.splitlines(keepends=True):
        m = re.match(r"^\s*\[([^\]]+)\]\s*$", line)
        if m:
            sec = m.group(1).strip()
            if _is_protected_codex_section(sec):
                skipping = False
            else:
                skipping = sec == "mcp_servers" or sec.startswith("mcp_servers.")
        if not skipping:
            out.append(line)
    return "".join(out).rstrip() + "\n\n"


def yaml_scalar(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    return json.dumps(str(value), ensure_ascii=False)


def dsh_server_name(raw: str, used: set[str]) -> str:
    """Sanitize and deduplicate serverName to match DSH [A-Za-z0-9_-]{1,32}."""
    name = re.sub(r"[^A-Za-z0-9_-]", "-", str(raw)).strip("-")[:32] or "server"
    base, i = name, 2
    while name in used:
        suffix = f"-{i}"
        name = base[: 32 - len(suffix)] + suffix
        i += 1
    used.add(name)
    return name


def render_dsh_mcp_block(servers: dict[str, dict]) -> str:
    """Render shared MCP servers as Cordis `- insert:` per-server rows for DeepSeek Harness."""
    lines = [
        DSH_BLOCK_START,
        "# Managed by ~/.ai-hub/sync.py: edit ~/.ai-hub/mcp/servers.json and re-run sync.py",
    ]
    used: set[str] = set()
    if servers:
        lines.append("- insert:")
    for raw_name, cfg in servers.items():
        name = dsh_server_name(str(raw_name), used)
        fields: dict[str, Any] = {"serverName": name}
        if "url" in cfg:
            fields["transport"] = "streamable-http"
            fields["url"] = cfg["url"]
            if cfg.get("headers"):
                fields["headers"] = {str(k): str(v) for k, v in cfg["headers"].items()}
        else:
            fields["transport"] = "stdio"
            fields["command"] = cfg.get("command", "")
            if cfg.get("args"):
                fields["args"] = [str(a) for a in cfg["args"]]
            if cfg.get("cwd"):
                fields["cwd"] = cfg["cwd"]
            if cfg.get("env"):
                fields["env"] = {str(k): str(v) for k, v in cfg["env"].items()}
        if cfg.get("startup_timeout_sec") is not None:
            fields["startupTimeoutMs"] = int(float(cfg["startup_timeout_sec"]) * 1000)
        if cfg.get("tool_timeout_sec") is not None:
            fields["toolCallTimeoutMs"] = int(float(cfg["tool_timeout_sec"]) * 1000)
        if name == "mempalace":
            fields["toolLoading"] = "on-demand"
        lines.append(f"    - id: {DSH_ROW_ID_PREFIX}{name}")
        lines.append(f"      name: {yaml_scalar(DSH_SERVER_ROW_PLUGIN)}")
        lines.append("      config:")
        for key, value in fields.items():
            if isinstance(value, list):
                lines.append(f"        {key}: [{', '.join(yaml_scalar(x) for x in value)}]")
            elif isinstance(value, dict):
                lines.append(f"        {key}:")
                for ek, ev in value.items():
                    lines.append(f"          {yaml_scalar(ek)}: {yaml_scalar(ev)}")
            else:
                lines.append(f"        {key}: {yaml_scalar(value)}")
    lines.append(DSH_BLOCK_END)
    return "\n".join(lines) + "\n"


def foreign_dsh_block_entries(block: str) -> str:
    """Preserve non-aihub entries that DSH's UI editor may have appended inside the managed block."""
    lines = [
        line for line in block.splitlines()
        if line.strip() not in (DSH_BLOCK_START, DSH_BLOCK_END)
    ]
    foreign: list[str] = []
    i = 0
    while i < len(lines):
        if not lines[i].startswith("- "):
            i += 1
            continue
        start = i
        i += 1
        while i < len(lines) and not lines[i].startswith("- "):
            i += 1
        chunk = lines[start:i]
        first = chunk[0].strip()
        if re.match(r"^- id:\s*mcp-manager\s*$", first):
            continue
        if first == "- insert:":
            items: list[list[str]] = []
            cur: list[str] | None = None
            for line in chunk[1:]:
                if re.match(r"^    - ", line):
                    if cur is not None:
                        items.append(cur)
                    cur = [line]
                elif cur is not None:
                    cur.append(line)
            if cur is not None:
                items.append(cur)
            keep = [
                item for item in items
                if not any(re.match(r"^\s*- id:\s*mcp-server-aihub-", x) for x in item)
            ]
            if keep:
                body = "\n".join("\n".join(item) for item in keep).rstrip("\n")
                foreign.append(chunk[0] + "\n" + body)
            continue
        foreign.append("\n".join(chunk).rstrip("\n"))
    return "\n".join(foreign).strip("\n")


def sync_dsh_mcp(servers: dict[str, dict], dry_run: bool) -> None:
    """Merge shared MCP servers into DeepSeek Harness cordis.patch.yml without clobbering UI edits."""
    if not DSH_PATCH.parent.exists():
        return
    block = render_dsh_mcp_block(servers)
    old_text = DSH_PATCH.read_text(encoding="utf-8") if DSH_PATCH.exists() else ""
    legacy_pat = re.compile(
        r"\n?# >>> ai-hub mcp-manager start.*?# <<< ai-hub mcp-manager end <<<\n?",
        re.S,
    )
    cleaned_old = legacy_pat.sub("\n", old_text)
    pattern = re.compile(
        re.escape(DSH_BLOCK_START) + r".*?" + re.escape(DSH_BLOCK_END) + r"\n?",
        re.S,
    )
    foreign = [foreign_dsh_block_entries(m.group(0)) for m in pattern.finditer(cleaned_old)]
    kept = pattern.sub("", cleaned_old).rstrip()
    pieces = [kept] if kept else []
    pieces.extend(part for part in foreign if part)
    pieces.append(block.rstrip("\n"))
    new_text = "\n\n".join(pieces) + "\n"
    if new_text == old_text:
        print(f"  [skip]   deepseek    -> {DSH_PATCH} (no MCP changes)")
        return
    if dry_run:
        print(f"  [dryrun] deepseek    -> {DSH_PATCH} ({len(servers)} servers)")
        return
    class _CordisLoader(yaml.SafeLoader):
        pass
    _CordisLoader.add_constructor("tag:yaml.org,2002:js", lambda l, n: l.construct_scalar(n))
    yaml.load(new_text, Loader=_CordisLoader)
    if DSH_PATCH.exists():
        bk = BACKUP_ROOT / datetime.now().strftime("%Y%m%d-%H%M%S")
        bk.mkdir(parents=True, exist_ok=True)
        shutil.copy2(DSH_PATCH, bk / "cordis.patch.yml")
    DSH_PATCH.write_text(new_text, encoding="utf-8")
    print(f"  [synced] deepseek    -> {DSH_PATCH} ({len(servers)} servers)")


def sync_mcp(dry_run: bool, only: str) -> None:
    print("\n=== 3. Syncing MCP Configs (Partial Merge) ===")
    env = load_env(MCP_ENV_FILE)
    all_servers = json.loads(MCP_SERVERS_FILE.read_text(encoding="utf-8")).get("mcpServers", {})

    appdata = Path(os.environ.get("APPDATA", ""))
    json_targets = [
        ("antigravity", HOME / ".gemini" / "config" / "mcp_config.json"),
        ("workbuddy",   HOME / ".workbuddy" / "mcp.json"),
        ("claude",      HOME / ".claude.json"),
        ("trae",        appdata / "Trae" / "User" / "mcp.json"),
    ]
    for tool, path in json_targets:
        if only not in ("all", tool):
            continue
        if not path.parent.exists():
            continue
        servers = get_servers_for_tool(all_servers, tool, env)
        if dry_run:
            print(f"  [dryrun] {tool:11s} -> {path} ({len(servers)} servers)")
            continue
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        data["mcpServers"] = servers
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"  [synced] {tool:11s} -> {path} ({len(servers)} servers)")

    # OpenCode (opencode.json)
    oc_path = HOME / ".config" / "opencode" / "opencode.json"
    if only in ("all", "opencode") and oc_path.parent.exists():
        oc_raw = get_servers_for_tool(all_servers, "opencode", env)
        oc_mcp = {}
        for name, cfg in oc_raw.items():
            if "url" in cfg:
                entry: dict[str, Any] = {"type": "remote", "url": cfg["url"], "enabled": True}
                if cfg.get("headers"):
                    entry["headers"] = cfg["headers"]
                oc_mcp[name] = entry
            elif "command" in cfg:
                entry = {"type": "local", "command": [cfg["command"]] + [str(a) for a in cfg.get("args", [])], "enabled": True}
                if cfg.get("env"):
                    entry["environment"] = cfg["env"]
                oc_mcp[name] = entry
        if dry_run:
            print(f"  [dryrun] opencode    -> {oc_path} ({len(oc_mcp)} servers)")
        else:
            data = json.loads(oc_path.read_text(encoding="utf-8")) if oc_path.exists() else {}
            data["mcp"] = oc_mcp
            oc_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"  [synced] opencode    -> {oc_path} ({len(oc_mcp)} servers)")

    # Codex (config.toml) - preserves protected built-ins like node_repl
    codex_path = HOME / ".codex" / "config.toml"
    if only in ("all", "codex") and codex_path.parent.exists():
        codex_servers = get_servers_for_tool(all_servers, "codex", env)
        if dry_run:
            print(f"  [dryrun] codex       -> {codex_path} ({len(codex_servers)} servers + protected built-ins)")
        else:
            old_text = codex_path.read_text(encoding="utf-8") if codex_path.exists() else ""
            new_text = strip_toml_mcp_sections(old_text) + render_codex_mcp_toml(codex_servers)
            tomllib.loads(new_text)
            codex_path.write_text(new_text, encoding="utf-8")
            print(f"  [synced] codex       -> {codex_path} ({len(codex_servers)} servers + protected built-ins)")

    # Hermes (config.yaml)
    hermes_path = HOME / ".hermes" / "config.yaml"
    if only in ("all", "hermes") and hermes_path.parent.exists():
        hermes_servers = get_servers_for_tool(all_servers, "hermes", env)
        if dry_run:
            print(f"  [dryrun] hermes      -> {hermes_path} ({len(hermes_servers)} servers)")
        else:
            data = yaml.safe_load(hermes_path.read_text(encoding="utf-8")) if hermes_path.exists() else {}
            if not isinstance(data, dict):
                data = {}
            data["mcp_servers"] = hermes_servers
            dumped = yaml.safe_dump(data, allow_unicode=True, sort_keys=False, default_flow_style=False)
            yaml.safe_load(dumped)
            hermes_path.write_text(dumped, encoding="utf-8")
            print(f"  [synced] hermes      -> {hermes_path} ({len(hermes_servers)} servers)")

    # DeepSeek Harness (dsh)
    if only in ("all", "deepseek"):
        sync_dsh_mcp(get_servers_for_tool(all_servers, "deepseek", env), dry_run)


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync ~/.ai-hub unified configs to all harnesses")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without modifying disk")
    parser.add_argument(
        "--only",
        choices=["all", "antigravity", "codex", "opencode", "claude", "workbuddy", "hermes", "trae", "deepseek"],
        default="all",
        help="Sync only the specified harness (default: all)",
    )
    args = parser.parse_args()
    sync_links(args.dry_run, args.only)
    sync_rules(args.dry_run, args.only)
    sync_mcp(args.dry_run, args.only)
    print("\nDone!" + (" (dry-run mode)" if args.dry_run else ""))


if __name__ == "__main__":
    main()
