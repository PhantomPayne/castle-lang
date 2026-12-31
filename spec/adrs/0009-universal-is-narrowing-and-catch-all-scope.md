# 0009 — Universal `is .Case` Narrowing and Catch-All Scope

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`

## One Decision

Castle scopes its catch-all ban explicitly to `match` and error-handling
(`catch`), and provides universal `is .Case` / `is .Case(v)` single-case
testing and path narrowing across all closed variants (including `Option<T>`),
restricted to positive `&&` conjuncts of `if` (and future `guard`) conditions,
with compiler facts recording every `is` and `==` test on a 3+-case variant.

## Context & Motivation

`if payment is .Captured { ship(order) } else { refund(order) }` treats
`else` as a catch-all: adding `.Disputed` silently takes the `else` branch.
Restricting narrowing syntax solely to `Option<T>` (`if let`) avoids that for
`Option` (which never gains cases), yet pushes authors away from domain
`variant`s by denying them ergonomic single-case checks.

Scoping the catch-all ban honestly to exhaustive multi-case dispatch (`match`
and `catch`) while surfacing compiler facts for `is`/`==` tests on 3+-case
variants keeps domain variants ergonomic without over-claiming exhaustiveness
on boolean `if` branches.

## Decision

1. **Catch-all ban scoped to `match` and `catch`:** `spec/00-charter.md` is
   updated in place so the no-catch-all guarantee applies accurately to
   `match` and error-handling (`catch`) on closed domains.
2. **Universal `is .Case`:** Tests whether a closed variant (including
   `Option<T>`) holds `.Case`. On an immutable local root plus record-field
   path (such as `order.payment`), a positive `&&` conjunct in an `if` (or
   future `guard`) condition narrows that path to `.Case` and unlocks its
   payload fields (`order.payment.auth_id`, or `opt.value` on `Option`).
3. **Restricted `is .Case(v)` payload binding:** Permitted only as a positive
   `&&` conjunct in an `if` (or future `guard`) condition. Rejected under `!`,
   under `||`, or in a stored `Bool` (`error[castle/invalid-narrowing]`). Patterns
   always bind and never compare against an existing local.
4. **No negative narrowing:** Failed `is` tests narrow nothing in `else`
   branches or after `!`.
5. **Diff visibility for 3+-case variants:** Compiler facts record every `is`
   and `==` test on a variant with 3 or more cases so behavior diffs highlight
   affected call sites whenever a variant gains a new case.

## Against (Alternatives Considered)

- **`Option`-only `if let`:** avoids `is` catch-all risk on custom variants,
  but gives `Option<T>` special control-flow privilege over domain `variant`s
  (contrary to ADR 0006).
- **Allowing `is .Case(v)` in arbitrary boolean expressions:** creates murky
  definite-assignment rules across `!`, `||`, and stored `Bool` values.
- **Forbidding `else` on `if x is .Case`:** makes simple single-case guard and
  branch code clumsy when `match` already covers exhaustive multi-case
  dispatch.

## 6-Question Decision Gate

1. **One decision:** scope the catch-all ban to `match`/`catch`, adopt
   universal `is .Case` / `is .Case(v)` narrowing in positive `&&` conjuncts,
   and emit facts for `is`/`==` tests on 3+-case variants.
2. **Affected surfaces:** `spec/00-charter.md`, `spec/core/03-functions.md`,
   `spec/diagnostics.md`, and
   `conformance/core/is-binding-under-not-error.castle`.
3. **Status & dependencies:** settled and compacted into `spec/00-charter.md`
   and `spec/core/03-functions.md`; pairs with ADR 0006.
4. **Failure modes:** `is .Case(v)` under `!`, `||`, or in a stored `Bool`
   fails compilation with `error[castle/invalid-narrowing]`.
5. **Executable falsifier:** `conformance/core/is-binding-under-not-error.castle`
   rejecting `if !(x is .Some(v))`, plus positive narrowing scenarios and
   future behavior-diff tests asserting 3+-case `is`/`==` facts appear.
6. **Surface visibility:** compiler facts record every `is` and `==` test on
   3+-case variants; `match`/`catch` remain strictly exhaustive with no
   closed-domain catch-all.

## Threat Check

```text
Claims affected: none (updates Charter accuracy for a compiler-checked review rule)
New authority or data exposure: none (narrows an over-broad catch-all claim honestly)
Who could exploit it, and what they control: PR adding a new case to a 3+-case variant while an existing `if x is .Case { ... } else { ... }` silently routes the new case into `else`
Change to trusted code (TCB): none
Disposition and owner: detect and surface via compiler facts recording every `is` and `==` test on 3+-case variants so behavior diffs flag affected sites; keep `match` and `catch` strictly exhaustive
Falsifier (Specified | Executable | Verified): Specified
```

## Consequences & Deletions

- Avoids `Option`-only `if let` syntax (which did not exist in `castle2` prior
  to this ADR) while keeping uniform narrowing across all variants.
- Narrows `spec/00-charter.md` catch-all wording strictly to what `castlec`
  enforces in `match` and `catch`.
- Accepted costs: single-case `is` tests are not exhaustiveness-checked on
  their own; reviewers rely on compiler facts and behavior diffs when adding
  cases to 3+-case variants.

## Compaction Checklist

- [x] `spec/00-charter.md` scopes the catch-all ban to `match` and `catch`
- [x] `spec/core/03-functions.md` defines `is .Case`, `is .Case(v)`, path narrowing, and 3+-case facts
- [x] `spec/diagnostics.md` registers `invalid-narrowing`
- [x] `conformance/core/is-binding-under-not-error.castle` added
- [x] `python3 scripts/conformance_matrix.py check && ./scripts/check.sh` passed

## Implementation Follow-Ups

- [ ] Tables/diffs chapter specifying the exact fact schema for 3+-case `is`/`==` tests
- [ ] `04-control-flow.md` reusing `is .Case` / `is .Case(v)` inside `guard`
