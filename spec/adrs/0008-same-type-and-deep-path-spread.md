# 0008 — Same-Type and Deep-Path Record Spread (No Cross-Type Spread)

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`

## One Decision

Record update literals allow **same-type spread**
(`Order { ...order, status: .Shipped }`) and **deep-path spread**
(`Config { ...cfg, db.pool.size: 20 }`), and rule out **cross-type spread**
(`PublicProfile { ...user }`), with single-evaluation bases, prefix-grouped
desugaring, record-only path traversal, and deadness checked over written leaf
paths.

## Context & Motivation

Because Castle values are immutable with no field assignment, updating a field
two or three levels deep without deep-path spread forces verbose nested record
literals. At the same time, cross-type spread creates a silent review bug:
adding a field (such as `ssn`) to a target DTO causes every existing
`AuditPayload { ...user }` to copy `user.ssn` with zero diff at the call site.

Ruling out cross-type spread is also strictly reversible later without
breaking existing code.

## Decision

1. **Same-type spread only:** The spread source must have the exact same
   nominal record type and type arguments as the constructed record
   (`error[castle/cross-type-spread]`).
2. **Single spread, placed first:** A record update literal allows at most one
   spread entry, placed before field and path overrides
   (`error[castle/spread-must-be-first]`).
3. **Evaluate base once, group paths by prefix:** The base expression
   evaluates exactly once before overrides. Multiple paths under the same
   prefix (such as `db.pool.size: 20` and `db.pool.max: 40`) group before
   desugaring into nested same-type spreads so no update is lost.
4. **Record fields only:** Deep-path traversal walks record fields only;
   traversing `Option<R>`, variant payloads, or `newtype` `.value` fails at
   compile time (`error[castle/invalid-spread-path]`).
5. **No duplicates, overlaps, or dead spreads:** Duplicate fields
   (`error[castle/duplicate-field]`), overlapping paths such as `db:` alongside
   `db.pool.size:` (`error[castle/overlapping-spread-path]`), and a spread that leaves
   no surviving field outside the written leaf paths (`error[castle/dead-spread]`) are
   compile errors. Deadness is checked over the written leaf paths of the
   spread the user wrote (not over intermediate desugared inner spreads).
6. **Refinement invalidation:** Rebuilding a field drops content refinements
   on the rebuilt path (forcing re-validation when a field requires refined
   input).

## Against (Alternatives Considered)

- **Cross-type spread (`B { ...a }`):** saves DTO mapping lines, but hides new
  copied fields from PR diffs.
- **Shallow-only spread:** keeps the compiler slightly smaller, but makes
  updating nested immutable configs and aggregates painful to write and read.
- **Mutable field assignment:** breaks Castle's immutable-value baseline and
  path-narrowing soundness.

## 6-Question Decision Gate

1. **One decision:** permit same-type and deep-path spread with strict
   prefix-grouped single-eval rules; forbid cross-type spread.
2. **Affected surfaces:** `spec/core/02-types.md`, `spec/diagnostics.md`,
   `conformance/core/cross-type-spread-error.castle`, and
   `conformance/core/deep-spread-valid.castle`.
3. **Status & dependencies:** settled and compacted into
   `spec/core/02-types.md`.
4. **Failure modes:** cross-type spread, misplaced/multiple spreads, non-record
   path steps, duplicate fields, overlapping paths, and dead overrides all fail
   at compile time with named error slugs.
5. **Executable falsifier:** `conformance/core/deep-spread-valid.castle`
   verifying prefix-grouped updates and preserved untouched fields, plus
   `conformance/core/cross-type-spread-error.castle` rejecting cross-type
   spread.
6. **Surface visibility:** every cross-type copy is written explicitly at the
   call site.

## Threat Check

```text
Claims affected: none yet (supports future privacy flow review and state-transition enforcement)
New authority or data exposure: none (avoids silent cross-type field copying in DTO literals)
Who could exploit it, and what they control: PR or agent adding a sensitive field to a target DTO hoping existing spreads copy it silently, or bypassing a future transition by updating a lifecycle field directly
Change to trusted code (TCB): none
Disposition and owner: rule out cross-type copying structurally in castlec; future state-transition rules can inspect direct field writes via compiler tables
Falsifier (Specified | Executable | Verified): Specified
```

## Consequences & Deletions

- Avoids cross-type spread matching (which did not exist in `castle2` prior to
  this ADR).
- Keeps nested immutable record updates concise and single-evaluation.
- Accepted costs: DTO conversions list each copied field explicitly.

## Compaction Checklist

- [x] `spec/core/02-types.md` specifies same-type spread, deep-path grouping, single-eval base, and leaf-path deadness
- [x] `spec/diagnostics.md` registers all spread error slugs
- [x] `conformance/core/cross-type-spread-error.castle` and `deep-spread-valid.castle` added
- [x] `python3 scripts/conformance_matrix.py check && ./scripts/check.sh` passed

## Implementation Follow-Ups

- [ ] Negative scenarios for `overlapping-spread-path`, `invalid-spread-path`, `dead-spread`, and `spread-must-be-first`
- [ ] State-transition and tables chapters defining per-path field-write facts
