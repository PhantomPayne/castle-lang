# 0012 — Local Type Inference Without Call-Site Type Arguments

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`
- **Compacted into:** [`spec/core/02-types.md`](../core/02-types.md), [`spec/core/03-functions.md`](../core/03-functions.md), [`spec/diagnostics.md`](../diagnostics.md)

## Decision

Castle omits explicit call-site `<T>` type-argument syntax and computes every
expression's type locally from its syntax, operands, and expected type (never
from later statements). Exact inference rules live in `spec/core/03-functions.md`.

## Why

Call-site `<T>` syntax introduces the classic `f(a < b, c > (d))` parsing
ambiguity, while whole-function Hindley-Milner inference produces non-local
error messages and lets a line near the bottom of a function silently alter the
type of an empty list near the top. Local bidirectional inference keeps parsing
LL-friendly and makes every type readable cold.

## Against

- **Explicit call-site `<T>` syntax (`Map.empty<String, Int>()`):** invites
  `f(a < b, c > (d))` grammar ambiguity when a `let` annotation
  (`let m: Map<String, Int> = Map.empty()`) already works cleanly.
- **Whole-function Hindley-Milner inference:** lets distant later statements
  change the inferred type of earlier expressions and obscures where to fix
  type errors.

## Consequences & Costs

- Keeps the parser LL-friendly without call-site `<T>` syntax and keeps type
  errors local to the offending expression.
- Accepted costs: ambiguous empty containers (`let xs = []`,
  `let m = Map.empty()`) require a `let` type annotation.

## Threat Check

No boundary impact, because local type inference is a compile-time checking
rule that introduces no new runtime authority or isolation surface.
