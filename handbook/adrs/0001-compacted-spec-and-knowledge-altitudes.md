# 0001 — Compacted Spec, Knowledge Altitudes, and Context-Budget Ratchets

- **Status:** `accepted-compacted`
- **Date:** 2026-12-30
- **Scope:** `handbook/`

## One Decision

Keep normative language truth in a single compacted `spec/` tree separated by
knowledge altitude (`spec/`, `design/`, `handbook/`, `guide/`, `skills/castle/`,
`*/adrs/`), enforce hard file and aggregate byte budgets with
`scripts/ratchet.py`, and scale large topics using an overview index linked to
focused sub-docs rather than raising caps or appending amendments.

## Context & Motivation

1. **Append-only drift:** RFC and amendment-log workflows force every reader
   and coding agent to replay historical patches in order to know what the
   language means today.
2. **Unbounded files:** long single-file specs and guides overflow context
   windows and encourage skimming past invariants.
3. **Mixed altitudes:** blending language guarantees, compiler internals, and
   contributor process in the same file makes claims sound stronger than their
   enforcer and tangles unrelated edits.

## Decision

1. **Compacted, never-patched `spec/`:** `spec/` holds only current normative
   truth. Amendment, patch, draft, and WIP filenames under `spec/` and markers
   like `TBD`, `TODO`, `FIXME`, `open question`, `amended by`, and
   `superseded by` fail `scripts/doclint.py`. When an ADR is accepted, rewrite
   the affected doc cleanly in place and delete superseded wording.
2. **Separated knowledge altitudes:** each directory owns one job:
   - `spec/` — normative language guarantees
   - `design/` — compiler and runtime architecture
   - `handbook/` — contributor workflows, rubrics, and process guides
   - `*/adrs/` — historical rationale (`spec/`, `design/`, `handbook/`)
   - `guide/` — human learning docs
   - `skills/castle/` — shippable user-agent skill

   Keep `handbook/` focused on process: markdown hyperlinks inside `handbook/`
   point only to other `handbook/` files. Refer to non-process paths such as
   `spec/00-charter.md` or `scripts/ratchet.py` in inline backticks.
3. **Hard byte budgets (`scripts/ratchet.py` + `scripts/ratchet.json`):**
   - `AGENTS.md` ≤ 4,096 bytes
   - `README.md` ≤ 12,000 bytes
   - `skills/castle/castle-card.md` ≤ 8,000 bytes
   - Individual `.md` files under `spec/`, `design/`, and `handbook/` ≤ 20,000 bytes
   - Aggregate `spec/` ≤ 160,000 bytes and `skills/castle/` ≤ 16,000 bytes
4. **Overview + linked sub-docs pattern:** when a document approaches roughly
   15–16 KB, split it into a scannable overview index linking out to focused
   topic sub-docs inside the same altitude. Do not raise `ratchet.json` limits
   or compress prose into terse shorthand just to fit under 20 KB.

## Against (Alternatives Considered)

- **Append-only RFC or amendment logs inside `spec/`:** preserves history
  inline, but forces readers and agents to reconstruct current truth by
  mentally applying layers of overrides.
- **Soft, un-enforced length guidelines:** gradually erode under normal PR
  pressure until core docs no longer fit comfortably in a working context.
- **Compressing prose into shorthand to stay under 20 KB:** saves bytes at the
  cost of clarity and hides details that belong in a focused sub-doc.
- **Cross-altitude hyperlinks from `handbook/` into `spec/` or `design/`:**
  couples contributor process docs to non-process layouts and breaks clean
  separation between how we work and what Castle specifies.

## 6-Question Decision Gate

1. **One decision:** enforce compacted docs, separated altitudes, hard byte
   budgets, and the overview + linked sub-docs split pattern.
2. **Affected surfaces:** `AGENTS.md`, [`../writing.md`](../writing.md),
   `scripts/doclint.py`, `scripts/ratchet.py`, and `scripts/ratchet.json`.
3. **Status & dependencies:** active and enforced by `./scripts/check.sh`.
4. **Failure modes:** amendment filenames, `TBD`/`TODO`/`FIXME` markers in
   `spec/`, broken links, or oversized files fail `doclint` or `ratchet` loudly
   with file paths and byte counts.
5. **Executable falsifier:** unit tests in `scripts/test_doclint.py` and
   `scripts/test_ratchet.py` verify that amendment names, hygiene markers, and
   over-budget files fail checks.
6. **Surface visibility:** doc-only governance; zero changes to emitted WASM
   artifacts, `.facts.lock`, or `castlec diff`.

## Threat Check

No boundary impact, because this ADR governs documentation structure and lint
budgets rather than compiler, ABI, or runtime behavior.

## Consequences & Deletions

- No amendment logs, addenda, or live override files under `spec/`.
- Large topics live as a short index plus focused sub-docs rather than a
  single sprawling file.
- Accepted cost: editing a rule requires rewriting the affected doc cleanly in
  place instead of appending a dated note at the bottom.

## Compaction Checklist

- [x] `AGENTS.md` documents knowledge altitudes, compacted `spec/`, and budgets
- [x] [`../writing.md`](../writing.md) documents the 15–16 KB overview + linked sub-docs split pattern
- [x] `scripts/doclint.py` enforces no amendment filenames and `spec/` hygiene markers
- [x] `scripts/ratchet.py` and `scripts/ratchet.json` enforce file and aggregate byte caps
- [x] `./scripts/check.sh full` passed
