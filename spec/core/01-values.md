<!-- doc: kind=reference craft=co-rough certainty=likely -->

# Core: Values, Primitives & Operators

Lexical basics, primitive value types, numeric conversions, string literals,
interpolation, operator precedence, and newline rules. Rationale lives in
[ADR 0004](../adrs/0004-numeric-model-decimal-and-finite-float.md) and
[ADR 0011](../adrs/0011-expression-precedence-and-newlines.md).

## Lexical Basics

- **[values.lexical.1]** Comments start with `//` and run to end of line.
  Reserved keywords are `fn`, `pure`, `let`, `if`, `else`, `match`, `is`, `or`,
  `record`, `variant`, `newtype`, `true`, and `false`, plus reserved words for
  upcoming chapters (`return`, `raise`, `guard`, `for`, `loop`, `try`, `catch`,
  `error`, `drawbridge`, `impl`, `uses`, `raises`, `given`, `becomes`,
  `requests`, `provides`, `export`, `import`). Numeric literals permit `_`
  digit separators (`1_000`). Fractional literals require digits on both sides
  of `.` (`0.5`, not `.5`; `1.0f`, not `1f`). Malformed tokens or keyword
  misuse fail with `error[castle/syntax-error]`.

## Primitives

- **[values.primitives.1]** Castle defines eight primitive types: `Bool`,
  `Int`, `Decimal`, `Float`, `String`, `Bytes`, `Void`, and `Never`. There are
  no tuples, no `Char` type, and no implicit conversions between numeric types.
  Mixing `Int`, `Decimal`, and `Float` in an operator or argument position
  fails with `error[castle/implicit-numeric-conversion]`. Explicit conversions are
  `Decimal.from_int`, `Float.from_int`, `Float.from_decimal`, and
  `Int.from_decimal_trunc` (trapping with `trap[castle/integer-overflow]` if out of
  `Int` range).

```castle:valid
fn line_total(price: Decimal, quantity: Int): Decimal {
  price * Decimal.from_int(quantity)
}
```

- **[values.primitives.2]** **`Int`** is a signed 64-bit integer mapping 1-to-1
  to WIT `s64`. Literals outside `-9223372036854775808` to
  `9223372036854775807` fail with `error[castle/integer-literal-out-of-range]`; write
  the minimum value as `Int.MIN` or `-9223372036854775808` (parsed as a single
  negated literal). Arithmetic (`+`, `-`, `*`, `/`, and unary `-`) traps on
  overflow (`trap[castle/integer-overflow]`, including `-Int.MIN`) and division by
  zero (`trap[castle/divide-by-zero]`). Integer division truncates toward zero.
  `Int.rem(dividend: ..., divisor: ...)` also traps on a zero divisor
  (`Int.rem(dividend: Int.MIN, divisor: -1)` returns `0`). Non-trapping
  arithmetic uses labeled helpers such as
  `Int.checked_add(left: ..., right: ...)`,
  `Int.checked_rem(dividend: ..., divisor: ...)`,
  `Int.wrapping_add(left: ..., right: ...)`,
  `Int.saturating_add(left: ..., right: ...)`, and matching `sub`/`mul`
  helpers.

- **[values.primitives.3]** **`Decimal`** is the default type for fractional
  and scientific literals without an `f` suffix (`19.99`, `1e3`). Values are
  bounded to IEEE `decimal128` limits: **34 significant digits** and exponent
  range **−6143 to +6144** (out-of-range literals fail with
  `error[castle/decimal-literal-out-of-range]`). Scale is unobservable:
  `1.0 == 1.00`, equality and display use normalized form, and fixed-scale
  display strings (such as `"19.90"`) use a named formatter. `+`, `-`, and `*`
  are exact or trap with `trap[castle/decimal-overflow]` (exponent out of range) or
  `trap[castle/decimal-precision-loss]` (more than 34 significant digits required).
  Bare `/` on `Decimal` is `error[castle/decimal-bare-division]`. Division and
  rounded multiplication take the built-in `Rounding` variant
  (`variant Rounding { HalfEven, HalfUp, HalfDown, Up, Down, Floor, Ceiling }`):
  `Decimal.div(dividend: ..., divisor: ..., scale: ..., rounding: ...)`
  (trapping on zero divisor with `trap[castle/divide-by-zero]`) and
  `Decimal.mul_round(left: ..., right: ..., scale: ..., rounding: ...)`. Both
  helpers accept any `Int` `scale` and trap with `trap[castle/decimal-precision-loss]`
  if the rounded result at that `scale` requires more than 34 significant
  digits, or `trap[castle/decimal-overflow]` if its exponent exceeds −6143 to +6144.
  Because WIT has no native decimal type, `Decimal` crosses WIT boundaries
  using a standard Castle WIT encoding defined in the future WIT interop
  chapter.

- **[values.primitives.4]** **`Float`** is an opt-in finite IEEE-754 64-bit
  floating-point type mapping to WIT `f64`, written with an `f` suffix (`1.5f`,
  `1e3f`; overflowing literals fail with `error[castle/float-literal-out-of-range]`).
  Negative zero (`-0.0f`) canonicalizes to `+0.0f` on every literal and
  operation. Any operation producing `NaN` or `±Inf` traps with
  `trap[castle/non-finite-float]`. Every inbound WIT `f64` value — including values
  nested inside records, variants, and collections — is validated at the
  component boundary (trapping with `trap[castle/invalid-wit-float]` if non-finite)
  and canonicalizes `-0.0` to `+0.0`.

