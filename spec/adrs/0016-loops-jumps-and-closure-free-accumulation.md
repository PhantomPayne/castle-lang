# 0016 — Loops, Jumps, and Closure-Free Accumulation

- **Status:** `accepted-compacted`
- **Date:** 2027-01-01
- **Scope:** `spec/`
- **Compacted into:** [`spec/core/01-values.md`](../core/01-values.md), [`spec/core/02-types.md`](../core/02-types.md), [`spec/core/03-functions.md`](../core/03-functions.md), [`spec/core/04-errors.md`](../core/04-errors.md), [`spec/core/06-control-flow.md`](../core/06-control-flow.md), [`spec/diagnostics.md`](../diagnostics.md), [`spec/glossary.md`](../glossary.md)

## Decision

Castle adds bounded `for` iteration over `List<T>` (direct `for x in xs` and
piped `xs |> for x`), backed by `Int.range`, `Map.entries`, and `Set.to_list`.
Single-binding `with` carries loop state with explicit `continue s` and
`break s`, and `loop` / `loop with` handle unbounded iteration without
`while`. Jumps (`return`, `break`, and `continue`) are statement-only diverging
forms, branch and `loop` inference skip `Never` members, and statements after
diverging code fail with `castle/unreachable-code`. Exact rules live in
[`spec/core/06-control-flow.md`](../core/06-control-flow.md).

## Why

Under named, downward-only functions
([`0002`](0002-named-functions-no-lambdas.md)), immutable local bindings
(`[fn.bindings.1]`), concrete callback error sets
([`0014`](0014-explicit-error-model.md)), and pure collection combinators
([`0015`](0015-capabilities-and-static-reach.md)), effectful, fallible,
multi-context, and early-exiting iteration needs direct-style loops rather
than closures or monad transformers.

Single-binding `with` keeps every local binding immutable and reuses nominal
`record` spread for compound state without adding tuples, assignment
statements, or narrowing-invalidation rules. Keeping `for` strictly `List<T>`
avoids ad hoc trait-like overloading while `Int.range`, `Map.entries`, and
`Set.to_list` stay ordinary pure functions. Making `return`, `break`, and
`continue` diverging statements eliminates subexpression precedence hazards
(such as `opt or return false && is_admin`) and keeps `return a + b` greedy on
its own line. Keeping `List.*` eager in `spec/` preserves referential
transparency on `let` extraction while leaving pure trap-free pipeline fusion
lowering to `design/`.

## Against

- **Local mutable `var` or block-scoped `mutate { ... }`:** introduces
  reassignment statements, breaks binding immutability across blocks, requires
  forbidding field mutation and narrowing on mutable roots, allows silent
  infinite loops when a branch forgets to update state, and invites wrapping
  large functions in `mutate`.
- **Multi-binding `loop with` (`continue (a: ..., b: ...)`):** creates a
  labeled tuple in a tuple-free language (`[values.primitives.1]`) and forces
  every `continue` to restate unchanged fields; a nominal `record` with spread
  names only what changed.
- **Bare `continue` or `break` inside `for ... with`:** ambiguous after legal
  same-block `let acc = ...` rebinding; requiring explicit `continue acc` and
  `break acc` costs one word and matches `loop with`.
- **`while` keyword:** redundant with `loop` + `guard <cond> else { break ... }`
  under immutable state bindings.
- **Labeled loops:** adds label syntax and shadowing rules; extracting a named
  helper with `return` is cheap because helpers infer both capability reach
  and error sets.
- **Parallel `Stream.*` namespace or `can_trap` compile errors before `for`:**
  creates a `List.*` vs. `Stream.*` footgun and turns routine trapping
  arithmetic ([`0004`](0004-numeric-model-decimal-and-finite-float.md)) into
  viral compile errors across distant callers.
- **First-class `IntRange` type or ad hoc `for` overloading on `Map`/`Set`:**
  forces new equality, map-key, and WIT rules for `IntRange` and trait-like
  special cases in `for`; returning `List<...>` with a normative constant-space
  rule for direct `Int.range` in `for` avoids both.
- **Expression-position `return`/`break`/`continue` (`opt or return ...`):**
  creates precedence conflicts with `&&`/`||`, requires terminator rules inside
  lists, and makes `let x = return 1` valid; `guard` covers `.None` early
  exits cleanly while `opt or raise` stays unchanged.
- **Shipping `collect` + `yield`/`emit` in this ADR:** additive syntax with
  unsettled ergonomics (`collect { ... emit ... }` vs. `collect for ...`);
  deferred to a future ADR after testing `for ... with` on real programs.

## Consequences & Costs

- Moves `return`, `guard`, `for`, `loop`, `break`, `continue` into core
  reserved keywords and reserves `in` and `with` in `[values.lexical.1]`.
- Adds `Int.range` to `[values.int.3]`, `MapEntry<K, V>`, `Map.entries`,
  `Map.insert` (for immutable `Map` accumulation in `for ... with`), and
  `Set.to_list` to `[types.collections.1]`, `|> for` to `[fn.calls.3]`,
  `Never`-skipping inference to `[fn.types.1]`, `loop` to `castle/try-in-head`
  and parenthesized record-literal heads in `[values.eval.2]` (and
  `castle/try-in-head` in `[errors.handle.1]`), `break`/`continue` to
  handler-arm divergence in `[errors.handle.1]`, `]` to bare `raise`
  terminators in `[values.eval.2]`, and diverging `let` initializers to
  `[fn.bindings.1]`.
- Adds `castle/invalid-jump`, `castle/loop-fallthrough`, and
  `castle/unreachable-code` to `spec/diagnostics.md`.
- Accepted costs: multi-field loop state declares a nominal `record`;
  iterating a `Map` or `Set` writes `Map.entries(m)` or `Set.to_list(s)`;
  `for ... with` requires explicit `continue acc` and `break acc`; list
  building uses `for ... with acc: List<T> = []` and `List.push` until a
  future `collect` ADR lands; pure pipeline fusion lowering and `Int.range`
  constant-space codegen live in `design/`.

## Threat Check

```text
Claims affected: static-capability-reach (empty/zero-iteration loop bodies count toward reach); runtime loop bounds rely on Host-Controlled Resource Bounds in spec/THREAT_MODEL.md
New authority or data exposure: none
Who could exploit it, and what they control: guest author writing non-terminating loops, hiding capability calls inside empty or zero-iteration loop bodies, or sneaking external jumps out of try ... else blocks
Change to trusted code (TCB): trusts castlec CFG, jump-target, loop-fallthrough, reachability, and static-reach checks (compiler-checked under NG3; no run-host claim added)
Disposition and owner: eliminate invalid jumps, loop with fallthrough, unreachable statements, and external else jumps in castlec; count empty and zero-iteration loop bodies in static reach ([cap.reach.1]); bound runtime loops via Host-Controlled Resource Bounds (spec/THREAT_MODEL.md, ADR 0001)
Falsifier (Specified | Executable | Verified): Specified (conformance/core/cf-*.castle)
```
