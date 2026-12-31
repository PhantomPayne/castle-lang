#!/usr/bin/env python3
"""Documentation linter for Castle.

Checks:
  1. No amendment/patch/draft/wip path segments under spec/ or design/ (outside */adrs/)
  2. Normative hygiene in spec/ and design/ prose and HTML (no TBDs/TODOs/FIXMEs/open questions/amended by/superseded by)
  3. Canonical glossary enforcement (bans synonyms from spec/glossary.md in spec/ prose)
  4. Unique normative rule IDs **[section.topic.N]** and valid references (including links) across docs
  5. Namespaced diagnostic IDs (<namespace>/<slug>), legacy E0xxx ban, and spec/diagnostics.md registry
  6. Explicit castle:* tags on Castle code fences in spec/, guide/, skills/
  7. Unclosed markdown fenced blocks and unclosed HTML comments reported loudly across all .md files
  8. Exact-case relative/root-absolute links & images, #fragment anchors, handbook/ containment, and spec/ -> design/ ban
  9. One-way traceability: design/ -> spec/ and accepted-compacted design/adrs/ -> design/
 10. Two-axis doc-meta headers (including README.md) and anti-slop checks on all authored docs (including ai-draft and ADRs)
 11. Vendor- and runtime-neutrality in normative spec/ prose, HTML, link/image URLs, and non-code/indented blocks (outside spec/adrs/)
 12. No prototype codenames (`castle1`/`castle2`) in Markdown prose
 13. Use `uv run python scripts/...` rather than bare `python`/`python3` in Markdown and scripts/*.py
 14. Alignment between spec/diagnostics.md registry rows and their cited spec rules
 15. Valid ADR status headers across all */adrs/ directories (historical ADRs are exempt from rule-ID checks)

Anti-overfitting rule: only add checks here when the violation is an objective
fact, the fix is obvious, and no fragile regex exceptions are needed. Leave
phrasing, nuance, and design taste to handbook/writing.md and PR review.

Usage:
    uv run python scripts/doclint.py check
"""

from __future__ import annotations

import posixpath
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple
from urllib.parse import unquote

from markdown_it import MarkdownIt
from markdown_it.token import Token

ROOT = Path(__file__).resolve().parent.parent
MD = MarkdownIt("commonmark").enable("table")

AMENDMENT_TOKEN_RE = re.compile(
    r"(?:^|[-_.])(amendments?|patch(?:es)?|drafts?|wips?)(?:$|[-_.])",
    re.IGNORECASE,
)
HYGIENE_RE = re.compile(
    r"\b(TBDs?|TODOs?|FIXMEs?|open questions?|amended by|superseded by)\b",
    re.IGNORECASE,
)
RULE_ID_INNER = r"[a-z][a-z0-9-]*\.[a-z][a-z0-9-]*\.[0-9]+"
RULE_DEF_INNER_RE = re.compile(rf"^\[({RULE_ID_INNER})\]$")
RULE_REF_RE = re.compile(rf"\[({RULE_ID_INNER})\]")
RULE_BARE_RE = re.compile(rf"^({RULE_ID_INNER})$")

DIAG_SEGMENT = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"
DIAG_ID_INNER = rf"{DIAG_SEGMENT}/{DIAG_SEGMENT}"
DIAG_ID_RE = re.compile(rf"^{DIAG_ID_INNER}$")
DIAG_BRACKET_RE = re.compile(r"\b(error|warn|warning|trap)\[([^\]]*)\]")
DIAG_PREFIX_RE = re.compile(r"\b(error|warn|warning|trap)$")
LEGACY_ERROR_CODE_RE = re.compile(r"\b(E0\d{3})\b")
CASTLE_INFO_RE = re.compile(
    rf"^castle:(?:valid|parse-only|grammar|pseudo|(?P<kind>error|trap)(?:\((?P<diag>{DIAG_ID_INNER})\))?)$"
)
VALID_ERROR_LAYERS = {"parse", "check"}
VALID_TRAP_LAYERS = {"run"}
ERROR_REGISTRY_HEADINGS = {"Error Registry", "Diagnostic Registry"}
TRAP_REGISTRY_HEADINGS = {"Trap Registry"}

ADR_STATUS_RE = re.compile(r"^\s*[-*]\s*\*\*Status:\*\*\s*`([a-z-]+)`\s*$", re.MULTILINE)
VALID_ADR_STATUSES = {
    "draft",
    "review",
    "accepted-compacted",
    "rejected",
    "superseded",
}
PLAIN_LINE_ANCHOR_RE = re.compile(r"^L\d+(?:-L\d+)?$")

NON_CODE_FENCES = {"", "text", "txt", "plaintext", "console", "log", "output"}
NON_CODE_VENDOR_FENCES = {
    "",
    "text",
    "txt",
    "mermaid",
    "plaintext",
    "ascii",
    "console",
    "log",
    "output",
}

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
GHOST_CODENAME_RE = re.compile(r"\bcastle[12]\b", re.IGNORECASE)
BARE_PYTHON_SCRIPTS_RE = re.compile(r"\bpython3?\s+scripts/")
UV_RUN_PYTHON_PREFIX_RE = re.compile(
    r"uv\s+run(?:\s+--?[a-zA-Z0-9_-]+(?:=\S+)?)*\s+$"
)
VENDOR_RUNTIMES_ICASE_RE = re.compile(
    r"(?<![A-Za-z])(wasmtime|wasmer|wasmedge|fermyon|wasmcloud|rivet|cloudflare|wrangler|fastly)(?![A-Za-z])",
    re.IGNORECASE,
)
VENDOR_SPIN_RE = re.compile(
    r"(?<![A-Za-z])(Spin)(?![A-Za-z])"
    r"(?!(?:\s+|-)(?:up|down|out|off|lock|locks|loop|loops|until|wait|waiting)\b)"
)


def parse_markdown(text: str) -> Tuple[List[Token], Dict[str, Any]]:
    """Parse Markdown into CommonMark+table tokens and environment metadata."""
    env: Dict[str, Any] = {}
    tokens = MD.parse(text, env)
    return tokens, env


def _inline_text(tok: Token, include_code: bool) -> str:
    """Flatten an inline token's children into plain text (including image alt text)."""
    parts: List[str] = []
    for child in tok.children or ():
        ctype = child.type
        if ctype in ("text", "image"):
            parts.append(child.content)
        elif ctype == "code_inline" and include_code:
            parts.append(child.content)
        elif ctype in ("softbreak", "hardbreak"):
            parts.append(" ")
    return "".join(parts)


def _iter_inline_prose(tokens: List[Token]) -> Iterable[Tuple[int, str, str]]:
    """Yield (lineno, prose_no_code, prose_with_code) for each inline block token."""
    for tok in tokens:
        if tok.type != "inline":
            continue
        lineno = (tok.map[0] + 1) if tok.map else 1
        yield (
            lineno,
            _inline_text(tok, include_code=False),
            _inline_text(tok, include_code=True),
        )


