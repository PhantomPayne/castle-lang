<!-- doc: kind=process craft=co-focused certainty=settled -->

# NNNN — Short Decision Title

Copy this template into `spec/adrs/NNNN-short-kebab-title.md` for language
decisions, `design/adrs/NNNN-short-kebab-title.md` for compiler and internal
systems decisions, or `handbook/adrs/NNNN-short-kebab-title.md` for
scaffolding, docs, site, and workflow decisions.

- **Status:** `draft` | `review` | `accepted-compacted` | `rejected` | `superseded`
- **Date:** YYYY-MM-DD
- **Scope:** `spec/` | `design/` | `handbook/` | `tooling`
- **Compacted into:** <live doc path(s)> *(add `Superseded by:` when `superseded`)*

## Decision

State the single decision in 1–3 sentences. Point to the live `spec/`,
`design/`, or `handbook/` doc for exact rules and signatures instead of
restating them verbatim.

## Why

What concrete problem, gap, or falsification result triggered this?

## Against

List realistic alternatives and **why** each was rejected.

- **Alternative A:** ...
- **Alternative B:** ...

## Consequences & Costs

List only real consequences, accepted costs, and actual deletions from this
repo (omit deletions if nothing was removed). Keep rejected alternatives in
`## Against` — do not mention working-directory names, earlier prototypes, PR
numbers, or things absent from this repo.

- ...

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

---

## Author Gate (Check Before Merging — Do Not Copy Into Stored ADRs)

- **Simplicity check:** can ordinary explicit code solve this without new
  compiler machinery, inference, flags, or hidden state?
- **One decision:** one choice per ADR; split independent choices.
- **Affected surfaces:** which live docs, diagnostics, `design/` docs, and
  conformance scenarios change?
- **Dependencies:** what must already exist or change alongside this?
- **Failure modes:** behavior on success, `raise`, trap, cancellation, retry,
  and partial completion?
- **Executable falsifier:** what test fails if this guarantee breaks, and what
  independent oracle detects it?
- **Surface visibility:** what changes in the emitted WASM artifact,
  `.facts.lock`, `castlec diff`, or replay journal, and what must stay out?
- **Pre-merge compaction:** rewrite target docs cleanly in place, update
  `spec/glossary.md` and `spec/diagnostics.md` if affected, and run
  `./scripts/check.sh`.
