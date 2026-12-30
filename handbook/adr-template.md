<!-- doc: kind=process craft=co-focused certainty=settled -->

# NNNN — Short Decision Title

Copy this template into `spec/adrs/NNNN-short-kebab-title.md` for language
decisions, `design/adrs/NNNN-short-kebab-title.md` for compiler and internal
systems decisions, or `handbook/adrs/NNNN-short-kebab-title.md` for
scaffolding, docs, site, and workflow decisions.

- **Status:** `draft` | `review` | `accepted-compacted` | `rejected` | `superseded`
- **Date:** YYYY-MM-DD
- **Scope:** `spec/` | `design/` | `handbook/` | `tooling`

## One Decision

State the single decision in 1–2 sentences. Separate independent choices into
separate ADRs.

## Context & Motivation

What concrete problem, gap, or falsification result triggered this?

## Decision

Exact syntax, semantics, or architectural contract to adopt.

## Against (Alternatives Considered)

List realistic alternatives and **why** each was rejected (including accepted
tradeoffs of the chosen option).

- **Alternative A:** ...
- **Alternative B:** ...

## 6-Question Decision Gate

1. **One decision:** what single choice is made, and which consequences follow mechanically?
2. **Affected surfaces:** which `[rule.id]`s, diagnostic IDs, `design/` docs, conformance tests, and stories change?
3. **Status & dependencies:** what is already built, ruled, or blocked?
4. **Failure modes:** behavior on success, `raise`, trap, cancellation, retry, and partial completion?
5. **Executable falsifier:** what test fails if this guarantee breaks, and what independent oracle detects it?
6. **Surface visibility:** what changes in the emitted WASM artifact, `.facts.lock`, `castlec diff`, and replay journal, and what must *never* appear there?

## Threat Check

See [`threat-modeling.md`](threat-modeling.md) (including the 5-question
**Don't Over-Promise** check). If this ADR does not touch a trust boundary,
replace the block below with `No boundary impact, because <reason>.`

```text
Claims affected:
New authority or data exposure:
Who could exploit it, and what they control:
Change to trusted code (TCB):
Disposition and owner:
Falsifier (Specified | Executable | Verified):
```

## Consequences & Deletions

- What gets deleted, merged, or simplified?
- What new complexity or cost is accepted?

## Compaction Checklist

Before setting status to `accepted-compacted`:

- [ ] `spec/` (or `design/`) rewritten cleanly in place (no amendment note, no leftover old text)
- [ ] `spec/glossary.md` and `spec/diagnostics.md` updated if terms or codes changed
- [ ] `spec/grammar/` updated if syntax changed
- [ ] Positive & negative BDD scenarios added to `conformance/` and stories to `stories/`
- [ ] `uv run --no-sync python scripts/conformance_matrix.py write && ./scripts/check.sh` passed