def _iter_links(tokens: List[Token]) -> Iterable[Tuple[int, str]]:
    """Yield (lineno, url) for every link_open href and image src token."""
    for tok in tokens:
        if tok.type != "inline":
            continue
        cur_line = (tok.map[0] + 1) if tok.map else 1
        for child in tok.children or ():
            if child.type == "link_open":
                yield cur_line, child.attrGet("href") or ""
            elif child.type == "image":
                yield cur_line, child.attrGet("src") or ""
            elif child.type in ("softbreak", "hardbreak"):
                cur_line += 1


def _slugify_heading(raw: str) -> str:
    """Convert heading text into a GitHub-style anchor slug."""
    slug = re.sub(r"[^\w\s-]", "", raw.strip().lower())
    return re.sub(r"\s", "-", slug)


def extract_heading_slugs(
    text: str, tokens: Optional[List[Token]] = None
) -> Set[str]:
    """Extract GitHub-style heading anchor slugs from a Markdown document."""
    if tokens is None:
        tokens, _ = parse_markdown(text)
    slugs: Set[str] = set()
    seen: Dict[str, int] = {}
    for idx, tok in enumerate(tokens):
        if tok.type != "heading_open" or idx + 1 >= len(tokens):
            continue
        inline_tok = tokens[idx + 1]
        if inline_tok.type != "inline":
            continue
        base = _slugify_heading(_inline_text(inline_tok, include_code=True))
        if not base:
            continue
        count = seen.get(base, 0)
        slug = base if count == 0 else f"{base}-{count}"
        while slug in slugs:
            count += 1
            slug = f"{base}-{count}"
        seen[base] = count + 1
        slugs.add(slug)
    return slugs


def _iter_rule_defs_from_tokens(tokens: List[Token]) -> Iterable[Tuple[str, int]]:
    """Yield (rule_id, lineno) for bold **[section.topic.N]** definitions outside fences."""
    for tok in tokens:
        if tok.type != "inline":
            continue
        children = tok.children or []
        cur_line = (tok.map[0] + 1) if tok.map else 1
        i = 0
        while i < len(children):
            child = children[i]
            if (
                child.type == "strong_open"
                and i + 2 < len(children)
                and children[i + 1].type == "text"
                and children[i + 2].type == "strong_close"
            ):
                match = RULE_DEF_INNER_RE.match(children[i + 1].content)
                if match:
                    yield match.group(1), cur_line
                    i += 3
                    continue
            if child.type in ("softbreak", "hardbreak"):
                cur_line += 1
            i += 1


def discover_rule_defs(text: str) -> List[Tuple[str, int]]:
    """Discover **[section.topic.N]** rule definitions in Markdown prose."""
    tokens, _ = parse_markdown(text)
    return list(_iter_rule_defs_from_tokens(tokens))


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


def _is_design_md(rel: str) -> bool:
    return (
        rel.startswith("design/")
        and not rel.startswith("design/adrs/")
        and rel.endswith(".md")
    )


def _is_readme_md(rel: str) -> bool:
    return PurePosixPath(rel).name == "README.md"


def _is_compacted_md(rel: str) -> bool:
    return _is_spec_md(rel) or _is_design_md(rel)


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


def _fence_head(info: str) -> str:
    stripped = info.strip()
    return stripped.split()[0].lower() if stripped else ""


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
    rel: str,
    text: str,
    meta: Optional[Dict[str, str]],
    tokens: Optional[List[Token]] = None,
) -> List[str]:
    """Enforce concrete anti-slop prose rules on all authored docs (including ai-draft and ADRs)."""
    del meta
    if rel == "handbook/writing.md":
        return []
    if tokens is None:
        tokens, _ = parse_markdown(text)
    issues: List[str] = []
    for lineno, prose, _ in _iter_inline_prose(tokens):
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


def check_ghost_history(
    rel: str,
    text: str,
    tokens: Optional[List[Token]] = None,
) -> List[str]:
    """Flag prototype/worktree codenames (`castle1`/`castle2`) in Markdown prose."""
    if rel in {"handbook/writing.md", ".greptile/rules.md"}:
        return []
    if tokens is None:
        tokens, _ = parse_markdown(text)
    issues: List[str] = []
    for lineno, _, prose_with_code in _iter_inline_prose(tokens):
        for match in GHOST_CODENAME_RE.finditer(prose_with_code):
            issues.append(
                f"{rel}:{lineno}: [ghost-history] use 'Castle' instead of prototype codename '{match.group(0)}'"
            )
    return issues


def _has_bare_python_scripts(line: str) -> bool:
    for match in BARE_PYTHON_SCRIPTS_RE.finditer(line):
        if UV_RUN_PYTHON_PREFIX_RE.search(line[: match.start()]):
            continue
        return True
    return False


def check_python_uv_commands(
    rel: str,
    text: str,
    tokens: Optional[List[Token]] = None,
) -> List[str]:
    """Flag bare python/python3 invocations targeting scripts/; require 'uv run python'."""
    if rel.endswith(".md"):
        if tokens is None:
            tokens, _ = parse_markdown(text)
        issues: List[str] = []
        for lineno, _, prose_with_code in _iter_inline_prose(tokens):
            if _has_bare_python_scripts(prose_with_code):
                issues.append(
                    f"{rel}:{lineno}: [python-uv] use 'uv run python scripts/...' instead of bare python/python3"
                )
        for tok in tokens:
            if tok.type != "fence":
                continue
            start_line = (tok.map[0] + 1) if tok.map else 1
            for offset, line in enumerate(tok.content.splitlines(), start=1):
                if _has_bare_python_scripts(line):
                    issues.append(
                        f"{rel}:{start_line + offset}: [python-uv] use 'uv run python scripts/...' instead of bare python/python3"
                    )
        return issues
    if (
        rel.startswith("scripts/")
        and rel.endswith(".py")
        and not rel.startswith("scripts/test_")
    ):
        issues = []
        for lineno, line in enumerate(text.splitlines(), start=1):
            if lineno == 1 and line.startswith("#!"):
                continue
            if _has_bare_python_scripts(line):
                issues.append(
                    f"{rel}:{lineno}: [python-uv] use 'uv run python scripts/...' instead of bare python/python3"
                )
        return issues
    return []


