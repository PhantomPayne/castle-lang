<!-- doc: kind=reference craft=co-rough certainty=likely -->

# Core: Control Flow, Loops & `guard`

Bounded `for` iteration (direct and piped), closure-free `with` accumulation,
general `loop` state machines, statement-only diverging jumps (`return`,
`break`, `continue`), `guard` with binding-attached narrowing, type-based
unreachable code, and interaction with `pure fn` and static reach. Rationale
lives in
[ADR 0001](../adrs/0001-fresh-one-shot-invocation-semantics.md),
[ADR 0002](../adrs/0002-named-functions-no-lambdas.md),
[ADR 0009](../adrs/0009-universal-is-narrowing-and-catch-all-scope.md),
[ADR 0014](../adrs/0014-explicit-error-model.md),
[ADR 0015](../adrs/0015-capabilities-and-static-reach.md),
[ADR 0016](../adrs/0016-loops-jumps-and-closure-free-accumulation.md), and
[ADR 0017](../adrs/0017-guard-and-binding-attached-narrowing.md).

## Bounded Iteration (`for` & `|> for`)

**[cf.for.1]** `for` iterates sequentially over a `List<T>` using either the
direct form `for <binder> in <expr> { ... }` or the piped form
`<expr> |> for <binder> { ... }` ([fn.calls.3]):

- **Binder & scope:** `<binder>` is a `lower` local identifier or `_`
  ([fn.decl.1]), shares the loop body's scope, and obeys [fn.bindings.1]
  (shadowing an enclosing block's local or a top-level function fails with
  `error[castle/local-shadow-cross-block]`).
- **Iterable:** `<expr>` must have type `List<T>`
  (`error[castle/type-mismatch]` otherwise) and evaluates once before iteration
  begins; `<expr>` cannot see `<binder>`. In the direct form's `<expr>`,
  unparenthesized `try` fails with `error[castle/try-in-head]`
  ([values.eval.2]), and a record literal requires parentheses
  (`error[castle/syntax-error]`). A direct-form `for` used as any binary
  operand, including the left side of `|>`, requires parentheses
  (`error[castle/syntax-error]`); the piped form is an ordinary pipe step
  ([fn.calls.3]), so `ids |> try load_all() |> for x { ... }` is valid, and
  any non-call, non-`for`, non-propagating-`try` pipe target fails with
  `error[castle/invalid-pipe-target]`.
- **Plain `for`:** Without `with`, `for` evaluates to `Void`. The body must
  evaluate to `Void` or `Never` (`error[castle/unused-value]` otherwise), and
  only bare `break` and bare `continue` are permitted ([cf.jumps.1]).
- **Counted & collection helpers:** Core provides ordinary `pure fn` helpers
  returning `List<...>` rather than overloading `for` across multiple types
  ([values.int.3], [types.collections.1]):
  - `Int.range(start: Int, end: Int): List<Int>` yields
    `start, start + 1, ..., end - 1`, returns `[]` when `start >= end`, and
    raises no arithmetic trap (including when `end - start` would overflow
    `Int`). When an `Int.range(...)` call appears directly
    as the iterable of `for` or piped directly into `for`
    (`Int.range(...) |> for`), iteration runs in constant space without
    materializing the list.
  - `Map.entries<K, V>(map: Map<K, V>): List<MapEntry<K, V>>` returns entries
    in insertion order using the built-in `record MapEntry<K, V> { key: K, value: V }`.
  - `Set.to_list<T>(set: Set<T>): List<T>` returns elements in insertion order.
  - Bare `String` and `Bytes` iteration are rejected (`[values.bytes.1]`,
    `error[castle/type-mismatch]`).

```castle:valid
pure fn sum_squares(n: Int): Int {
  for i in Int.range(start: 0, end: n) with acc = 0 {
    acc + (i * i)
  }
}
```

## Loop-Carried Accumulation (`for ... with`)

**[cf.for.2]** Adding `with` turns `for` into a value-producing expression
returning the final state type `S`:

```castle:pseudo
for <binder> in <expr> with <acc>[: S] = <init> { ... }
<expr> |> for <binder> with <acc>[: S] = <init> { ... }
```

- **State binding:** A single state binding `<acc>` (`lower` identifier, not
  `_`, which fails with `error[castle/syntax-error]`) shares the loop body's
  scope and obeys [fn.bindings.1] (`error[castle/local-shadow-cross-block]`).
  `<binder>` and `<acc>` must have distinct names
  (`error[castle/duplicate-declaration]` otherwise). The piped form rejects an
  `in <expr>` clause (`error[castle/syntax-error]`). Multi-field state uses a
  nominal `record` with same-type spread ([types.spread.1]).
- **Evaluation order & head checks:** `<expr>` evaluates first, then `<init>`.
  Neither can reference `<binder>` or `<acc>`. Unparenthesized `try` in
  `<init>` fails with `error[castle/try-in-head]` ([values.eval.2]), and a
  record literal in `<init>` requires parentheses
  (`error[castle/syntax-error]`).
