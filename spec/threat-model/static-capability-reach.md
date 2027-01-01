<!-- doc: kind=explanation craft=co-rough certainty=likely -->

# Static Capability Reach

Part of [`spec/THREAT_MODEL.md`](../THREAT_MODEL.md).

- **Governing spec chapter:** [`spec/core/05-capabilities.md`](../core/05-capabilities.md)
- **Rationale:** [`ADR 0015`](../adrs/0015-capabilities-and-static-reach.md)

- **[threat.static-capability-reach.1]** **`static-capability-reach`
  (`compiler-checked`) — Complete nominal reach for closed entry points.** For
  every closed, compiler-verified entry point, reported named reach contains
  every nominal capability operation the entry point invokes through Castle
  code without first passing through another capability operation.

**Enforcer:** `compiler-checked` — trusts `castlec` and the build machine
(`NG3`). Pairs with `run-host`
[`no-ambient-authority`](no-ambient-authority.md) at the component boundary.

**Broken by:** an entry point invoking a nominal capability operation through
Castle code (without first passing through another capability operation) that
is missing from its reported named reach.

## Trusts

`castlec` elaborator, typechecker, static reach builder, and compiler facts
emitter.

## Dispositions

- **Eliminate structurally:** compute reach over elaborated, type-checked
  bodies without dead-code elimination or constant folding using the naming
  rule (stopping at terminal nominal capability operations); forbid `fn(...)`
  types on operations, nested function types, and non-value escapes; enforce
  `pure fn`; verify reach from source across packages; and fail closed on any
  reachable unbound operation.
- **Detect & surface:** emit declared purity, operation-level named reach, open
  callback dependencies, callback-binding edges `(caller, callee, param,
  target)`, and deterministic shortest witness paths (`call`/`pass`) in facts;
  surface `pure fn` to `fn` downgrades, new operations, and new bindings in
  cross-build diffs.
- **Accept limits:** static reach is not an intra-component runtime sandbox
  (`NG6`, `L1`), does not constrain provider reach, grants, call counts,
  arguments, or data disclosure/taint, leaves non-export open helpers open to
  caller-injected authority, and excludes host-adapter dispatch (`NG5`, `L2`).

## Falsifiers

*Evidence state: Specified. Live capability-operation execution and
recording-host probes require drawbridge wiring.*

- **Expected reach facts probe** (on
  `conformance/core/cap-open-callback-and-op-arg-valid.castle`): assert facts
  report `retry_once` with named reach `∅` and open `{attempt}`, `emit_all` with
  named reach `∅` and open `{sink}`, and `run_checkout` with named reach
  `{Log.info, Payments.capture}` and open `∅`, plus callback-binding edges
  `(run_checkout, emit_all, sink, Log.info)` and
  `(run_checkout, retry_once, attempt, Payments.capture)` and `pass` witnesses.
- **Closed entry point probe (with omitted-operation control):** execute a
  closed entry point under a recording host that logs every nominal capability
  operation invoked directly by Castle code (excluding operations invoked inside
  a capability provider). Assert the observed set is nonempty and a subset of
  reported named reach, and verify the probe fails when a control drops an
  actually observed operation from reported named reach.
- **Mutual-recursion reach probe:** for mutually recursive helpers where one
  member names `Clock.now_ms`, assert `Clock.now_ms` appears in the reported
  named reach of every member of the recursive cycle.
- **Pure controls:** a `pure fn` calling a plain inferred-`∅` helper,
  forwarding a `pure fn(...)` parameter, or calling an inferred-`∅`
  open-callback helper with a `∅`-reach callback executes and passes.
- **Pure and escape negatives:** direct, transitive/recursive, dead-branch,
  handled-`try`, effectful-open-helper, and callback-passing reaches inside
  `pure fn` — plus declaring an open `fn(...)` parameter on `pure fn` or
  passing a non-`pure` function or capability operation to a `pure fn(...)` slot
  — fail with `error[castle/pure-function-violation]`. Escaping a capability
  name (including `List<Mail>`) fails with
  `error[castle/capability-value-escape]`; escaping a capability operation or
  placing `fn(...)` in an operation signature fails with
  `error[castle/function-value-escape]`.
- **Package verification probe:** supply a dependency whose shipped metadata
  falsely claims `∅` reach while its source calls `Http.post`; assert builds
  recompute reach from source and still fail a `pure fn` caller with
  `error[castle/pure-function-violation]`.

Back to [`spec/THREAT_MODEL.md`](../THREAT_MODEL.md).