def _extract_rule_spans(
    files_by_rel: Dict[str, str],
) -> Dict[str, str]:
    """Map each spec rule ID to its text span until the next rule ID or heading."""
    rule_spans: Dict[str, str] = {}
    rule_marker_re = re.compile(rf"\*\*\[({RULE_ID_INNER})\]\*\*")
    heading_re = re.compile(r"^#{1,6}\s")
    for rel in sorted(files_by_rel):
        if not _is_spec_md(rel):
            continue
        lines = files_by_rel[rel].splitlines()
        cur_id: Optional[str] = None
        cur_lines: List[str] = []
        in_fence = False
        fence_char = ""
        fence_len = 0

        def _flush() -> None:
            nonlocal cur_id, cur_lines
            if cur_id is not None and cur_id not in rule_spans:
                rule_spans[cur_id] = "\n".join(cur_lines)
            cur_id = None
            cur_lines = []

        for line in lines:
            stripped = line.lstrip()
            m_fence = re.match(r"^(`{3,}|~{3,})", stripped)
            if m_fence:
                marker = m_fence.group(1)
                if not in_fence:
                    in_fence = True
                    fence_char = marker[0]
                    fence_len = len(marker)
                elif marker[0] == fence_char and len(marker) >= fence_len:
                    in_fence = False
                if cur_id is not None:
                    cur_lines.append(line)
                continue
            if in_fence:
                if cur_id is not None:
                    cur_lines.append(line)
                continue
            if heading_re.match(stripped):
                _flush()
                continue
            m_rule = rule_marker_re.search(line)
            if m_rule:
                _flush()
                cur_id = m_rule.group(1)
                cur_lines = [line]
            elif cur_id is not None:
                cur_lines.append(line)
        _flush()
    return rule_spans


def check_diagnostic_rule_alignment(
    files_by_rel: Dict[str, str],
    tokens_by_rel: Optional[Dict[str, List[Token]]] = None,
) -> List[str]:
    """Ensure every spec/diagnostics.md row cites a rule that mentions that diagnostic."""
    if "spec/diagnostics.md" not in files_by_rel:
        return []
    diagnostics_text = files_by_rel["spec/diagnostics.md"]
    if tokens_by_rel is not None and "spec/diagnostics.md" in tokens_by_rel:
        tokens = tokens_by_rel["spec/diagnostics.md"]
    else:
        tokens, _ = parse_markdown(diagnostics_text)

    rule_spans = _extract_rule_spans(files_by_rel)
    kind_by_heading = {
        "Error Registry": "error",
        "Diagnostic Registry": "error",
        "Trap Registry": "trap",
    }
    issues: List[str] = []
    in_section: Optional[str] = None
    in_tbody = False
    row_line = 1
    row_cells: Optional[List[str]] = None

    idx = 0
    while idx < len(tokens):
        tok = tokens[idx]
        if tok.type == "heading_open" and tok.tag == "h2" and idx + 1 < len(tokens):
            heading_text = _inline_text(tokens[idx + 1], include_code=True).strip()
            in_section = heading_text if heading_text in kind_by_heading else None
            idx += 2
            continue
        if in_section is not None:
            if tok.type == "tbody_open":
                in_tbody = True
            elif tok.type == "tbody_close":
                in_tbody = False
            elif in_tbody and tok.type == "tr_open":
                row_cells = []
                row_line = (tok.map[0] + 1) if tok.map else 1
            elif in_tbody and tok.type == "tr_close":
                if row_cells and len(row_cells) >= 2:
                    raw_id = row_cells[0]
                    rule_cell = row_cells[3] if len(row_cells) >= 4 else ""
                    if raw_id.startswith("`") and raw_id.endswith("`") and len(raw_id) > 2:
                        diag_id = raw_id[1:-1]
                        if DIAG_ID_RE.match(diag_id):
                            kind = kind_by_heading[in_section]
                            rule_matches = list(RULE_REF_RE.finditer(rule_cell))
                            if not rule_matches:
                                issues.append(
                                    f"spec/diagnostics.md:{row_line}: [diagnostics-drift] "
                                    f"row '{diag_id}' is missing a [section.topic.N] Spec Rule citation"
                                )
                            else:
                                expected_token = f"{kind}[{diag_id}]"
                                for m_rule in rule_matches:
                                    rule_id = m_rule.group(1)
                                    if rule_id not in rule_spans:
                                        issues.append(
                                            f"spec/diagnostics.md:{row_line}: [diagnostics-drift] "
                                            f"row '{diag_id}' cites unknown rule '[{rule_id}]'"
                                        )
                                    elif expected_token not in rule_spans[rule_id]:
                                        issues.append(
                                            f"spec/diagnostics.md:{row_line}: [diagnostics-drift] "
                                            f"rule '[{rule_id}]' does not mention '{expected_token}'"
                                        )
                row_cells = None
            elif (
                in_tbody
                and row_cells is not None
                and tok.type == "td_open"
                and idx + 1 < len(tokens)
            ):
                cell_tok = tokens[idx + 1]
                if cell_tok.type == "inline":
                    row_cells.append(_reconstruct_cell(cell_tok))
                    idx += 2
                    continue
        idx += 1
    return issues


def check_adr_statuses(files_by_rel: Dict[str, str]) -> List[str]:
    """Validate '- **Status:** `<status>`' headers on all */adrs/ files (excluding README.md)."""
    issues: List[str] = []
    for rel in sorted(files_by_rel):
        if not _is_adr_md(rel) or _is_readme_md(rel):
            continue
        status_match = ADR_STATUS_RE.search(files_by_rel[rel])
        if not status_match:
            issues.append(
                f"{rel}:1: [adr-status] missing or malformed "
                "'- **Status:** `<status>`' header"
            )
            continue
        status = status_match.group(1)
        if status not in VALID_ADR_STATUSES:
            issues.append(
                f"{rel}:1: [adr-status] invalid ADR status '{status}' "
                f"(valid: {', '.join(sorted(VALID_ADR_STATUSES))})"
            )
    return issues


def parse_banned_synonyms(glossary_text: str) -> List[Tuple[str, str]]:
    """Parse | Banned Term | Use Instead | rows under ## Banned Synonyms."""
    tokens, _ = parse_markdown(glossary_text)
    banned: List[Tuple[str, str]] = []
    in_section = False
    in_tbody = False
    row_cells: Optional[List[str]] = None

    idx = 0
    while idx < len(tokens):
        tok = tokens[idx]
        if tok.type == "heading_open" and tok.tag == "h2" and idx + 1 < len(tokens):
            heading_text = _inline_text(tokens[idx + 1], include_code=True).strip()
            in_section = heading_text == "Banned Synonyms"
            idx += 2
            continue
        if in_section:
            if tok.type == "tbody_open":
                in_tbody = True
            elif tok.type == "tbody_close":
                in_tbody = False
            elif in_tbody and tok.type == "tr_open":
                row_cells = []
            elif in_tbody and tok.type == "tr_close":
                if row_cells and len(row_cells) >= 2 and row_cells[0]:
                    banned.append((row_cells[0], row_cells[1]))
                row_cells = None
            elif (
                in_tbody
                and row_cells is not None
                and tok.type == "td_open"
                and idx + 1 < len(tokens)
            ):
                cell_tok = tokens[idx + 1]
                if cell_tok.type == "inline":
                    if len(row_cells) == 0:
                        raw = (
                            _inline_text(cell_tok, include_code=True)
                            .strip()
                            .strip("`")
                        )
                    else:
                        raw = _reconstruct_cell(cell_tok)
                    row_cells.append(raw)
                    idx += 2
                    continue
        idx += 1
    return banned


