#!/usr/bin/env python3
"""Documentation linter for Castle.

Checks:
  1. No amendment/patch/draft/wip filenames under spec/
  2. Normative hygiene in spec/ prose (no TBD/TODO/FIXME/open question/amended by/superseded by)
  3. Canonical glossary enforcement (bans synonyms from spec/glossary.md in spec/ prose)
  4. Unique normative rule IDs **[section.topic.N]** and valid references across docs
  5. Concrete E0xxx error codes registered in spec/diagnostics.md
  6. Explicit castle:* tags on Castle code fences in spec/, guide/, skills/
  7. Relative markdown links resolve to existing files

Usage:
    python3 scripts/doclint.py check
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple

ROOT = Path(__file__).resolve().parent.parent

AMENDMENT_NAME_RE = re.compile(r"(amendment|patch|draft|wip)", re.IGNORECASE)
HYGIENE_RE = re.compile(
    r"\b(TBD|TODO|FIXME|open question|amended by|superseded by)\b",
    re.IGNORECASE,
)
RULE_ID_INNER = r"[a-z][a-z0-9-]*\.[a-z][a-z0-9-]*\.[0-9]+"
RULE_DEF_RE = re.compile(rf"\*\*\[({RULE_ID_INNER})\]\*\*")
RULE_REF_RE = re.compile(rf"\[({RULE_ID_INNER})\]")
ERROR_RANGE_RE = re.compile(r"`?E0\d{3}`?\s*[–-]\s*`?E0\d{3}`?")
ERROR_CODE_RE = re.compile(r"\b(E0\d{3})\b")
REGISTRY_CODE_RE = re.compile(r"^\|\s*`(E0\d{3})`\s*\|")
FENCE_OPEN_RE = re.compile(r"^(`{3,})(.*)$")
CASTLE_INFO_RE = re.compile(
    r"^castle:(?:valid|parse-only|grammar|pseudo|error(?:\((E0\d{3})\))?)$"
)
INLINE_CODE_RE = re.compile(r"`[^`]*`")
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")

SCOPED_USER_PREFIXES = ("spec/", "guide/", "skills/")
DOC_META_PREFIXES = ("spec/", "design/", "guide/", "handbook/", "skills/")

DOC_META_RE = re.compile(
    r"^<!--\s*doc:\s*kind=([a-z-]+)\s+craft=([a-z-]+)\s+certainty=([a-z-]+)\s*-->$"
)
FRONTMATTER_RE = re.compile(r"\A---\r?\n[\s\S]*?\r?\n---\r?\n?")
VALID_KINDS = {"pitch", "tutorial", "how-to", "reference", "explanation", "process"}
VALID_CRAFTS = {"ai-draft", "co-rough", "co-focused", "hand-written"}
VALID_CERTAINTIES = {"exploring", "likely", "settled", "implemented"}

META_OPENER_RE = re.compile(
    r"^\s*This (?:document|directory|file|page|section) "
    r"(?:defines|holds|explains|covers|specifies|outlines)\b",
    re.IGNORECASE,
)
FILLER_WORDS_RE = re.compile(
    r"\b(leverage|leverages|leveraging|utilize|utilizes|utilizing|"
    r"delve|delves|delving|seamless|seamlessly|comprehensive|fundamentally)\b",
    re.IGNORECASE,
)
BINARY_REFRAME_RE = re.compile(
    r"\b(?:it is|it's|this is) not just\b",
    re.IGNORECASE,
)


def _strip_inline_code(line: str) -> str:
    return INLINE_CODE_RE.sub("", line)


def _iter_lines_with_fence_state(
    text: str,
) -> Iterable[Tuple[int, str, bool, Optional[Tuple[str, str]]]]:
    """Yield (lineno, line, in_fence, fence_open_info) for each line.

    fence_open_info is (backticks, stripped_info) on an opening fence line, else None.
    """
    fence_ticks = 0
    for idx, line in enumerate(text.splitlines(), start=1):
        match = FENCE_OPEN_RE.match(line.lstrip())
        if match:
            ticks, info = match.group(1), match.group(2).strip()
            if fence_ticks == 0:
                fence_ticks = len(ticks)
                yield idx, line, True, (ticks, info)
                continue
            if len(ticks) >= fence_ticks and info == "":
                fence_ticks = 0
                yield idx, line, True, None
                continue
        yield idx, line, fence_ticks > 0, None


def _is_adr_md(rel: str) -> bool:
    return rel.endswith(".md") and rel.startswith(
        ("spec/adrs/", "design/adrs/", "handbook/adrs/")
    )


def _is_spec_md(rel: str) -> bool:
    return (
        rel.startswith("spec/")
        and not rel.startswith("spec/adrs/")
        and rel.endswith(".md")
    )


def _is_scoped_md(rel: str) -> bool:
    return (
        rel.endswith(".md")
        and rel.startswith(SCOPED_USER_PREFIXES)
        and not rel.startswith("spec/adrs/")
    )


def _is_doc_meta_required(rel: str) -> bool:
    return (
        rel.endswith(".md")
        and rel.startswith(DOC_META_PREFIXES)
        and not _is_adr_md(rel)
    )


def parse_doc_meta(text: str) -> Optional[Dict[str, str]]:
    """Parse <!-- doc: kind=... craft=... certainty=... --> from the first non-empty line
    after any leading YAML frontmatter."""
    body = FRONTMATTER_RE.sub("", text, count=1)
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        match = DOC_META_RE.match(stripped)
        if not match:
            return None
        return {
            "kind": match.group(1),
            "craft": match.group(2),
            "certainty": match.group(3),
        }
    return None


def check_doc_meta(rel: str, text: str) -> List[str]:
    """Require valid kind/craft/certainty headers on authored docs."""
    meta = parse_doc_meta(text)
    if meta is None:
        if _is_doc_meta_required(rel):
            return [
                f"{rel}:1: [doc-meta] missing '<!-- doc: kind=... craft=... certainty=... -->' header"
            ]
        return []
    issues: List[str] = []
    if meta["kind"] not in VALID_KINDS:
        issues.append(
            f"{rel}:1: [doc-meta] invalid kind '{meta['kind']}' (valid: {', '.join(sorted(VALID_KINDS))})"
        )
    if meta["craft"] not in VALID_CRAFTS:
        issues.append(
            f"{rel}:1: [doc-meta] invalid craft '{meta['craft']}' (valid: {', '.join(sorted(VALID_CRAFTS))})"
        )
    if meta["certainty"] not in VALID_CERTAINTIES:
        issues.append(
            f"{rel}:1: [doc-meta] invalid certainty '{meta['certainty']}' (valid: {', '.join(sorted(VALID_CERTAINTIES))})"
        )
    return issues


def check_anti_slop(
    rel: str, text: str, meta: Optional[Dict[str, str]]
) -> List[str]:
    """Enforce concrete anti-slop prose rules strictly on co-focused / hand-written docs."""
    if not meta or meta.get("craft") not in {"co-focused", "hand-written"}:
        return []
    if rel == "handbook/writing.md":
        return []
    issues: List[str] = []
    for lineno, line, in_fence, _ in _iter_lines_with_fence_state(text):
        if in_fence:
            continue
        prose = _strip_inline_code(line)
        if META_OPENER_RE.search(prose):
            issues.append(
                f"{rel}:{lineno}: [anti-slop] cut meta-opener prose; start directly with the subject"
            )
        for match in FILLER_WORDS_RE.finditer(prose):
            issues.append(
                f"{rel}:{lineno}: [anti-slop] avoid filler word '{match.group(1)}'"
            )
        if BINARY_REFRAME_RE.search(prose):
            issues.append(
                f"{rel}:{lineno}: [anti-slop] cut binary-reframe cliche ('not just ...'); state what it does directly"
            )
    return issues


def parse_banned_synonyms(glossary_text: str) -> List[Tuple[str, str]]:
    """Parse | Banned Term | Use Instead | rows under ## Banned Synonyms."""
    banned: List[Tuple[str, str]] = []
    in_section = False
    for _, line, in_fence, _ in _iter_lines_with_fence_state(glossary_text):
        if in_fence:
            continue
        stripped = line.strip()
        if stripped.startswith("## "):
            in_section = stripped == "## Banned Synonyms"
            continue
        if not in_section or not stripped.startswith("|"):
            continue
        parts = [p.strip() for p in stripped.strip("|").split("|")]
        if len(parts) < 2:
            continue
        term, replacement = parts[0], parts[1]
        if not term or term.lower() == "banned term" or set(term) <= {"-", ":"}:
            continue
        banned.append((term.strip("`"), replacement))
    return banned


