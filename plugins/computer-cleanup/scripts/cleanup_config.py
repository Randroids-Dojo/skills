#!/usr/bin/env python3
"""Local-only profile loading. No account access, Git sync, or cleanup operations."""
from __future__ import annotations

import argparse
import copy
import json
import math
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import platform
import re
import socket
import stat
import sys
from urllib.parse import urlsplit

DEFAULTS = {
    "version": 1, "workspace_roots": [], "protected_paths": [],
    "protected_apps": [], "inactive_days": 60, "target_free_gib": None,
    "backup_destinations": {}, "default_backup_destination": None,
    "pull_before_run": False,
}
LIST_FIELDS = {"workspace_roots", "protected_paths", "protected_apps"}
ALIAS = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}\Z")
PRIVATE_IGNORE = """machine-id
*.local.json
machines/*.local.json
reports/
archives/
*.bundle
*.zip
*.tar
*.gz
*.part*
.env*
*.key
*.pem
*.p12
*.pfx
*.jks
*.keystore
"""


class ProfileError(ValueError):
    pass


def host_platform() -> str:
    return {"Windows": "windows", "Darwin": "macos"}.get(platform.system(), "linux")


def reject_skill_output(path: Path) -> Path:
    """Do not accidentally write private data into a skill checkout/install."""
    target = path.expanduser().absolute().resolve()
    skill = Path(__file__).resolve().parents[1]
    if target == skill or skill in target.parents:
        raise ProfileError("Private output must be outside the skill tree")
    for parent in (target, *target.parents):
        if (parent / ".claude-plugin" / "marketplace.json").is_file():
            raise ProfileError("Private output must be outside the skills catalog repository")
    return target


def config_directory(override: str | None = None) -> Path:
    if override:
        path = Path(override).expanduser()
    else:
        base = Path(os.environ["XDG_CONFIG_HOME"]) if os.environ.get("XDG_CONFIG_HOME") else Path.home() / ".config"
        path = base / "computer-cleanup"
    if not path.is_absolute():
        raise ProfileError("Configuration directory must be an absolute path")
    return reject_skill_output(path)


def config_write_directory(root: Path) -> Path:
    root = reject_skill_output(root)
    for parent in root.parents:
        if (parent / ".git").exists() and not (root / ".git").exists():
            raise ProfileError("Use a directory outside other Git checkouts or a separate private repository")
    return root


def checked_alias(value: str) -> str:
    if not isinstance(value, str) or not ALIAS.fullmatch(value):
        raise ProfileError("Machine/destination aliases use lowercase letters, digits, hyphens and underscores")
    return value


def plain_file(path: Path, root: Path) -> None:
    if not path.resolve().is_relative_to(root.resolve()):
        raise ProfileError("Profile file escaped its configuration directory")
    for item in (path, *path.parents):
        if item == root:
            break
        if item.exists() or item.is_symlink():
            info = item.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                raise ProfileError("Linked profile files/directories are not supported")
    if path.exists() and not path.is_file():
        raise ProfileError("Expected a regular profile file")