def check_glossary_table(
    files_by_rel: Dict[str, str],
    banned: List[Tuple[str, str]],
    tokens_by_rel: Optional[Dict[str, List[Token]]] = None,
) -> List[str]:
    """Fail loudly if spec/glossary.md has ## Banned Synonyms but parses zero rows."""
    if "spec/glossary.md" not in files_by_rel or banned:
        return []
    if tokens_by_rel is not None and "spec/glossary.md" in tokens_by_rel:
        tokens = tokens_by_rel["spec/glossary.md"]
    else:
        tokens, _ = parse_markdown(files_by_rel["spec/glossary.md"])
    for idx, tok in enumerate(tokens):
        if tok.type == "heading_open" and tok.tag == "h2" and idx + 1 < len(tokens):
            if (
                _inline_text(tokens[idx + 1], include_code=True).strip()
                == "Banned Synonyms"
            ):
                return [
                    "spec/glossary.md:1: [glossary] '## Banned Synonyms' section parsed zero rows (check table syntax)"
                ]
    return []


def _reconstruct_cell(inline_tok: Token) -> str:
    """Reconstruct simple inline text keeping backticks around inline code spans."""
    parts: List[str] = []
    for child in inline_tok.children or ():
        if child.type == "text":
            parts.append(child.content)
        elif child.type == "code_inline":
            parts.append(f"`{child.content}`")
        elif child.type in ("softbreak", "hardbreak"):
            parts.append(" ")
    return "".join(parts).strip()


def parse_registry_layers(
    diagnostics_text: str, headings: Set[str]
) -> Dict[str, str]:
    """Parse | `namespace/slug` | layer | ... | rows under matching ## headings."""
    tokens, _ = parse_markdown(diagnostics_text)
    layers: Dict[str, str] = {}
    in_section = False
    in_tbody = False
    row_cells: Optional[List[str]] = None

    idx = 0
    while idx < len(tokens):
        tok = tokens[idx]
        if tok.type == "heading_open" and tok.tag == "h2" and idx + 1 < len(tokens):
            heading_text = _inline_text(tokens[idx + 1], include_code=True).strip()
            in_section = heading_text in headings
            idx += 2
            continue
        if in_section:
            if tok.type == "tbody_open":
                in_tbody = True
            elif tok.type == "tbody_close":
                in_tbody = False
            elif in_tbody and tok.type == "tr_open":
                row_cells = []
            elif in_tbody and tok.type == "tr_close":
                if row_cells and len(row_cells) >= 2:
                    raw_id, layer = row_cells[0], row_cells[1]
                    if (
                        raw_id.startswith("`")
                        and raw_id.endswith("`")
                        and len(raw_id) > 2
                    ):
                        diag_id = raw_id[1:-1]
                        if DIAG_ID_RE.match(diag_id):
                            layers[diag_id] = layer
                row_cells = None
            elif (
                in_tbody
                and row_cells is not None
                and tok.type == "td_open"
                and idx + 1 < len(tokens)
            ):
                cell_tok = tokens[idx + 1]
                if cell_tok.type == "inline":
                    row_cells.append(_reconstruct_cell(cell_tok))
                    idx += 2
                    continue
        idx += 1
    return layers


def parse_registered_diagnostics(diagnostics_text: str) -> Set[str]:
    """Parse registered <namespace>/<slug> IDs under ## Error Registry or ## Diagnostic Registry."""
    return set(
        parse_registry_layers(diagnostics_text, ERROR_REGISTRY_HEADINGS).keys()
    )


def parse_registered_traps(diagnostics_text: str) -> Set[str]:
    """Parse registered <namespace>/<slug> trap IDs under ## Trap Registry."""
    return set(
        parse_registry_layers(diagnostics_text, TRAP_REGISTRY_HEADINGS).keys()
    )


def check_diagnostics_registry(
    files_by_rel: Dict[str, str],
    tokens_by_rel: Optional[Dict[str, List[Token]]] = None,
) -> List[str]:
    """Validate ## Error Registry, ## Diagnostic Registry, and ## Trap Registry rows strictly."""
    if "spec/diagnostics.md" not in files_by_rel:
        return []
    diagnostics_text = files_by_rel["spec/diagnostics.md"]
    if tokens_by_rel is not None and "spec/diagnostics.md" in tokens_by_rel:
        tokens = tokens_by_rel["spec/diagnostics.md"]
    else:
        tokens, _ = parse_markdown(diagnostics_text)

    issues: List[str] = []
    seen_ids: Dict[str, Tuple[str, int]] = {}
    valid_by_heading: Dict[str, Set[str]] = {
        "Error Registry": VALID_ERROR_LAYERS,
        "Diagnostic Registry": VALID_ERROR_LAYERS,
        "Trap Registry": VALID_TRAP_LAYERS,
    }
    in_section: Optional[str] = None
    in_tbody = False
    row_line = 1
    row_cells: Optional[List[str]] = None

    idx = 0
    while idx < len(tokens):
        tok = tokens[idx]
        if tok.type == "heading_open" and tok.tag == "h2" and idx + 1 < len(tokens):
            heading_text = _inline_text(tokens[idx + 1], include_code=True).strip()
            in_section = heading_text if heading_text in valid_by_heading else None
            idx += 2
            continue
        if in_section is not None:
            if tok.type == "tbody_open":
                in_tbody = True
            elif tok.type == "tbody_close":
                in_tbody = False
            elif in_tbody and tok.type == "tr_open":
                row_cells = []
                row_line = (tok.map[0] + 1) if tok.map else 1
            elif in_tbody and tok.type == "tr_close":
                if row_cells is not None:
                    non_empty = [c for c in row_cells if c]
                    if len(row_cells) < 2 or (len(non_empty) == 1 and not row_cells[1]):
                        issues.append(
                            f"spec/diagnostics.md:{row_line}: [diagnostics-registry] "
                            "malformed table row (missing layer column)"
                        )
                    elif row_cells:
                        raw_id, layer = row_cells[0], row_cells[1]
                        if not (
                            raw_id.startswith("`")
                            and raw_id.endswith("`")
                            and len(raw_id) > 2
                        ):
                            issues.append(
                                f"spec/diagnostics.md:{row_line}: [diagnostics-registry] "
                                f"malformed diagnostic ID '{raw_id}' (must be wrapped in backticks)"
                            )
                            diag_id = raw_id.strip("`").strip()
                        else:
                            diag_id = raw_id[1:-1]
                            if not DIAG_ID_RE.match(diag_id):
                                issues.append(
                                    f"spec/diagnostics.md:{row_line}: [diagnostics-registry] "
                                    f"malformed diagnostic ID '{raw_id}' (expected <namespace>/<slug>)"
                                )
                            elif diag_id in seen_ids:
                                prev_sec, prev_line = seen_ids[diag_id]
                                issues.append(
                                    f"spec/diagnostics.md:{row_line}: [diagnostics-registry] "
                                    f"duplicate diagnostic '{diag_id}' "
                                    f"(already in ## {prev_sec} at line {prev_line})"
                                )
                            else:
                                seen_ids[diag_id] = (in_section, row_line)
                        valid_layers = valid_by_heading[in_section]
                        if layer not in valid_layers:
                            expected = " or ".join(sorted(valid_layers))
                            issues.append(
                                f"spec/diagnostics.md:{row_line}: [diagnostics-registry] "
                                f"invalid layer '{layer}' for '{diag_id}' (expected {expected})"
                            )
                row_cells = None
            elif (
                in_tbody
                and row_cells is not None
                and tok.type == "td_open"
                and idx + 1 < len(tokens)
            ):
                cell_tok = tokens[idx + 1]
                if cell_tok.type == "inline":
                    row_cells.append(_reconstruct_cell(cell_tok))
                    idx += 2
                    continue
        idx += 1
    return issues


