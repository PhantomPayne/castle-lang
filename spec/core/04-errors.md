<!-- doc: kind=reference craft=co-rough certainty=likely -->

# Core: Errors, `raises` & `try`

Dedicated `raises` channel, nominal structured error leaves, flat acyclic
error sets, internal inference, explicit boundaries, per-call `try`,
exhaustive single-call handling, and the error-vs-trap boundary. Rationale
lives in [ADR 0001](../adrs/0001-fresh-one-shot-invocation-semantics.md),
[ADR 0002](../adrs/0002-named-functions-no-lambdas.md),
[ADR 0004](../adrs/0004-numeric-model-decimal-and-finite-float.md),
[ADR 0014](../adrs/0014-explicit-error-model.md), and
[ADR 0016](../adrs/0016-loops-jumps-and-closure-free-accumulation.md).

## Dedicated `raises` Channel

**[errors.channel.1]** Functions fail through a typed `raises` channel, not
`Result<T, E>` return values. Neither error sets nor individual error leaves
are first-class values: they appear only in `raise`, `raises` clauses,
callback `raises` types, handler patterns, and `error` declarations.
Attempting to store, pass, or return an error leaf, an error set, or an
`else(name)` metadata binding fails with `error[castle/error-value-escape]`.
`error` declarations are non-generic. Error payload fields must be data types
([types.data.1]) and cannot contain functions
(`error[castle/function-value-escape]`). Error leaf constructors follow
variant single- and multi-field label rules ([types.variants.1],
`error[castle/invalid-variant-payload]`), and error patterns follow flat
matching and shadowing rules ([fn.match.1]).

## Error Leaves & Flat Acyclic Sets

**[errors.leaves.1]** Errors are declared with `error` as standalone nominal
leaves (`error CartEmpty`, `error NotFound(id: Int)`) or grouped nominal
leaves (`error PaymentError { Declined(reason: String, retryable: Bool), Timeout }`);
either form may carry optional structured typed payloads. Each leaf has a
single canonical declaring path (such as `PaymentError.Timeout` or
`OrderError.Conflict`) and is always written by that canonical path (no
leading-dot `.Leaf` shorthand). A grouped error name (`PaymentError`) or alias
(`error ApiError = CartEmpty | PaymentError | OrderError.Conflict`) denotes an
**error set**, never a single leaf: `raise PaymentError` (or `raise` on any
group, set alias, or non-leaf expression such as `raise 1` or `raise f()`)
fails with `error[castle/invalid-raise]`, and `PaymentError => ...` in a
handler is a set-name arm (`error[castle/error-catch-all]`).

Named error sets are flat, acyclic, transparent groupings that introduce no
new leaf paths; cyclic error-set aliases fail with
`error[castle/cyclic-error-set]`. Explicit `raises` set syntax is either a
single error leaf, group, or alias name, or a `|`-separated union
(`raises PaymentError`, `raises CartEmpty | PaymentError`). Combining calls
unions their leaf sets. The escaping error set of a `try call { ... }` handler
is `(unhandled leaves if else is present) ∪ (all leaves raised by arm bodies,
including bare raise)`.

```castle:valid
error CartEmpty

error PaymentError {
  Declined(reason: String, retryable: Bool),
  Timeout,
}

error CheckoutError = CartEmpty | PaymentError
```

## Infallible Default, `pure fn` & Inference

**[errors.infer.1]** Default `fn` and `pure fn` declarations are infallible.
`pure fn` restricts capability reach and open callback parameters
([fn.decl.2], [cap.pure.1]) and may declare `raises` (for deterministic
parsing or validation). Fallible internal helpers write
bare `raises` in the post-signature slot, and the compiler infers the least
fixed point of statically reachable raised leaves across the call graph
(including recursive helpers). Bare `raises` on a helper whose inferred error
set is empty fails with `error[castle/unused-raises]`.

```castle:valid
error InvalidEmail

pure fn parse_email(raw: String): String raises {
  if String.byte_len(raw) == 0 {
    raise InvalidEmail
  }
  String.trim(raw)
}
```

## Explicit Boundaries, Visible Error Sets & Ceilings