- **Local inference:** Under [fn.types.1], an expected type on the `for ... with`
  expression flows into `<init>`, or authors may annotate `: S` on `<acc>`
  when `<init>` needs an expected type (such as `[]` or `.None`).
- **Iteration & exit:** The body's tail expression must have type `S` or
  `Never` and supplies the next value of `<acc>`. When the list ends (including
  zero iterations), the expression evaluates to the final `S`. Both
  `continue <expr>` and `break <expr>` require an explicit operand of type `S`;
  bare `continue` or `break` fails with `error[castle/invalid-jump]`
  ([cf.jumps.1]), preventing ambiguity after same-block `let acc = ...`
  rebinding.

```castle:valid
pure fn is_positive(n: Int): Bool {
  n > 0
}

pure fn double_capped(items: List<Int>, limit: Int): List<Int> {
  items
    |> List.filter(keep: is_positive)
    |> for item with acc: List<Int> = [] {
      if List.len(acc) >= limit {
        break acc
      }
      List.push(items: acc, value: item * 2)
    }
}
```

## General Loops (`loop` & `loop with`)

**[cf.loop.1]** `loop` expresses unbounded or pull-driven iteration (such as
cursor pagination, batched reads, or binary search). Castle has no `while`
keyword; place `guard <cond> else { break ... }` inside `loop`.

- **Plain `loop { ... }`:** Repeats until `break`, `return`, or `raise`. Body
  fall-through must have type `Void` or `Never` (`error[castle/unused-value]`
  otherwise). Result type `R` comes from the expected type if present, or
  otherwise from the first complete non-`Never` `break` targeting the loop in
  source order ([fn.types.1]). Bare `break` contributes `Void`; mixing bare
  `break` with non-`Void` `break expr` fails with `error[castle/type-mismatch]`.
  A `loop` with zero `break` statements targeting it (or whose `break`
  operands all synthesize `Never`) has type `Never` regardless of expected
  type.
- **Stateful `loop with <state>[: S] = <init> { ... }`:** Carries a single
  state binding `<state>` (`lower` identifier, not `_`, which fails with
  `error[castle/syntax-error]`), sharing the body's
  scope and obeying [fn.bindings.1]
  (`error[castle/local-shadow-cross-block]`). Result type `R` is derived from
  `break` statements targeting the loop identically to plain `loop`. `<init>`
  cannot reference `<state>` and does not inherit an expected type from `R`
  because state `S` and result `R` are independent (annotate `: S` when
  `<init>` is `[]` or `.None`). Unparenthesized `try` in `<init>` fails with
  `error[castle/try-in-head]` ([values.eval.2]), and a record literal in
  `<init>` requires parentheses (`error[castle/syntax-error]`).
- **Explicit path termination:** A `loop with` body must have type `Never`
  (every normal control-flow path diverges via `continue <next_state>` of type
  `S`, `break` of type `Void` or `break <result>` of type `R`, `return`,
  `raise`, or another `Never`-typed expression). Falling through the end of
  the body fails with `error[castle/loop-fallthrough]`. Multi-field state uses
  a nominal `record` with same-type spread ([types.spread.1]).
- **Binary operands:** Using `loop` as a binary operand requires parentheses
  ([values.eval.2]).

```castle:valid
record SearchState {
  lo: Int,
  hi: Int,
}

pure fn find_index(items: List<Int>, target: Int): Option<Int> {
  let start = SearchState { lo: 0, hi: List.len(items) - 1 }
  loop with s = start {
    if s.lo > s.hi {
      break .None
    }
    let mid = s.lo + ((s.hi - s.lo) / 2)
    guard List.get(items: items, index: mid) is .Some(val) else { break .None }
    if val == target {
      break .Some(mid)
    }
    if val < target {
      continue SearchState { ...s, lo: mid + 1 }
    } else {
      continue SearchState { ...s, hi: mid - 1 }
    }
  }
}
```

## Diverging Statements (`return`, `break`, `continue`)

**[cf.jumps.1]** `return`, `break`, and `continue` are diverging statements,
not general subexpressions. They are valid as statements inside blocks and as
single-statement `match` or `try` handler arm bodies (giving the enclosing
block or arm type `Never`). Placing `return`, `break`, or `continue`
*directly* as an operand (such as an `or` fallback or binary operand), head
expression (such as `if return`, `guard break`, or `for x in continue`), call
argument, literal element or field, or `let` initializer fails with
`error[castle/syntax-error]`; nested blocks and arms inside them (such as
`let r = if flag { return 0 } else { x }`) are permitted.

- **Termination & operands:** A newline or `}` terminates bare `return`,
  `break`, and `continue` ([values.eval.2]). When followed by an operand on the
  same line, the operand parses as a full expression (`return a + b` parses as
  `return (a + b)`).
- **`return`:** `return expr` checks `expr` against the enclosing function's
  declared return type. Bare `return` is valid only in `: Void` functions
  (`error[castle/type-mismatch]` otherwise).