def check_no_amendment_filenames(paths: Iterable[str]) -> List[str]:
    """Fail if any directory or file segment under spec/ or design/ (outside */adrs/) looks like a draft/patch."""
    issues: List[str] = []
    for rel in sorted(paths):
        if rel.startswith("spec/") and not rel.startswith("spec/adrs/"):
            altitude = "spec/"
        elif rel.startswith("design/") and not rel.startswith("design/adrs/"):
            altitude = "design/"
        else:
            continue
        sub_parts = Path(rel).parts[1:]
        for part in sub_parts:
            if AMENDMENT_TOKEN_RE.search(part):
                issues.append(
                    f"{rel}:1: [filename] disallowed amendment/draft path segment '{part}' under {altitude}"
                )
                break
    return issues


def check_unclosed_html_comments(
    rel: str, text: str, tokens: Optional[List[Token]] = None
) -> List[str]:
    """Report unclosed HTML comments in HTML blocks and inline HTML."""
    if tokens is None:
        tokens, _ = parse_markdown(text)
    issues: List[str] = []
    for tok in tokens:
        if tok.type == "html_block":
            if tok.content.count("<!--") > tok.content.count("-->"):
                lineno = (tok.map[0] + 1) if tok.map else 1
                issues.append(f"{rel}:{lineno}: [html] unclosed HTML comment")
        elif tok.type == "inline":
            opens = 0
            closes = 0
            for child in tok.children or ():
                if child.type in ("html_inline", "text"):
                    opens += child.content.count("<!--")
                    closes += child.content.count("-->")
            if opens > closes:
                lineno = (tok.map[0] + 1) if tok.map else 1
                issues.append(f"{rel}:{lineno}: [html] unclosed HTML comment")
    return issues


def check_compacted_hygiene(
    rel: str, text: str, tokens: Optional[List[Token]] = None
) -> List[str]:
    """Reject hedging and patch-tape markers in spec/ and design/ prose and HTML."""
    if not _is_compacted_md(rel):
        return []
    altitude = "spec/" if _is_spec_md(rel) else "design/"
    if tokens is None:
        tokens, _ = parse_markdown(text)
    issues: List[str] = []
    for lineno, prose, _ in _iter_inline_prose(tokens):
        for match in HYGIENE_RE.finditer(prose):
            issues.append(
                f"{rel}:{lineno}: [hygiene] disallowed marker '{match.group(1)}' in {altitude}"
            )
    for tok in tokens:
        if tok.type == "html_block":
            lineno = (tok.map[0] + 1) if tok.map else 1
            for match in HYGIENE_RE.finditer(tok.content):
                issues.append(
                    f"{rel}:{lineno}: [hygiene] disallowed marker '{match.group(1)}' in {altitude}"
                )
        elif tok.type == "inline":
            cur_line = (tok.map[0] + 1) if tok.map else 1
            for child in tok.children or ():
                if child.type == "html_inline":
                    for match in HYGIENE_RE.finditer(child.content):
                        issues.append(
                            f"{rel}:{cur_line}: [hygiene] disallowed marker '{match.group(1)}' in {altitude}"
                        )
                elif child.type in ("softbreak", "hardbreak"):
                    cur_line += 1
    return issues


def check_spec_vendor_neutrality(
    rel: str, text: str, tokens: Optional[List[Token]] = None
) -> List[str]:
    """Reject host/runtime vendor names in normative spec/ prose, HTML, URLs, and non-code/indented blocks."""
    if not _is_spec_md(rel):
        return []
    if tokens is None:
        tokens, _ = parse_markdown(text)
    issues: List[str] = []

    def _scan(lineno: int, sample: str) -> None:
        for regex in (VENDOR_RUNTIMES_ICASE_RE, VENDOR_SPIN_RE):
            for match in regex.finditer(sample):
                issues.append(
                    f"{rel}:{lineno}: [vendor-neutral] host/runtime vendor name "
                    f"'{match.group(1)}' in spec/; keep vendor details in design/hosts/"
                )

    for lineno, _, prose_with_code in _iter_inline_prose(tokens):
        _scan(lineno, prose_with_code)

    for tok in tokens:
        if tok.type == "inline":
            cur_line = (tok.map[0] + 1) if tok.map else 1
            for child in tok.children or ():
                if child.type == "link_open":
                    # Autolinks (<https://...>) already appear verbatim in _iter_inline_prose.
                    if child.markup != "autolink":
                        href = child.attrGet("href") or ""
                        if href:
                            _scan(cur_line, href)
                elif child.type == "image":
                    src = child.attrGet("src") or ""
                    if src:
                        _scan(cur_line, src)
                elif child.type == "html_inline":
                    _scan(cur_line, child.content)
                elif child.type in ("softbreak", "hardbreak"):
                    cur_line += 1
        elif tok.type == "fence":
            start_line = (tok.map[0] + 1) if tok.map else 1
            info = tok.info or ""
            if info.strip():
                _scan(start_line, info)
            if _fence_head(info) in NON_CODE_VENDOR_FENCES:
                for offset, line in enumerate(tok.content.splitlines(), start=1):
                    _scan(start_line + offset, line)
        elif tok.type in ("html_block", "code_block"):
            start_line = (tok.map[0] + 1) if tok.map else 1
            for offset, line in enumerate(tok.content.splitlines()):
                _scan(start_line + offset, line)
    return issues


def check_glossary_synonyms(
    rel: str,
    text: str,
    banned: List[Tuple[str, str]],
    tokens: Optional[List[Token]] = None,
) -> List[str]:
    """Reject banned glossary synonyms in spec/ prose outside glossary.md."""
    if not _is_spec_md(rel) or rel == "spec/glossary.md" or not banned:
        return []
    if tokens is None:
        tokens, _ = parse_markdown(text)
    issues: List[str] = []
    patterns = [
        (term, replacement, re.compile(rf"\b{re.escape(term)}\b", re.IGNORECASE))
        for term, replacement in banned
    ]
    for lineno, prose, _ in _iter_inline_prose(tokens):
        for term, replacement, regex in patterns:
            if regex.search(prose):
                issues.append(
                    f"{rel}:{lineno}: [glossary] banned synonym '{term}'; use {replacement}"
                )
    return issues


