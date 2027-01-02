# 0017 — `guard` and Binding-Attached Path Narrowing

- **Status:** `accepted-compacted`
- **Date:** 2027-01-01
- **Scope:** `spec/`
- **Compacted into:** [`spec/core/01-values.md`](../core/01-values.md), [`spec/core/03-functions.md`](../core/03-functions.md), [`spec/core/06-control-flow.md`](../core/06-control-flow.md), [`spec/diagnostics.md`](../diagnostics.md), [`spec/glossary.md`](../glossary.md)

## Decision

Castle adds statement-only `guard <cond> else { ... }` with mandatory
divergence (`error[castle/guard-must-diverge]`), universal `is .Case` /
`is .Case(v)` narrowing and payload bindings entering the enclosing block (not
the `else` block), same-line `else` placement relative to the condition's last
token, 3+-case variant `is`/`==` compiler facts matching
[`0009`](0009-universal-is-narrowing-and-catch-all-scope.md), and
**binding-attached** path narrowing so same-block `let` rebinding drops prior
refinements. Exact rules live in
[`spec/core/06-control-flow.md`](../core/06-control-flow.md).

## Why

Without `guard`, precondition validation and `is .Case(v)` narrowing push
happy-path code rightward inside nested `if` blocks — especially inside `for`
and `loop` bodies where `guard cond else { continue }` or
`guard cond else { break ... }` keeps iteration flat and readable cold.

Unlike `if`, `guard` injects narrowed paths into the **enclosing** block where
same-block `let` rebinding is legal (`[fn.bindings.1]`). Tracking narrowing by
identifier name rather than by binding would allow reading payload fields from
a rebound value holding a different variant case. Attaching path narrowing to
the specific binding closes that soundness hole without banning same-block
rebinding.

## Against

- **`Option`-only `guard let`:** violates universal variant parity
  ([`0006`](0006-option-builtin-variant.md),
  [`0009`](0009-universal-is-narrowing-and-catch-all-scope.md)); `is .Case(v)`
  works uniformly across `Option<T>` and domain `variant`s.
- **Non-diverging `guard` `else` blocks:** lets execution fall past a failed
  precondition with missing bindings and invalid narrowed paths.
- **Name-based path narrowing:** unsound under legal same-block rebinding
  (narrowing `order.payment is .Authorized` via `guard`, then rebinding
  `let order = reset(order)`, then reading `order.payment.auth_id`).
- **Banning same-block rebinding after `guard`:** breaks idiomatic
  `let raw = String.trim(raw)` style and introduces a special-case scope rule.
- **Exposing `guard` binders inside `else`:** those bindings are only
  initialized when `<cond>` succeeds.

## Consequences & Costs

- Adds `castle/guard-must-diverge` to `spec/diagnostics.md` and updates
  `castle/invalid-narrowing`, `castle/local-shadow-cross-block`, and
  `castle/try-in-head`.
- Updates `[fn.narrow.1]` and `spec/glossary.md` to cover both `if` and
  `guard` with binding-attached narrowing.
- Requires `else` on the same line as the last token of `<cond>` in
  `[values.eval.2]`.
- Accepted costs: `guard` `else` blocks must always be braced and diverging
  (no `else if`); a top-level `guard` inside `try ... else { ... raise }` is
  rejected with `castle/invalid-else-raise` when its `else` exits early (use
  `if`); single-case `is` tests in `guard` remain non-exhaustive and rely on
  3+-case compiler facts in behavior diffs
  ([`0009`](0009-universal-is-narrowing-and-catch-all-scope.md)).

## Threat Check

```text
Claims affected: none (closes a compile-time narrowing soundness hole and extends ADR 0009 diff visibility to guard)
New authority or data exposure: none
Who could exploit it, and what they control: PR adding a case to a 3+-case variant tested by guard, or rebinding a narrowed root in the same block to read a payload field from the wrong variant case
Change to trusted code (TCB): trusts castlec binding-attached narrowing tracker and facts emitter (compiler-checked under NG3; no run-host claim added)
Disposition and owner: eliminate stale narrowed reads via binding-attached narrowing and non-diverging guard else blocks via castle/guard-must-diverge in castlec; surface 3+-case guard is/== sites via compiler facts in behavior diffs
Falsifier (Specified | Executable | Verified): Specified (conformance/core/cf-guard-*.castle)
```
