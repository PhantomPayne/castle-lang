<!-- doc: kind=reference craft=co-rough certainty=likely -->

# Core: Capabilities & Static Reach

Capability declarations, non-value discipline, static reach via the naming rule,
`pure fn` and inferred `fn` (with no function-level `uses` clause), callback
rules, ambient-free built-ins, and compiler fact requirements. Rationale lives
in [ADR 0001](../adrs/0001-fresh-one-shot-invocation-semantics.md),
[ADR 0002](../adrs/0002-named-functions-no-lambdas.md),
[ADR 0003](../adrs/0003-wasm-wit-components-only.md),
[ADR 0014](../adrs/0014-explicit-error-model.md), and
[ADR 0015](../adrs/0015-capabilities-and-static-reach.md).

## Capability Declarations & Non-Value Discipline

**[cap.decl.1]** Capabilities are declared with `capability` as nominal,
non-generic, operation-only interfaces containing one or more
newline-separated operation declarations:

```castle:valid
error MailError {
  SendFailed(reason: String),
}

capability Clock {
  fn now_ms(): Int
}

capability Mail {
  fn ping(): Bool
  fn send(to: String, body: String): Void raises MailError
}

fn send_receipt(to: String, order_id: Int): Void raises {
  let ts = Clock.now_ms()
  try Mail.send(to: to, body: "Order ${order_id} @ ${ts}")
}
```

- **Naming, identity & shape:** Capability names use `Upper` and operation
  names use `lower` ([fn.calls.1]). Empty capabilities, generic capabilities or
  operations, `pure fn` operations, fields, and operation bodies inside
  `capability { ... }` fail with `error[castle/syntax-error]`. Colliding with
  built-in namespaces (such as `List`, `String`, or `Int`), another top-level
  declaration, or another operation name in the same capability fails with
  `error[castle/duplicate-declaration]`. Two capabilities are distinct by their
  canonical declaring identity regardless of identical operation signatures or
  import aliases.
- **Explicit signatures & error sets:** Every operation declares an explicit
  return type, including `: Void` ([fn.decl.1]), and is either infallible or
  declares an explicit error set `raises E`. Bare `raises` on a capability
  operation fails with `error[castle/bare-raises-at-boundary]`
  ([errors.boundaries.1]).
- **First-order data types only:** Operation parameters, return types, and
  error payloads must be data types ([types.data.1]). Any `fn(...)` type
  directly or nested inside an operation parameter, return type, or error
  payload fails with `error[castle/function-value-escape]`.
- **Non-value discipline:** Capabilities are not values. Referencing a
  capability name in any value, binding, field, or type position (including
  generic type arguments such as `List<Mail>`, taking precedence over
  `error[castle/non-data-type-arg]` per [types.data.1]) fails with
  `error[castle/capability-value-escape]`. Referencing a capability operation
  outside a direct call or downward callback argument (such as
  `let f = Log.info`, storing, or returning) fails with
  `error[castle/function-value-escape]` ([fn.values.1]).
- **Call conventions:** Capability operations are invoked as `Cap.op(...)` and
  follow declared-arity labeling ([fn.calls.2]), pipes ([fn.calls.3]), and
  per-call `try` ([errors.try.1]).

```castle:error(castle/capability-value-escape)
capability Mail {
  fn send(to: String, body: String): Void
}

fn keep_mail(): Int {
  let saved = Mail
  0
}
```

## Static Reach & Terminal Capability Operations

**[cap.reach.1]** Every function has **static reach** consisting of two
properties computed over its elaborated, type-checked body with no dead-code
elimination or constant folding (unreachable branches such as
`if false { Http.post(...) }` and handled `try` branches still count):

1. **Named reach:** the least fixed point of canonical nominal capability
   operations reachable through named function references and
   capability-operation references in the body. Calling a function or operation
   and passing it as a callback argument count identically.
2. **Open callback dependencies:** every non-`pure` `fn(...)` parameter
   declared by the function, whether or not the body invokes it.

**Forwarding attribution:** For `entry -> forward(emit_log) -> invoke(cb)`,
where `emit_log` reaches `Log.info`, `entry` acquires `{Log.info}` in its
named reach because `entry` names `emit_log`. `forward` and `invoke` retain
their own open callback dependencies and do not acquire `{Log.info}` from one
caller's argument.

**Terminal capability operations:** Referencing `Cap.op` contributes
`{Cap.op}` and ends traversal at that boundary. Named reach does not follow
provider wiring, simulation fakes, or host grants; component wiring resolves
named reach to host reach separately, and backing a capability with a pure
simulation fake never makes callers `pure fn`.

