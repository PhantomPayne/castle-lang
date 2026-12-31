<!-- doc: kind=reference craft=co-rough certainty=likely -->

# Diagnostics

Castle identifies every language-defined compile-time error and runtime trap
with a stable kebab-case slug rather than a numeric code.

## Diagnostic Contract

- **Compile errors** use `error[<slug>]` in prose and diagnostics output,
  `castle:error(<slug>)` on code fences, and `@expect fail:<slug>` in
  `conformance/` scenarios (with `@stage` matching the registry `Layer`).
  Every compile error carries four fields: **span** (file, line, column),
  **cause** (the offending expression or declaration), **missing fact** (the
  rule or requirement violated), and **fix hint** (a concrete edit to resolve
  it).
- **Runtime traps** use `trap[<slug>]` in prose and trap reports,
  `castle:trap(<slug>)` on code fences, and `@expect trap:<slug>` in
  `conformance/` scenarios staged at `run`. Trap reports identify the trap
  slug and runtime execution context; trap-to-span reporting is owned by the
  runtime design.
- Once a slug is published in a stable spec chapter, renaming or repurposing
  it requires a language ADR.

## Error Registry

| Slug | Layer | Summary | Spec Rule |
|---|---|---|---|
| `ambiguous-leading-dot` | parse | Malformed line-leading `.` that cannot start a case constructor | [values.eval.1] |
| `call-argument-error` | check | Wrong argument count, missing/forbidden/unknown/duplicate/out-of-order label, or piping into nullary function | [fn.calls.1] |
| `closed-domain-else` | check | Catch-all (`else`, `_`, or bare binding) used in `match` over a closed domain | [fn.match.1] |
| `comparison-chain` | parse | Chained non-associative comparison or `is` operator without parentheses | [values.operators.1] |
| `cross-type-spread` | check | Record spread source differs from target record type or type arguments | [types.spread.1] |
| `dead-spread` | check | Spread leaves no surviving field outside the written leaf paths | [types.spread.2] |
| `decimal-bare-division` | check | Bare `/` applied to `Decimal`; use `Decimal.div(dividend: ..., divisor: ..., scale: ..., rounding: ...)` | [values.primitives.3] |
| `decimal-literal-out-of-range` | check | `Decimal` literal exceeds 34 significant digits or exponent range | [values.primitives.3] |
| `duplicate-declaration` | check | Two declarations share the same name (overloading is forbidden) | [fn.decl.1] |
| `duplicate-field` | check | Record literal or spread names the same field more than once | [types.spread.2] |
| `duplicate-map-key` | check | `Map` literal repeats a constant key | [types.collections.1] |
| `float-literal-out-of-range` | check | `Float` literal overflows finite IEEE-754 `f64` | [values.primitives.4] |
| `function-value-escape` | check | Function used outside parameter-whole-type position, lambda, or closure | [fn.values.1] |
| `implicit-numeric-conversion` | check | Operands or arguments mix `Int`, `Decimal`, and `Float` without conversion | [values.primitives.1] |
| `integer-literal-out-of-range` | check | Integer literal exceeds signed 64-bit `Int` range | [values.primitives.2] |
| `invalid-identifier-casing` | check | Declaration or qualified name violates `Upper` / `lower` / `UPPER_CASE` casing rules | [fn.calls.1] |
| `invalid-interpolation` | check | Interpolation expression type is outside the closed printable primitive set | [values.strings.2] |
| `invalid-match-target` | check | `match` scrutinee is a record, collection, `newtype`, `Bytes`, or `Void` | [fn.match.1] |
| `invalid-narrowing` | check | `is .Case(v)` used outside a positive `&&` conjunct of `if` or `guard` | [fn.narrow.1] |
| `invalid-operator-type` | check | Operator applied to operands of an unsupported type | [values.operators.1] |
| `invalid-optional-chain` | check | `?.` applied to a non-`Option`, `Option<Option<R>>`, or non-field step | [types.option.2] |
| `invalid-or-operand` | check | `or` applied to a non-`Option` LHS (such as `Bool`) or incompatible RHS | [types.option.3] |
| `invalid-pipe-target` | check | Right-hand side of `\|>` is not a callable function call | [fn.calls.2] |
| `invalid-spread-path` | check | Deep-path spread traverses a non-record field (`Option`, variant, or `newtype`) | [types.spread.2] |
| `invalid-variant-payload` | check | Variant constructor uses wrong arity or violates single/multi-field label rules | [types.variants.1] |
| `local-shadow-cross-block` | check | Local `let` binding shadows a binding from an enclosing block or top-level function | [fn.bindings.1] |
| `method-syntax-unsupported` | parse | Method call, type-attached `impl` block, `self` receiver, or extension method | [fn.calls.1] |
| `missing-match-arm` | check | `match` omits required closed-domain cases or open-domain `else` arm | [fn.match.1] |
| `missing-record-field` | check | Record literal omits a required field | [types.records.1] |
| `non-data-type-arg` | check | Non-data type supplied to an unbounded generic type parameter | [types.data.1] |
| `or-pipe-precedence` | parse | `\|>` appears to the right of `or` in the same chain without parentheses | [values.operators.1] |
| `overlapping-spread-path` | check | Record spread updates both a prefix field and a nested path beneath it | [types.spread.2] |
| `pure-function-violation` | check | `pure fn` closure touches a capability or lets a raised error escape | [fn.decl.2] |
| `recursive-data-type` | check | Data type refers to itself directly or indirectly | [types.data.1] |
| `return-type-required` | parse | Function declaration omits explicit `: ReturnType` (including `: Void`) | [fn.decl.1] |
| `spread-must-be-first` | parse | Record spread is not first or appears more than once in a literal | [types.spread.1] |
| `syntax-error` | parse | Malformed token, keyword misuse, or statement/expression syntax error | [values.eval.1] |
| `type-annotation-required` | check | Generic type parameter cannot be solved locally from arguments or expected type | [fn.bindings.1] |
| `type-mismatch` | check | Expression type does not match expected type | [fn.branch.1] |
| `unknown-field` | check | Field name does not exist on target record or narrowed case | [types.records.1] |
| `unreachable-arm` | check | Duplicate or shadowed arm in `match` can never execute | [fn.match.1] |
| `unresolved-name` | check | Identifier or qualified name does not resolve in scope | [fn.calls.1] |
| `untyped-leading-dot` | check | Leading-dot `.Upper` used without an expected variant type | [types.variants.2] |
| `unused-value` | check | Non-`Void`, non-`Never` expression result discarded without `let _ =` | [fn.bindings.1] |

## Trap Registry

| Slug | Layer | Summary | Spec Rule |
|---|---|---|---|
| `decimal-overflow` | run | `Decimal` result exponent exceeds IEEE `decimal128` range (−6143 to +6144) | [values.primitives.3] |
| `decimal-precision-loss` | run | Exact `Decimal` `+`, `-`, or `*` requires more than 34 significant digits | [values.primitives.3] |
| `divide-by-zero` | run | Integer or decimal division or remainder by zero | [values.primitives.2] |
| `integer-overflow` | run | Signed 64-bit `Int` overflow, including negating the minimum value | [values.primitives.2] |
| `invalid-wit-float` | run | Inbound WIT `f64` (including nested values) is `NaN` or `±Inf` | [values.primitives.4] |
| `non-finite-float` | run | `Float` operation produces `NaN` or `±Inf` | [values.primitives.4] |
