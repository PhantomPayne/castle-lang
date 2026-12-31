# 0008 — Same-Type and Deep-Path Record Spread (No Cross-Type Spread)

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`
- **Compacted into:** [`spec/core/02-types.md`](../core/02-types.md), [`spec/diagnostics.md`](../diagnostics.md)

## Decision

Record update literals allow same-type spread and deep-path dotted spread
(single-evaluation base, prefix-grouped desugaring, record-only traversal,
deadness checked over written leaf paths), and forbid cross-type spread. Exact
rules live in `spec/core/02-types.md`.

## Why

Because Castle values are immutable with no field assignment, updating a field
two or three levels deep without deep-path spread forces verbose nested record
literals. Meanwhile, cross-type spread creates a silent review bug: adding a
field (such as `ssn`) to a target DTO causes every existing
`AuditPayload { ...user }` to copy `user.ssn` with zero diff at the call site.
Forbidding cross-type spread is also strictly reversible later without
breaking existing code.

## Against

- **Cross-type spread (`B { ...a }`):** saves DTO mapping lines, but hides new
  copied fields from PR diffs.
- **Shallow-only spread:** keeps the compiler slightly smaller, but makes
  updating nested immutable configs and aggregates painful to write and read.
- **Mutable field assignment:** breaks Castle's immutable-value baseline and
  path-narrowing soundness.

## Consequences & Costs

- Nested immutable record updates stay concise and single-evaluation, while
  every cross-type field copy is written explicitly at the call site.
- Accepted costs: DTO conversions list each copied field explicitly.

## Threat Check

```text
Claims affected: none yet (supports privacy flow review and state-transition enforcement)
New authority or data exposure: none (prevents silent cross-type field copying in DTO literals)
Who could exploit it, and what they control: PR or agent adding a sensitive field to a target DTO hoping existing spreads copy it silently, or bypassing a transition by updating a lifecycle field directly
Change to trusted code (TCB): none
Disposition and owner: rule out cross-type copying structurally in castlec; state-transition rules can inspect direct field writes via compiler tables
Falsifier (Specified | Executable | Verified): Specified
```
