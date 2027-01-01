<!-- doc: kind=reference craft=co-rough certainty=likely -->

# Core: Functions, Pipes, `match` & Narrowing

Function declarations, downward-only named function passing, labeled calls,
pipes, local inference, `if`/`else`, exhaustive `match`, and universal `is`
narrowing. Rationale lives in
[ADR 0002](../adrs/0002-named-functions-no-lambdas.md),
[ADR 0007](../adrs/0007-plain-functions-and-pipes-no-methods.md),
[ADR 0009](../adrs/0009-universal-is-narrowing-and-catch-all-scope.md),
[ADR 0010](../adrs/0010-labeled-calls-by-arity.md), and
[ADR 0012](../adrs/0012-local-type-inference-no-call-type-args.md).

## Declarations & `pure fn`

**[fn.decl.1]** Functions are declared with `fn` or `pure fn` with a fixed
parameter list (no default or variadic parameters). Every parameter has a name
and type, and every declaration specifies an explicit return type, including
`: Void`; omitting the return type fails with
`error[castle/return-type-required]`. Overloading is forbidden (one name, one
signature; duplicate names fail with `error[castle/duplicate-declaration]`).
Declaration casing is strict: types, capabilities, error declarations,
variant cases, error leaves, and type parameters use `Upper`; functions,
capability operations, fields, and locals use `lower`; built-in constants use
`UPPER_CASE` (`error[castle/invalid-identifier-casing]`). Generic declarations
accept unbounded data-type parameters (`fn first<T>(xs: List<T>): Option<T>`,
constrained by [types.data.1]).

```castle:valid
pure fn first_or_zero(xs: List<Int>): Int {
  xs |> List.get(index: 0) or 0
}
```

**[fn.decl.2]** A `pure fn` cannot reach any capability or declare an open
`fn(...)` parameter, checked transitively at its definition ([cap.pure.1]).
Violating either condition fails with
`error[castle/pure-function-violation]`. A `pure fn` may declare `raises`
([errors.infer.1]).

## Named Functions Only

**[fn.values.1]** Function types (`fn(A): B`, `pure fn(A): B`) may appear
**only as the whole type of a parameter of a top-level function declaration**.
Nested function types (such as `fn(fn(Int): Int): Int`), anonymous lambdas,
capturing closures, trailing block parameters, returning functions, storing
functions in records/variants/error payloads/collections/`let` bindings, or
instantiating a generic type parameter with a function type all fail with
`error[castle/function-value-escape]`.

A function parameter may be forwarded whole to another call, and qualified
functions (such as `String.trim`) may be passed as function arguments. Indirect
calls through `fn(...)` parameters are always positional (including when
piped), determined by the static callee kind. A `pure fn(...)` parameter
accepts only a declared `pure fn` or a forwarded `pure fn(...)` parameter
([cap.pure.1]). Standard collection combinators (`List.map`, `List.filter`,
`List.filter_with`) are `pure fn` taking `pure fn(...)` callbacks
([cap.callbacks.1]). An open `fn(...)` parameter on a plain `fn` charges the
supplied function's or capability operation's reach to the site that names it
under the naming rule ([cap.reach.1]); callback error sets are either
infallible or concrete `raises E` ([errors.callbacks.1]). Parameterized
higher-order helpers pass context explicitly:

```castle:pseudo
pure fn List.filter_with<T, C>(
  items: List<T>,
  ctx: C,
  keep: pure fn(T, C): Bool,
): List<T>
```

```castle:valid
pure fn exceeds_min(total: Decimal, min_total: Decimal): Bool {
  total > min_total
}

pure fn big_totals(totals: List<Decimal>, floor: Decimal): List<Decimal> {
  totals |> List.filter_with(ctx: floor, keep: exceeds_min)
}
```

## Calls & Pipes

### Plain Calls & Casing

**[fn.calls.1]** Castle has no methods, no type-attached `impl` blocks, no
`self` receiver parameter, and no extension methods (`drawbridge impl` remains
the composition-root syntax). Writing method-call syntax, a type-attached `impl`
block, or a `self` receiver fails with `error[castle/method-syntax-unsupported]`.
Calls are direct (`f(...)`) or qualified (`Name.lower(...)`, reserved in core
for built-in namespaces and capabilities). Unresolved identifiers or qualified
names fail with `error[castle/unresolved-name]`. Qualified casing is strict:
`Name.lower` names a function or capability operation, `Name.Upper` names a
variant case constructor or grouped error leaf, and `Name.UPPER_CASE` names a
built-in constant (such as `Int.MIN`); violations fail with
`error[castle/invalid-identifier-casing]`.

### Declared-Arity Labeling

**[fn.calls.2]** Call-argument labeling is governed by the callee's **declared
parameter count** (counting any piped argument):

- **1 declared parameter:** single positional argument with no label
  (`String.trim(raw)`).
- **2+ declared parameters:** every argument inside `(...)` is labeled in
  declaration order (`line_total(price: 19.99, quantity: 2)`), with no mixing
  and no shorthand (`f(price:)`).

Wrong argument count, missing/forbidden/unknown/duplicate/out-of-order labels,
re-binding parameter 0 in a pipe, or piping into a 0-parameter function fail
with `error[castle/call-argument-error]`.

```castle:valid
pure fn line_total(price: Decimal, quantity: Int): Decimal {
  price * Decimal.from_int(quantity)
}

pure fn invoice_line(raw_label: String, price: Decimal, quantity: Int): String {
  let clean = String.trim(raw_label)
  let total = line_total(price: price, quantity: quantity)
  "${clean}: ${total}"
}
```

### Pipes (`|>`)

