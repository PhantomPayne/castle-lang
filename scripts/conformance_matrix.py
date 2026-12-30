#!/usr/bin/env python3
"""Generate and verify conformance/CONFORMANCE.md from spec/ and conformance/.

Usage:
    python3 scripts/conformance_matrix.py write    regenerate conformance/CONFORMANCE.md
    python3 scripts/conformance_matrix.py check    validate scenarios, citations, and freshness
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Set, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import doclint  # noqa: E402

ROOT = SCRIPT_DIR.parent
MATRIX_PATH = ROOT / "conformance" / "CONFORMANCE.md"

RULE_DEF_RE = re.compile(r"\*\*\[([a-z][a-z0-9-]*\.[a-z][a-z0-9-]*\.[0-9]+)\]\*\*")
FENCE_RE = re.compile(r"^(`{3,})(.*)$")

HEADER_SCENARIO_RE = re.compile(r"^//\s*@scenario\s+(.+?)\s*$")
HEADER_RULE_RE = re.compile(
    r"^//\s*@rule\s+\[([a-z][a-z0-9-]*\.[a-z][a-z0-9-]*\.[0-9]+)\]\s*$"
)
HEADER_STAGE_RE = re.compile(r"^//\s*@stage\s+(\S+)\s*$")
HEADER_EXPECT_RE = re.compile(r"^//\s*@expect\s+(\S+)\s*$")
HEADER_HINT_RE = re.compile(r"^//\s*@hint\s+(.+?)\s*$")
HEADER_WHY_RE = re.compile(r"^//\s*@why\s+(.+?)\s*$")
EXPECT_FAIL_RE = re.compile(r"^fail:(E0\d{3})$")

VALID_STAGES = {"parse", "check", "run"}
STAGE_RANK = {
    "spec-only": 0,
    "parsed": 1,
    "checked": 2,
    "executed": 3,
}
STAGE_TO_STATUS = {
    "parse": "parsed",
    "check": "checked",
    "run": "executed",
}


@dataclass(frozen=True)
class RuleDef:
    rule_id: str
    spec_file: str


@dataclass(frozen=True)
class ConformanceCase:
    rel_path: str
    scenario: str
    rules: Tuple[str, ...]
    stage: str
    expect: str
    hint: str
    why: str


def discover_rules(root: Path) -> List[RuleDef]:
    spec_dir = root / "spec"
    if not spec_dir.is_dir():
        return []
    rules: List[RuleDef] = []
    for path in sorted(spec_dir.rglob("*.md")):
        if path.is_symlink():
            continue
        rel = path.relative_to(root).as_posix()
        if rel.startswith("spec/adrs/"):
            continue
        fence_ticks = 0
        for line in path.read_text(encoding="utf-8").splitlines():
            m_fence = FENCE_RE.match(line.lstrip())
            if m_fence:
                ticks, info = m_fence.group(1), m_fence.group(2).strip()
                if fence_ticks == 0:
                    fence_ticks = len(ticks)
                    continue
                if len(ticks) >= fence_ticks and info == "":
                    fence_ticks = 0
                    continue
            if fence_ticks > 0:
                continue
            for match in RULE_DEF_RE.finditer(line):
                rules.append(RuleDef(rule_id=match.group(1), spec_file=rel))
    return sorted(rules, key=lambda r: (r.spec_file, r.rule_id))


def discover_cases(root: Path) -> List[ConformanceCase]:
    conf_dir = root / "conformance"
    if not conf_dir.is_dir():
        return []
    cases: List[ConformanceCase] = []
    for path in sorted(conf_dir.rglob("*.castle")):
        if path.is_symlink():
            continue
        rel = path.relative_to(root).as_posix()
        if rel.startswith("spec/adrs/"):
            continue
        scenario = ""
        rule_ids: List[str] = []
        stage = ""
        expect = ""
        hint = ""
        why = ""
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.startswith("//"):
                if line.strip():
                    break
                continue
            m = HEADER_SCENARIO_RE.match(line)
            if m:
                scenario = m.group(1)
                continue
            m = HEADER_RULE_RE.match(line)
            if m:
                rule_ids.append(m.group(1))
                continue
            m = HEADER_STAGE_RE.match(line)
            if m:
                stage = m.group(1)
                continue
            m = HEADER_EXPECT_RE.match(line)
            if m:
                expect = m.group(1)
                continue
            m = HEADER_HINT_RE.match(line)
            if m:
                hint = m.group(1)
                continue
            m = HEADER_WHY_RE.match(line)
            if m:
                why = m.group(1)
                continue
        # Companion helper modules inside multi-file scenario folders carry no
        # @scenario/@rule headers and are skipped cleanly.
        if not scenario and not rule_ids:
            continue
        cases.append(
            ConformanceCase(
                rel_path=rel,
                scenario=scenario,
                rules=tuple(rule_ids),
                stage=stage,
                expect=expect,
                hint=hint,
                why=why,
            )
        )
    return cases


def _registered_error_codes(root: Path) -> Set[str]:
    diag_path = root / "spec" / "diagnostics.md"
    if not diag_path.is_file():
        return set()
    return doclint.parse_registered_error_codes(diag_path.read_text(encoding="utf-8"))


def validate_case(
    case: ConformanceCase,
    rule_ids: Set[str],
    registered_codes: Set[str],
) -> List[str]:
    issues: List[str] = []
    if not case.scenario:
        issues.append(f"{case.rel_path}: missing @scenario header")
    if not case.rules:
        issues.append(f"{case.rel_path}: missing @rule [section.topic.N] header")
    for rid in case.rules:
        if rid not in rule_ids:
            issues.append(
                f"{case.rel_path}: unknown @rule '[{rid}]' (not defined in spec/)"
            )
    if case.stage not in VALID_STAGES:
        issues.append(
            f"{case.rel_path}: invalid or missing @stage '{case.stage}' (expected parse, check, or run)"
        )
    if case.expect == "pass":
        pass
    else:
        m_fail = EXPECT_FAIL_RE.match(case.expect)
        if not m_fail:
            issues.append(
                f"{case.rel_path}: invalid or missing @expect '{case.expect}' (expected pass or fail:E0xxx)"
            )
        else:
            code = m_fail.group(1)
            if registered_codes and code not in registered_codes:
                issues.append(
                    f"{case.rel_path}: unregistered @expect error code '{code}' (add to spec/diagnostics.md)"
                )
            if not case.hint:
                issues.append(
                    f"{case.rel_path}: negative scenario ({case.expect}) requires @hint"
                )
    if not case.why:
        issues.append(f"{case.rel_path}: missing @why header")
    return issues


def build_matrix(root: Path) -> Tuple[str, List[str]]:
    rules = discover_rules(root)
    cases = discover_cases(root)
    rule_ids = {r.rule_id for r in rules}
    registered_codes = _registered_error_codes(root)
    issues: List[str] = []

    by_rule: Dict[str, List[ConformanceCase]] = {r.rule_id: [] for r in rules}
    for case in cases:
        issues.extend(validate_case(case, rule_ids, registered_codes))
        for rid in case.rules:
            if rid in by_rule:
                by_rule[rid].append(case)

    counts = {"executed": 0, "checked": 0, "parsed": 0, "spec-only": 0}
    rows: List[str] = []
    for rule in rules:
        linked = by_rule[rule.rule_id]
        status = "spec-only"
        for case in linked:
            if case.stage in STAGE_TO_STATUS:
                candidate = STAGE_TO_STATUS[case.stage]
                if STAGE_RANK[candidate] > STAGE_RANK[status]:
                    status = candidate
        counts[status] += 1
        tests_str = ", ".join(f"`{c.rel_path}`" for c in linked) if linked else "—"
        rows.append(
            f"| `{rule.rule_id}` | `{rule.spec_file}` | `{status}` | {tests_str} |"
        )

    lines = [
        "# Conformance Matrix",
        "",
        "<!-- Generated by `python3 scripts/conformance_matrix.py write`. Do not edit by hand. -->",
        "",
        "## Summary",
        "",
        "| Status | Count |",
        "|---|---|",
        f"| Total rules | {len(rules)} |",
        f"| BDD scenarios | {len(cases)} |",
        f"| `executed` | {counts['executed']} |",
        f"| `checked` | {counts['checked']} |",
        f"| `parsed` | {counts['parsed']} |",
        f"| `spec-only` | {counts['spec-only']} |",
        "",
        "## Rules",
        "",
        "| Rule ID | Spec File | Status | Tests |",
        "|---|---|---|---|",
    ]
    lines.extend(rows)
    lines.append("")
    return "\n".join(lines), sorted(issues)


def main(argv: List[str]) -> int:
    if argv not in (["write"], ["check"]):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    rendered, issues = build_matrix(ROOT)
    if issues:
        print("\n".join(issues), file=sys.stderr)
        return 1
    if argv == ["write"]:
        MATRIX_PATH.parent.mkdir(parents=True, exist_ok=True)
        MATRIX_PATH.write_text(rendered, encoding="utf-8")
        print(f"conformance_matrix: wrote {MATRIX_PATH.relative_to(ROOT).as_posix()}")
        return 0

    if not MATRIX_PATH.is_file():
        print(
            "conformance/CONFORMANCE.md is missing; run: python3 scripts/conformance_matrix.py write",
            file=sys.stderr,
        )
        return 1
    existing = MATRIX_PATH.read_text(encoding="utf-8")
    if existing != rendered:
        print(
            "conformance/CONFORMANCE.md is stale; run: python3 scripts/conformance_matrix.py write",
            file=sys.stderr,
        )
        return 1
    print("conformance_matrix: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