def text(value: object, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or any(ord(c) < 32 for c in value):
        raise ProfileError(f"{field} must be nonempty text without control characters")
    return value


def validate_layer(data: object, *, shared: bool = False) -> dict:
    if not isinstance(data, dict):
        raise ProfileError("Profile layer must be a JSON object")
    allowed = set(DEFAULTS) | (set() if shared else {"platform"})
    if set(data) - allowed:
        raise ProfileError("Unknown profile field; credentials and executable settings are not supported")
    if shared and "version" not in data:
        raise ProfileError("Shared profile requires version")
    if "version" in data and (type(data["version"]) is not int or data["version"] != 1):
        raise ProfileError("Unsupported profile version")
    for key in LIST_FIELDS & data.keys():
        if not isinstance(data[key], list):
            raise ProfileError(f"{key} must be an array")
        for value in data[key]:
            text(value, key)
    if "inactive_days" in data and (type(data["inactive_days"]) is not int or data["inactive_days"] < 0):
        raise ProfileError("inactive_days must be a nonnegative integer")
    target = data.get("target_free_gib")
    if target is not None and (type(target) not in (int, float) or (isinstance(target, float) and not math.isfinite(target)) or target <= 0):
        raise ProfileError("target_free_gib must be positive or null")
    if "pull_before_run" in data and type(data["pull_before_run"]) is not bool:
        raise ProfileError("pull_before_run must be boolean")
    if "platform" in data and (not isinstance(data["platform"], str) or data["platform"] not in {"windows", "macos", "linux"}):
        raise ProfileError("Unknown machine platform")
    default = data.get("default_backup_destination")
    if default is not None:
        checked_alias(default)
    if "backup_destinations" in data:
        if not isinstance(data["backup_destinations"], dict):
            raise ProfileError("backup_destinations must be an object")
        for alias, dest in data["backup_destinations"].items():
            checked_alias(alias)
            if not isinstance(dest, dict) or set(dest) - {"provider", "location", "account_hint"}:
                raise ProfileError("Unknown backup destination field; store no credentials")
            for key, value in dest.items():
                text(value, key)
                if key == "provider" and not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", value):
                    raise ProfileError("Invalid provider label")
                if key == "location" and "://" in value:
                    try:
                        url = urlsplit(value)
                    except ValueError:
                        raise ProfileError("Malformed backup location URL") from None
                    if url.username or url.password:
                        raise ProfileError("Backup locations cannot embed URL credentials")
                    if re.search(r"(?i)(?:[?&])(?:access_token|token|password|signature|sig|api_key|apikey|key|authorization|x-amz-signature|x-goog-signature)=", value):
                        raise ProfileError("Use stable backup locations, not signed credential URLs")
    return data


def load_layer(path: Path, root: Path, *, shared: bool = False) -> dict:
    plain_file(path, root)
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"), parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
    except (ValueError, UnicodeError):
        raise ProfileError("Malformed profile JSON") from None
    return validate_layer(data, shared=shared)


def merge(base: dict, layer: dict) -> dict:
    result = copy.deepcopy(base)
    for key, value in layer.items():
        if key in LIST_FIELDS:
            result[key] = list(dict.fromkeys(result[key] + value))
        elif key == "backup_destinations":
            for alias, dest in value.items():
                result[key][alias] = {**result[key].get(alias, {}), **dest}
        else:
            result[key] = copy.deepcopy(value)
    return result


def machine_alias(root: Path, override: str | None = None) -> str:
    if override:
        return checked_alias(override)
    binding = root / "machine-id"
    plain_file(binding, root)
    if binding.exists():
        return checked_alias(binding.read_text(encoding="utf-8-sig").strip())
    fallback = re.sub(r"[^a-z0-9_-]", "-", socket.gethostname().lower()).strip("-_")[:64] or "computer"
    return checked_alias(fallback)


def expand_path(value: str, home: str, machine: str, os_name: str) -> str:
    value = value.replace("${HOME}", home).replace("${MACHINE_ID}", machine)
    if value == "~" or value.startswith(("~/", "~\\")):
        value = home + value[1:]
    if "${" in value or value.startswith("~"):
        raise ProfileError("Unsupported path substitution")
    cls = PureWindowsPath if os_name == "windows" else PurePosixPath
    path = cls(value)
    if not path.is_absolute():
        raise ProfileError("Profile path must be absolute on the selected platform")
    return str(path)


def resolve(root: Path, machine: str | None = None, *, home: str | None = None, os_name: str | None = None) -> dict:
    root = reject_skill_output(root)
    alias = machine_alias(root, machine)
    os_name = os_name or host_platform()
    home = home or str(Path.home())
    result = copy.deepcopy(DEFAULTS)
    layers = [root / "profile.json", root / "machines" / f"{alias}.json", root / "profile.local.json", root / "machines" / f"{alias}.local.json"]
    for index, path in enumerate(layers):
        layer = load_layer(path, root, shared=index == 0)
        if "platform" in layer and layer["platform"] != os_name:
            raise ProfileError("Selected machine profile is for a different platform")
        result = merge(result, layer)
    for key in ("workspace_roots", "protected_paths"):
        result[key] = list(dict.fromkeys(expand_path(v, home, alias, os_name) for v in result[key]))
    for dest in result["backup_destinations"].values():
        if not {"provider", "location"} <= dest.keys():
            raise ProfileError("Resolved backup destination needs provider and location")
        if dest["provider"] == "filesystem":
            dest["location"] = expand_path(dest["location"], home, alias, os_name)
    default = result["default_backup_destination"]
    if default is not None and default not in result["backup_destinations"]:
        raise ProfileError("Default backup destination does not exist")
    result.update(machine=alias, platform=os_name, config_dir=str(root))
    return result


def write_private(path: Path, value: str, *, replace: bool = False) -> bool:
    plain_file(path, path.parent)
    flags = os.O_WRONLY | os.O_CREAT | (os.O_TRUNC if replace else os.O_EXCL) | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags, 0o600)
    except FileExistsError:
        return False
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
        stream.write(value)
    return True