**[fn.calls.3]** The pipe operator `x |> f(...)` evaluates `x` first, binds `x`
to parameter 0 (never the first unfilled parameter), and validates the
remaining arguments against `f`'s remaining parameters under [fn.calls.2]
(`error[castle/call-argument-error]`). For 2+-parameter functions, every
remaining argument inside `(...)` stays labeled (`xs |> List.get(index: 0)`).
The right-hand side must be a function call (`x |> f()`, never bare `x |> f`)
or a propagating call `x |> try f(...)` ([errors.try.1], with no handler block
inside a pipe step); non-call targets, handler blocks, variant cases, and
`newtype` constructors fail with `error[castle/invalid-pipe-target]`.

```castle:valid
pure fn normalize(raw: String): String {
  raw
    |> String.trim()
    |> String.to_lower()
}
```

## Bindings, Blocks & Unused Values

**[fn.bindings.1]** Blocks are expression-oriented and evaluate to their final
expression; an empty block `{}` or a block ending in `let` or an `else`-less
`if` has type `Void`. Parameters share the body's scope (so
`let raw = String.trim(raw)` is valid). Local bindings are immutable
(`let x = expr` or `let x: T = expr`). Rebinding a local name within the same
block is permitted; shadowing a local from an enclosing block or a top-level
function fails with `error[castle/local-shadow-cross-block]`. Discarding a
non-`Void`, non-`Never` expression result fails with
`error[castle/unused-value]`; write `let _ = expr` to discard explicitly.

## Type Checking & Local Inference

**[fn.types.1]** Whenever an expression's type does not match its expected
type (unless a more specific diagnostic applies), checking fails with
`error[castle/type-mismatch]`. Type inference is
strictly local (no call-site `<T>` syntax): an expression's type comes from its
syntax, operands, and expected type — never from later statements. Unsolved
type parameters fail with `error[castle/type-annotation-required]`. Arguments
needing an expected type (`[]`, `.None`) solve after concrete arguments
(`List.push(items: [], value: 1)`). Without an expected type, `if`/`match`
branches and list literals take it from the first complete member. `==` and
`!=` propagate expected types bidirectionally. `Never` is never inferred for a
type parameter, and `Option<Never>` does not fit `Option<Int>`.

## Branching (`if` / `else`)

**[fn.branch.1]** Conditions in `if` must have type `Bool`
(`error[castle/type-mismatch]` otherwise). An `if` used as a value requires an
`else` branch whose type matches the `then` branch. An `if` without `else` is
allowed only in statement position and has type `Void`.

## Exhaustive `match`

### Targets & Patterns

**[fn.match.1]** `match` inspects a value against ordered arms whose result
expressions must share one type. `match` on a record, collection, `newtype`,
`Bytes`, or `Void` fails with `error[castle/invalid-match-target]`. Patterns
are **flat** (no nested patterns), **bind** names (never comparing against
existing locals), and may not shadow an enclosing block's local or top-level
function (`error[castle/local-shadow-cross-block]`). Bare `.Case` matches any
payload. Single-field parenthesized patterns take no label (`.Some(v)`,
`.Authorized(_)`); multi-field parenthesized patterns list every field by label
or name-binding shorthand (`.Captured(payment_id, amount)`). Or-patterns
(`.A | .B => ...`) bind nothing.

### Exhaustiveness & Catch-All Ban

**[fn.match.2]**

- **Closed domains** (`variant`, `Option<T>`, `Bool`) require every case to be
  covered; omitting a case fails with `error[castle/missing-match-arm]`. A
  catch-all top-level arm — `else => ...`, `_ => ...`, or a bare binding
  `other => ...` — on a closed domain fails with
  `error[castle/closed-domain-else]`.
- **Open domains** (`Int`, `Decimal`, `Float`, `String`) match literal patterns
  and require a final `else => ...` arm (`error[castle/missing-match-arm]`
  otherwise).
- Duplicate or shadowed arms fail with `error[castle/unreachable-arm]`.

```castle:valid
variant Payment {
  Pending,
  Authorized(auth_id: String),
  Captured(payment_id: String, amount: Decimal),
}

pure fn status_label(p: Payment): String {
  match p {
    .Pending => "pending"
    .Authorized(_) => "authorized"
    .Captured(payment_id: _, amount) => "captured ${amount}"
  }
}
```

## Universal `is` Testing & Path Narrowing

**[fn.narrow.1]** Single-case checks use `expr is .Case` (and flat case
patterns such as `expr is .Some(v)` or `expr is .Captured(payment_id, amount)`
for payload binding) uniformly across all closed variants, including
`Option<T>`. Plain `expr is .Case` with no binder is an ordinary `Bool`
expression; storing its result narrows nothing.

- **Path narrowing & binding scope:** in a positive `&&` conjunct of an `if`
  condition, `is` binds pattern names and narrows an immutable local-root
  record-field path (unlocking payload fields such as `order.payment.auth_id`
  or `opt.value`) for subsequent `&&` conjuncts and the `then` branch.
- **Restriction on binders:** `expr is .Case(...)` with binders is permitted
  only as a positive `&&` conjunct of an `if` condition. Placing it under `!`,
  under `||`, or in a stored `Bool` fails with `error[castle/invalid-narrowing]`.
- **No negative narrowing:** failed `is` tests narrow nothing in `else`
  branches or after `!`.
- **Diff visibility:** compiler facts record every `is` and `==` test on a
  variant with 3 or more cases so behavior diffs surface affected sites when a
  new case is added.

```castle:valid
pure fn greeting(user: Option<String>): String {
  if user is .Some(name) && String.byte_len(name) > 0 {
    "Hello, ${name}"
  } else {
    "Hello, guest"
  }
}
```
