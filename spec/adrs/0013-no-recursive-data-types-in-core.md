# 0013 — Forbid Recursive Data Types in Core

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`
- **Compacted into:** [`spec/core/02-types.md`](../core/02-types.md), [`spec/diagnostics.md`](../diagnostics.md)

## Decision

Core Castle forbids recursive data type definitions — directly or indirectly
through other declarations or generic type arguments. If recursion is
reconsidered later, accept or reject types by finite-value inhabitation rather
than only checking indirection through `List`/`Option`/`Map` (which would
wrongly reject finite recursive variants such as expression trees). Exact rule
lives in `spec/core/02-types.md`.

## Why

Recursive data types complicate three parts of Castle's baseline
simultaneously: total structural `==` and `Debug` (ADR 0005, which otherwise
risk unbounded stack depth), generic monomorphization (such as non-terminating
`Nest<List<T>>`), and WebAssembly Component Model WIT boundaries (which forbid
recursive types). Disallowing recursion is strictly reversible later without
breaking existing code.

## Against

- **Allowing all recursive types in core:** complicates structural equality
  stack bounds, risks non-terminating generic instantiation, and breaks 1-to-1
  WIT mapping.
- **Allowing recursion only through `List`/`Option`/`Map`:** still exposes
  deeply nested equality/WIT issues while arbitrarily rejecting valid finite
  types such as `variant Expr { Num(value: Int), Add(left: Expr, right: Expr) }`.

## Consequences & Costs

- Keeps core data layouts, structural `==`, generic instantiation, and WIT
  mapping finite.
- Accepted costs: tree- and graph-shaped domain structures cannot be expressed
  as directly recursive `variant` or `record` types in core (use indexed flat
  collections such as `List` with integer indices).

## Threat Check

No boundary impact, because forbidding recursive data types strictly narrows
the accepted type graph and avoids stack-depth hazards in equality checking.
