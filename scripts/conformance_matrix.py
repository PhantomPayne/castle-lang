#!/usr/bin/env python3
"""Generate and verify conformance/CONFORMANCE.md from spec/ and conformance/.

Usage:
    uv run python scripts/conformance_matrix.py write    generate conformance/CONFORMANCE.md
    uv run python scripts/conformance_matrix.py check    validate scenarios, citations, and layer alignment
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

AT_HEADER_RE = re.compile(r"^//\s*@")
HEADER_DIRECTIVE_RE = re.compile(r"^//\s*@([a-zA-Z0-9_-]+)(?:\s+(.*?))?\s*$")
HEADER_RULE_RE = re.compile(
    rf"^//\s*@rule\s+\[({doclint.RULE_ID_INNER})\]\s*$"
)
HEADER_STAGE_RE = re.compile(r"^//\s*@stage\s+(\S+)\s*$")
HEADER_EXPECT_RE = re.compile(r"^//\s*@expect\s+(\S+)\s*$")
EXPECT_FAIL_RE = re.compile(rf"^fail:({doclint.DIAG_ID_INNER})$")
EXPECT_TRAP_RE = re.compile(rf"^trap:({doclint.DIAG_ID_INNER})$")
SCENARIO_FN_RE = re.compile(
    r"^\s*(?:pure\s+)?fn\s+scenario\s*\(\s*\)\s*:\s*Bool\b", re.MULTILINE
)

VALID_STAGES = {"parse", "check", "run"}
VALID_ERROR_LAYERS = doclint.VALID_ERROR_LAYERS
VALID_TRAP_LAYERS = doclint.VALID_TRAP_LAYERS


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
    header_issues: Tuple[str, ...] = ()
    has_scenario_fn: bool = True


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
        text = path.read_text(encoding="utf-8")
        for rule_id, _ in doclint.discover_rule_defs(text):
            rules.append(RuleDef(rule_id=rule_id, spec_file=rel))
    return sorted(rules, key=lambda r: (r.spec_file, r.rule_id))


def discover_cases(root: Path) -> List[ConformanceCase]:
    conf_dir = root / "conformance"
    if not conf_dir.is_dir():
        return []
    parsed: List[Tuple[Path, bool, ConformanceCase]] = []
    dirs_with_entrypoints: Set[Path] = set()
    for path in sorted(conf_dir.rglob("*.castle")):
        if path.is_symlink():
            continue
        rel = path.relative_to(root).as_posix()
        scenario = ""
        rule_ids: List[str] = []
        seen_rules: Set[str] = set()
        header_issues: List[str] = []
        saw_directive = False
        has_code = False
        in_header = True
        stage = ""
        expect = ""
        hint = ""
        why = ""
        source_text = path.read_text(encoding="utf-8")
        for line in source_text.splitlines():
            stripped = line.lstrip()
            if not stripped:
                continue
            if stripped.startswith("//"):
                if not in_header:
                    continue
                if not AT_HEADER_RE.match(stripped):
                    continue
                saw_directive = True
                if line != stripped:
                    header_issues.append(
                        f"{rel}: directive line must not be indented '{line}'"
                    )
                m_dir = HEADER_DIRECTIVE_RE.match(stripped)
                if not m_dir:
                    header_issues.append(
                        f"{rel}: unrecognized or malformed header '{stripped}'"
                    )
                    continue
                directive = m_dir.group(1)
                value = (m_dir.group(2) or "").strip()
                if directive == "scenario":
                    if not value:
                        header_issues.append(
                            f"{rel}: malformed or empty @scenario header '{stripped}'"
                        )
                    elif scenario:
                        header_issues.append(f"{rel}: duplicate @scenario header")
                    else:
                        scenario = value
                elif directive == "rule":
                    m = HEADER_RULE_RE.match(stripped)
                    if not m:
                        header_issues.append(
                            f"{rel}: unrecognized or malformed header '{stripped}'"
                        )
                    else:
                        rid = m.group(1)
                        if rid in seen_rules:
                            header_issues.append(f"{rel}: duplicate @rule '[{rid}]'")
                        else:
                            seen_rules.add(rid)
                            rule_ids.append(rid)
                elif directive == "stage":
                    m = HEADER_STAGE_RE.match(stripped)
                    if not m:
                        header_issues.append(
                            f"{rel}: unrecognized or malformed header '{stripped}'"
                        )
                    elif stage:
                        header_issues.append(f"{rel}: duplicate @stage header")
                    else:
                        stage = m.group(1)
                elif directive == "expect":
                    m = HEADER_EXPECT_RE.match(stripped)
                    if not m:
                        header_issues.append(
                            f"{rel}: unrecognized or malformed header '{stripped}'"
                        )
                    elif expect:
                        header_issues.append(f"{rel}: duplicate @expect header")
                    else:
                        expect = m.group(1)
                elif directive == "hint":
                    if not value:
                        header_issues.append(
                            f"{rel}: malformed or empty @hint header '{stripped}'"
                        )
                    elif hint:
                        header_issues.append(f"{rel}: duplicate @hint header")
                    else:
                        hint = value
                elif directive == "why":
                    if not value:
                        header_issues.append(
                            f"{rel}: malformed or empty @why header '{stripped}'"
                        )
                    elif why:
                        header_issues.append(f"{rel}: duplicate @why header")
                    else:
                        why = value
                else:
                    header_issues.append(
                        f"{rel}: unrecognized or malformed header '{stripped}'"
                    )
                continue
            in_header = False
            has_code = True
        if saw_directive:
            dirs_with_entrypoints.add(path.parent)
            if not has_code:
                header_issues.append(f"{rel}: scenario has no Castle code body")
        parsed.append(
            (
                path,
                saw_directive,
                ConformanceCase(
                    rel_path=rel,
                    scenario=scenario,
                    rules=tuple(rule_ids),
                    stage=stage,
                    expect=expect,
                    hint=hint,
                    why=why,
                    header_issues=tuple(header_issues),
                    has_scenario_fn=bool(SCENARIO_FN_RE.search(source_text)),
                ),
            )
        )

    cases: List[ConformanceCase] = []
    conf_resolved = conf_dir.resolve()
    for path, saw_directive, case in parsed:
        if not saw_directive:
            parent = path.parent
            is_companion = parent not in dirs_with_entrypoints and any(
                anc.resolve() != conf_resolved
                and conf_resolved in anc.resolve().parents
                and anc in dirs_with_entrypoints
                for anc in parent.parents
            )
            if is_companion:
                continue
        cases.append(case)
    return cases


def _registered_diagnostics(
    root: Path,
) -> Tuple[bool, Dict[str, str], Dict[str, str]]:
    diag_path = root / "spec" / "diagnostics.md"
    if not diag_path.is_file():
        return False, {}, {}
    text = diag_path.read_text(encoding="utf-8")
    return (
        True,
        doclint.parse_registry_layers(text, doclint.ERROR_REGISTRY_HEADINGS),
        doclint.parse_registry_layers(text, doclint.TRAP_REGISTRY_HEADINGS),
    )


def validate_case(
    case: ConformanceCase,
    rule_ids: Set[str],
    has_diagnostics_file: bool,
    error_layers: Dict[str, str],
    trap_layers: Dict[str, str],
) -> List[str]:
    issues: List[str] = list(case.header_issues)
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
    elif m_fail := EXPECT_FAIL_RE.match(case.expect):
        diag = m_fail.group(1)
        if diag.startswith("castle/"):
            if not has_diagnostics_file:
                issues.append(
                    f"{case.rel_path}: @expect '{case.expect}' requires "
                    "spec/diagnostics.md (missing diagnostic registry)"
                )
            elif diag not in error_layers:
                issues.append(
                    f"{case.rel_path}: unregistered @expect diagnostic '{diag}' "
                    "(add to spec/diagnostics.md)"
                )
            else:
                layer = error_layers[diag]
                if layer not in VALID_ERROR_LAYERS:
                    issues.append(
                        f"{case.rel_path}: diagnostic '{diag}' has invalid registry layer '{layer}' (expected parse or check)"
                    )
                elif case.stage in VALID_STAGES and case.stage != layer:
                    issues.append(
                        f"{case.rel_path}: @stage '{case.stage}' disagrees with diagnostic '{diag}' layer '{layer}'"
                    )
        if not case.hint:
            issues.append(
                f"{case.rel_path}: negative scenario ({case.expect}) requires @hint"
            )
    elif m_trap := EXPECT_TRAP_RE.match(case.expect):
        diag = m_trap.group(1)
        if diag.startswith("castle/"):
            if not has_diagnostics_file:
                issues.append(
                    f"{case.rel_path}: @expect '{case.expect}' requires "
                    "spec/diagnostics.md (missing diagnostic registry)"
                )
            elif diag not in trap_layers:
                issues.append(
                    f"{case.rel_path}: unregistered @expect trap '{diag}' "
                    "(add to spec/diagnostics.md ## Trap Registry)"
                )
            else:
                layer = trap_layers[diag]
                if layer not in VALID_TRAP_LAYERS:
                    issues.append(
                        f"{case.rel_path}: trap '{diag}' has invalid registry layer '{layer}' (expected run)"
                    )
        if case.stage in VALID_STAGES and case.stage != "run":
            issues.append(
                f"{case.rel_path}: trap scenario ({case.expect}) requires @stage run"
            )
    else:
        issues.append(
            f"{case.rel_path}: invalid or missing @expect '{case.expect}' "
            "(expected pass, fail:<namespace>/<slug>, or trap:<namespace>/<slug>)"
        )
    if not case.why:
        issues.append(f"{case.rel_path}: missing @why header")
    if case.stage == "run" and not case.has_scenario_fn:
        issues.append(
            f"{case.rel_path}: @stage run scenario must define 'fn scenario(): Bool'"
        )
    return issues


def build_matrix(root: Path) -> Tuple[str, List[str]]:
    rules = discover_rules(root)
    cases = discover_cases(root)
    rule_ids = {r.rule_id for r in rules}
    has_diag_file, error_layers, trap_layers = _registered_diagnostics(root)
    issues: List[str] = []

    by_rule: Dict[str, List[ConformanceCase]] = {r.rule_id: [] for r in rules}
    for case in cases:
        issues.extend(
            validate_case(case, rule_ids, has_diag_file, error_layers, trap_layers)
        )
        for rid in case.rules:
            if rid in by_rule:
                by_rule[rid].append(case)

    counts = {
        "executed": 0,
        "checked": 0,
        "parsed": 0,
        "authored": 0,
        "spec-only": 0,
    }
    rows: List[str] = []
    for rule in rules:
        linked = by_rule[rule.rule_id]
        status = "authored" if linked else "spec-only"
        counts[status] += 1
        tests_str = (
            ", ".join(f"`{c.rel_path}` (`{c.stage}`)" for c in linked)
            if linked
            else "—"
        )
        rows.append(
            f"| `{rule.rule_id}` | `{rule.spec_file}` | `{status}` | {tests_str} |"
        )

    lines = [
        "# Conformance Matrix",
        "",
        "<!-- Generated by `uv run python scripts/conformance_matrix.py write`. Do not edit by hand. -->",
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
        f"| `authored` | {counts['authored']} |",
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

    print("conformance_matrix: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
