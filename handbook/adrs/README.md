# Scaffolding, Docs & Workflow ADRs (`handbook/adrs/`)

Historical decision records explaining **why** repository scaffolding,
documentation architecture, the Starlight site, BDD scenario tooling, workflows,
and verification gates work the way they do.

> **Historical rationale only.** Once accepted, update the relevant
> `handbook/`, `conformance/`, `scripts/`, or `site/` files in place and mark
> the ADR `accepted-compacted`.

## Lifecycle

| Status | Meaning |
|---|---|
| `draft` | Proposal being shaped; no effect on repo tooling or workflows yet. |
| `review` | Ready for review and owner decision. |
| `accepted-compacted` | Approved and reflected in the repo. |
| `rejected` | Declined; kept briefly so it isn't re-litigated. |
| `superseded` | Replaced by a later numbered ADR. |

## Naming & Workflow

Name files `NNNN-short-kebab-title.md` (zero-padded 4-digit sequence). Copy
[`../adr-template.md`](../adr-template.md) and compact accepted changes directly
into the relevant guide, script, or site plugin.

Read ADRs when you need the rationale ("why") and rejected alternatives behind
a settled `handbook/` guide or tooling choice. Current process rules always
live in `handbook/` itself, so this folder omits a duplicate file list.
