#!/usr/bin/env python3
"""Print a dashboard of doc kind, craft, and certainty across Castle.

Usage:
    uv run python scripts/docstatus.py
    uv run python scripts/docstatus.py --filter craft=ai-draft
    uv run python scripts/docstatus.py --filter certainty=exploring
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import doclint  # noqa: E402

ROOT = SCRIPT_DIR.parent


def collect_statuses(root: Path) -> List[Tuple[str, Dict[str, str]]]:
    rows: List[Tuple[str, Dict[str, str]]] = []
    for rel in doclint.list_repo_paths(root):
        if not rel.endswith(".md"):
            continue
        text = (root / rel).read_text(encoding="utf-8")
        meta = doclint.parse_doc_meta(text)
        if meta is not None:
            rows.append((rel, meta))
    return sorted(rows, key=lambda item: item[0])


def parse_filter(expr: Optional[str]) -> Optional[Tuple[str, str]]:
    if not expr:
        return None
    if "=" not in expr:
        raise ValueError(f"invalid --filter '{expr}'; expected key=value")
    key, value = expr.split("=", 1)
    if key not in {"kind", "craft", "certainty"}:
        raise ValueError(f"invalid filter key '{key}'; use kind, craft, or certainty")
    return key, value


def render_report(
    rows: List[Tuple[str, Dict[str, str]]],
    filt: Optional[Tuple[str, str]] = None,
) -> str:
    shown = [
        (rel, meta)
        for rel, meta in rows
        if filt is None or meta.get(filt[0]) == filt[1]
    ]
    if not shown:
        return "No matching docs."

    path_w = max([len("Path")] + [len(rel) for rel, _ in shown])
    lines = [
        f"{'Path'.ljust(path_w)}  {'Kind':<12}  {'Craft':<12}  {'Certainty':<11}",
        f"{'-' * path_w}  {'-' * 12}  {'-' * 12}  {'-' * 11}",
    ]
    for rel, meta in shown:
        lines.append(
            f"{rel.ljust(path_w)}  {meta['kind']:<12}  {meta['craft']:<12}  {meta['certainty']:<11}"
        )

    craft_counts = Counter(meta["craft"] for _, meta in rows)
    cert_counts = Counter(meta["certainty"] for _, meta in rows)
    lines.append("")
    lines.append(
        "Craft:     "
        + ", ".join(f"{k}={craft_counts[k]}" for k in sorted(craft_counts))
    )
    lines.append(
        "Certainty: "
        + ", ".join(f"{k}={cert_counts[k]}" for k in sorted(cert_counts))
    )
    lines.append(f"Total tracked docs: {len(rows)} (shown: {len(shown)})")
    return "\n".join(lines)


def main(argv: List[str]) -> int:
    parser = argparse.ArgumentParser(description="Show doc kind/craft/certainty status.")
    parser.add_argument(
        "--filter",
        dest="filt",
        help="Filter rows by key=value (kind, craft, or certainty)",
    )
    args = parser.parse_args(argv)
    try:
        filt = parse_filter(args.filt)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    rows = collect_statuses(ROOT)
    print(render_report(rows, filt))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
