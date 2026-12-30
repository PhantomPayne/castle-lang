# 0002 — BDD Scenario Tooling, Starlight Embeds, and Doc Status Tracking

- **Status:** `accepted-compacted`
- **Date:** 2026-12-28
- **Scope:** `handbook/`, `conformance/`, `scripts/`, `site/`

## One Decision

Keep `spec/core/` principle-first and keep root Markdown as the single source
of truth by pairing executable BDD `.castle` scenario headers with build-time
Starlight Remark embeds (`<Spec />`, `<Scenarios />`) and two-axis doc tracking
(`craft` × `certainty`).

## Context & Motivation

1. **Edge-case prose bloat:** cramming every corner-case ruling into `spec/core/`
   blows the context-window budget and lets prose drift from tests.
2. **Site drift risk:** copying Markdown into `site/src/content/docs/` or
   adding MDX syntax inside `spec/` breaks single-source-of-truth discipline.
3. **Unmarked AI drafts:** an untouched AI scaffold and a carefully co-edited
   doc look identical unless provenance and design certainty are tracked.

## Decision

1. **BDD scenario format (`conformance/`):** `.castle` entrypoints carry
   `@scenario`, `@rule [id]`, `@stage`, `@expect`, `@hint` (required for
   `fail:<diagnostic-id>`), and `@why`. Cross-module scenarios use a plain
   folder of real `.castle` files; helper modules omit `@scenario`/`@rule`.
   Enforced by `scripts/conformance_matrix.py`.
2. **Build-time Starlight Remark expansion (`site/`):** `<Spec src="..." />`
   and `<Scenarios rule="..." />` expand directly into `.mdx` mdast so native
   right-hand ToC links and Pagefind search work with zero duplicated Markdown.
3. **Doc tracking ([`../writing.md`](../writing.md)):** authored docs declare
   `<!-- doc: kind=... craft=... certainty=... -->`. `scripts/docstatus.py`
   reports status; `scripts/doclint.py` turns on anti-slop checks strictly for
   `co-focused` and `hand-written` docs; Starlight displays a compact status
   notice on full embeds when `craft=ai-draft` or `certainty=exploring`.

## Against (Alternatives Considered)

- **Sprawling prose edge-case lists in `spec/core/`:** bloats context-window
  budgets and drifts from executable tests.
- **Cucumber / Gherkin English files:** adds a brittle translation layer over
  runnable `.castle` files.
- **`txtar` virtual multi-file archives:** breaks normal editor tooling; a
  plain folder of real `.castle` files is simpler.
- **Runtime Astro components for `<Spec />`:** hides included headings from
  Starlight's native Table of Contents and Pagefind indexing.
- **Blocking anti-slop lint on `ai-draft` scaffolds:** creates churn before a
  doc is ready to be rewritten.

## 6-Question Decision Gate

1. **One decision:** unify scaffolding around single-source root Markdown, BDD
   scenario headers, build-time Remark embeds, and explicit doc status.
2. **Affected surfaces:** [`../writing.md`](../writing.md),
   `scripts/conformance_matrix.py`, `scripts/doclint.py`,
   `scripts/docstatus.py`, and the Starlight Remark include plugin when `site/`
   lands.
3. **Status & dependencies:** `scripts/doclint.py`, `scripts/docstatus.py`,
   `scripts/conformance_matrix.py`, and [`../writing.md`](../writing.md) are
   live; the Starlight Remark plugin (`site/src/plugins/remark-castle-include.ts`)
   lands with `site/`.
4. **Failure modes:** unknown `@rule`, missing `@scenario`/`@why`, missing
   `@hint` on `fail:<diagnostic-id>`, unregistered diagnostic IDs, invalid
   `doc` headers, and missing `<Spec src>`/`section` all fail automated checks
   loudly.
5. **Executable falsifier:** unit tests in `scripts/test_doclint.py`,
   `scripts/test_docstatus.py`, and `scripts/test_conformance_matrix.py` (plus
   Remark plugin tests when `site/` lands).
6. **Surface visibility:** rendered directly in Starlight pages and
   `conformance/CONFORMANCE.md`; zero changes to WASM artifacts or `.facts.lock`.

## Threat Check

An agent marking an unreviewed draft `craft=co-focused` or weakening `@hint` on
a negative scenario would bypass quality gates. `doclint.py` enforces stricter
anti-slop checks on `co-focused`/`hand-written` docs, and
`conformance_matrix.py` rejects negative scenarios without `@hint` or
registered diagnostic IDs.

## Consequences & Deletions

- No duplicate Markdown inside `site/src/content/docs/`.
- No custom multi-file archive format in `conformance/`.
- No separate prose edge-case ledger alongside `conformance/`.

## Compaction Checklist

- [x] [`../writing.md`](../writing.md) documents `kind`/`craft`/`certainty` tracking and BDD scenarios
- [x] `scripts/doclint.py`, `scripts/docstatus.py`, and `scripts/conformance_matrix.py` green
- [x] `./scripts/check.sh full` passed
- [ ] `site/src/plugins/remark-castle-include.ts` supports `<Spec />` and `<Scenarios />` (lands with `site/`)