def parse_registered_error_codes(diagnostics_text: str) -> Set[str]:
    """Parse registered E0xxx codes under ## Error Registry."""
    codes: Set[str] = set()
    in_section = False
    for _, line, in_fence, _ in _iter_lines_with_fence_state(diagnostics_text):
        if in_fence:
            continue
        stripped = line.strip()
        if stripped.startswith("## "):
            in_section = stripped == "## Error Registry"
            continue
        if not in_section:
            continue
        match = REGISTRY_CODE_RE.match(stripped)
        if match:
            codes.add(match.group(1))
    return codes


def check_no_amendment_filenames(paths: Iterable[str]) -> List[str]:
    """Fail if any filename under spec/ looks like an amendment/patch/draft/wip."""
    issues: List[str] = []
    for rel in sorted(paths):
        if not rel.startswith("spec/") or rel.startswith("spec/adrs/"):
            continue
        name = Path(rel).name
        if AMENDMENT_NAME_RE.search(name):
            issues.append(
                f"{rel}:1: [filename] disallowed amendment/draft filename under spec/"
            )
    return issues


def check_spec_hygiene(rel: str, text: str) -> List[str]:
    """Reject hedging and patch-tape markers in spec/ prose."""
    if not _is_spec_md(rel):
        return []
    issues: List[str] = []
    for lineno, line, in_fence, _ in _iter_lines_with_fence_state(text):
        if in_fence:
            continue
        prose = _strip_inline_code(line)
        for match in HYGIENE_RE.finditer(prose):
            issues.append(
                f"{rel}:{lineno}: [hygiene] disallowed marker '{match.group(1)}' in spec/"
            )
    return issues


