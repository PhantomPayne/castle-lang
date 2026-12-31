# 0007 — Plain Functions and `|>` Pipes (No Methods or Type-Attached `impl` Blocks)

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`
- **Compacted into:** [`spec/core/03-functions.md`](../core/03-functions.md), [`spec/core/01-values.md`](../core/01-values.md), [`spec/diagnostics.md`](../diagnostics.md), [`README.md`](../../README.md)

## Decision

Castle has no methods, no type-attached `impl` blocks, no `self` receiver
parameter, and no extension methods; all callable logic is plain named
functions called directly or chained with `|>` (binding param 0, RHS always a
call), and `.` strictly means record field access or qualified lookup. Exact
rules and casing live in `spec/core/03-functions.md`.

## Why

Method syntax creates two call spellings (`x.m(a)` vs `x |> f(a)`), drags in
`impl` blocks and `self` receiver rules, and hits the extension-method wall
where built-in helpers use dot syntax while user-defined helpers cannot. With
Castle's focus on one obvious spelling, minimal context-window size, and
inspectable named symbols (ADR 0002), plain functions paired with `|>` compose
standard library and user helpers uniformly.

## Against

- **Inherent `impl` methods plus `|>`:** gives left-to-right chaining inside
  boolean guards (`email.trim().contains("@")`), but maintains two call
  spellings, requires `impl`/`self`, and still blocks dot-calling user helpers
  without extension methods.
- **Per-entry extension methods:** solves the dot-call wall at the cost of
  complex import rules, shadowing checks, and ambiguity diagnostics.
- **Unrestricted UFCS (`x.f(a)` ≡ `f(x, a)`):** collides on common names
  (`len`, `map`, `get`) unless Castle adds type-directed overloading, and
  duplicates `|>`.

## Consequences & Costs

- Removes `self: Order` from the illustrative example in `README.md` (using
  explicit root naming: `given order.payment is .Authorized becomes .Captured`).
- No type-attached `impl` blocks, method-resolution fallback, or
  extension-method import rules in `castlec`; standard library helpers and user
  helpers compose identically in `|>` chains.
- Accepted costs: short inline conditions write nested qualified calls (e.g.,
  `String.contains(text: String.trim(email), needle: "@")`) instead of
  dot-chains; transition clauses name the root parameter; configured or
  stateful `provides` adapters cannot rely on `self` or closures and will need
  explicit wiring design in the capabilities chapter.

## Threat Check

No boundary impact, because ruling out methods simplifies static call
resolution and reinforces `finite-call-targets`.
