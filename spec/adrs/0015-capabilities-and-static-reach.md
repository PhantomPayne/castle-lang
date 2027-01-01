# 0015 — Capabilities and Static Reach (No Function-Level `uses`)

- **Status:** `accepted-compacted`
- **Date:** 2027-01-01
- **Scope:** `spec/`
- **Compacted into:** [`spec/00-charter.md`](../00-charter.md), [`spec/THREAT_MODEL.md`](../THREAT_MODEL.md), [`spec/threat-model/finite-call-targets.md`](../threat-model/finite-call-targets.md), [`spec/threat-model/static-capability-reach.md`](../threat-model/static-capability-reach.md), [`spec/core/01-values.md`](../core/01-values.md), [`spec/core/02-types.md`](../core/02-types.md), [`spec/core/03-functions.md`](../core/03-functions.md), [`spec/core/04-errors.md`](../core/04-errors.md), [`spec/core/05-capabilities.md`](../core/05-capabilities.md), [`spec/diagnostics.md`](../diagnostics.md), [`spec/glossary.md`](../glossary.md), [`README.md`](../../README.md)

## Decision

Castle defines capabilities as nominal, non-generic, first-order, non-value
interfaces and omits function-level `uses` clauses entirely: `pure fn`
guarantees empty named reach with zero open callback parameters, while plain
`fn` infers operation-level static reach. Named reach follows the naming rule
over elaborated bodies (calls and callback arguments count identically) and
stops at nominal capability operations as terminal nodes. Standard collection
combinators (`List.map`, `List.filter`, `List.filter_with`) require declared
`pure fn` callbacks, while inferred helpers may still accept open `fn(...)`
callbacks and capability operations with concrete `raises E` signatures; exact
rules live in [`spec/core/05-capabilities.md`](../core/05-capabilities.md).

## Why

The WebAssembly host already enforces the runtime sandbox across component
imports ([`0003`](0003-wasm-wit-components-only.md)), so in-language
capability tracking exists for purity guarantees, cold-read review, and
behavior diffs. Under named, downward-only functions
([`0002`](0002-named-functions-no-lambdas.md)), removing function-level `uses`
deletes signature churn, avoids a `uses`-versus-`raises` ceiling asymmetry
beside [`0014`](0014-explicit-error-model.md), eliminates stale fences and
style debates over where to place annotations, and makes `pure fn` the single
inline guarantee while Open Tables and behavior diffs expose operation-level
reach across every function and export.

Stopping static reach at nominal capability operations keeps function semantics
decoupled from drawbridge wiring, simulation fakes, and host grants, and lets
the naming rule account for downward-only callbacks without effect variables or
invoked-parameter summaries.

## Against

- **Direct-only (non-propagating) `uses`:** checking only direct `Cap.op`
  calls lets `uses Mail` mislead cold readers while helpers reach `Http`/`Fs`.
- **Transitive exact `uses` (mandatory or optional):** contradicts `raises E`'s
  ceiling semantics on the same signature, breaks on stubs and removed
  `Log`/`Clock` calls, and invites style debates over checkpoint placement.
- **Transitive ceiling `allows` (with slack):** avoids refactor breakage, yet
  rots as capabilities drop and invites broad padded `allows` lists.
- **Pure-by-default with bare `uses`:** symmetric with
  [`0014`](0014-explicit-error-model.md), yet marks every intermediate helper
  and reads awkwardly on callbacks (`fn(T): Void uses` vs. `pure fn(T): Bool`).
- **Invoked-parameter summaries:** marginally tighter for uninvoked callbacks,
  yet adds parameter substitution to fixed-point inference and couples caller
  reach to callee bodies.
- **Effectful `List.map` / `List.filter` (or `List.for_each`):** forfeits a
  declared-pure contract and exposes callback evaluation order; without
  polymorphic `raises` ([`0014`](0014-explicit-error-model.md)), `List.map`
  still cannot accept arbitrary raising I/O. `for` loops cover effectful and
  fallible iteration uniformly.
- **Pure-only callbacks everywhere:** forbids concrete-`raises` domain helpers
  (such as retry wrappers) that the naming rule already handles cheaply.
- **Exempting `Log` from `pure fn`:** lets debug logs bypass purity checks
  and disclose data inside `pure fn`.
- **Capability-set aliases (`capability AppCaps = ...`):** unlike error sets
  (checked exhaustively by callers), capability aliases have no brake and let
  one line silently widen reach across many sites.
- **Inline narrow-capability syntax (`capability Sub: Base { op1, op2 }`):**
  deferred until drawbridge wiring and operation-level policy rules are tested
  on real programs.
- **First-class object-capability values:** forces threading capability values
  through helpers or adds points-to complexity, conflicting with the Charter's
  low-churn reach model.

## Consequences & Costs

- Adds `capability` to core keywords and removes `uses` from reserved keywords
  in `[values.lexical.1]`.
- Adds `castle/capability-value-escape` to `spec/diagnostics.md`, adds
  `List.map` and `List.filter` to `[types.collections.1]`, and updates
  `[types.data.1]`, `[fn.decl.1]`, `[fn.decl.2]`, `[fn.values.1]`,
  `[errors.infer.1]`, `spec/00-charter.md`, `spec/THREAT_MODEL.md`,
  `spec/threat-model/finite-call-targets.md`, `spec/glossary.md`, and
  `README.md`.
- Accepted costs: no inline nonempty capability ceiling on an individual
  function signature (sub-component fences move to Open Tables policy rules and
  behavior diffs); **all** callers (not just `pure fn` callers) must supply a
  declared `pure fn` or forwarded `pure fn(...)` parameter to a `pure fn(...)`
  slot; passing an uninvoked callback still charges its reach; inferred reach
  becomes part of a package's compiler-verified interface; live
  capability-operation execution waits for drawbridge wiring.
- Deferred to separate ADRs: drawbridge wiring (`requests`/`provides`, one-call
  wiring thunks, and host scopes), invocation-scoped resource handles and
  transaction (`PgTx`) deterministic drop, observability (`Log`/`Trace`/
  `Metrics`), and module/package visibility.

## Threat Check

```text
Claims affected: static-capability-reach (new compiler-checked claim), finite-call-targets (capability operations forbid function parameters and standalone escapes)
New authority or data exposure: none (does not grant runtime authority; pairs with run-host no-ambient-authority)
Who could exploit it, and what they control: PR, dependency, or agent smuggling capability calls into pure code, passing an effectful callback through an open helper, downgrading pure fn to plain fn, hiding a capability in a dead branch, escaping a capability or operation as a value, or tampering with shipped package metadata
Change to trusted code (TCB): trusts castlec reach analysis, elaborator, and facts emitter (compiler-checked under NG3; no run-host claim added)
Disposition and owner: eliminate structurally in castlec (naming rule, terminal capability operations, first-order operations, pure fn checks, package reach recomputation/verification from source, and unbound component fail-closed); detect silent reach expansion, callback injection, and pure fn downgrades via operation-level facts, callback-binding edges, and witness paths in behavior diffs; accept limits (NG6/L1 intra-component sharing, NG5/L2 host dispatch, no data-disclosure/taint tracking, and non-exported open helpers admitting caller-injected authority)
Falsifier (Specified | Executable | Verified): Specified (conformance/core/cap-*.castle and spec/threat-model/static-capability-reach.md)
```
