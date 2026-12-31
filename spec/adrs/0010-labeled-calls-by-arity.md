# 0010 — Labeled Calls Determined by Declared Arity

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`

## One Decision

Call-argument labeling is determined by declared parameter count (including
any piped value): 1-parameter functions and 1-field variant or `newtype`
constructors and patterns take a single positional argument with no label,
while 2+-parameter functions and 2+-field variant constructors require labels
on every argument inside `(...)` in declaration order.

## Context & Motivation

Optional labels invite style debates and duplicate spellings, while pure
keyword arguments on 1-parameter calls (`String.trim(text: raw)`) add noise
without buying a new fact. An explicit-arg-count rule (`19.99 |> line_total(2)`
positional while `line_total(price: 19.99, quantity: 2)` is labeled) turns
piping into a loophole that bypasses labels and lets same-type binary pipes
silently swap arguments when a parameter order changes.

## Decision

1. **Declared arity governs labels:**
   - **1 declared parameter:** pass positionally with no label
     (`String.trim(raw)`).
   - **2+ declared parameters:** label every argument inside `(...)` in
     declaration order (`line_total(price: 19.99, quantity: 2)`). No mixing
     positional and labeled arguments, and no call shorthand (`f(price:)`).
2. **Pipes (`|>`):** `x |> f(...)` evaluates `x` first, binds `x` to parameter
   0 (never "first unfilled"), and checks the remaining arguments against the
   remaining parameters using the callee's **full declared arity**. So
   `xs |> List.get(index: 0)` and `totals |> List.filter_with(ctx: floor, keep: exceeds_min)`
   keep their labels; piping into a 0-parameter function or re-supplying
   parameter 0 fails with `error[castle/call-argument-error]`.
3. **Indirect calls:** calls through `fn(A, B): C` parameters are always
   positional (including when piped), because function types erase parameter
   names. This depends on the static callee kind, never on concrete target
   propagation.
4. **Variant and `newtype` constructors and patterns:** 1-field cases and
   `newtype` wrappers take a positional value with no label (`.Some(5)`,
   `.Authorized(_)`, `OrderId(42)`); field names stay on declarations for
   narrowed reads (`opt.value`, `order.payment.auth_id`). 2+-field cases
   require labels in declaration order. Constructors are not functions and
   cannot be piped into.
5. **No defaults or variadics:** functions have a fixed parameter list with no
   default values or variadic parameters.

## Against (Alternatives Considered)

- **Explicit-arg-count rule (`x |> f(y)` unlabeled):** makes piping a way to
  bypass labels on 2-parameter calls and lets same-type binary calls
  (`exceeds_min`, `String.contains`) silently swap arguments when parameters
  reorder.
- **Optional labels (positional first, then labeled):** creates multiple valid
  spellings for the same call and invites style debates.
- **Arbitrary label order:** adds permutations that complicate cold reading and
  left-to-right evaluation.
- **Required labels on 1-parameter calls:** adds ceremony that buys no fact.
- **Implicit call shorthand (`f(price, quantity)`):** visually resurrects
  positional calls without the distinct braces of record shorthand.

## 6-Question Decision Gate

1. **One decision:** derive call labeling strictly from declared parameter
   count, counting piped arguments and keeping indirect calls positional.
2. **Affected surfaces:** `spec/core/01-values.md`, `spec/core/02-types.md`,
   `spec/core/03-functions.md`, `spec/diagnostics.md`, `README.md`, and
   `conformance/core/*.castle`.
3. **Status & dependencies:** settled and compacted into `spec/core/01–03`;
   builds on ADR 0007.
4. **Failure modes:** wrong arity, missing/forbidden/unknown/duplicate or
   out-of-order labels, re-binding parameter 0 in a pipe, or piping into a
   0-parameter function fail with `error[castle/call-argument-error]`.
5. **Executable falsifier:** `conformance/core/call-missing-label-pipe-error.castle`
   and `conformance/core/call-label-on-unary-error.castle`, plus labeled
   positive scenarios (`decimal-from-int-valid.castle`,
   `pipe-and-match-valid.castle`).
6. **Surface visibility:** every direct or qualified 2+-parameter
   named-function call carries parameter labels at the call site (indirect
   calls through `fn(...)` parameters remain positional); parameter names are
   part of the public source API.

## Threat Check

No boundary impact, because parameter labeling is a compile-time source
readability rule that does not change runtime authority or isolation.

## Consequences & Deletions

- Updates existing PR 4 examples and scenarios (`README.md`, `spec/core/01–03`,
  `conformance/core/*.castle`) to label 2+-parameter calls and drop labels on
  1-field constructors/patterns.
- Avoids mixed positional/labeled calls and unlabeled 2-parameter pipes.
- Accepted costs: parameter names on 2+-parameter functions are part of the
  public source API (and the future WIT interop chapter must map kebab-case
  names, handle keywords, and define resource-handle parameter labels).

## Compaction Checklist

- [x] `spec/core/01-values.md`, `02-types.md`, `03-functions.md` updated cleanly
- [x] Consequences & Deletions only claims removing things that existed in this repo prior to this ADR (use "Avoids" / "Rules out" for rejected alternatives)
- [x] `spec/diagnostics.md` registers `call-argument-error`
- [x] `python3 scripts/conformance_matrix.py check && ./scripts/check.sh` passed

## Implementation Follow-Ups

- [ ] WIT interop chapter defining `auth-id` → `auth_id` mapping, keyword escaping, and resource handle labels
- [ ] Negative scenarios for out-of-order labels, duplicate parameter-0 pipe binding, and piping into `newtype` constructors
