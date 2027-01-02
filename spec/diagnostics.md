<!-- doc: kind=reference craft=co-rough certainty=likely -->

# Diagnostics

Castle identifies every language-defined compile-time error and runtime trap
with a stable namespaced diagnostic ID (`<namespace>/<slug>`, built-ins under `castle/<slug>`) rather than a numeric code.

## Diagnostic Contract

- **Compile errors** use `error[<namespace>/<slug>]` in prose and diagnostics output,
  `castle:error(<namespace>/<slug>)` on code fences, and `@expect fail:<namespace>/<slug>` in
  `conformance/` scenarios (with `@stage` matching the registry `Layer`).
  Every compile error carries four fields: **span** (file, line, column),
  **cause** (the offending expression or declaration), **missing fact** (the
  rule or requirement violated), and **fix hint** (a concrete edit to resolve
  it).
- **Runtime traps** use `trap[<namespace>/<slug>]` in prose and trap reports,
  `castle:trap(<namespace>/<slug>)` on code fences, and `@expect trap:<namespace>/<slug>` in
  `conformance/` scenarios staged at `run`. Trap reports identify the trap
  slug and runtime execution context; trap-to-span reporting is owned by the
  runtime design.
- Once a slug is published in a stable spec chapter, renaming or repurposing
  it requires a language ADR.

## Error Registry

