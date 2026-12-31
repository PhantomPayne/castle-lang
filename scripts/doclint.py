#!/usr/bin/env python3
"""Documentation linter for Castle.

Checks:
  1. No amendment/patch/draft/wip path segments under spec/ (outside spec/adrs/)
  2. Normative hygiene in spec/ prose (no TBDs/TODOs/FIXMEs/open questions/amended by/superseded by)
  3. Canonical glossary enforcement (bans synonyms from spec/glossary.md in spec/ prose)
  4. Unique normative rule IDs **[section.topic.N]** and valid references across docs
  5. Concrete kebab-case error[slug] / trap[slug] citations registered in spec/diagnostics.md
  6. Explicit castle:* tags on Castle code fences in spec/, guide/, skills/
  7. Unclosed markdown fenced blocks reported loudly across all .md files
  8. Relative markdown links resolve, and handbook/ links stay inside handbook/
  9. Two-axis doc-meta headers (including README.md) and anti-slop checks on co-focused/hand-written docs
 10. Vendor- and runtime-neutrality in normative spec/ prose (outside spec/adrs/)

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

AMENDMENT_TOKEN_RE = re.compile(
    r"(?:^|[-_.])(amendments?|patch(?:es)?|drafts?|wips?)(?:$|[-_.])",
    re.IGNORECASE,
)
HYGIENE_RE = re.compile(
    r"\b(TBDs?|TODOs?|FIXMEs?|open questions?|amended by|superseded by)\b",
    re.IGNORECASE,
)
RULE_ID_INNER = r"[a-z][a-z0-9-]*\.[a-z][a-z0-9-]*\.[0-9]+"
RULE_DEF_RE = re.compile(rf"\*\*\[({RULE_ID_INNER})\]\*\*")
RULE_REF_RE = re.compile(rf"\[({RULE_ID_INNER})\]")
DIAG_SLUG_INNER = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)+"
DIAG_SLUG_FULL_RE = re.compile(rf"^{DIAG_SLUG_INNER}$")
ERROR_CITE_RAW_RE = re.compile(r"\berror\[([^\]]*)\]")
TRAP_CITE_RAW_RE = re.compile(r"\btrap\[([^\]]*)\]")
REGISTRY_ROW_RE = re.compile(r"^\|\s*`([^`]+)`\s*\|\s*([a-z-]+)\s*\|")
FENCE_OPEN_RE = re.compile(r"^(`{3,}|~{3,})(.*)$")
CASTLE_INFO_RE = re.compile(
    rf"^castle:(?:valid|parse-only|grammar|pseudo|(?P<kind>error|trap)\((?P<slug>{DIAG_SLUG_INNER})\))$"
)
INLINE_CODE_RE = re.compile(r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)")
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
MD_LINK_TARGET_RE = re.compile(r"\]\([^)]*\)")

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
    r"\b(leverage|leverages|leveraged|leveraging|utilize|utilizes|utilized|utilizing|"
    r"delve|delves|delved|delving|seamless|seamlessly|robust|crucial|comprehensive|"
    r"fundamentally)\b",
    re.IGNORECASE,
)
BINARY_REFRAME_RE = re.compile(
    r"\b(?:it is|it's|this is) not just\b",
    re.IGNORECASE,
)
VENDOR_RUNTIMES_ICASE_RE = re.compile(
    r"(?<![A-Za-z])(wasmtime|wasmer|wasmedge|fermyon|wasmcloud|rivet|cloudflare|wrangler|fastly)(?![A-Za-z])",
    re.IGNORECASE,
)
VENDOR_SPIN_RE = re.compile(
    r"(?<![A-Za-z])(Spin)(?![A-Za-z])(?!\s+(?:up|down|out|off|lock|locks|loop|loops|until|wait|waiting)\b)"
)


def _strip_inline_code(line: str) -> str:
    return INLINE_CODE_RE.sub("", line)


def _iter_lines_with_fence_state(
    text: str,
) -> Iterable[Tuple[int, str, bool, Optional[Tuple[str, str]]]]:
    """Yield (lineno, line, in_fence, fence_open_info) for each line.

    fence_open_info is (marker, stripped_info) on an opening fence line, else None.
    """
    fence_char = ""
    fence_len = 0
    for idx, line in enumerate(text.splitlines(), start=1):
        match = FENCE_OPEN_RE.match(line.lstrip())
        if match:
            marker, info = match.group(1), match.group(2).strip()
            char = marker[0]
            if fence_len == 0:
                # Ignore inline backtick runs (e.g. ```code```) that start a line.
                if char == "`" and "`" in info:
                    yield idx, line, False, None
                    continue
                fence_char = char
                fence_len = len(marker)
                yield idx, line, True, (marker, info)
                continue
            if char == fence_char and len(marker) >= fence_len and info == "":
                fence_char = ""
                fence_len = 0
                yield idx, line, True, None
                continue
        yield idx, line, fence_len > 0, None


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
    if rel == "README.md":
        return True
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


def check_diagnostics_registry(files_by_rel: Dict[str, str]) -> List[str]:
    """Validate ## Error Registry and ## Trap Registry rows strictly."""
    diagnostics_text = files_by_rel.get("spec/diagnostics.md")
    if not diagnostics_text:
        return []
    issues: List[str] = []
    seen_slugs: Dict[str, Tuple[str, int]] = {}
    valid_by_section = {
        "## Error Registry": {"parse", "check"},
        "## Trap Registry": {"run"},
    }
    in_section: Optional[str] = None
    for lineno, line, in_fence, _ in _iter_lines_with_fence_state(diagnostics_text):
        if in_fence:
            continue
        stripped = line.strip()
        if stripped.startswith("## "):
            in_section = stripped if stripped in valid_by_section else None
            continue
        if in_section is None or not stripped.startswith("|"):
            continue
        parts = [p.strip() for p in stripped.strip("|").split("|")]
        if not parts:
            continue
        raw_slug = parts[0]
        if raw_slug.lower() in {"slug", "code"} or set(raw_slug) <= {"-", ":"}:
            continue
        if len(parts) < 2:
            issues.append(
                f"spec/diagnostics.md:{lineno}: [diagnostics-registry] "
                f"malformed table row (missing layer column)"
            )
            continue
        layer = parts[1]
        if not (raw_slug.startswith("`") and raw_slug.endswith("`") and len(raw_slug) > 2):
            issues.append(
                f"spec/diagnostics.md:{lineno}: [diagnostics-registry] "
                f"malformed slug '{raw_slug}' (must be wrapped in backticks)"
            )
            slug = raw_slug.strip("`").strip()
        else:
            slug = raw_slug[1:-1]
            if not DIAG_SLUG_FULL_RE.match(slug):
                issues.append(
                    f"spec/diagnostics.md:{lineno}: [diagnostics-registry] "
                    f"malformed slug '{raw_slug}'"
                )
            elif slug in seen_slugs:
                prev_sec, prev_line = seen_slugs[slug]
                issues.append(
                    f"spec/diagnostics.md:{lineno}: [diagnostics-registry] "
                    f"duplicate diagnostic slug '{slug}' (already in {prev_sec} at line {prev_line})"
                )
            else:
                seen_slugs[slug] = (in_section, lineno)
        valid_layers = valid_by_section[in_section]
        if layer not in valid_layers:
            expected = " or ".join(sorted(valid_layers))
            issues.append(
                f"spec/diagnostics.md:{lineno}: [diagnostics-registry] "
                f"invalid layer '{layer}' for '{slug}' (expected {expected})"
            )
    return issues