def check_glossary_synonyms(
    rel: str, text: str, banned: List[Tuple[str, str]]
) -> List[str]:
    """Reject banned glossary synonyms in spec/ prose outside glossary.md."""
    if not _is_spec_md(rel) or rel == "spec/glossary.md" or not banned:
        return []
    issues: List[str] = []
    patterns = [
        (term, replacement, re.compile(rf"\b{re.escape(term)}\b", re.IGNORECASE))
        for term, replacement in banned
    ]
    for lineno, line, in_fence, _ in _iter_lines_with_fence_state(text):
        if in_fence:
            continue
        prose = _strip_inline_code(line)
        for term, replacement, regex in patterns:
            if regex.search(prose):
                issues.append(
                    f"{rel}:{lineno}: [glossary] banned synonym '{term}'; use {replacement}"
                )
    return issues


def check_rule_ids(files_by_rel: Dict[str, str]) -> List[str]:
    """Ensure unique rule ID definitions in spec/ and valid references across docs."""
    issues: List[str] = []
    defined: Dict[str, Tuple[str, int]] = {}

    for rel in sorted(files_by_rel):
        if not _is_spec_md(rel):
            continue
        for lineno, line, in_fence, _ in _iter_lines_with_fence_state(files_by_rel[rel]):
            if in_fence:
                continue
            prose = _strip_inline_code(line)
            for match in RULE_DEF_RE.finditer(prose):
                rule_id = match.group(1)
                if rule_id in defined:
                    prev_rel, prev_line = defined[rule_id]
                    issues.append(
                        f"{rel}:{lineno}: [rule-id] duplicate definition '[{rule_id}]' "
                        f"(already defined at {prev_rel}:{prev_line})"
                    )
                else:
                    defined[rule_id] = (rel, lineno)

    for rel in sorted(files_by_rel):
        for lineno, line, in_fence, _ in _iter_lines_with_fence_state(files_by_rel[rel]):
            if in_fence:
                continue
            prose = _strip_inline_code(line)
            def_spans = [m.span() for m in RULE_DEF_RE.finditer(prose)]
            for match in RULE_REF_RE.finditer(prose):
                start, end = match.span()
                if any(ds <= start and end <= de for ds, de in def_spans):
                    continue
                rule_id = match.group(1)
                if rule_id not in defined:
                    issues.append(
                        f"{rel}:{lineno}: [rule-id] unknown rule reference '[{rule_id}]'"
                    )
    return issues


