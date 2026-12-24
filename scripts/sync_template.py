#!/usr/bin/env python3
"""
Cross-platform multi-harness sync script template (copy to ~/.ai-hub/sync.py and customize).
- Skills & Memory: Windows Directory Junction (mklink /J) or POSIX Symlink (ln -s)
- Rules:  Rendered from rules/GLOBAL.md (+ optional rules/overrides/<tool>.md)
- MCP:    Partially merged from mcp/servers.json (+ mcp/.env) without clobbering other settings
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

# Adjust target paths to match the harnesses installed on the machine
SKILL_TARGETS = [
    HOME / ".agents" / "skills",
    HOME / ".codex" / "skills",
    HOME / ".config" / "opencode" / "skills",
    HOME / ".workbuddy" / "skills",
    HOME / ".hermes" / "skills",
    HOME / ".claude" / "skills",
]

RULE_TARGETS = {
    "antigravity": HOME / ".gemini" / "GEMINI.md",
    "codex":       HOME / ".codex" / "AGENTS.md",
    "opencode":    HOME / ".config" / "opencode" / "my-preferences.md",
    "workbuddy":   HOME / ".workbuddy" / "SOUL.md",
    "hermes":      HOME / ".hermes" / "SOUL.md",
    "claude":      HOME / ".claude" / "CLAUDE.md",
    "deepseek":    HOME / ".dsh" / "AGENTS.md",
}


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
        if "all" in targets or tool in targets:
            cfg = {k: v for k, v in raw_cfg.items() if k != "targets"}
            result[name] = expand_placeholders(cfg, env)
    return result


def sync_links(dry_run: bool) -> None:
    print("=== 1. Syncing Skills & Memory Links ===")
    if MEMORY_SRC.exists():
        print(ensure_dir_link(HOME / ".mempalace", MEMORY_SRC, dry_run))
    for dst in SKILL_TARGETS:
        if dst.parent.exists():
            print(ensure_dir_link(dst, SKILLS_SRC, dry_run))


def sync_rules(dry_run: bool) -> None:
    print("\n=== 2. Syncing Rules ===")
    base_text = RULES_GLOBAL.read_text(encoding="utf-8").strip()
    for tool, dst in RULE_TARGETS.items():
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
        key = name if re.match(r"^[A-Za-z0-9_-]+$", name) else toml_escape(name)
        lines.append(f"[mcp_servers.{key}]")
        for field in ("command", "url", "cwd"):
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


def strip_toml_mcp_sections(text: str) -> str:
    text = re.sub(r"# >>> ai-hub mcp_servers start.*?# <<< ai-hub mcp_servers end <<<\n?", "", text, flags=re.S)
    out, skipping = [], False
    for line in text.splitlines(keepends=True):
        m = re.match(r"^\s*\[([^\]]+)\]\s*$", line)
        if m:
            sec = m.group(1).strip()
            skipping = sec == "mcp_servers" or sec.startswith("mcp_servers.")
        if not skipping:
            out.append(line)
    return "".join(out).rstrip() + "\n\n"


def sync_mcp(dry_run: bool) -> None:
    print("\n=== 3. Syncing MCP Configs (Partial Merge) ===")
    env = load_env(MCP_ENV_FILE)
    all_servers = json.loads(MCP_SERVERS_FILE.read_text(encoding="utf-8")).get("mcpServers", {})

    # Harnesses using JSON top-level "mcpServers"
    json_targets = [
        ("antigravity", HOME / ".gemini" / "config" / "mcp_config.json"),
        ("workbuddy",   HOME / ".workbuddy" / "mcp.json"),
        ("claude",      HOME / ".claude.json"),
    ]
    for tool, path in json_targets:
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
    if oc_path.parent.exists():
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

    # Codex (config.toml)
    codex_path = HOME / ".codex" / "config.toml"
    if codex_path.parent.exists():
        codex_servers = get_servers_for_tool(all_servers, "codex", env)
        if dry_run:
            print(f"  [dryrun] codex       -> {codex_path} ({len(codex_servers)} servers)")
        else:
            old_text = codex_path.read_text(encoding="utf-8") if codex_path.exists() else ""
            new_text = strip_toml_mcp_sections(old_text) + render_codex_mcp_toml(codex_servers)
            tomllib.loads(new_text)
            codex_path.write_text(new_text, encoding="utf-8")
            print(f"  [synced] codex       -> {codex_path} ({len(codex_servers)} servers)")

    # Hermes (config.yaml)
    hermes_path = HOME / ".hermes" / "config.yaml"
    if hermes_path.parent.exists():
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

    # DeepSeek Harness (~/.dsh/profiles/desktop/cordis.patch.yml)
    # New plugin rows in Cordis patch layers MUST be wrapped under `- insert:` using
    # `@deepseek-ai/dsh-mcp-manager/server` so Connectors UI lists and manages them (row schema forbids `enabled`).
    dsh_path = HOME / ".dsh" / "profiles" / "desktop" / "cordis.patch.yml"
    if dsh_path.parent.exists():
        dsh_raw = get_servers_for_tool(all_servers, "deepseek", env)
        dsh_rows = []
        used_names: set[str] = set()
        for raw_name, cfg in dsh_raw.items():
            clean = re.sub(r"[^A-Za-z0-9_-]", "-", str(raw_name)).strip("-")[:32] or "server"
            base, idx = clean, 2
            while clean in used_names:
                suffix = f"-{idx}"
                clean = base[: 32 - len(suffix)] + suffix
                idx += 1
            used_names.add(clean)
            row_cfg: dict[str, Any] = {"serverName": clean}
            if "url" in cfg:
                row_cfg["transport"] = "streamable-http"
                row_cfg["url"] = cfg["url"]
                if cfg.get("headers"):
                    row_cfg["headers"] = {str(k): str(v) for k, v in cfg["headers"].items()}
            elif "command" in cfg:
                row_cfg["transport"] = "stdio"
                row_cfg["command"] = cfg["command"]
                if cfg.get("args"):
                    row_cfg["args"] = [str(a) for a in cfg["args"]]
                if cfg.get("env"):
                    row_cfg["env"] = {str(k): str(v) for k, v in cfg["env"].items()}
                if cfg.get("cwd"):
                    row_cfg["cwd"] = str(cfg["cwd"])
                if clean == "mempalace":
                    row_cfg["toolLoading"] = "on-demand"
            else:
                continue
            dsh_rows.append(
                {
                    "id": f"mcp-server-aihub-{clean}",
                    "name": "@deepseek-ai/dsh-mcp-manager/server",
                    "config": row_cfg,
                }
            )
        if dry_run:
            print(f"  [dryrun] deepseek    -> {dsh_path} ({len(dsh_rows)} servers)")
        else:
            old_text = dsh_path.read_text(encoding="utf-8") if dsh_path.exists() else ""
            cleaned = re.sub(
                r"\n?# >>> ai-hub mcp(?:-manager)? start.*?# <<< ai-hub mcp(?:-manager)? end <<<\n?",
                "\n",
                old_text,
                flags=re.S,
            ).rstrip()
            insert_block = [{"insert": dsh_rows}] if dsh_rows else []
            block = (
                "# >>> ai-hub mcp start (managed by .ai-hub/sync.py) >>>\n"
                + (yaml.safe_dump(insert_block, allow_unicode=True, sort_keys=False, default_flow_style=False).rstrip() + "\n" if insert_block else "")
                + "# <<< ai-hub mcp end <<<\n"
            )
            new_text = (cleaned + "\n\n" + block) if cleaned else block
            class _CordisLoader(yaml.SafeLoader):
                pass
            _CordisLoader.add_constructor("tag:yaml.org,2002:js", lambda l, n: l.construct_scalar(n))
            yaml.load(new_text, Loader=_CordisLoader)
            dsh_path.write_text(new_text, encoding="utf-8")
            print(f"  [synced] deepseek    -> {dsh_path} ({len(dsh_rows)} servers)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync ~/.ai-hub unified configs to all harnesses")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without modifying disk")
    args = parser.parse_args()
    sync_links(args.dry_run)
    sync_rules(args.dry_run)
    sync_mcp(args.dry_run)
    print("\nDone!" + (" (dry-run mode)" if args.dry_run else ""))


if __name__ == "__main__":
    main()