def parse_registry_layers(diagnostics_text: str, section_heading: str) -> Dict[str, str]:
    """Parse | `slug` | layer | ... | rows under a given ## section heading."""
    layers: Dict[str, str] = {}
    in_section = False
    for _, line, in_fence, _ in _iter_lines_with_fence_state(diagnostics_text):
        if in_fence:
            continue
        stripped = line.strip()
        if stripped.startswith("## "):
            in_section = stripped == section_heading
            continue
        if not in_section:
            continue
        match = REGISTRY_ROW_RE.match(stripped)
        if match and DIAG_SLUG_FULL_RE.match(match.group(1)):
            layers[match.group(1)] = match.group(2)
    return layers


def parse_registry_slugs(diagnostics_text: str, section_heading: str) -> Set[str]:
    """Parse registered kebab-case slugs under a given ## section heading."""
    return set(parse_registry_layers(diagnostics_text, section_heading).keys())


def parse_registered_error_codes(diagnostics_text: str) -> Set[str]:
    """Parse registered error slugs under ## Error Registry."""
    return parse_registry_slugs(diagnostics_text, "## Error Registry")


def parse_registered_trap_codes(diagnostics_text: str) -> Set[str]:
    """Parse registered trap slugs under ## Trap Registry."""
    return parse_registry_slugs(diagnostics_text, "## Trap Registry")


