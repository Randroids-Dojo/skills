#!/usr/bin/env python3
"""Local artifact checksums and multipart verification. No uploads or source deletion."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import unicodedata

from cleanup_config import ProfileError, reject_skill_output

BLOCK = 1024 * 1024


class BackupError(ValueError):
    pass


def portable_name(name: str) -> str:
    if not isinstance(name, str) or not name or name in {".", ".."} or name[-1:] in {" ", "."}:
        raise BackupError("Invalid artifact filename")
    if any(ord(c) < 32 or c in '<>:"/\\|?*' for c in name):
        raise BackupError("Artifact filenames must be portable basenames")
    if name.split(".", 1)[0].upper() in {"CON", "PRN", "AUX", "NUL", *[f"COM{i}" for i in range(1, 10)], *[f"LPT{i}" for i in range(1, 10)]}:
        raise BackupError("Reserved artifact filename")
    return name


def filename_key(name: str) -> str:
    """Conservatively reject case/normalization aliases across PC and Mac storage."""
    return unicodedata.normalize("NFD", portable_name(name)).casefold()


def regular_file(path: Path) -> os.stat_result:
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise BackupError("Expected a regular, non-linked local artifact")
    return info


def digest(path: Path) -> dict:
    before = regular_file(path)
    h = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        while block := stream.read(BLOCK):
            size += len(block)
            h.update(block)
    after = regular_file(path)
    if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino) or size != before.st_size:
        raise BackupError("Artifact changed while hashing")
    return {"name": portable_name(path.name), "bytes": size, "sha256": h.hexdigest()}


def write_manifest(path: Path, data: dict) -> None:
    path = reject_skill_output(path)
    # Exclusive creation prevents stale manifests from being overwritten.
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2)
        stream.write("\n")


def record(paths: list[Path], output: Path) -> dict:
    if not paths:
        raise BackupError("At least one artifact is required")
    entries = [digest(path) for path in paths]
    if len({filename_key(e["name"]) for e in entries}) != len(entries):
        raise BackupError("Artifact basenames collide on case-insensitive filesystems")
    data = {"version": 1, "artifacts": entries, "assemblies": []}
    write_manifest(output, data)
    return data


def split(source: Path, output_dir: Path, part_mib: int) -> dict:
    if type(part_mib) is not int or not 1 <= part_mib <= 4096:
        raise BackupError("part-mib must be between 1 and 4096")
    before = regular_file(source)
    name = portable_name(source.name)
    output_dir = reject_skill_output(output_dir)
    output_dir.mkdir(mode=0o700)  # Must be a new task-owned directory.
    chunk = part_mib * 1024 * 1024
    entries = []
    whole = hashlib.sha256()
    total = 0
    with source.open("rb") as stream:
        for number in range(1, max(1, math.ceil(before.st_size / chunk)) + 1):
            part_name = portable_name(f"{name}.part{number:06d}")
            count = 0
            h = hashlib.sha256()
            with (output_dir / part_name).open("xb") as part:
                while count < chunk:
                    block = stream.read(min(BLOCK, chunk - count))
                    if not block:
                        break
                    part.write(block)
                    count += len(block)
                    total += len(block)
                    h.update(block)
                    whole.update(block)
            entries.append({"name": part_name, "bytes": count, "sha256": h.hexdigest()})
        if stream.read(1):
            raise BackupError("Source archive grew during splitting")
    after = regular_file(source)
    if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino) or total != before.st_size:
        raise BackupError("Source archive changed; partial parts have no valid manifest")
    data = {"version": 1, "artifacts": entries, "assemblies": [{"name": name, "parts": [e["name"] for e in entries], "bytes": total, "sha256": whole.hexdigest()}]}
    write_manifest(output_dir / "backup-manifest.json", data)
    return data


def validate_entry(entry: object) -> dict:
    if not isinstance(entry, dict) or set(entry) != {"name", "bytes", "sha256"}:
        raise BackupError("Invalid artifact entry")
    portable_name(entry["name"])
    if type(entry["bytes"]) is not int or entry["bytes"] < 0 or not isinstance(entry["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]):
        raise BackupError("Invalid artifact size/checksum")
    return entry


def load_manifest(path: Path) -> dict:
    regular_file(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (ValueError, UnicodeError):
        raise BackupError("Invalid manifest JSON") from None
    if not isinstance(data, dict) or set(data) != {"version", "artifacts", "assemblies"} or type(data["version"]) is not int or data["version"] != 1:
        raise BackupError("Unsupported manifest")
    if not isinstance(data["artifacts"], list) or not data["artifacts"] or not isinstance(data["assemblies"], list):
        raise BackupError("Manifest needs artifacts and an assembly list")
    names = [validate_entry(e)["name"] for e in data["artifacts"]]
    if len({filename_key(name) for name in names}) != len(names):
        raise BackupError("Artifact names collide on case-insensitive filesystems")
    assembly_names = set()
    for assembly in data["assemblies"]:
        if not isinstance(assembly, dict) or set(assembly) != {"name", "parts", "bytes", "sha256"}:
            raise BackupError("Invalid assembly entry")
        validate_entry({key: assembly[key] for key in ("name", "bytes", "sha256")})
        parts = assembly["parts"]
        if not isinstance(parts, list) or not parts or any(not isinstance(p, str) or p not in names for p in parts) or len(set(parts)) != len(parts):
            raise BackupError("Missing or duplicate assembly parts")
        assembly_key = filename_key(assembly["name"])
        if assembly_key in assembly_names:
            raise BackupError("Duplicate assembly names")
        assembly_names.add(assembly_key)
    return data


def verify(data: dict, directory: Path) -> dict:
    for expected in data["artifacts"]:
        actual = digest(directory / expected["name"])
        if actual != expected:
            raise BackupError("Downloaded artifact checksum/size mismatch: " + expected["name"])
    for assembly in data["assemblies"]:
        h = hashlib.sha256()
        count = 0
        for name in assembly["parts"]:
            path = directory / name
            regular_file(path)
            with path.open("rb") as stream:
                while block := stream.read(BLOCK):
                    h.update(block)
                    count += len(block)
        if count != assembly["bytes"] or h.hexdigest() != assembly["sha256"]:
            raise BackupError("Whole-archive reconstruction mismatch")
    return {"verified": True, "artifacts": len(data["artifacts"]), "assemblies": len(data["assemblies"])}


def assemble(data: dict, directory: Path, output: Path) -> dict:
    if len(data["assemblies"]) != 1:
        raise BackupError("Assembly requires exactly one whole-archive definition")
    verify(data, directory)
    output = reject_skill_output(output)
    portable_name(output.name)
    # No clobbering. An unexpected write failure may leave this new file partial.
    with output.open("xb") as target:
        for name in data["assemblies"][0]["parts"]:
            regular_file(directory / name)
            with (directory / name).open("rb") as source:
                shutil.copyfileobj(source, target, BLOCK)
    actual = digest(output)
    expected = data["assemblies"][0]
    if actual["bytes"] != expected["bytes"] or actual["sha256"] != expected["sha256"]:
        raise BackupError("Assembly failed; the new output is incomplete and must not be used")
    return {"assembled": True, "bytes": actual["bytes"], "sha256": actual["sha256"]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("record")
    p.add_argument("files", nargs="+", type=Path)
    p.add_argument("--output", required=True, type=Path)
    p = sub.add_parser("split")
    p.add_argument("archive", type=Path)
    p.add_argument("--output-dir", required=True, type=Path)
    p.add_argument("--part-mib", required=True, type=int)
    for command in ("verify", "assemble"):
        p = sub.add_parser(command)
        p.add_argument("manifest", type=Path)
        p.add_argument("--directory", required=True, type=Path)
        if command == "assemble":
            p.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.command == "record":
            data = record(args.files, args.output)
            result = {"recorded": len(data["artifacts"])}
        elif args.command == "split":
            data = split(args.archive, args.output_dir, args.part_mib)
            result = {"parts": len(data["artifacts"]), "manifest": str(args.output_dir / "backup-manifest.json")}
        else:
            data = load_manifest(args.manifest)
            result = verify(data, args.directory) if args.command == "verify" else assemble(data, args.directory, args.output)
        print(json.dumps(result, indent=2))
        return 0
    except (BackupError, ProfileError, OSError) as error:
        print(f"Backup verification error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
