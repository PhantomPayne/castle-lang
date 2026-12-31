# 0010 — Labeled Calls Determined by Declared Arity

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`
- **Compacted into:** [`spec/core/01-values.md`](../core/01-values.md), [`spec/core/02-types.md`](../core/02-types.md), [`spec/core/03-functions.md`](../core/03-functions.md), [`spec/diagnostics.md`](../diagnostics.md), [`README.md`](../../README.md)

## Decision

Call-argument labeling is determined by declared parameter count (counting any
piped value): 1-parameter functions and 1-field variant or `newtype`
constructors and patterns take a single unlabeled positional argument, while
2+-parameter functions and 2+-field variant constructors require labels on
every argument inside `(...)` in declaration order; indirect `fn(...)` calls
are always positional. Exact rules live in `spec/core/03-functions.md`.

## Why

Optional labels invite style debates and duplicate spellings, while labels on
1-parameter calls (`String.trim(s: raw)`) add noise without buying a new fact.
An explicit-arg-count rule (`19.99 |> line_total(2)` positional while
`line_total(price: 19.99, quantity: 2)` is labeled) turns piping into a
loophole that bypasses labels and lets same-type binary pipes silently swap
arguments when parameter order changes.

## Against

- **Explicit-arg-count rule (`x |> f(y)` unlabeled):** makes piping bypass
  labels on 2-parameter calls and lets same-type binary calls (`exceeds_min`,
  `String.contains`) silently swap arguments when parameters reorder.
- **Optional labels (positional first, then labeled):** creates multiple valid
  spellings for the same call and invites style debates.
- **Arbitrary label order:** adds permutations that complicate cold reading and
  left-to-right evaluation.
- **Required labels on 1-parameter calls:** adds ceremony that buys no fact.
- **Implicit call shorthand (`f(price, quantity)`):** visually resurrects
  positional calls without the distinct braces of record shorthand.

## Consequences & Costs

- One canonical call spelling per arity: 1-parameter calls stay concise without
  labels, while 2+-parameter calls and pipes keep argument roles explicit at
  the call site.
- Updates `README.md` examples to label 2+-parameter calls and drop labels on
  1-field constructors.
- Accepted costs: parameter names on 2+-parameter functions are part of the
  public source API (the WIT interop chapter must map kebab-case names, handle
  keywords, and define resource-handle parameter labels).

## Threat Check

No boundary impact, because parameter labeling is a compile-time source
readability rule that does not change runtime authority or isolation.
