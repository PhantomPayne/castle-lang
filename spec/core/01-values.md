<!-- doc: kind=reference craft=co-rough certainty=likely -->

# Core: Values, Primitives & Operators

Lexical basics, primitive value types, numeric conversions, string literals,
interpolation, operator precedence, newline rules, and built-in value
signatures. Rationale lives in
[ADR 0004](../adrs/0004-numeric-model-decimal-and-finite-float.md),
[ADR 0011](../adrs/0011-expression-precedence-and-newlines.md),
[ADR 0016](../adrs/0016-loops-jumps-and-closure-free-accumulation.md), and
[ADR 0017](../adrs/0017-guard-and-binding-attached-narrowing.md).

## Lexical Basics

**[values.lexical.1]** Comments start with `//` and run to end of line.
Reserved keywords are `fn`, `pure`, `let`, `if`, `else`, `match`, `is`, `or`,
`record`, `variant`, `newtype`, `error`, `raise`, `raises`, `try`,
`capability`, `return`, `guard`, `for`, `in`, `with`, `loop`, `break`,
`continue`, `true`, and `false`, plus words reserved for other chapters
(`drawbridge`, `impl`, `given`, `becomes`, `requests`, `provides`, `export`,
`import`). Numeric literals permit `_` digit
separators (`1_000`). Fractional literals require digits on both sides of `.`
(`0.5`, not `.5`; `1.0f`, not `1f`). Malformed tokens or keyword misuse fail
with `error[castle/syntax-error]`.

## Primitives & Conversions

**[values.primitives.1]** Castle defines eight primitive types: `Bool`, `Int`,
`Decimal`, `Float`, `String`, `Bytes`, `Void`, and `Never`. There are no
tuples, no `Char` type, and no implicit conversions between numeric types.
Mixing `Int`, `Decimal`, and `Float` in an operator or argument position fails
with `error[castle/implicit-numeric-conversion]`. Explicit conversions are
`Decimal.from_int`, `Float.from_int`, `Float.from_decimal`, and
`Int.from_decimal_trunc` (trapping with `trap[castle/integer-overflow]` if out
of `Int` range).

```castle:valid
fn line_total(price: Decimal, quantity: Int): Decimal {
  price * Decimal.from_int(quantity)
}
```

## Int

### Literals & Range

**[values.int.1]** `Int` is a signed 64-bit integer mapping 1-to-1 to WIT
`s64`. Literals outside `-9223372036854775808` to `9223372036854775807` fail
with `error[castle/integer-literal-out-of-range]`; write the minimum value as
`Int.MIN` or `-9223372036854775808` (parsed as a single negated literal).

### Trapping Arithmetic

**[values.int.2]** Arithmetic (`+`, `-`, `*`, `/`, and unary `-`) traps on
overflow (`trap[castle/integer-overflow]`, including `-Int.MIN`) and division
by zero (`trap[castle/divide-by-zero]`). Integer division truncates toward
zero. `Int.rem(dividend: ..., divisor: ...)` also traps on a zero divisor
(`Int.rem(dividend: Int.MIN, divisor: -1)` returns `0`).

### Non-Trapping Helpers

**[values.int.3]** Non-trapping arithmetic uses labeled helpers:
`Int.checked_add`, `Int.checked_sub`, `Int.checked_mul`, `Int.checked_div`, and
`Int.checked_rem` return `Option<Int>` (`.None` on overflow or zero divisor);
`Int.wrapping_add`, `Int.wrapping_sub`, `Int.wrapping_mul`,
`Int.saturating_add`, `Int.saturating_sub`, and `Int.saturating_mul` return
`Int`. Counted iteration uses `Int.range(start: ..., end: ...)` returning
`List<Int>` (constant space when iterated directly by `for` or `|> for`,
[cf.for.1]).

## Decimal

### Literals, Bounds & Scale

**[values.decimal.1]** `Decimal` is the default type for fractional and
scientific literals without an `f` suffix (`19.99`, `1e3`). Values are bounded
to IEEE `decimal128` limits: **34 significant digits** and exponent range
**−6143 to +6144** (out-of-range literals fail with
`error[castle/decimal-literal-out-of-range]`). Scale is unobservable:
`1.0 == 1.00`, equality and display use normalized form, and fixed-scale
display strings (such as `"19.90"`) use a named formatter. Because WIT has no
native decimal type, `Decimal` crosses WIT boundaries using a standard Castle
WIT encoding defined in the WIT interop chapter.

### Exact Arithmetic & Rounding

**[values.decimal.2]** `+`, `-`, and `*` are exact or trap with
`trap[castle/decimal-overflow]` (exponent out of range) or
`trap[castle/decimal-precision-loss]` (more than 34 significant digits
required). Bare `/` on `Decimal` is `error[castle/decimal-bare-division]`.
Division and rounded multiplication take the built-in `Rounding` variant
(`variant Rounding { HalfEven, HalfUp, HalfDown, Up, Down, Floor, Ceiling }`):
`Decimal.div` traps on zero divisor with `trap[castle/divide-by-zero]`, and
both `Decimal.div` and `Decimal.mul_round` accept any `Int` `scale` and trap
with `trap[castle/decimal-precision-loss]` if the rounded result at that
`scale` requires more than 34 significant digits, or
`trap[castle/decimal-overflow]` if its exponent exceeds −6143 to +6144.