**[errors.boundaries.1]** Omitting `raises` on a function declaration
declares the empty error set: any error leaf escaping a function with no
`raises` clause fails with `error[castle/undeclared-error]`. Component exports
and capability operations must declare an explicit error set or be infallible;
bare `raises` at a component export or capability operation fails with
`error[castle/bare-raises-at-boundary]`.

Every explicit `raises E` clause follows one rule across boundaries and
internal helpers: callers see the declared set `E`, the body may raise any
subset of `E` including the empty set (exempt from
`error[castle/unused-raises]`), and raising a leaf outside `E` fails with
`error[castle/undeclared-error]`. A call's **visible error set** is `E` when
the callee declares an explicit `raises E` (the empty set when omitted), and
its inferred error set when the callee is an internal helper with bare
`raises`. Because set aliases are transparent, adding a leaf to a nested alias
widens an export's expanded set; compiler facts record expanded export error
sets so behavior diffs surface widening across builds.

## Concrete Callback Error Sets

**[errors.callbacks.1]** Callback parameters ([fn.values.1]) are either
infallible (`fn(A): B`, `pure fn(A): B`) or declare a concrete explicit error
set (`fn(A): B raises E`, `pure fn(A): B raises E`). Bare `raises` on a
callback parameter type (`fn(A): B raises`) fails with
`error[castle/bare-raises-at-boundary]`. Subset subtyping accepts any narrower
or infallible named function; passing a function whose visible error set
exceeds the callback parameter's set fails with
`error[castle/undeclared-error]`.

## Per-Call `try` & `raise`

**[errors.try.1]** Every propagating call requires prefix `try` bound
directly to that single call at precedence 1 ([values.operators.1]):
`try load_user(id).name` parses as `(try load_user(id)).name`,
`try load_user(id)?.profile` parses as `(try load_user(id))?.profile`,
`!try ready(x)` parses as `!(try ready(x))`, `try f(x) + 1` parses as
`(try f(x)) + 1`, and `raw |> try parse_step()` is a valid propagating pipe
step ([fn.calls.3]). Applying `try` to a non-call operand (`try raw`,
`try (1 + 2)`, `try { f() }`) fails with `error[castle/syntax-error]`. In
nested raising calls, a handler on an outer call covers only that outer call
while inner `try` errors propagate outward. Calling a raising function without
`try` or a handler fails with `error[castle/unhandled-error]`. Applying `try`
to an infallible call fails with `error[castle/unused-try]`.

`raise` sits at precedence 2 ([values.operators.1]) and has type `Never`
([values.void.1]), so `user?.name or raise NotFound` parses as
`user?.name or (raise NotFound)` ([types.option.3]).

```castle:valid
error EmptyInput

pure fn non_empty(raw: String): String raises {
  if String.byte_len(raw) == 0 {
    raise EmptyInput
  }
  raw
}

pure fn clean(raw: String): String raises {
  let trimmed = String.trim(raw)
  trimmed |> try non_empty()
}
```

```castle:error(castle/unused-try)
pure fn doubled(n: Int): Int {
  try Int.wrapping_add(left: n, right: n)
}
```

## Single-Call Exhaustive Handling

**[errors.handle.1]** There is no `catch` keyword and no multi-statement
`try { ... }` block. `try call { Leaf => ... }` attaches to a single raising
call (not a pipe chain or arbitrary expression) and is exhaustive by default.

- **Head-position ban:** any `try` expression (both propagating `try call` and
  handler `try call { ... }`) in a block-headed position (`if`/`match`/`guard`
  conditions, direct-form `for` iterables, and `for ... with`/`loop with`
  initializers) fails with `error[castle/try-in-head]` unless enclosed in
  delimiters (`(...)`, `[...]`, `{...}`). Bind the call with `let` on its own
  line, or parenthesize `(try ...)` ([values.eval.2]).
- **No catch-alls or missing arms:** wildcard (`_`), `else => ...`, bare
  variable binding (`other => ...`), and set-name arms (`PaymentError => ...`)
  fail with `error[castle/error-catch-all]`. Omitting a leaf from the call's
  visible error set fails with `error[castle/missing-error-arm]`. Explicit
  multi-leaf or-patterns
  (`PaymentError.Declined | PaymentError.Timeout => ...`) are permitted and
  bind nothing (matching [fn.match.1]).
