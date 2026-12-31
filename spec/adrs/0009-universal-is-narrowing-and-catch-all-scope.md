# 0009 — Universal `is .Case` Narrowing and Catch-All Scope

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`
- **Compacted into:** [`spec/00-charter.md`](../00-charter.md), [`spec/core/03-functions.md`](../core/03-functions.md), [`spec/diagnostics.md`](../diagnostics.md)

## Decision

Castle scopes its catch-all ban explicitly to `match` and error-handling
(`catch`), and provides universal `is .Case` / `is .Case(v)` single-case
testing and path narrowing across all closed variants (including `Option<T>`),
restricted to positive `&&` conjuncts of `if` conditions, with compiler facts
recording every `is` and `==` test on a 3+-case variant. Exact rules live in
`spec/core/03-functions.md`.

## Why

`if payment is .Captured { ship(order) } else { refund(order) }` treats
`else` as a catch-all: adding `.Disputed` silently takes `else`. Restricting
narrowing syntax solely to `Option<T>` (`if let`) prevents that for `Option`
yet pushes authors away from domain `variant`s by denying them ergonomic
single-case checks. Scoping the catch-all ban honestly to exhaustive multi-case
dispatch while recording facts for 3+-case `is`/`==` tests keeps domain
variants ergonomic without over-claiming exhaustiveness on boolean `if`
branches.

## Against

- **`Option`-only `if let`:** removes `is` catch-all risk on custom variants,
  but gives `Option<T>` special control-flow privilege over domain `variant`s
  (contrary to ADR 0006).
- **Allowing `is .Case(v)` in arbitrary boolean expressions:** creates murky
  definite-assignment rules across `!`, `||`, and stored `Bool` values.
- **Forbidding `else` on `if x is .Case`:** makes simple single-case branch
  code clumsy when `match` already covers exhaustive multi-case dispatch.

## Consequences & Costs

- Narrows `spec/00-charter.md` catch-all wording strictly to `match` and
  `catch`.
- One narrowing form (`is .Case` / `is .Case(v)`) covers `Option<T>` and custom
  `variant`s uniformly without a separate `Option`-only branch construct.
- Accepted costs: single-case `is` tests are not exhaustiveness-checked on
  their own; reviewers rely on compiler facts and behavior diffs when adding
  cases to 3+-case variants.

## Threat Check

```text
Claims affected: none (updates Charter accuracy for a compiler-checked review rule)
New authority or data exposure: none (narrows an over-broad catch-all claim honestly)
Who could exploit it, and what they control: PR adding a new case to a 3+-case variant while an existing `if x is .Case { ... } else { ... }` silently routes the new case into `else`
Change to trusted code (TCB): none
Disposition and owner: detect and surface via compiler facts recording every `is` and `==` test on 3+-case variants so behavior diffs flag affected sites; keep `match` and `catch` strictly exhaustive
Falsifier (Specified | Executable | Verified): Specified
```
