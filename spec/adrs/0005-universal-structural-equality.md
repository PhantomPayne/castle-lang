# 0005 — Universal Structural Equality (No Overrides, Tooling-Only `Debug`)

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`
- **Compacted into:** [`spec/core/02-types.md`](../core/02-types.md), [`spec/diagnostics.md`](../diagnostics.md)

## Decision

Every Castle **data type** (a kind-closed set excluding WIT resources and
handles) provides built-in structural `==`/`!=`, `Map`-key / `Set`-element
membership (with no user-facing `Hash` method), and tooling/test `Debug`
formatting — with no user overrides, no `derive(...)`, and no `omit(...)`.
Exact rules and query-adapter obligations live in `spec/core/02-types.md`.

## Why

Allowing custom equality, hashing, and derivation exclusions forces a large
trait/bound surface (`Eq`, `Hash`, `derive(...)`, `omit(...)`), lets buggy
overrides break `Map` invariants, and makes query pushdown distrust `==`. Once
`Float` is finite and canonicalized and `Decimal` scale is unobservable
(ADR 0004), every plain data value admits a sound, total structural equality
and formatting relation.

## Against

- **User-overridable `Eq`/`Hash` interfaces and `derive(...)` / `omit(...)`:**
  expands the type-system and bound surface, risks inconsistent `Eq`/`Hash`
  implementations, and forces query planners to treat `==` as opaque user code.
- **Exposing a user-facing `Hash` function:** freezes the hash algorithm
  across compiler versions and targets for no everyday application benefit.
- **Making `Debug` a general production stringifier:** turns every record —
  including sensitive fields — into an effortless disclosure path inside
  application code.

## Consequences & Costs

- No `derive(...)`, `omit(...)`, user-facing `Hash`, or `Eq`/`Hash` trait
  bounds in `castlec`.
- Query adapters can reason about `==` without opaque user overrides (and must
  preserve Castle equality semantics across collations and `NULL`), while WIT
  resources/handles stay outside structural equality.
- Accepted costs: types needing custom logical equality (such as
  case-insensitive strings) normalize at construction or compare via a named
  helper; `Map`/`Set` equality ignores order even though iteration preserves
  insertion order; privacy redaction must operate by type when sensitivity
  markers land.

## Threat Check

```text
Claims affected: none yet (prepares privacy/disclosure rules in a future spec chapter)
New authority or data exposure: universal Debug can disclose field contents if used as a production stringifier once sensitive fields exist
Who could exploit it, and what they control: guest code or PR passing a record containing sensitive fields into Debug output or logs
Change to trusted code (TCB): none
Disposition and owner: limit Debug strictly to test and diagnostic tooling in core; the privacy pillar will redact sensitive fields by type and flag records containing sensitive fields at sinks
Falsifier (Specified | Executable | Verified): Specified
```