def check_rule_ids(
    files_by_rel: Dict[str, str],
    tokens_by_rel: Optional[Dict[str, List[Token]]] = None,
) -> List[str]:
    """Ensure unique rule ID definitions in spec/ and valid references (including links) across docs."""
    issues: List[str] = []
    defined: Dict[str, Tuple[str, int]] = {}

    def _tokens(rel: str) -> List[Token]:
        if tokens_by_rel is not None and rel in tokens_by_rel:
            return tokens_by_rel[rel]
        toks, _ = parse_markdown(files_by_rel[rel])
        return toks

    for rel in sorted(files_by_rel):
        if not _is_spec_md(rel):
            continue
        for rule_id, lineno in _iter_rule_defs_from_tokens(_tokens(rel)):
            if rule_id in defined:
                prev_rel, prev_line = defined[rule_id]
                issues.append(
                    f"{rel}:{lineno}: [rule-id] duplicate definition '[{rule_id}]' "
                    f"(already defined at {prev_rel}:{prev_line})"
                )
            else:
                defined[rule_id] = (rel, lineno)

    def _check_refs(rel: str, lineno: int, prose: str) -> None:
        for match in RULE_REF_RE.finditer(prose):
            rule_id = match.group(1)
            if rule_id not in defined:
                issues.append(
                    f"{rel}:{lineno}: [rule-id] unknown rule reference '[{rule_id}]'"
                )

    for rel in sorted(files_by_rel):
        if _is_adr_md(rel):
            continue
        is_spec = _is_spec_md(rel)
        for tok in _tokens(rel):
            if tok.type != "inline":
                continue
            children = tok.children or []
            cur_line = (tok.map[0] + 1) if tok.map else 1
            parts: List[str] = []
            i = 0
            while i < len(children):
                child = children[i]
                if (
                    is_spec
                    and child.type == "strong_open"
                    and i + 2 < len(children)
                    and children[i + 1].type == "text"
                    and children[i + 2].type == "strong_close"
                    and RULE_DEF_INNER_RE.match(children[i + 1].content)
                ):
                    i += 3
                    continue
                if child.type == "link_open":
                    # Flush preceding text, then inspect link text for bare linked rule IDs
                    # such as [alpha.typo.9](../spec/a.md).
                    if parts:
                        _check_refs(rel, cur_line, "".join(parts))
                        parts.clear()
                    link_line = cur_line
                    link_parts: List[str] = []
                    j = i + 1
                    while j < len(children) and children[j].type != "link_close":
                        inner = children[j]
                        if inner.type == "text":
                            link_parts.append(inner.content)
                        elif inner.type in ("softbreak", "hardbreak"):
                            link_parts.append(" ")
                            cur_line += 1
                        j += 1
                    link_text = "".join(link_parts).strip()
                    bare_match = RULE_BARE_RE.match(link_text)
                    if bare_match:
                        rule_id = bare_match.group(1)
                        if rule_id not in defined:
                            issues.append(
                                f"{rel}:{link_line}: [rule-id] unknown rule reference '[{rule_id}]'"
                            )
                    else:
                        _check_refs(rel, link_line, link_text)
                    i = j + 1
                    continue
                if child.type == "text":
                    parts.append(child.content)
                elif child.type in ("softbreak", "hardbreak"):
                    _check_refs(rel, cur_line, "".join(parts))
                    parts.clear()
                    cur_line += 1
                i += 1
            if parts:
                _check_refs(rel, cur_line, "".join(parts))
    return issues


def check_diagnostics(
    files_by_rel: Dict[str, str],
    tokens_by_rel: Optional[Dict[str, List[Token]]] = None,
) -> List[str]:
    """Enforce namespaced diagnostic IDs, ban legacy E0xxx, and require spec/diagnostics.md for castle/*."""
    has_diag_file = "spec/diagnostics.md" in files_by_rel
    registered_errors = (
        parse_registered_diagnostics(files_by_rel["spec/diagnostics.md"])
        if has_diag_file
        else set()
    )
    registered_traps = (
        parse_registered_traps(files_by_rel["spec/diagnostics.md"])
        if has_diag_file
        else set()
    )
    issues: List[str] = []

    def _check_diag_id(
        rel: str, lineno: int, kind: str, raw_inner: str
    ) -> None:
        if raw_inner.startswith("<") and raw_inner.endswith(">"):
            return
        if not DIAG_ID_RE.match(raw_inner):
            issues.append(
                f"{rel}:{lineno}: [error-code] invalid diagnostic ID '{raw_inner}'; "
                "use <namespace>/<slug> (e.g. castle/undeclared-capability)"
            )
            return
        if not raw_inner.startswith("castle/"):
            return
        if not has_diag_file:
            issues.append(
                f"{rel}:{lineno}: [error-code] diagnostic '{raw_inner}' requires "
                "spec/diagnostics.md (missing diagnostic registry)"
            )
        elif kind == "trap":
            if raw_inner not in registered_traps:
                issues.append(
                    f"{rel}:{lineno}: [error-code] unregistered trap '{raw_inner}' "
                    "(add to spec/diagnostics.md ## Trap Registry)"
                )
        elif raw_inner not in registered_errors:
            issues.append(
                f"{rel}:{lineno}: [error-code] unregistered diagnostic '{raw_inner}' "
                "(add to spec/diagnostics.md)"
            )

    def _scan_text(rel: str, lineno: int, sample: str) -> None:
        for match in LEGACY_ERROR_CODE_RE.finditer(sample):
            issues.append(
                f"{rel}:{lineno}: [error-code] legacy code '{match.group(1)}' is banned; "
                "use <namespace>/<slug> (e.g. castle/undeclared-capability)"
            )
        for match in DIAG_BRACKET_RE.finditer(sample):
            _check_diag_id(rel, lineno, match.group(1), match.group(2).strip())

    for rel in sorted(files_by_rel):
        if not _is_scoped_md(rel):
            continue
        if tokens_by_rel is not None and rel in tokens_by_rel:
            tokens = tokens_by_rel[rel]
        else:
            tokens, _ = parse_markdown(files_by_rel[rel])
        for lineno, _, prose_with_code in _iter_inline_prose(tokens):
            _scan_text(rel, lineno, prose_with_code)
        for tok in tokens:
            if tok.type == "inline":
                children = tok.children or []
                cur_line = (tok.map[0] + 1) if tok.map else 1
                i = 0
                while i < len(children):
                    child = children[i]
                    if (
                        child.type == "link_open"
                        and i > 0
                        and children[i - 1].type == "text"
                        and (m_pref := DIAG_PREFIX_RE.search(children[i - 1].content))
                    ):
                        link_line = cur_line
                        link_parts: List[str] = []
                        j = i + 1
                        while j < len(children) and children[j].type != "link_close":
                            inner = children[j]
                            if inner.type in ("text", "code_inline"):
                                link_parts.append(inner.content)
                            elif inner.type in ("softbreak", "hardbreak"):
                                link_parts.append(" ")
                                cur_line += 1
                            j += 1
                        _check_diag_id(
                            rel,
                            link_line,
                            m_pref.group(1),
                            "".join(link_parts).strip(),
                        )
                        i = j + 1
                        continue
                    if child.type in ("softbreak", "hardbreak"):
                        cur_line += 1
                    i += 1
            elif tok.type == "fence":
                if _fence_head(tok.info or "") not in NON_CODE_FENCES:
                    continue
                start_line = (tok.map[0] + 1) if tok.map else 1
                for offset, line in enumerate(tok.content.splitlines(), start=1):
                    _scan_text(rel, start_line + offset, line)
    return issues