def check_no_amendment_filenames(paths: Iterable[str]) -> List[str]:
    """Fail if any directory or file segment under spec/ looks like an amendment/draft/wip."""
    issues: List[str] = []
    for rel in sorted(paths):
        if not rel.startswith("spec/") or rel.startswith("spec/adrs/"):
            continue
        sub_parts = Path(rel).parts[1:]
        for part in sub_parts:
            if AMENDMENT_TOKEN_RE.search(part):
                issues.append(
                    f"{rel}:1: [filename] disallowed amendment/draft path segment '{part}' under spec/"
                )
                break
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


def check_spec_vendor_neutrality(rel: str, text: str) -> List[str]:
    """Reject host/runtime vendor names in normative spec/ prose and text diagrams."""
    if not _is_spec_md(rel):
        return []
    issues: List[str] = []
    fence_info = ""
    for lineno, line, in_fence, open_info in _iter_lines_with_fence_state(text):
        if open_info is not None:
            _, fence_info = open_info
            continue
        if in_fence:
            head = fence_info.split()[0] if fence_info else ""
            is_non_code = head == "" or head in {"text", "mermaid", "plaintext", "ascii", "console"}
            if not is_non_code:
                continue
            scan_line = line
        else:
            fence_info = ""
            scan_line = MD_LINK_TARGET_RE.sub("]()", line)
        for regex in (VENDOR_RUNTIMES_ICASE_RE, VENDOR_SPIN_RE):
            for match in regex.finditer(scan_line):
                issues.append(
                    f"{rel}:{lineno}: [vendor-neutral] host/runtime vendor name "
                    f"'{match.group(1)}' in spec/; keep vendor details in design/hosts/"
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
    """Ensure concrete error[slug] and trap[slug] citations in spec/, guide/, skills/ are registered."""
    diagnostics_text = files_by_rel.get("spec/diagnostics.md", "")
    registered_errors = parse_registered_error_codes(diagnostics_text)
    registered_traps = parse_registered_trap_codes(diagnostics_text)
    issues: List[str] = []

    for rel in sorted(files_by_rel):
        if not _is_scoped_md(rel):
            continue
        for lineno, line, in_fence, _ in _iter_lines_with_fence_state(files_by_rel[rel]):
            if in_fence:
                continue
            for match in ERROR_CITE_RAW_RE.finditer(line):
                raw = match.group(1)
                if raw.startswith("<") and raw.endswith(">"):
                    continue
                if not DIAG_SLUG_FULL_RE.match(raw):
                    issues.append(
                        f"{rel}:{lineno}: [error-code] malformed error slug '{raw}' "
                        "(expected kebab-case slug with at least one hyphen)"
                    )
                elif raw not in registered_errors:
                    issues.append(
                        f"{rel}:{lineno}: [error-code] unregistered error slug '{raw}' "
                        "(add to spec/diagnostics.md ## Error Registry)"
                    )
            for match in TRAP_CITE_RAW_RE.finditer(line):
                raw = match.group(1)
                if raw.startswith("<") and raw.endswith(">"):
                    continue
                if not DIAG_SLUG_FULL_RE.match(raw):
                    issues.append(
                        f"{rel}:{lineno}: [error-code] malformed trap slug '{raw}' "
                        "(expected kebab-case slug with at least one hyphen)"
                    )
                elif raw not in registered_traps:
                    issues.append(
                        f"{rel}:{lineno}: [error-code] unregistered trap slug '{raw}' "
                        "(add to spec/diagnostics.md ## Trap Registry)"
                    )
    return issues


def check_unclosed_fences(rel: str, text: str) -> List[str]:
    """Fail when a fenced code block is left open at EOF."""
    open_line: Optional[int] = None
    open_char = ""
    open_len = 0
    lines = text.splitlines()
    for lineno, _, in_fence, open_info in _iter_lines_with_fence_state(text):
        if open_info is not None:
            marker, _ = open_info
            open_line = lineno
            open_char = marker[0]
            open_len = len(marker)
        elif in_fence and open_line is not None:
            match = FENCE_OPEN_RE.match(lines[lineno - 1].lstrip())
            if match:
                marker, info = match.group(1), match.group(2).strip()
                if marker[0] == open_char and len(marker) >= open_len and info == "":
                    open_line = None
    if open_line is not None:
        return [f"{rel}:{open_line}: [fence] unclosed fenced block"]
    return []


def check_castle_fences(
    rel: str,
    text: str,
    registered_errors: Set[str],
    registered_traps: Optional[Set[str]] = None,
) -> List[str]:
    """Require explicit castle:* fence tags in spec/, guide/, and skills/."""
    if not _is_scoped_md(rel):
        return []
    traps = registered_traps if registered_traps is not None else set()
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
                "castle:error(<slug>), or castle:trap(<slug>)"
            )
            continue
        kind = match.group("kind")
        slug = match.group("slug")
        if kind == "error" and slug not in registered_errors:
            issues.append(
                f"{rel}:{lineno}: [error-code] unregistered error slug '{slug}' in fence '{info}'"
            )
        elif kind == "trap" and slug not in traps:
            issues.append(
                f"{rel}:{lineno}: [error-code] unregistered trap slug '{slug}' in fence '{info}'"
            )
    return issues


