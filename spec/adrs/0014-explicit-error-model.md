# 0014 — Explicit Error Model

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`
- **Compacted into:** [`spec/00-charter.md`](../00-charter.md), [`spec/core/01-values.md`](../core/01-values.md), [`spec/core/03-functions.md`](../core/03-functions.md), [`spec/core/04-errors.md`](../core/04-errors.md), [`spec/glossary.md`](../glossary.md), [`spec/diagnostics.md`](../diagnostics.md), [`spec/threat-model/finite-call-targets.md`](../threat-model/finite-call-targets.md), [`README.md`](../../README.md)

## Decision

Castle functions fail through a dedicated, typed `raises` channel of nominal
structured error leaves grouped into flat acyclic sets, with exact error sets
inferred inside a component and declared explicitly at published boundaries,
per-call `try` propagation, single-call exhaustive handling with no `catch`
keyword or catch-all swallowing, static-only `else(name)` diagnostic metadata,
and uncatchable traps with no implicit cleanup. Exact rules live in
[`spec/core/04-errors.md`](../core/04-errors.md).

## Why

Applications need explicit, reviewable failure contracts without forcing
checked-exception signature edits across every intermediate helper or pushing
developers and agents to collapse distinct failures into generic strings.
Under fresh one-shot invocations
([`0001`](0001-fresh-one-shot-invocation-semantics.md)), named functions only
([`0002`](0002-named-functions-no-lambdas.md)), and WebAssembly WIT components
([`0003`](0003-wasm-wit-components-only.md)), keeping open unions confined to
the `raises` channel, requiring per-call `try`, and forbidding `catch` /
`else(e)` error values keeps early exits visible cold in PR diffs, keeps
`pure fn` strictly about capabilities, and keeps error diffs first-class
inside the one-context-window spec budget.

## Against

- **Plain `Result<T, E>` return values (including `Result` with open
  unions):** either creates wrapper-variant and `map_err` boilerplate (pushing
  agents toward `AppError(String)`) or leaks open unions into the entire type
  system, bloating spec size and weakening direct error facts in diffs and
  state rules.
- **Unmarked propagation (no per-call `try`):** cuts noise in I/O-heavy code
  but hides early exits inside multi-step functions where prior external
  effects do not roll back (`0001`, `L6`), letting previously infallible
  helpers silently start aborting callers.
- **Mandatory explicit error sets on every internal helper:** forces cascading
  signature churn across intermediate helpers whenever a deep dependency adds
  a leaf.
- **First-class error-set values, `else(e)` binders, and `try_partition`:**
  opens silent-drop and `log(e); 500` swallowing backdoors unless paired with
  non-discardability, opacity, and no-generic-storage rules across the type
  system.
- **Polymorphic `raises?` / `raises f` callback parameters in v1:** splits
  bare `raises` into two meanings (non-empty vs. possibly empty), demands
  context-sensitive parametric inference and effect algebra, and complicates
  published boundaries.
- **Keeping `pure fn` infallible:** forces deterministic parsers and
  validators (zero capabilities) to look identical to I/O functions.
- **`defer` / `finally` and guest trap handlers:** guest cleanup cannot run
  on WebAssembly traps, OOM, fuel exhaustion, timeout, or host cancellation
  ([`0001`](0001-fresh-one-shot-invocation-semantics.md)), so guest `defer`
  would advertise false safety on those paths.
- **Wildcard (`_`), `else =>`, bare-binding, set-name, and `as err` or-pattern
  arms:** catch-all arms silently absorb newly added leaves; forbidding
  `as err` keeps error or-patterns identical to `[fn.match.1]` (static
  `name.name` metadata lives on `else(name)` blocks).
- **`err.summary` metadata field:** `error` declarations carry no summary
  string, and formatting payload fields would leak sensitive values into logs;
  only static `name.name: String` is exposed.

## Consequences & Costs

- Drops `catch` from and adds `break` and `continue` to reserved keywords in
  `[values.lexical.1]`; moves `error`, `raise`, `raises`, and `try` to core
  keywords; updates `spec/00-charter.md` error-handling wording to `try` and
  boundary-explicit / helper-inferred sets.
- Updates `pure fn` (`[fn.decl.2]`, `spec/glossary.md`, `spec/diagnostics.md`)
  to govern capability reach only, and updates `[fn.values.1]` so open
  `fn(...)` parameters propagate capability reach only (callback error sets
  are infallible or concrete `raises E`).
- Accepted costs: no generic library `retry` or `with_transaction` over caller
  error sets in v1; internal fallible helpers carry bare `raises` and per-call
  `try`; removing a leaf breaks callers via strict dead-arm and unused-`try`
  errors; deliberate swallowing remains possible via explicit source edits
  (surfaced by compiler facts and behavior diffs); `bare-raises-at-boundary`
  for exports awaits drawbridge export syntax for conformance scenarios.
- Deferred to separate ADRs: WIT error and external-world mapping
  (Castle-authored exports, pre-existing WIT worlds, parameter-position and
  nested `result`s, resources in payloads), module/package error visibility,
  traps/host recovery and resource lifecycle (such as uncommitted SQL
  transaction teardown and trap identity), and state transitions
  (`given ... becomes ...`) across caught errors.

## Threat Check

```text
Claims affected: finite-call-targets (error payloads forbid functions, extending ADR 0002)
New authority or data exposure: none (error leaves and sets are non-value compile-time sets; else(name) exposes only static name.name: String and never payload data)
Who could exploit it, and what they control: PR, dependency, or agent storing a function in an error payload, adding a new error leaf, appending to a multi-leaf arm, hiding control-flow escapes inside else blocks, widening a nested set alias on an export, or logging sensitive payload fields via diagnostic metadata
Change to trusted code (TCB): trusts castlec typechecker, CFG checker, inference, and compiler facts (compiler-checked under NG3; no run-host claim added)
Disposition and owner: eliminate functions in error payloads (castle/function-value-escape), silent visible-set absorption, head-position ambiguity, else CFG escapes, and payload-bearing diagnostic metadata in castlec; detect deliberate swallowing, beneath-ceiling drift, and nested-alias export widening via compiler facts and behavior diffs (diff spec lives in its own chapter); accept residual reviewer-judgment risk (NG7), partial external effects (L6), and no implicit rollback (NG8)
Falsifier (Specified | Executable | Verified): Specified (conformance/core/error-*.castle and spec/threat-model/finite-call-targets.md)
```