def check_unclosed_fences(
    rel: str, text: str, tokens: Optional[List[Token]] = None
) -> List[str]:
    """Fail when a fenced code block is left open at EOF or container end."""
    if tokens is None:
        tokens, _ = parse_markdown(text)
    issues: List[str] = []
    for tok in tokens:
        if tok.type != "fence" or not tok.map:
            continue
        start, end = tok.map
        span = end - start
        content = tok.content
        is_closed = (
            span >= 2
            and content.count("\n") == span - 2
            and (content == "" or content.endswith("\n"))
        )
        if not is_closed:
            issues.append(f"{rel}:{start + 1}: [fence] unclosed fenced block")
    return issues


def check_castle_fences(
    rel: str,
    text: str,
    registered_diags: Set[str],
    has_diagnostics_file: bool = True,
    tokens: Optional[List[Token]] = None,
    registered_traps: Optional[Set[str]] = None,
) -> List[str]:
    """Require explicit castle:* fence tags in spec/, guide/, and skills/."""
    if not _is_scoped_md(rel):
        return []
    if tokens is None:
        tokens, _ = parse_markdown(text)
    traps = registered_traps if registered_traps is not None else set()
    issues: List[str] = []
    for tok in tokens:
        if tok.type != "fence":
            continue
        info = (tok.info or "").strip()
        info_lower = info.lower()
        if not (
            info_lower == "castle" or info_lower.startswith(("castle:", "castle "))
        ):
            continue
        lineno = (tok.map[0] + 1) if tok.map else 1
        match = CASTLE_INFO_RE.match(info)
        if not match:
            issues.append(
                f"{rel}:{lineno}: [fence] untagged or invalid Castle fence '{info}'; "
                "use castle:valid, castle:parse-only, castle:grammar, castle:pseudo, "
                "castle:error(<namespace>/<slug>), or castle:trap(<namespace>/<slug>)"
            )
            continue
        kind = match.group("kind")
        diag_id = match.group("diag")
        if diag_id and diag_id.startswith("castle/"):
            if not has_diagnostics_file:
                issues.append(
                    f"{rel}:{lineno}: [error-code] diagnostic '{diag_id}' in fence '{info}' "
                    "requires spec/diagnostics.md (missing diagnostic registry)"
                )
            elif kind == "trap":
                if diag_id not in traps:
                    issues.append(
                        f"{rel}:{lineno}: [error-code] unregistered trap '{diag_id}' "
                        f"in fence '{info}'"
                    )
            elif diag_id not in registered_diags:
                issues.append(
                    f"{rel}:{lineno}: [error-code] unregistered diagnostic '{diag_id}' "
                    f"in fence '{info}'"
                )
    return issues


def _build_repo_index(paths: Iterable[str]) -> Tuple[Set[str], Set[str]]:
    exact_files = set(paths)
    exact_dirs: Set[str] = {""}
    for rel in exact_files:
        parent = posixpath.dirname(rel)
        while parent:
            exact_dirs.add(parent)
            parent = posixpath.dirname(parent)
    return exact_files, exact_dirs


def _resolve_relative_link(rel: str, target_path: str) -> str:
    """Resolve target_path relative to rel's directory (or repo root if leading '/')."""
    if target_path.startswith("/"):
        norm = posixpath.normpath(target_path.lstrip("/"))
        return "" if norm == "." else norm
    base_dir = PurePosixPath(rel).parent.as_posix()
    joined = target_path if base_dir == "." else f"{base_dir}/{target_path}"
    norm = posixpath.normpath(joined)
    return "" if norm == "." else norm


def _extract_local_links(
    rel: str, tokens: List[Token]
) -> Iterable[Tuple[int, str, str, str, bool]]:
    """Yield (lineno, raw_href, resolved_rel_path, fragment, is_dir_link) for local links/images.

    Skips empty links and external schemes (http:, https:, mailto:, tel:).
    """
    for lineno, href in _iter_links(tokens):
        raw_target = href.strip()
        if not raw_target or raw_target.lower().startswith(
            ("http://", "https://", "mailto:", "tel:")
        ):
            continue
        if "#" in raw_target:
            target_part, raw_fragment = raw_target.split("#", 1)
            fragment = unquote(raw_fragment)
        else:
            target_part, fragment = raw_target, ""
        if "?" in target_part:
            target_part = target_part.split("?", 1)[0]
        target_path = unquote(target_part)
        is_dir_link = target_path.endswith("/")
        if not target_path:
            yield lineno, raw_target, rel, fragment, False
            continue
        resolved = _resolve_relative_link(rel, target_path)
        yield lineno, raw_target, resolved, fragment, is_dir_link


def check_markdown_links(
    rel: str,
    text: str,
    root: Path,
    exact_files: Optional[Set[str]] = None,
    exact_dirs: Optional[Set[str]] = None,
    heading_slugs_by_rel: Optional[Dict[str, Set[str]]] = None,
    tokens: Optional[List[Token]] = None,
) -> List[str]:
    """Validate exact-case relative/root-absolute links & images, #fragment anchors, handbook/ containment, and spec/ -> design/ ban."""
    if tokens is None:
        tokens, _ = parse_markdown(text)
    if exact_files is None or exact_dirs is None:
        exact_files, exact_dirs = _build_repo_index(list_linkable_paths(root))
    if heading_slugs_by_rel is None:
        heading_slugs_by_rel = {}
    if rel not in heading_slugs_by_rel:
        heading_slugs_by_rel[rel] = extract_heading_slugs(text, tokens)

    issues: List[str] = []
    for lineno, raw_target, resolved, fragment, is_dir_link in _extract_local_links(
        rel, tokens
    ):
        # Same-file anchor link.
        if resolved == rel and raw_target.startswith("#"):
            if fragment and fragment not in heading_slugs_by_rel[rel]:
                issues.append(f"{rel}:{lineno}: [link] broken anchor '{raw_target}'")
            continue

        # Escape above repository root.
        if resolved == ".." or resolved.startswith("../"):
            if rel.startswith("handbook/"):
                issues.append(
                    f"{rel}:{lineno}: [handbook-link] handbook/ link '{raw_target}' "
                    "must stay inside handbook/; use inline backticks for other paths"
                )
            else:
                issues.append(f"{rel}:{lineno}: [link] broken link '{raw_target}'")
            continue

        # handbook/ links stay strictly inside handbook/.
        if rel.startswith("handbook/") and not (
            resolved == "handbook" or resolved.startswith("handbook/")
        ):
            issues.append(
                f"{rel}:{lineno}: [handbook-link] handbook/ link '{raw_target}' "
                "must stay inside handbook/; use inline backticks for other paths"
            )
            continue

        # spec/ must never hyperlink to design/.
        if _is_spec_md(rel) and (
            resolved == "design" or resolved.startswith("design/")
        ):
            issues.append(
                f"{rel}:{lineno}: [spec-link] spec/ link '{raw_target}' "
                "must not point into design/; use inline backticks instead"
            )
            continue

        target_rel = resolved.rstrip("/")
        if is_dir_link:
            if target_rel not in exact_dirs:
                issues.append(f"{rel}:{lineno}: [link] broken link '{raw_target}'")
                continue
        elif target_rel not in exact_files and target_rel not in exact_dirs:
            issues.append(f"{rel}:{lineno}: [link] broken link '{raw_target}'")
            continue

        if fragment and target_rel.endswith(".md") and target_rel in exact_files:
            if "?plain=1" in raw_target and PLAIN_LINE_ANCHOR_RE.match(fragment):
                continue
            if target_rel not in heading_slugs_by_rel:
                target_text = (root / target_rel).read_text(encoding="utf-8")
                heading_slugs_by_rel[target_rel] = extract_heading_slugs(target_text)
            if fragment not in heading_slugs_by_rel[target_rel]:
                issues.append(f"{rel}:{lineno}: [link] broken anchor '{raw_target}'")
    return issues