**Closed entry points:** Component exports cannot accept `fn(...)` parameters
(the export diagnostic belongs to the drawbridge chapter). This yields two
distinct guarantees:

- **Closed entry point (export):** Reported named reach contains every nominal
  capability operation the entry point invokes through Castle code without
  first passing through another capability operation.
- **Arbitrary function:** Named reach covers what the function's own code can
  name directly or transitively, not authority injected by a caller through an
  open `fn(...)` parameter.

## `pure fn` & Inferred `fn` (No Function-Level `uses`)

**[cap.pure.1]** Castle has no function-level `uses` clause; `uses` is an
ordinary identifier, not a reserved keyword ([values.lexical.1]). Writing a
`uses` clause on a function declaration fails with `error[castle/syntax-error]`.
Every function is either `pure fn` or plain `fn`:

- **`pure fn`:** requires empty named reach (`∅`) **and** zero open callback
  parameters (`pure fn(...)` parameters only), checked transitively at its
  definition. Violating either condition fails with
  `error[castle/pure-function-violation]`. `pure fn` guarantees zero
  capability reach, not totality (`raises`, traps, and non-termination remain
  possible).
- **Plain `fn`:** static reach is always inferred at operation granularity (a
  plain `fn` may happen to have `∅` named reach).

Compatibility rules between `pure fn` and plain `fn`:

- A `pure fn` may call a plain inferred-`∅` helper with no open callback
  dependencies.
- A `pure fn` may call an inferred-`∅` open-callback helper when every supplied
  callback argument has `∅` named reach.
- A declared `pure fn` or a forwarded `pure fn(...)` parameter satisfies both
  `pure fn(...)` and open `fn(...)` slots. Passing any non-`pure` function
  (including a plain inferred-`∅` helper), an open `fn(...)` parameter, or a
  capability operation to a `pure fn(...)` slot fails with
  `error[castle/pure-function-violation]`.

```castle:error(castle/pure-function-violation)
capability Log {
  fn info(msg: String): Void
}

pure fn check_total(amount: Int): Int {
  if false {
    Log.info("unreachable")
  }
  amount
}
```

## Pure Collection Combinators, Open Callbacks & Operations as Arguments

**[cap.callbacks.1]** Standard collection combinators (`List.map`,
`List.filter`, and `List.filter_with` in [types.collections.1]) are declared
`pure fn` taking `pure fn(...)` callbacks ([cap.pure.1]). Effectful or fallible
iteration uses `for` loops.

Plain inferred `fn` helpers may declare open `fn(...)` callback parameters with
infallible or concrete `raises E` signatures ([errors.callbacks.1]). Under
[cap.reach.1], the concrete callback target's reach is charged at the site that
names it.

Capability operations (such as `Log.info` or `Mail.send`) may be passed as
arguments to open `fn(...)` callback parameters wherever parameter and
return types match and [errors.callbacks.1] error-set subset subtyping
holds, contributing that operation to the naming caller's reach (`pure
fn(...)` slots reject them per [cap.pure.1]).

## No Ambient Pseudo-Pure Capabilities

**[cap.ambient.1]** Core predeclares no capabilities. Standard or host
interfaces such as `Clock`, `Random`, `Log`, `Http`, `Fs`, and database
interfaces are declared as ordinary capabilities and never bypass `pure fn`
checks. Pure built-in namespaces (`Int`, `Decimal`, `Float`, `String`, `Bytes`,
`List`, `Map`, `Set`, `Option`) reach `∅`.

## Facts, Diff Visibility & Unbound Fail-Closed

**[cap.facts.1]** Per-build compiler facts expose:

- declared purity (`pure fn` vs. plain `fn`),
- per-function and per-export operation-level named reach,
- open callback parameter dependencies,
- callback-binding edges `(caller, callee, param, target)`, and
- deterministic shortest witness paths distinguishing `call` and `pass` edges.

Cross-build behavior diffs surface `pure fn` to `fn` downgrades (even when
named reach stays `∅`), newly reached operations, and new callback bindings.

Across package boundaries, `castlec` recomputes or verifies static reach from
source rather than trusting shipped metadata; false empty-reach metadata must
never suppress reach or purity diagnostics.

Building an executable component with any reachable unbound capability
operation (under [cap.reach.1], including unreachable branches and uninvoked
callbacks) fails closed. Component wiring (`requests`/`provides`), the
unbound-capability diagnostic, and live capability-operation execution belong
to the drawbridge chapter.
