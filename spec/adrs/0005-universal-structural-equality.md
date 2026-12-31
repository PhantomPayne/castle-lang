# 0005 — Universal Structural Equality (No Overrides, Tooling-Only `Debug`)

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`

## One Decision

Every Castle **data type** (a closed set excluding future WIT resources and
handles) provides built-in structural `==`/`!=`, `Map`-key / `Set`-element
membership (with no user-facing `Hash` method), and tooling/test `Debug`
formatting — with no user overrides, no `derive(...)`, and no `omit(...)`.

## Context & Motivation

Allowing custom equality, hashing, and derivation exclusions forces a large
trait/bound surface (`Eq`, `Hash`, `derive(...)`, `omit(...)`), lets buggy
overrides break `Map` invariants, and makes query pushdown distrust `==`.

Once `Float` is finite and canonicalized and `Decimal` scale is unobservable
(ADR 0004), every plain data value admits a sound, total structural equality
and formatting relation.

## Decision

1. **Data-type set closed by kind:** Any type built from primitives (`Bool`,
   `Int`, `Decimal`, `Float`, `String`, `Bytes`, `Void`, `Never`), `Option<T>`,
   `List<T>`, `Map<K, V>`, `Set<T>`, `record`, `variant`, and `newtype` over
   data types (so future stdlib nominal value types such as `Date`, `Instant`,
   and `Duration` automatically participate). Unbounded generic type
   parameters require data-type arguments (`error[castle/non-data-type-arg]`),
   keeping future WIT resources/handles outside `==`.
2. **Universal `==` / `!=`:** Compares values structurally by type and field
   values. `Decimal` compares normalized values (`1.0 == 1.00`), `Float`
   compares canonicalized values (`-0.0` is `+0.0`), `{} == {}` is `true`
   (for `Void`), and `Map`/`Set` equality ignores insertion order (while
   iteration preserves insertion order).
3. **Internal hashing:** Any data type may serve as a `Map` key or `Set`
   element. Castle exposes no user-facing `Hash` method and freezes no hash
   algorithm.
4. **Tooling-only `Debug`:** Built-in `Debug` formatting is restricted to test
   and diagnostic tooling, not production string formatting or interpolation.
5. **No overrides or derivation syntax:** Castle rules out `derive(...)`,
   `omit(...)`, and custom `eq`/`hash`/`debug` hooks.
6. **Query adapter obligation:** SQL and structured query adapters must
   preserve Castle equality semantics (including collations and `NULL`
   handling) rather than assuming raw SQL `=` matches blindly.

## Against (Alternatives Considered)

- **User-overridable `Eq`/`Hash` interfaces and `derive(...)` / `omit(...)`:**
  expands the type-system and bound surface substantially, risks inconsistent
  `Eq`/`Hash` implementations, and forces query planners to treat `==` as
  opaque user code.
- **Exposing a user-facing `Hash` function:** freezes the hash algorithm
  across compiler versions and targets for no everyday application benefit.
- **Making `Debug` a general production stringifier:** turns every record —
  including future sensitive fields — into an effortless disclosure path
  inside application code.

## 6-Question Decision Gate

1. **One decision:** provide universal structural `==`, internal `Map`/`Set`
   membership, and tooling-only `Debug` on the closed data-type set with no
   overrides.
2. **Affected surfaces:** `spec/core/02-types.md`, `spec/diagnostics.md`, and
   future privacy, WIT resources, and query chapters.
3. **Status & dependencies:** settled and compacted into `spec/core/02-types.md`;
   depends on finite canonicalized `Float` and normalized `Decimal` from
   ADR 0004.
4. **Failure modes:** instantiating an unbounded data-type parameter with a
   non-data type (such as a future WIT resource) fails at compile time with
   `error[castle/non-data-type-arg]`.
5. **Executable falsifier:** conformance tests covering structural equality
   across records, variants, normalized `Decimal`, canonicalized `Float`,
   order-insensitive `Map`/`Set` equality, and `non-data-type-arg` rejection
   once resources land.
6. **Surface visibility:** avoids `derive(...)`, `omit(...)`, and `Eq`/`Hash`
   bounds in source and compiler tables; `Debug` stays out of production
   interpolation.

## Threat Check

```text
Claims affected: none yet (prepares privacy/disclosure rules in a future spec chapter)
New authority or data exposure: universal Debug can disclose field contents if used as a production stringifier once sensitive fields exist
Who could exploit it, and what they control: guest code or PR passing a record containing sensitive fields into Debug output or logs
Change to trusted code (TCB): none
Disposition and owner: limit Debug strictly to test and diagnostic tooling in core; the future privacy pillar will redact sensitive fields by type and flag records containing sensitive fields at sinks
Falsifier (Specified | Executable | Verified): Specified
```

## Consequences & Deletions

- Avoids `derive(...)`, `omit(...)`, user-facing `Hash`, and `Eq`/`Hash`
  generic bounds (none existed in `castle2` prior to this ADR).
- Rules out custom equality overrides that break query-adapter reasoning.
- Keeps future WIT resources/handles cleanly outside structural equality.
- Accepted costs: types needing custom logical equality (for example, case-
  insensitive strings) normalize values at construction or compare via a named
  helper; `Map`/`Set` equality ignores order even though iteration preserves
  insertion order; privacy redaction must operate by type when sensitivity
  markers land.

## Compaction Checklist

- [x] `spec/core/02-types.md` defines the kind-closed data-type set, structural `==`, order-insensitive `Map`/`Set` equality, and tooling-only `Debug`
- [x] `spec/diagnostics.md` registers `non-data-type-arg`
- [x] `python3 scripts/conformance_matrix.py check && ./scripts/check.sh` passed

## Implementation Follow-Ups

- [ ] Privacy chapter defining type-based redaction for `Debug` and sink checks on records containing sensitive fields
- [ ] Query adapter tests verifying collation and `NULL` handling preserve Castle equality
