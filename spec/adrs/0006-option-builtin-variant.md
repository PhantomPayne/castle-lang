# 0006 — `Option<T>` as a Built-In Two-Case Variant

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`

## One Decision

Optional values use one built-in 2-case nominal variant `Option<T>` with cases
`.Some(value: T)` and `.None`, mapping 1-to-1 to WIT `option<T>` with no type
flattening, no implicit `T` → `Option<T>` lift, no `T?` syntax, no `T | None`
union, and no `Option`-only `if let` or `some`/`none` keywords; `?.` drills
record fields and joins one `Option` layer per step, and `or` supplies lazy
fallbacks.

## Context & Motivation

Nullable syntax (`T?`) loads a "null vs non-null" mental model where nested
optionals (`T??`) feel nonsensical and where slapping `?` onto a field feels
cheaper than declaring a domain `variant` that distinguishes multiple reasons
for absence (such as `Found`, `Deleted`, and `NotFound`).

At the same time, flattening `T??` to `T?` diverges from WIT `option<T>`,
conflates an absent `Map` key with a stored `.None` value, and breaks generic
helpers like `unwrap_or<T>`.

## Decision

1. **Ordinary 2-case variant:** `Option<T>` is declared conceptually as
   `variant Option<T> { Some(value: T), None }`. It maps 1-to-1 to WIT
   `option<T>`.
2. **No type flattening and no implicit lift:** `Option<Option<T>>` stays
   distinct from `Option<T>`, so `List<Option<Int>>` and
   `Map<String, Option<Int>>` work cleanly with zero special generic rules.
   Passing `5` where `Option<Int>` is expected fails compilation; write
   `.Some(5)` with no label (matching ADR 0010), or `Option.Some(5)` when no
   expected type is known.
3. **No `T?`, `T | None`, `some`/`none`, or `if let`:** `Option<T>` shares
   `.Upper` construction, `match`, and universal `is .Case` / `is .Case(v)`
   narrowing (ADR 0009) with every other `variant`.
4. **Optional chaining (`?.`) joins one layer per step:** `e?.f` traverses
   record fields only. If `e` has type `Option<R>` and field `f` has type `F`,
   `e?.f` yields `Option<G>` when `F` is `Option<G>` and `Option<F>` otherwise
   (inside generic code, an unresolved `T` counts as non-`Option`). `?.` is a
   compile error on non-`Option` receivers and on `Option<Option<R>>`
   (`error[castle/invalid-optional-chain]`). It applies per step, so `a?.b.c` fails
   if `a?.b` is an `Option`.
5. **Fallback operator (`or`):** Lazy and right-associative, sitting directly
   below `|>` and above comparisons, `&&`, and `||` (ADR 0011). For
   `lhs: Option<T>`, `rhs` has type `T` or `Never` (yielding `T`), so
   `a or b or "anon"` parses as `a or (b or "anon")` with no
   `Option<Option<T>> or .None` ambiguity. `Bool` on the LHS fails
   (`error[castle/invalid-or-operand]`, suggesting `||`). A `|>` to the right of `or`
   in the same chain requires parentheses (`error[castle/or-pipe-precedence]`), while
   `m |> Map.get(key: "k") or "x"` is valid.

## Against (Alternatives Considered)

- **`T?` nullable shorthand:** invites the "double null" confusion and makes
  optional fields feel lighter than explicit domain variants.
- **`T | None` union spelling:** implies general anonymous structural unions
  (`User | Deleted | None`) that Castle intentionally rejects for nominal
  exhaustiveness and WIT compatibility.
- **Flattening `T??` to `T?`:** breaks WIT `option<option<T>>`, conflates
  missing keys with stored `.None` values in `Map<K, Option<V>>`, and blocks
  generic `Option` unwrapping.
- **Banning `Option` as a type argument (`List<Option<Int>>`):** pushes
  nullable JSON/SQL arrays into boilerplate wrapper variants.
- **Modeling presence as a compile-time predicate:** compile-time content
  predicates refine an existing runtime value; absence needs a runtime
  discriminant bit, not an erased check.

## 6-Question Decision Gate

1. **One decision:** represent optional values strictly as the built-in 2-case
   variant `Option<T>` (`.Some(value: T)` / `.None`) with `?.` joining record
   field chains and lazy `or` fallbacks.
2. **Affected surfaces:** `spec/core/02-types.md`, `spec/core/01-values.md`,
   `spec/diagnostics.md`, and `conformance/core/option-chain-join.castle`.
3. **Status & dependencies:** settled and compacted into
   `spec/core/02-types.md`; pairs with ADR 0009 for `is .Some(v)` narrowing.
4. **Failure modes:** chaining `?.` on non-`Option` or `Option<Option<R>>`
   fails with `error[castle/invalid-optional-chain]`; `or` on `Bool` fails with
   `error[castle/invalid-or-operand]`; an unparenthesized `|>` to the right of `or` in
   the same chain fails with `error[castle/or-pipe-precedence]`; bare `.Some(5)`
   without an expected type fails with `error[castle/untyped-leading-dot]`.
5. **Executable falsifier:** `conformance/core/option-chain-join.castle`
   verifying `user?.profile?.name` joins `Option<Profile>` cleanly, plus
   negative tests for `invalid-optional-chain`, `invalid-or-operand`, and
   `or-pipe-precedence`.
6. **Surface visibility:** maps 1-to-1 to WIT `option<T>`; no hidden implicit
   lifts or flattening rules.

## Threat Check

No boundary impact, because `Option<T>` maps 1-to-1 to WIT `option<T>` without
introducing new authority or weakening type boundaries.

## Consequences & Deletions

- Avoids `T?`, `some`/`none` keywords, implicit `T → T?` lift, `if let`, and
  flattening/generic-optional special errors (none existed in `castle2` prior
  to this ADR).
- Gives `Option<T>` the same visual weight as custom domain `variant`s while
  keeping `user?.profile?.name or "anon"` ergonomic for genuinely optional
  data.
- Accepted costs: constructing an optional writes `.Some(v)` or `.None`;
  `Option<Option<T>>` can appear when putting `Option<T>` inside generic
  containers like `Map<K, Option<T>>`.

## Compaction Checklist

- [x] `spec/core/02-types.md` defines `Option<T>`, `?.` join semantics, and `or`
- [x] `spec/diagnostics.md` registers `invalid-optional-chain`, `invalid-or-operand`, `or-pipe-precedence`, and `untyped-leading-dot`
- [x] `conformance/core/option-chain-join.castle` added
- [x] `python3 scripts/conformance_matrix.py check && ./scripts/check.sh` passed

## Implementation Follow-Ups

- [ ] Negative scenarios for `Option<Option<R>>` chaining, `invalid-or-operand`, and `or-pipe-precedence`