- **Unlabeled `break` & `continue`:** Jumps target strictly the nearest
  enclosing `for` or `loop` (a `break` or `continue` nested inside a block in
  a loop's own header targets the enclosing outer loop; extract a named helper
  and use `return` for multi-level exits). Using `break` or `continue` outside
  a loop, or with a missing or unexpected operand for the enclosing loop kind,
  fails with `error[castle/invalid-jump]`:

| Enclosing loop | `continue` | `break` | Body tail |
|---|---|---|---|
| Plain `for` | bare | bare | `Void` or `Never` |
| `for ... with` | `continue s` (`S`) | `break s` (`S`) | `S` or `Never` |
| Plain `loop` | bare | bare (`Void`) or `break r` (`R`) | `Void` or `Never` |
| `loop with` | `continue s` (`S`) | bare (`Void`) or `break r` (`R`) | `Never` |

- **Interaction with `try ... else`:** Inside an error handler's
  `else { ... raise }` or `else(name) { ... raise }` block ([errors.else.1]),
  early `return` and any `break` or `continue` targeting a loop outside the
  `else` block fail with `error[castle/invalid-else-raise]`. A loop wholly
  inside the `else` block may use `break` and `continue` targeting itself.

```castle:error(castle/invalid-jump)
pure fn bad_exit(n: Int): Int {
  break n
}
```

## `guard` & Binding-Attached Narrowing

**[cf.guard.1]** `guard <cond> else { ... }` validates preconditions and
exits early without adding block nesting.

- **Syntax & position:** `guard` is statement-only (evaluating to `Void` on
  pass; using `guard` as an expression or bare single-statement `match`/`try`
  arm fails with `error[castle/syntax-error]`). `else` must sit on the same
  line as the last token of `<cond>`
  ([values.eval.2]) and must introduce a `{ ... }` block, never `else if`
  (`error[castle/syntax-error]` otherwise). Unparenthesized `try` in `<cond>`
  fails with `error[castle/try-in-head]`, and record literals in `<cond>`
  require parentheses (`error[castle/syntax-error]`).
- **Condition & narrowing:** `<cond>` must have type `Bool`
  (`error[castle/type-mismatch]` otherwise). Positive `&&` conjuncts may use
  `expr is .Case` or `expr is .Case(v)` under [fn.narrow.1]; placing a binding
  `is` pattern under `!`, under `||`, or in a stored `Bool` fails with
  `error[castle/invalid-narrowing]`. Compiler facts record every `is` and `==`
  test on a 3+-case variant inside `guard` identically to `if`
  ([fn.narrow.1]).
- **Mandatory divergence:** The `else` block must have type `Never` (every
  normal path exits via `return`, `raise`, `break`, `continue`, or another
  diverging expression). Falling through fails with
  `error[castle/guard-must-diverge]`.
- **Scope & binding-attached narrowing:** Payload bindings and path narrowings
  from positive `&&` conjuncts enter subsequent `&&` conjuncts and all
  subsequent statements in the **enclosing block**, never the `else` block.
  Same-block rebinding (`guard user is .Some(user) else { ... }`) is allowed
  (inside `else`, `user` remains the original binding); shadowing an enclosing
  block's local or a top-level function fails with
  `error[castle/local-shadow-cross-block]`. Path narrowing attaches to the
  **binding**, not the identifier name: rebinding the root via
  `let order = ...` drops its narrowing for subsequent statements (stale
  payload reads fail with `error[castle/unknown-field]`, [fn.narrow.1]).
- **Interaction with `try ... else`:** Any `guard` inside a handler
  `else { ... raise }` or `else(name) { ... raise }` block whose `else` exits
  via `return`, `raise`, or external `break`/`continue` fails with
  `error[castle/invalid-else-raise]` ([errors.else.1]); a `guard` whose `else`
  jumps strictly to a loop wholly inside the handler `else` block (or uses
  another non-exiting `Never` expression permitted by [errors.else.1]) is valid.

```castle:valid
variant Payment {
  Pending,
  Authorized(auth_id: String),
}

record Order {
  payment: Payment,
}

pure fn auth_code(order: Order): Option<String> {
  guard order.payment is .Authorized else { return .None }
  .Some(order.payment.auth_id)
}
```

## Unreachable Code, `pure fn` & Static Reach

**[cf.unreachable.1]** Any statement in a block following a `Never`-typed
statement — including `return`, `raise`, `break`, `continue`, a `loop` with
no `break`, an exhaustive `match` or `if`/`else` whose branches all diverge,
or a `let` binding whose initializer has actual synthesized type `Never` (even
with an explicit `: T` annotation) — fails with
`error[castle/unreachable-code]`. Reachability is strictly type-based with no
constant folding: `if false { ... }` has a `Bool` condition and is not
rejected.

Both `for` and `loop` are permitted inside `pure fn` ([cap.pure.1] guarantees
empty capability reach, not totality; host resource limits bound execution).
Under [cap.reach.1], capability operations inside a `for` or `loop` body
always count toward static reach even for zero-iteration iterables such as
`Int.range(start: 0, end: 0)`.