def check_traceability(
    files_by_rel: Dict[str, str],
    exact_files: Set[str],
    tokens_by_rel: Optional[Dict[str, List[Token]]] = None,
) -> List[str]:
    """Enforce design/ -> spec/ and accepted-compacted design/adrs/ -> design/ traceability."""
    issues: List[str] = []

    def _tokens(rel: str) -> List[Token]:
        if tokens_by_rel is not None and rel in tokens_by_rel:
            return tokens_by_rel[rel]
        toks, _ = parse_markdown(files_by_rel[rel])
        return toks

    for rel in sorted(files_by_rel):
        if _is_design_md(rel) and not _is_readme_md(rel):
            has_spec_link = any(
                resolved in exact_files and _is_spec_md(resolved)
                for _, _, resolved, _, _ in _extract_local_links(rel, _tokens(rel))
            )
            if not has_spec_link:
                issues.append(
                    f"{rel}:1: [design-trace] design/ doc must link to at least one "
                    "live spec/ doc (outside spec/adrs/)"
                )
        elif (
            rel.startswith("design/adrs/")
            and rel.endswith(".md")
            and not _is_readme_md(rel)
        ):
            status_match = ADR_STATUS_RE.search(files_by_rel[rel])
            if not status_match or status_match.group(1) != "accepted-compacted":
                continue
            has_design_link = any(
                resolved in exact_files
                and _is_design_md(resolved)
                and not _is_readme_md(resolved)
                for _, _, resolved, _, _ in _extract_local_links(rel, _tokens(rel))
            )
            if not has_design_link:
                issues.append(
                    f"{rel}:1: [design-adr-trace] accepted-compacted design/adrs/ doc must "
                    "link to at least one live design/ doc (outside design/adrs/ and README.md)"
                )
    return issues


def _list_git_paths(root: Path, include_symlinks: bool) -> List[str]:
    """List tracked and unignored files relative to root."""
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
        if include_symlinks:
            if not full.exists() or full.is_dir():
                continue
        elif full.is_symlink() or not full.is_file():
            continue
        paths.append(rel)
    return paths


def list_repo_paths(root: Path) -> List[str]:
    """List tracked and unignored regular files relative to root, skipping symlinks."""
    return _list_git_paths(root, include_symlinks=False)


def list_linkable_paths(root: Path) -> List[str]:
    """List tracked and unignored files including valid non-directory symlinks."""
    return _list_git_paths(root, include_symlinks=True)


def run_checks(root: Path) -> List[str]:
    """Run all doclint checks on a repository root and return sorted issues."""
    paths = list_repo_paths(root)
    exact_files, exact_dirs = _build_repo_index(list_linkable_paths(root))
    files_by_rel: Dict[str, str] = {}
    tokens_by_rel: Dict[str, List[Token]] = {}
    heading_slugs_by_rel: Dict[str, Set[str]] = {}
    for rel in paths:
        if rel.endswith(".md"):
            text = (root / rel).read_text(encoding="utf-8")
            files_by_rel[rel] = text
            tokens, _ = parse_markdown(text)
            tokens_by_rel[rel] = tokens
            heading_slugs_by_rel[rel] = extract_heading_slugs(text, tokens)

    banned = parse_banned_synonyms(files_by_rel.get("spec/glossary.md", ""))
    has_diag_file = "spec/diagnostics.md" in files_by_rel
    registered_diags = (
        parse_registered_diagnostics(files_by_rel["spec/diagnostics.md"])
        if has_diag_file
        else set()
    )
    registered_traps = (
        parse_registered_traps(files_by_rel["spec/diagnostics.md"])
        if has_diag_file
        else set()
    )

    issues: List[str] = []
    issues.extend(check_no_amendment_filenames(paths))
    issues.extend(check_glossary_table(files_by_rel, banned, tokens_by_rel))
    for rel, text in files_by_rel.items():
        tokens = tokens_by_rel[rel]
        meta = parse_doc_meta(text)
        issues.extend(check_doc_meta(rel, text))
        issues.extend(check_anti_slop(rel, text, meta, tokens))
        issues.extend(check_ghost_history(rel, text, tokens))
        issues.extend(check_python_uv_commands(rel, text, tokens))
        issues.extend(check_unclosed_html_comments(rel, text, tokens))
        issues.extend(check_compacted_hygiene(rel, text, tokens))
        issues.extend(check_spec_vendor_neutrality(rel, text, tokens))
        issues.extend(check_glossary_synonyms(rel, text, banned, tokens))
        issues.extend(check_unclosed_fences(rel, text, tokens))
        issues.extend(
            check_castle_fences(
                rel,
                text,
                registered_diags,
                has_diag_file,
                tokens,
                registered_traps=registered_traps,
            )
        )
        issues.extend(
            check_markdown_links(
                rel,
                text,
                root,
                exact_files=exact_files,
                exact_dirs=exact_dirs,
                heading_slugs_by_rel=heading_slugs_by_rel,
                tokens=tokens,
            )
        )
    for rel in paths:
        if rel.startswith("scripts/") and rel.endswith(".py"):
            issues.extend(
                check_python_uv_commands(rel, (root / rel).read_text(encoding="utf-8"))
            )
    issues.extend(check_adr_statuses(files_by_rel))
    issues.extend(check_traceability(files_by_rel, exact_files, tokens_by_rel))
    issues.extend(check_rule_ids(files_by_rel, tokens_by_rel))
    issues.extend(check_diagnostics_registry(files_by_rel, tokens_by_rel))
    issues.extend(check_diagnostic_rule_alignment(files_by_rel, tokens_by_rel))
    issues.extend(check_diagnostics(files_by_rel, tokens_by_rel))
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