```castle:valid
fn split_three_ways(total: Decimal): Decimal {
  Decimal.div(dividend: total, divisor: 3.0, scale: 2, rounding: .HalfEven)
}
```

## Float

### Finite Literals & Operations

**[values.float.1]** `Float` is an opt-in finite IEEE-754 64-bit
floating-point type mapping to WIT `f64`, written with an `f` suffix (`1.5f`,
`1e3f`; overflowing literals fail with
`error[castle/float-literal-out-of-range]`). Negative zero (`-0.0f`)
canonicalizes to `+0.0f` on every literal and operation. Any operation
producing `NaN` or `±Inf` traps with `trap[castle/non-finite-float]`.
`Float.from_int` and `Float.from_decimal` round using IEEE-754
round-to-nearest-ties-to-even (`Float.from_decimal` traps with
`trap[castle/non-finite-float]` if out of finite `f64` range).

### Inbound WIT Boundary Validation

**[values.float.2]** Every inbound WIT `f64` value — including values nested
inside records, variants, and collections — is validated at the component
boundary, trapping with `trap[castle/invalid-wit-float]` if non-finite and
canonicalizing `-0.0` to `+0.0`.

## String, Bytes, Void & Never

**[values.bytes.1]** `String` is an immutable sequence of valid UTF-8 bytes
with no integer indexing. Explicit length functions distinguish units:
`String.byte_len(s)` returns UTF-8 byte length and `String.scalar_count(s)`
returns Unicode scalar count. `Bytes` is an immutable byte sequence mapping to
WIT `list<u8>`.

**[values.void.1]** `Void` is a single-value type representing the absence of a
meaningful result; its sole value is the empty block `{}`. At WIT boundaries,
`Void` is valid only as a function result or the success side of a `result`;
`Option<Void>` is rejected at WIT boundaries. `Never` is the bottom type
inhabited by diverging expressions; it fits any expected type.

## Strings & Interpolation

**[values.strings.1]** Castle has two string literal forms, both cooked and
supporting standard escapes (`\\`, `\"`, `\n`, `\r`, `\t`, `\${`) and
`${expr}` interpolation:

- **Single-line** `"..."`: excludes raw `\r` and `\n`.
- **Multiline** `"""..."""`: strips the newline immediately after opening
  `"""`, omits the closing-delimiter line, and strips leading indentation on
  each content line relative to the column of the closing `"""` delimiter.

```castle:valid
fn receipt_summary(order_id: String, total: Decimal): String {
  """
      Order ${order_id}
      Total: $${total}
      """
}
```

**[values.strings.2]** Only the digraph `${` opens an interpolation. Bare `{`,
`}`, and `$` are literal text (so `"$${price}"` renders `$` followed by
`price`); write `\${` for a literal `${`. The expression inside `${...}`
cannot contain a bare `{`, and nested `"..."` strings are allowed inside
`${...}`. Only a closed set of printable types may be interpolated: `String`,
`Int`, `Decimal` (normalized), `Float` (shortest round-trip decimal), and
`Bool`. Interpolating a `newtype`, `Option`, `Bytes`, `Void`, `record`,
`variant`, or bare type parameter fails with
`error[castle/invalid-interpolation]`.

## Operators & Precedence

**[values.operators.1]** Operators follow fixed precedence from tightest to
loosest:

| Prec | Operators | Associativity | Notes |
|---|---|---|---|
| 1 (tightest) | `e.field`, `e?.field`, `f(...)`, `try f(...)` | left | Callee is a name or `Name.member`; `try` binds directly to one call [errors.try.1] |
| 2 | Unary `-`, `!`, `raise` | prefix | `-` numeric; `!` `Bool`; `raise` takes an error leaf constructor or is bare [errors.try.1] |
| 3 | `*`, `/` | left | Same numeric type; `/` forbidden on `Decimal` |
| 4 | `+`, `-` | left | Same numeric type; no `%` infix (`Int.rem`) |
| 5 | `\|>` | left | Pipe [fn.calls.3]; RHS must be a call, propagating `try` call, or `for` loop |
| 6 | `or` | right | Lazy `Option` fallback [types.option.3] |
| 7 | `<`, `<=`, `>`, `>=`, `==`, `!=`, `is` | non-assoc | `< <= > >=` on `Int`, `Decimal`, `Float`, `String`; `is` [fn.narrow.1] |
| 8 | `&&` | left | `Bool` only; short-circuiting |
| 9 (loosest) | `\|\|` | left | `Bool` only; short-circuiting |