def initialize(root: Path, machine: str | None = None) -> dict:
    root = config_write_directory(root)
    alias = machine_alias(root, machine)
    binding = root / "machine-id"
    if binding.exists() and machine_alias(root) != alias:
        raise ProfileError("Existing machine binding differs; it was not overwritten")
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    machines = root / "machines"
    if (machines.exists() or machines.is_symlink()) and (stat.S_ISLNK(machines.lstat().st_mode) or getattr(machines.lstat(), "st_file_attributes", 0) & 0x400 or machines.resolve().parent != root.resolve()):
        raise ProfileError("Linked machine profile directory refused")
    machines.mkdir(exist_ok=True, mode=0o700)
    ignore = root / ".gitignore"
    plain_file(ignore, root)
    existing = ignore.read_text(encoding="utf-8-sig") if ignore.exists() else ""
    missing = [] if existing.endswith(PRIVATE_IGNORE) else PRIVATE_IGNORE.splitlines()
    if missing:
        # Append after existing negations so required privacy exclusions win.
        flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0)
        with os.fdopen(os.open(ignore, flags, 0o600), "w", encoding="utf-8", newline="\n") as stream:
            stream.write(("\n" if existing and not existing.endswith("\n") else "") + "\n".join(missing) + "\n")
    files = {
        root / "profile.json": json.dumps(DEFAULTS, indent=2) + "\n",
        machines / f"{alias}.json": json.dumps({"version": 1, "platform": host_platform()}, indent=2) + "\n",
        binding: alias + "\n",
    }
    created = [str(path) for path, value in files.items() if write_private(path, value)]
    return {"config_dir": str(root), "machine": alias, "created": created, "ignore_rules_added": len(missing), "network_actions": False}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config-dir")
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="Create generic local profiles without overwriting files")
    init.add_argument("--machine")
    get = commands.add_parser("resolve", help="Resolve preferences; output contains private metadata, never credentials")
    get.add_argument("--machine")
    get.add_argument("--save", action="store_true", help="Save to ignored resolved.local.json")
    args = parser.parse_args()
    try:
        root = config_directory(args.config_dir)
        if args.command == "init":
            result = initialize(root, args.machine)
        else:
            result = resolve(root, args.machine)
            if args.save:
                initialize(root, result["machine"])
                write_private(root / "resolved.local.json", json.dumps(result, indent=2) + "\n", replace=True)
                result = {"config_dir": str(root), "machine": result["machine"], "saved": "resolved.local.json"}
        print(json.dumps(result, indent=2))
        return 0
    except (ProfileError, OSError) as error:
        print(f"Configuration error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