def check_markdown_links(rel: str, text: str, root: Path) -> List[str]:
    """Ensure relative markdown links resolve to existing files or directories.

    Links inside handbook/ must also stay strictly inside handbook/.
    """
    issues: List[str] = []
    base_dir = (root / rel).parent
    handbook_dir = (root / "handbook").resolve()
    for lineno, line, in_fence, _ in _iter_lines_with_fence_state(text):
        if in_fence:
            continue
        prose = _strip_inline_code(line)
        for match in MD_LINK_RE.finditer(prose):
            stripped = match.group(1).strip()
            if not stripped:
                continue
            raw_target = stripped.split()[0].strip("<>")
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
            if rel.startswith("handbook/"):
                try:
                    resolved.relative_to(handbook_dir)
                except ValueError:
                    issues.append(
                        f"{rel}:{lineno}: [handbook-link] handbook/ link '{raw_target}' "
                        "must stay inside handbook/; use inline backticks for other paths"
                    )
                    continue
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
    diagnostics_text = files_by_rel.get("spec/diagnostics.md", "")
    registered_errors = parse_registered_error_codes(diagnostics_text)
    registered_traps = parse_registered_trap_codes(diagnostics_text)

    issues: List[str] = []
    issues.extend(check_no_amendment_filenames(paths))
    for rel, text in files_by_rel.items():
        meta = parse_doc_meta(text)
        issues.extend(check_doc_meta(rel, text))
        issues.extend(check_anti_slop(rel, text, meta))
        issues.extend(check_spec_hygiene(rel, text))
        issues.extend(check_spec_vendor_neutrality(rel, text))
        issues.extend(check_glossary_synonyms(rel, text, banned))
        issues.extend(check_unclosed_fences(rel, text))
        issues.extend(
            check_castle_fences(rel, text, registered_errors, registered_traps)
        )
        issues.extend(check_markdown_links(rel, text, root))
    issues.extend(check_rule_ids(files_by_rel))
    issues.extend(check_diagnostics_registry(files_by_rel))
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