| ID | Layer | Summary | Spec Rule |
|---|---|---|---|
| `castle/ambiguous-leading-dot` | parse | Malformed line-leading `.` that cannot start a case constructor | [values.eval.2] |
| `castle/bare-raises-at-boundary` | check | Bare `raises` used at a component export, capability operation, or callback parameter type | [errors.boundaries.1], [errors.callbacks.1], [cap.decl.1] |
| `castle/call-argument-error` | check | Wrong argument count, missing/forbidden/unknown/duplicate/out-of-order label, or piping into nullary function | [fn.calls.2] |
| `castle/capability-value-escape` | check | Capability name used in a value, binding, field, or type position | [cap.decl.1] |
| `castle/closed-domain-else` | check | Catch-all (`else`, `_`, or bare binding) used in `match` over a closed domain | [fn.match.2] |
| `castle/comparison-chain` | parse | Chained non-associative comparison or `is` operator without parentheses | [values.operators.1] |
| `castle/cross-type-spread` | check | Record spread source differs from target record type or type arguments | [types.spread.1] |
| `castle/cyclic-error-set` | check | Named error-set aliases form a cycle | [errors.leaves.1] |
| `castle/dead-error-arm` | check | Error handler arm names an unreachable or duplicate leaf, or uses an `else` re-raise clause after covering every leaf | [errors.handle.1] |
| `castle/dead-spread` | check | Spread leaves no surviving field outside the written leaf paths | [types.spread.3] |
| `castle/decimal-bare-division` | check | Bare `/` applied to `Decimal`; use `Decimal.div(dividend: ..., divisor: ..., scale: ..., rounding: ...)` | [values.decimal.2] |
| `castle/decimal-literal-out-of-range` | check | `Decimal` literal exceeds 34 significant digits or exponent range | [values.decimal.1] |
| `castle/duplicate-declaration` | check | Two declarations share the same name or collide with a built-in namespace, or `for` repeats the binder name for `with` | [fn.decl.1], [cap.decl.1], [cf.for.2] |
| `castle/duplicate-field` | check | Record literal or spread names the same field more than once | [types.spread.3] |
| `castle/duplicate-map-key` | check | `Map` literal repeats a constant key | [types.collections.1] |
| `castle/error-catch-all` | check | Wildcard (`_`), `else =>`, bare binding, or set-name arm used in a `try` error handler | [errors.handle.1] |
| `castle/error-value-escape` | check | Error leaf, error set, or `else(name)` metadata stored, passed, or returned as a value | [errors.channel.1], [errors.else.1] |
| `castle/float-literal-out-of-range` | check | `Float` literal overflows finite IEEE-754 `f64` | [values.float.1] |
| `castle/function-value-escape` | check | Function type outside parameter-whole-type position, nested function type, lambda/closure, standalone capability operation value, or `fn(...)` type on a capability operation | [fn.values.1], [cap.decl.1] |
| `castle/guard-must-diverge` | check | `guard` `else` block does not diverge (`Never`) on every normal path | [cf.guard.1] |
| `castle/implicit-numeric-conversion` | check | Operands or arguments mix `Int`, `Decimal`, and `Float` without conversion | [values.primitives.1] |
| `castle/integer-literal-out-of-range` | check | Integer literal exceeds signed 64-bit `Int` range | [values.int.1] |
| `castle/invalid-else-raise` | check | Handler `else` block omits its terminal bare `raise`, exits early, raises another error, uses `else raise Other`, has a propagating `try`, or raises inside a nested handler | [errors.else.1], [cf.jumps.1], [cf.guard.1] |
| `castle/invalid-identifier-casing` | check | Declaration or qualified name violates `Upper` / `lower` / `UPPER_CASE` casing rules | [fn.calls.1] |
| `castle/invalid-interpolation` | check | Interpolation expression type is outside the closed printable primitive set | [values.strings.2] |
| `castle/invalid-jump` | check | `break` or `continue` used outside a loop or with a missing or unexpected operand for the enclosing loop kind | [cf.jumps.1], [cf.for.2] |
| `castle/invalid-match-target` | check | `match` scrutinee is a record, collection, `newtype`, `Bytes`, or `Void` | [fn.match.1] |
| `castle/invalid-narrowing` | check | `is .Case(v)` used outside a positive `&&` conjunct of `if` or `guard` | [fn.narrow.1], [cf.guard.1] |
| `castle/invalid-operator-type` | check | Operator applied to operands of an unsupported type | [values.operators.1] |
| `castle/invalid-optional-chain` | check | `?.` applied to a non-`Option`, `Option<Option<R>>`, or non-field step | [types.option.2] |
| `castle/invalid-or-operand` | check | `or` applied to a non-`Option` LHS (such as `Bool`) or incompatible RHS | [types.option.3] |
| `castle/invalid-pipe-target` | check | Right-hand side of `\|>` is not a callable function call, propagating `try` call, or `for` loop step | [fn.calls.3], [cf.for.1] |
| `castle/invalid-raise` | check | Bare `raise` used outside a handler arm or handler `else` block, or `raise` applied to a group, set alias, or non-leaf expression | [errors.leaves.1], [errors.handle.1] |
| `castle/invalid-spread-path` | check | Deep-path spread traverses a non-record field (`Option`, variant, or `newtype`) | [types.spread.2] |
| `castle/invalid-variant-payload` | check | Variant or error leaf constructor uses wrong arity or violates single/multi-field label rules | [types.variants.1], [errors.channel.1] |
| `castle/local-shadow-cross-block` | check | Local `let`, `for`, `loop`, `with`, `is` pattern (in `if` or `guard`), `match`, error pattern, or `else(name)` binding shadows a binding from an enclosing block or top-level function | [fn.bindings.1], [cf.for.1], [cf.for.2], [cf.loop.1], [cf.guard.1] |
| `castle/loop-fallthrough` | check | `loop with` body can fall through normally instead of ending every path in `continue`, `break`, `return`, or `raise` | [cf.loop.1] |
| `castle/method-syntax-unsupported` | parse | Method call, type-attached `impl` block, `self` receiver, or extension method | [fn.calls.1] |
| `castle/missing-error-arm` | check | `try` error handler omits a visible error leaf without an `else` re-raise clause | [errors.handle.1] |
| `castle/missing-match-arm` | check | `match` omits required closed-domain cases or open-domain `else` arm | [fn.match.2] |
| `castle/missing-record-field` | check | Record literal omits a required field | [types.records.1] |
| `castle/non-data-type-arg` | check | Non-data type supplied to an unbounded generic type parameter | [types.data.1] |
| `castle/or-pipe-precedence` | parse | `\|>` appears to the right of `or` in the same chain without parentheses | [values.operators.1] |
| `castle/overlapping-spread-path` | check | Record spread updates both a prefix field and a nested path beneath it | [types.spread.3] |
| `castle/pure-function-violation` | check | `pure fn` reaches a capability or declares an open `fn(...)` parameter, or a call passes a non-`pure` function or capability operation to a `pure fn(...)` slot | [fn.decl.2], [cap.pure.1] |
| `castle/recursive-data-type` | check | Data type refers to itself directly or indirectly | [types.data.2] |
| `castle/return-type-required` | parse | Function declaration omits explicit `: ReturnType` (including `: Void`) | [fn.decl.1] |
| `castle/spread-must-be-first` | parse | Record spread is not first or appears more than once in a literal | [types.spread.1] |
| `castle/syntax-error` | parse | Malformed token, keyword misuse, or statement/expression syntax error | [values.lexical.1] |
| `castle/try-in-head` | parse | Unparenthesized `try` expression placed in a block-headed position (`if`, `match`, `guard`, `for`, `loop`) | [errors.handle.1], [cf.for.1], [cf.for.2], [cf.loop.1], [cf.guard.1] |
| `castle/type-annotation-required` | check | Generic type parameter cannot be solved locally from arguments or expected type | [fn.types.1] |
| `castle/type-mismatch` | check | Expression type does not match expected type | [fn.types.1] |
| `castle/undeclared-error` | check | Error leaf escapes an infallible function or exceeds a declared error set | [errors.boundaries.1], [errors.callbacks.1] |
| `castle/unhandled-error` | check | Raising call executed without per-call `try` or a handler block | [errors.try.1] |
| `castle/unknown-field` | check | Field name does not exist on target record or narrowed case | [types.records.1], [fn.narrow.1], [cf.guard.1] |
| `castle/unreachable-arm` | check | Duplicate or shadowed arm in `match` can never execute | [fn.match.2] |
| `castle/unreachable-code` | check | Statement follows a `Never`-typed statement or diverging `let` in the same block | [cf.unreachable.1] |
| `castle/unresolved-name` | check | Identifier or qualified name does not resolve in scope | [fn.calls.1] |
| `castle/untyped-leading-dot` | check | Leading-dot `.Upper` used without an expected variant type | [types.variants.2] |
| `castle/unused-raises` | check | Bare `raises` declared on an internal helper whose inferred error set is empty | [errors.infer.1] |
| `castle/unused-try` | check | Per-call `try` applied to an infallible call | [errors.try.1] |
| `castle/unused-value` | check | Non-`Void`, non-`Never` expression result discarded without `let _ =` | [fn.bindings.1], [cf.for.1], [cf.loop.1] |

## Trap Registry

| ID | Layer | Summary | Spec Rule |
|---|---|---|---|
| `castle/decimal-overflow` | run | `Decimal` result exponent exceeds IEEE `decimal128` range (−6143 to +6144) | [values.decimal.2] |
| `castle/decimal-precision-loss` | run | `Decimal` arithmetic or rounded operation requires more than 34 significant digits | [values.decimal.2] |
| `castle/divide-by-zero` | run | Integer or decimal division or remainder by zero | [values.int.2] |
| `castle/integer-overflow` | run | Signed 64-bit `Int` overflow, including negating the minimum value | [values.int.2] |
| `castle/invalid-wit-float` | run | Inbound WIT `f64` (including nested values) is `NaN` or `±Inf` | [values.float.2] |
| `castle/non-finite-float` | run | `Float` operation produces `NaN` or `±Inf` | [values.float.1] |
