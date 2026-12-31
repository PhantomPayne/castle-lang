# 0013 — Forbid Recursive Data Types in Core

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`

## One Decision

Core Castle forbids recursive data type definitions — directly or indirectly
through other declarations or generic type arguments
(`error[castle/recursive-data-type]`).

## Context & Motivation

Recursive data types complicate three parts of Castle's baseline simultaneously:
total structural `==` and `Debug` (ADR 0005, which otherwise risk unbounded
stack depth), generic monomorphization (such as non-terminating
`Nest<List<T>>`), and WebAssembly Component Model WIT boundaries (which forbid
recursive types).

Because disallowing recursion is strictly reversible later without breaking
existing code, core bans it up front until a proper finite-value inhabitation
rule is designed.

## Decision

1. **No recursive data types:** a `record`, `variant`, or `newtype` may not
   refer to itself directly or indirectly through another declaration or
   generic type argument (`error[castle/recursive-data-type]`).
2. **Future relaxation path:** when recursion is reconsidered, accept or reject
   types based on whether a finite value exists rather than crudely checking
   only for indirection through `List`/`Option`/`Map` (which would wrongly
   reject finite recursive variants such as expression trees).

## Against (Alternatives Considered)

- **Allowing all recursive types in core:** complicates structural equality
  stack bounds, risks non-terminating generic instantiation, and breaks 1-to-1
  WIT mapping.
- **Allowing recursion only through `List`/`Option`/`Map`:** still exposes
  deeply nested equality/WIT issues while arbitrarily rejecting valid finite
  types such as `variant Expr { Num(value: Int), Add(left: Expr, right: Expr) }`.

## 6-Question Decision Gate

1. **One decision:** reject direct and indirect recursive data types in core.
2. **Affected surfaces:** `spec/core/02-types.md`, `spec/diagnostics.md`, and
   `conformance/core/recursive-data-type-error.castle`.
3. **Status & dependencies:** settled and compacted into `spec/core/02-types.md`.
4. **Failure modes:** declaring a self-referential `record`, `variant`, or
   `newtype` fails typechecking with `error[castle/recursive-data-type]`.
5. **Executable falsifier:** `conformance/core/recursive-data-type-error.castle`.
6. **Surface visibility:** every core data type is finite and non-recursive,
   keeping structural `==` and WIT mapping bounded.

## Threat Check

No boundary impact, because forbidding recursive data types strictly narrows
the accepted type graph and avoids stack-depth hazards in equality checking.

## Consequences & Deletions

- Avoids recursive type layouts, infinite generic instantiation, and WIT
  recursion mismatches (none existed in `castle2` prior to this ADR).
- Accepted costs: tree- and graph-shaped domain structures cannot be expressed
  as directly recursive `variant` or `record` types in core (use indexed flat
  collections such as `List` with integer indices).

## Compaction Checklist

- [x] `spec/core/02-types.md` states the recursive data-type ban
- [x] Consequences & Deletions only claims removing things that existed in this repo prior to this ADR (use "Avoids" / "Rules out" for rejected alternatives)
- [x] `spec/diagnostics.md` registers `recursive-data-type`
- [x] `conformance/core/recursive-data-type-error.castle` added
- [x] `python3 scripts/conformance_matrix.py check && ./scripts/check.sh` passed

## Implementation Follow-Ups

- [ ] Future ADR when lifting recursion with a finite-value inhabitation test