def check_error_codes(files_by_rel: Dict[str, str]) -> List[str]:
    """Ensure concrete E0xxx codes cited in spec/, guide/, skills/ are registered."""
    diagnostics_text = files_by_rel.get("spec/diagnostics.md", "")
    registered = parse_registered_error_codes(diagnostics_text)
    issues: List[str] = []

    for rel in sorted(files_by_rel):
        if not _is_scoped_md(rel):
            continue
        for lineno, line, in_fence, _ in _iter_lines_with_fence_state(files_by_rel[rel]):
            if in_fence:
                continue
            cleaned = ERROR_RANGE_RE.sub("", line)
            for match in ERROR_CODE_RE.finditer(cleaned):
                code = match.group(1)
                if code not in registered:
                    issues.append(
                        f"{rel}:{lineno}: [error-code] unregistered code '{code}' "
                        f"(add to spec/diagnostics.md)"
                    )
    return issues


def check_castle_fences(
    rel: str, text: str, registered_codes: Set[str]
) -> List[str]:
    """Require explicit castle:* fence tags in spec/, guide/, and skills/."""
    if not _is_scoped_md(rel):
        return []
    issues: List[str] = []
    for lineno, _, _, open_info in _iter_lines_with_fence_state(text):
        if open_info is None:
            continue
        _, info = open_info
        if not (info == "castle" or info.startswith("castle:") or info.startswith("castle ")):
            continue
        match = CASTLE_INFO_RE.match(info)
        if not match:
            issues.append(
                f"{rel}:{lineno}: [fence] untagged or invalid Castle fence '{info}'; "
                "use castle:valid, castle:parse-only, castle:grammar, castle:pseudo, "
                "or castle:error(E0xxx)"
            )
            continue
        code = match.group(1)
        if code and code not in registered_codes:
            issues.append(
                f"{rel}:{lineno}: [error-code] unregistered code '{code}' in fence '{info}'"
            )
    return issues


def check_markdown_links(rel: str, text: str, root: Path) -> List[str]:
    """Ensure relative markdown links resolve to existing files or directories."""
    issues: List[str] = []
    base_dir = (root / rel).parent
    for lineno, line, in_fence, _ in _iter_lines_with_fence_state(text):
        if in_fence:
            continue
        prose = _strip_inline_code(line)
        for match in MD_LINK_RE.finditer(prose):
            raw_target = match.group(1).strip().split()[0].strip("<>")
            if (
                not raw_target
                or raw_target.startswith("#")
                or raw_target.startswith(("http://", "https://", "mailto:"))
            ):
                continue
            target_path = raw_target.split("#", 1)[0]
            if not target_path:
                continue
            resolved = (base_dir / target_path).resolve()
            if not resolved.exists():
                issues.append(
                    f"{rel}:{lineno}: [link] broken link '{raw_target}'"
                )
    return issues


def list_repo_paths(root: Path) -> List[str]:
    """List tracked and unignored files relative to root, skipping symlinks."""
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
    paths: List[str] = []
    for rel in sorted(set(raw)):
        full = root / rel
        if full.is_symlink() or not full.is_file():
            continue
        paths.append(rel)
    return paths


def run_checks(root: Path) -> List[str]:
    """Run all doclint checks on a repository root and return sorted issues."""
    paths = list_repo_paths(root)
    files_by_rel: Dict[str, str] = {}
    for rel in paths:
        if rel.endswith(".md"):
            files_by_rel[rel] = (root / rel).read_text(encoding="utf-8")

    banned = parse_banned_synonyms(files_by_rel.get("spec/glossary.md", ""))
    registered_codes = parse_registered_error_codes(
        files_by_rel.get("spec/diagnostics.md", "")
    )

    issues: List[str] = []
    issues.extend(check_no_amendment_filenames(paths))
    for rel, text in files_by_rel.items():
        meta = parse_doc_meta(text)
        issues.extend(check_doc_meta(rel, text))
        issues.extend(check_anti_slop(rel, text, meta))
        issues.extend(check_spec_hygiene(rel, text))
        issues.extend(check_glossary_synonyms(rel, text, banned))
        issues.extend(check_castle_fences(rel, text, registered_codes))
        issues.extend(check_markdown_links(rel, text, root))
    issues.extend(check_rule_ids(files_by_rel))
    issues.extend(check_error_codes(files_by_rel))
    return sorted(issues)


def main(argv: List[str]) -> int:
    if argv != ["check"]:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    issues = run_checks(ROOT)
    if issues:
        print("\n".join(issues))
        print(f"\ndoclint: {len(issues)} issue(s) found", file=sys.stderr)
        return 1
    print("doclint: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
