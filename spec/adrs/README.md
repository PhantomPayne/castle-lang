# Language ADRs (`spec/adrs/`)

Historical decision records explaining **why** foundational language design
choices were made and what alternatives were rejected.

> **Historical rationale only.** Once accepted, normative rules live compacted
> in `spec/` (superseded text deleted) and the ADR is marked
> `accepted-compacted`. `spec/adrs/` is excluded from normative `spec/` rule-ID
> discovery, hygiene checks, and the aggregate `spec/` byte budget (individual
> files remain subject to per-file limits).

## Lifecycle

| Status | Meaning |
|---|---|
| `draft` | Proposal being shaped; no effect on `spec/` or code yet. |
| `review` | Ready for review and owner decision. |
| `accepted-compacted` | Approved and compacted into `spec/`. |
| `rejected` | Declined; kept briefly so it isn't re-litigated. |
| `superseded` | Replaced by a later numbered ADR. |

## Naming & Workflow

Name files `NNNN-short-kebab-title.md` (zero-padded 4-digit sequence). Copy
[`../../handbook/adr-template.md`](../../handbook/adr-template.md) and compact
accepted changes cleanly into `spec/`.

Read ADRs when you need the rationale ("why") and rejected alternatives behind
a settled `spec/` rule. Current normative behavior always lives in `spec/`
itself, so this folder omits a duplicate file list.
