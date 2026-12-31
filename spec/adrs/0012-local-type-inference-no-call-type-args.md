# 0012 — Local Type Inference Without Call-Site Type Arguments

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`

## One Decision

Castle omits explicit call-site `<T>` type-argument syntax and computes every
expression's type locally from its syntax, operands, and expected type (never
from later statements); unsolved type parameters fail with
`error[castle/type-annotation-required]`.

## Context & Motivation

Call-site `<T>` syntax introduces the classic `f(a < b, c > (d))` parsing
ambiguity, while whole-function Hindley-Milner inference produces non-local
error messages and lets a line near the bottom of a function silently alter the
type of an empty list near the top. Local bidirectional inference keeps parsing
LL-friendly and makes every type readable cold.

## Decision

1. **No call-site `<T>` syntax:** generic functions rely on argument and
   expected-type inference; annotate the enclosing `let` binding when a type
   parameter remains unsolved (`error[castle/type-annotation-required]`).
2. **Local information only:** an expression's type depends strictly on its
   own syntax, its operands, and the expected type supplied by its immediate
   context — never on later statements.
3. **Two-phase argument solving:** arguments that need an expected type (such
   as `[]` or `.None`) are solved after concrete arguments, so
   `List.push(items: [], value: 1)` resolves `List<Int>`.
4. **Bidirectional `==` / `!=`:** either operand may supply the expected type
   for the other (so `order.payment == .Pending` resolves `.Pending`).
5. **First complete member:** without an expected type, `if`/`match` branches
   and list literals take their expected type from the first element or arm
   with a complete type.
6. **`Never` is never inferred:** `Never` is never chosen to solve a generic
   type parameter; `Option<Never>` does not fit `Option<Int>`.

## Against (Alternatives Considered)

- **Explicit call-site `<T>` syntax (`Map.empty<String, Int>()`):** invites
  `f(a < b, c > (d))` grammar ambiguity when a `let` annotation
  (`let m: Map<String, Int> = Map.empty()`) already works cleanly.
- **Whole-function Hindley-Milner inference:** lets distant later statements
  change the inferred type of earlier expressions and obscures where to fix
  type errors.

## 6-Question Decision Gate

1. **One decision:** adopt local bidirectional type inference without call-site
   `<T>` syntax.
2. **Affected surfaces:** `spec/core/02-types.md`, `spec/core/03-functions.md`,
   and `spec/diagnostics.md`.
3. **Status & dependencies:** settled and compacted into `spec/core/02-types.md`
   and `03-functions.md`.
4. **Failure modes:** unsolved type parameters fail locally with
   `error[castle/type-annotation-required]`.
5. **Executable falsifier:** future typechecker conformance tests for
   `let xs = []` failing with `type-annotation-required`,
   `List.push(items: [], value: 1)` passing, and `order.payment == .Pending`
   passing.
6. **Surface visibility:** keeps types explicit at ambiguous bindings with no
   call-site turbofish or angle-bracket syntax.

## Threat Check

No boundary impact, because local type inference is a compile-time checking
rule that introduces no new runtime authority or isolation surface.

## Consequences & Deletions

- Avoids call-site `<T>` parsing ambiguity and non-local inference errors
  (neither existed in `castle2` prior to this ADR).
- Accepted costs: ambiguous empty containers (`let xs = []`,
  `let m = Map.empty()`) require a `let` type annotation.

## Compaction Checklist

- [x] `spec/core/02-types.md` and `03-functions.md` updated cleanly
- [x] Consequences & Deletions only claims removing things that existed in this repo prior to this ADR (use "Avoids" / "Rules out" for rejected alternatives)
- [x] `spec/diagnostics.md` registers `type-annotation-required`
- [x] `python3 scripts/conformance_matrix.py check && ./scripts/check.sh` passed

## Implementation Follow-Ups

- [ ] Conformance scenarios for `type-annotation-required`, two-phase `List.push`, and bidirectional `==`