- **[values.primitives.5]** **`String`** is an immutable sequence of valid
  UTF-8 bytes with no integer indexing. Explicit length functions distinguish
  units: `String.byte_len(s)` returns UTF-8 byte length and
  `String.scalar_count(s)` returns Unicode scalar count. **`Bytes`** is an
  immutable byte sequence mapping to WIT `list<u8>`.

- **[values.primitives.6]** **`Void`** is a single-value type representing the
  absence of a meaningful result; its sole value is the empty block `{}`. At
  WIT boundaries, `Void` is valid only as a function result or the success
  side of a `result`; `Option<Void>` is rejected at WIT boundaries. **`Never`**
  is the bottom type inhabited by diverging expressions; it fits any expected
  type.

## Strings & Interpolation

- **[values.strings.1]** Castle has two string literal forms, both cooked and
  supporting standard escapes (`\\`, `\"`, `\n`, `\r`, `\t`, `\${`) and
  `${expr}` interpolation:
  - **Single-line** `"..."`: excludes raw `\r` and `\n`.
  - **Multiline** `"""..."""`: strips the newline immediately after opening
    `"""`, omits the closing-delimiter line, and strips leading indentation on
    each content line relative to the column of the closing `"""` delimiter.

```castle:valid
fn order_query(min_total: Decimal): String {
  """
      SELECT id, total
      FROM orders
      WHERE total > ${min_total}
      """
}
```

- **[values.strings.2]** Only the digraph `${` opens an interpolation. Bare
  `{`, `}`, and `$` are literal text (so `"$${price}"` renders `$` followed by
  `price`); write `\${` for a literal `${`. The expression inside `${...}`
  cannot contain a bare `{`, and nested `"..."` strings are allowed inside
  `${...}`. Only a closed set of printable types may be interpolated: `String`,
  `Int`, `Decimal` (normalized), `Float` (shortest round-trip decimal), and
  `Bool`. Interpolating a `newtype`, `Option`, `Bytes`, `Void`, `record`,
  `variant`, or bare type parameter fails with `error[castle/invalid-interpolation]`.

## Operators & Precedence

- **[values.operators.1]** Operators follow fixed precedence from tightest to
  loosest:

| Prec | Operators | Associativity | Notes |
|---|---|---|---|
| 1 (tightest) | `e.field`, `e?.field`, `f(...)` | left | Callee is a name or `Name.member` |
| 2 | Unary `-`, `!` | prefix | `-` numeric; `!` `Bool` |
| 3 | `*`, `/` | left | Same numeric type; `/` forbidden on `Decimal` |
| 4 | `+`, `-` | left | Same numeric type; no `%` infix (`Int.rem`) |
| 5 | `\|>` | left | Pipe [fn.calls.2]; RHS must be a call |
| 6 | `or` | right | Lazy `Option` fallback [types.option.3] |
| 7 | `<`, `<=`, `>`, `>=`, `==`, `!=`, `is` | non-assoc | `< <= > >=` on `Int`, `Decimal`, `Float`, `String`; `is` [fn.narrow.1] |
| 8 | `&&` | left | `Bool` only; short-circuiting |
| 9 (loosest) | `\|\|` | left | `Bool` only; short-circuiting |

  Chaining comparisons or `is` without parentheses fails with
  `error[castle/comparison-chain]`. Applying an operator to unsupported operand types
  fails with `error[castle/invalid-operator-type]`. Conditions in `if` must have type
  `Bool`; there is no truthiness. Placing `|>` to the right of `or` in the same
  chain without parentheses fails with `error[castle/or-pipe-precedence]`, while
  `m |> Map.get(key: "k") or "x"` is valid.

```castle:error(castle/or-pipe-precedence)
fn label(name: Option<String>): String {
  name or "anon" |> String.trim()
}
```

## Evaluation Order, Newlines & Heads

- **[values.eval.1]** Evaluation is strictly **left to right** over the
  grouped expression tree: binary operators evaluate their entire left operand,
  then their entire right operand, then apply the operator (`&&`, `||`, and
  `or` short-circuit). A newline ends a statement only after a token that can
  end an expression, unless the **next token** (ignoring comments and blank
  lines) is a continuing operator (`?.`, `|>`, `or`, `&&`, `||`, `is`, `==`,
  `!=`, `<`, `<=`, `>`, `>=`, `+`, `*`, `/`). Lines starting with `-`, `(`,
  `[`, `.`, or `{` never continue — including inside `()` and `[]` (so
  `[1\n -1]` fails with `error[castle/syntax-error]`, never `[0]`). A malformed
  line-leading `.` fails with `error[castle/ambiguous-leading-dot]`. `else` must sit
  on the same line as the closing `}` of the `then` block. `if` and `match` as
  binary operands require parentheses, and record literals in
  `if`/`match`/`guard` heads require parentheses.