Chaining comparisons or `is` without parentheses fails with
`error[castle/comparison-chain]`. Applying an operator to unsupported operand
types fails with `error[castle/invalid-operator-type]`. Conditions in `if`
must have type `Bool`; there is no truthiness. Placing `|>` to the right of
`or` in the same chain without parentheses fails with
`error[castle/or-pipe-precedence]`, while `m |> Map.get(key: "k") or "x"` is
valid. `try load_user(id).name` parses as `(try load_user(id)).name`,
`try load_user(id)?.profile` parses as `(try load_user(id))?.profile`,
`!try ready(x)` parses as `!(try ready(x))`, `try f(x) + 1` parses as
`(try f(x)) + 1`, `user?.name or raise NotFound` parses as
`user?.name or (raise NotFound)`, and `x |> try f(...)` is a valid propagating
pipe step ([fn.calls.3], [errors.try.1]).

```castle:error(castle/or-pipe-precedence)
fn label(name: Option<String>): String {
  name or "anon" |> String.trim()
}
```

## Evaluation Order, Newlines & Heads

**[values.eval.1]** Evaluation is strictly **left to right** over the grouped
expression tree: binary operators evaluate their entire left operand, then
their entire right operand, then apply the operator (`&&`, `||`, and `or`
short-circuit).

**[values.eval.2]** A newline ends a statement only after a token that can end
an expression, unless the **next token** (ignoring comments and blank lines) is
a continuing operator (`?.`, `|>`, `or`, `&&`, `||`, `is`, `==`, `!=`, `<`,
`<=`, `>`, `>=`, `+`, `*`, `/`). Lines starting with `-`, `(`, `[`, `.`, or
`{` never continue — including inside `()` and `[]` (so `[1\n -1]` fails with
`error[castle/syntax-error]`, never `[0]`). Closing delimiters `)`, `]`, and
`}` terminate multiline calls, lists, and record literals normally (with or
without a trailing comma). A malformed line-leading `.` fails with
`error[castle/ambiguous-leading-dot]`. A newline or closing delimiter (`}`,
`)`, `,`, `]`) ends bare `raise` (so `A => raise` followed by `B => ...` on
the next line never parses as `raise B`, and `{ A => raise }` is valid). A
newline or `}` ends bare `return`, `break`, and `continue` ([cf.jumps.1]).
`else` must sit on the same line as the closing `}` of an `if` `then` block or
the last token of a `guard` condition (`error[castle/syntax-error]` otherwise;
[cf.guard.1]). `if`, `match`, `for` (outside `|>` pipe target position,
[fn.calls.3]), `loop`, and `try call { ... }` handlers as binary operands
require parentheses (`error[castle/syntax-error]` otherwise); record literals
in `if`/`match`/`guard`/`for`/`loop` heads require parentheses
(`error[castle/syntax-error]` otherwise); and `try` expressions (both
propagating `try call` and handler `try call { ... }`) in block-headed
positions (`if`/`match`/`guard` conditions, direct-form `for` iterables, and
`for ... with`/`loop with` initializers) are forbidden unless enclosed in
delimiters (`(...)`, `[...]`, `{...}`), failing with
`error[castle/try-in-head]` (bind with `let` on its own line or parenthesize
`(try ...)`).

## Built-In Value Signatures

All built-in value helpers below are `pure fn` (including the shorthand
`Int.checked_*`, `Int.wrapping_*`, and `Int.saturating_*` rows). Parameter
labels on 2+-parameter built-ins are part of the public source API
([fn.calls.2]):

| Function | Signature |
|---|---|
| `Decimal.from_int` | `pure fn Decimal.from_int(value: Int): Decimal` |
| `Decimal.div` | `pure fn Decimal.div(dividend: Decimal, divisor: Decimal, scale: Int, rounding: Rounding): Decimal` |
| `Decimal.mul_round` | `pure fn Decimal.mul_round(left: Decimal, right: Decimal, scale: Int, rounding: Rounding): Decimal` |
| `Float.from_int` | `pure fn Float.from_int(value: Int): Float` |
| `Float.from_decimal` | `pure fn Float.from_decimal(value: Decimal): Float` |
| `Int.from_decimal_trunc` | `pure fn Int.from_decimal_trunc(value: Decimal): Int` |
| `Int.rem` | `pure fn Int.rem(dividend: Int, divisor: Int): Int` |
| `Int.checked_{add,sub,mul,div,rem}` | `pure fn (left: Int, right: Int): Option<Int>` (`div`/`rem` use `dividend:`, `divisor:`) |
| `Int.wrapping_{add,sub,mul}` | `pure fn (left: Int, right: Int): Int` |
| `Int.saturating_{add,sub,mul}` | `pure fn (left: Int, right: Int): Int` |
| `Int.range` | `pure fn Int.range(start: Int, end: Int): List<Int>` |
| `String.byte_len` | `pure fn String.byte_len(s: String): Int` |
| `String.scalar_count` | `pure fn String.scalar_count(s: String): Int` |
| `String.trim` | `pure fn String.trim(s: String): String` |
| `String.to_lower` | `pure fn String.to_lower(s: String): String` |
| `String.to_upper` | `pure fn String.to_upper(s: String): String` |
