# 0006 — `Option<T>` as a Built-In Two-Case Variant

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`
- **Compacted into:** [`spec/core/02-types.md`](../core/02-types.md), [`spec/core/01-values.md`](../core/01-values.md), [`spec/diagnostics.md`](../diagnostics.md)

## Decision

Optional values use the built-in 2-case nominal variant `Option<T>`
(`.Some(value: T)` | `.None`), mapping 1-to-1 to WIT `option<T>` with no type
flattening, no implicit lift, no `T?`, no `T | None`, and no `Option`-only
`if let` or `some`/`none` keywords; `?.` drills record fields and joins one
`Option` layer per step, and `or` supplies lazy fallbacks. Exact rules live in
`spec/core/02-types.md`.

## Why

Nullable syntax (`T?`) encourages a "null vs non-null" mental model where
`T??` feels nonsensical and where slapping `?` onto a field feels cheaper than
declaring a domain `variant` that distinguishes multiple reasons for absence
(such as `Found`, `Deleted`, and `NotFound`). Meanwhile, flattening `T??` to
`T?` diverges from WIT `option<T>`, conflates an absent `Map` key with a
stored `.None`, and breaks generic helpers.

## Against

- **`T?` nullable shorthand:** invites "double null" confusion and makes
  optional fields feel lighter than explicit domain variants.
- **`T | None` union spelling:** implies general anonymous structural unions
  (`User | Deleted | None`) that Castle rejects for nominal exhaustiveness and
  WIT compatibility.
- **Flattening `T??` to `T?`:** breaks WIT `option<option<T>>`, conflates
  missing keys with stored `.None` values in `Map<K, Option<V>>`, and blocks
  generic `Option` unwrapping.
- **Banning `Option` as a type argument (`List<Option<Int>>`):** pushes
  nullable JSON/SQL arrays into boilerplate wrapper variants.
- **Modeling presence as a compile-time predicate:** compile-time content
  predicates refine an existing runtime value; absence needs a runtime
  discriminant bit, not an erased check.

## Consequences & Costs

- `Option<T>` reuses `.Upper` construction, `match`, and `is` narrowing with
  no separate nullable type syntax, implicit lifts, or flattening rules in
  `castlec`.
- Gives `Option<T>` the same visual weight as custom domain `variant`s while
  keeping `user?.profile?.name or "anon"` ergonomic for genuinely optional
  data.
- Accepted costs: constructing an optional writes `.Some(v)` or `.None`;
  `Option<Option<T>>` can appear when placing `Option<T>` inside generic
  containers such as `Map<K, Option<T>>`.

## Threat Check

No boundary impact, because `Option<T>` maps 1-to-1 to WIT `option<T>` without
introducing new authority or weakening type boundaries.
