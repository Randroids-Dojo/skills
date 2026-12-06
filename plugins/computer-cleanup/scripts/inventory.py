#!/usr/bin/env python3
"""Bounded metadata-only inventory. Does not read file contents or delete data."""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import shutil
import stat
import sys
import time

from cleanup_config import ProfileError, reject_skill_output


def scan(roots: list[Path], *, max_files: int = 200000, max_seconds: float = 60) -> dict:
    if type(max_files) is not int or max_files < 1 or type(max_seconds) not in (int, float) or not math.isfinite(max_seconds) or max_seconds <= 0:
        raise ValueError("Inventory limits must be positive")
    started = time.monotonic()
    roots = [p.expanduser().absolute() for p in roots]
    canonical = [p.resolve() for p in roots]
    # Overlapping roots would distort totals and waste the bounded scan budget.
    for index, root in enumerate(canonical):
        if any(root == other or root in other.parents or other in root.parents for other in canonical[:index]):
            raise ValueError("Inventory roots must not overlap")
    result = {"complete": True, "files": 0, "logical_bytes": 0, "unique_file_bytes": 0, "skipped_links": 0, "skipped_mounts": 0, "skipped_special": 0, "errors": 0, "roots": [], "groups": []}
    groups = {}
    identities = set()
    for root in roots:
        try:
            info = root.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                result["skipped_links"] += 1
                continue
            if not stat.S_ISDIR(info.st_mode):
                result["errors"] += 1
                continue
            result["roots"].append({"path": str(root), "free_bytes_before_scan": shutil.disk_usage(root).free})
            pending = [root]
            while pending:
                if time.monotonic() - started >= max_seconds:
                    result.update(complete=False, stop_reason="file or time limit")
                    return finish(result, groups, started)
                directory = pending.pop()
                try:
                    with os.scandir(directory) as entries:
                        for entry in entries:
                            if result["files"] >= max_files or time.monotonic() - started >= max_seconds:
                                result.update(complete=False, stop_reason="file or time limit")
                                return finish(result, groups, started)
                            try:
                                # Windows DirEntry metadata may omit st_dev/st_ino;
                                # use the same stat API as the root for mount/identity checks.
                                item = os.lstat(entry.path)
                                if stat.S_ISLNK(item.st_mode) or getattr(item, "st_file_attributes", 0) & 0x400:
                                    result["skipped_links"] += 1
                                    continue
                                if item.st_dev != info.st_dev:
                                    result["skipped_mounts"] += 1
                                    continue
                                path = Path(entry.path)
                                if stat.S_ISDIR(item.st_mode):
                                    pending.append(path)
                                elif stat.S_ISREG(item.st_mode):
                                    relative = path.relative_to(root)
                                    key = str(root / relative.parts[0]) if len(relative.parts) > 1 else str(root)
                                    group = groups.setdefault(key, {"path": key, "files": 0, "logical_bytes": 0})
                                    group["files"] += 1
                                    group["logical_bytes"] += item.st_size
                                    result["files"] += 1
                                    result["logical_bytes"] += item.st_size
                                    identity = (item.st_dev, item.st_ino) if item.st_ino else (str(path),)
                                    if identity not in identities:
                                        identities.add(identity)
                                        result["unique_file_bytes"] += item.st_size
                                else:
                                    result["skipped_special"] += 1
                            except OSError:
                                result["errors"] += 1
                except OSError:
                    result["errors"] += 1
        except OSError:
            result["errors"] += 1
    return finish(result, groups, started)


def finish(result: dict, groups: dict, started: float) -> dict:
    result["groups"] = sorted(groups.values(), key=lambda g: -g["logical_bytes"])
    result["elapsed_seconds"] = round(time.monotonic() - started, 3)
    result["complete"] = result["complete"] and not any(result[k] for k in ("errors", "skipped_links", "skipped_mounts", "skipped_special"))
    result["size_note"] = "Logical metadata sizes, with an inode-based hard-link estimate. Not allocated bytes, APFS clone accounting, or measured recovered space."
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", nargs="+", type=Path)
    parser.add_argument("--max-files", type=int, default=200000)
    parser.add_argument("--max-seconds", type=float, default=60)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        output = reject_skill_output(args.output)
        result = scan(args.roots, max_files=args.max_files, max_seconds=args.max_seconds)
        with output.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, indent=2)
            stream.write("\n")
        print(json.dumps({key: result[key] for key in ("complete", "files", "logical_bytes", "errors", "skipped_links", "skipped_mounts")}))
        return 0  # Partial coverage is explicit data, not permission to delete.
    except (OSError, ValueError, ProfileError) as error:
        print(f"Inventory error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
