#!/usr/bin/env python3
"""Enforce context-window budgets, file size limits, and shrinking ratchets.

Usage:
    uv run python scripts/ratchet.py check    fail on any file or aggregate budget violation
    uv run python scripts/ratchet.py lower    lower/drop oversized_files ceilings after splits
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "scripts" / "ratchet.json"
STEP = 10_000


def _est_tokens(num_bytes: int) -> int:
    return math.ceil(num_bytes / 4)


def _ceiling(size: int) -> int:
    """Round up to the next STEP so small edits in an oversized file do not force splits."""
    return -(-size // STEP) * STEP


def file_limit(rel: str, config: Dict[str, Any]) -> Optional[int]:
    limits = config.get("file_limits", {})
    if rel in limits:
        return int(limits[rel])
    for rule in config.get("prefix_limits", []):
        if rel.startswith(rule["prefix"]) and rel.endswith(rule["suffix"]):
            return int(rule["max_bytes"])
    return None


def measure_budgets(files: Dict[str, int]) -> Dict[str, int]:
    spec_total = sum(
        size
        for rel, size in files.items()
        if rel.startswith("spec/")
        and not rel.startswith("spec/adrs/")
        and rel.endswith(".md")
    )
    skills_total = sum(
        size for rel, size in files.items() if rel.startswith("skills/castle/")
    )
    return {
        "spec_total_bytes": spec_total,
        "skills_castle_total_bytes": skills_total,
    }


def check_sizes(
    files: Dict[str, int], config: Dict[str, Any]
) -> Tuple[List[str], Dict[str, int]]:
    issues: List[str] = []
    oversized = {k: int(v) for k, v in config.get("oversized_files", {}).items()}

    for rel in sorted(files):
        size = files[rel]
        limit = file_limit(rel, config)
        if limit is None:
            continue
        if rel in oversized:
            cap = oversized[rel]
            if size > cap:
                issues.append(
                    f"{rel}: {size} bytes exceeds ratchet ceiling {cap}; split or shrink it"
                )
            elif size <= limit or _ceiling(size) < cap:
                issues.append(
                    f"{rel}: shrank to {size} bytes (ceiling {cap}); run: uv run python scripts/ratchet.py lower"
                )
        elif size > limit:
            issues.append(
                f"{rel}: {size} bytes exceeds limit {limit}; split or shrink it"
            )

    for rel in sorted(oversized):
        if rel not in files:
            issues.append(
                f"{rel}: listed in oversized_files but missing; run: uv run python scripts/ratchet.py lower"
            )

    usage = measure_budgets(files)
    caps = config.get("budget_caps", {})
    for key, cap in sorted(caps.items()):
        actual = usage.get(key, 0)
        if actual > int(cap):
            issues.append(
                f"{key}: {actual} bytes (~{_est_tokens(actual)} tok) exceeds budget cap {cap}"
            )

    return issues, usage


def lowered_oversized(files: Dict[str, int], config: Dict[str, Any]) -> Dict[str, int]:
    """Return updated oversized_files: lower or drop only, never raise or add."""
    oversized = {k: int(v) for k, v in config.get("oversized_files", {}).items()}
    result: Dict[str, int] = {}
    for rel in sorted(oversized):
        if rel not in files:
            continue
        limit = file_limit(rel, config)
        size = files[rel]
        if limit is not None and size <= limit:
            continue
        result[rel] = min(oversized[rel], _ceiling(size))
    return result


def read_files(root: Path) -> Dict[str, int]:
    try:
        proc = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        )
        raw = [p for p in proc.stdout.split("\0") if p]
    except (subprocess.CalledProcessError, FileNotFoundError):
        raw = [
            p.relative_to(root).as_posix()
            for p in root.rglob("*")
            if not any(part in {".git", "target", "__pycache__"} for part in p.parts)
        ]
    sizes: Dict[str, int] = {}
    for rel in sorted(set(raw)):
        full = root / rel
        if full.is_symlink() or not full.is_file():
            continue
        sizes[rel] = full.stat().st_size
    return sizes


def load_config(path: Path = CONFIG_PATH) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_config(config: Dict[str, Any], path: Path = CONFIG_PATH) -> None:
    path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")


def main(argv: List[str]) -> int:
    if argv not in (["check"], ["lower"]):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    config = load_config()
    files = read_files(ROOT)
    if argv == ["lower"]:
        config["oversized_files"] = lowered_oversized(files, config)
        save_config(config)
        print("ratchet: lowered oversized_files ceilings")
        return 0

    issues, usage = check_sizes(files, config)
    caps = config.get("budget_caps", {})
    for key in sorted(usage):
        val = usage[key]
        cap = caps.get(key, "none")
        print(f"ratchet: {key} = {val} / {cap} bytes (~{_est_tokens(val)} est. tokens)")
    for rel in sorted(config.get("file_limits", {})):
        if rel in files:
            val = files[rel]
            cap = config["file_limits"][rel]
            print(f"ratchet: {rel} = {val} / {cap} bytes")

    if issues:
        print("\n" + "\n".join(issues), file=sys.stderr)
        return 1
    print("ratchet: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