- **No dead or duplicate handlers:** naming a leaf outside the call's visible
  error set, repeating a leaf across arms or inside an or-pattern, or writing
  any `else` re-raise clause (`else raise`, `else { ... }`, or
  `else(name) { ... }`) when every leaf in the visible error set is already
  handled fails with `error[castle/dead-error-arm]`.
- **Arm bodies & bare `raise`:** every arm must produce the call's success
  type or diverge (`return`, `break`, `continue`, `raise Other`, or bare
  `raise` in single-leaf or multi-leaf arms, re-raising the matched leaf with
  its original payload intact). Bare `raise` binds to the nearest enclosing
  handler arm or handler `else` block; bare `raise` outside a handler arm or
  handler `else` block fails with `error[castle/invalid-raise]`. A newline or
  closing delimiter (`}`, `)`, `,`, `]`) ends bare `raise` ([values.eval.2]).
- **`else` placement:** `else` must appear last in a handler block; any arm
  following `else` fails with `error[castle/syntax-error]`. An `else`-only
  handler block is permitted.

```castle:error(castle/try-in-head)
error NotFound

fn fetch_flag(id: Int): Bool raises NotFound {
  raise NotFound
}

fn check(id: Int): String {
  if try fetch_flag(id) {
    "found"
  } else {
    "missing"
  }
}
```

## Partial Handling & Static Observability

**[errors.else.1]** Partial handling inside a fallible function uses one of
three final forms: `else raise`, `else { ... }`, or `else(name) { ... }`
(where `name` is a user-chosen local identifier obeying [fn.bindings.1]), with
a single terminal bare `raise` line in block forms:

```castle:valid
error InvalidInput
error EmptyName

pure fn check_name(raw: String): String raises {
  if String.byte_len(raw) == 0 {
    raise EmptyName
  }
  if String.byte_len(raw) > 50 {
    raise InvalidInput
  }
  raw
}

pure fn normalize_name(raw: String): String raises {
  try check_name(raw) {
    EmptyName => "anon"
    else(err) {
      let _ = err.name
      raise
    }
  }
}
```

The `else(name)` binding exposes only `name.name: String` — the static
canonical leaf name from the error declaration (such as
`"PaymentError.Timeout"`), never rendering payload data. The binding itself
cannot be stored, passed, or returned (`error[castle/error-value-escape]`).

Every normal control-flow path inside `else { ... }` or `else(name) { ... }`
must reach the single terminal bare `raise`. Omitting the terminal bare
`raise` (such as `else { "failed" }`), writing `else raise Other`, adding an
extra non-terminal `raise`, early `return`, external `break` or `continue`,
`raise Other`, propagating `try`, or any `raise` inside nested handlers all
fail with `error[castle/invalid-else-raise]`. Locally handling an inner `try`
inside an `else` block never overwrites the active outer error re-raised by
the terminal bare `raise`.

## Anti-Swallowing & Diff Visibility

**[errors.diff.1]** A leaf newly added to a call's **visible error set**
cannot be absorbed without an explicit source edit to a handler
(`compiler-checked`). Leaves newly raised beneath an unchanged explicit
ceiling or callback set are not compile errors. Compiler facts record declared
sets, inferred sets, per-caller absorbed leaves, and leaf-to-arm routing so
behavior diffs surface beneath-ceiling drift and deliberate swallowing rather
than reporting a shrinking error set.

## Errors vs. Traps & No Implicit Cleanup

**[errors.traps.1]** `raises` covers expected domain, validation, and
external/capability failures — never ambient arithmetic ([values.int.2],
[values.decimal.2], [values.float.1]) or indexing ([types.collections.1]).
Castle provides no `panic!`, no `.unwrap()`, and no trapping `xs[i]` indexing.
Neither `raise` propagation nor traps run implicit user cleanup,
`defer`/`finally`, or implicit rollback. Traps (language hazards in
[diagnostics.md](../diagnostics.md) and host resource limits) are uncatchable
in guest code and terminate the invocation immediately.
