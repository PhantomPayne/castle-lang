<!-- doc: kind=reference craft=co-rough certainty=likely -->

# Core: Types, Records, Variants & `Option`

Nominal type declarations, same-type and deep-path record spread, `Option<T>`,
collections, and universal structural equality. Rationale lives in
[ADR 0005](../adrs/0005-universal-structural-equality.md),
[ADR 0006](../adrs/0006-option-builtin-variant.md),
[ADR 0008](../adrs/0008-same-type-and-deep-path-spread.md),
[ADR 0010](../adrs/0010-labeled-calls-by-arity.md),
[ADR 0013](../adrs/0013-no-recursive-data-types-in-core.md), and
[ADR 0016](../adrs/0016-loops-jumps-and-closure-free-accumulation.md).

## Data Types

**[types.data.1]** Castle's **data types** are closed by **kind**: the eight
primitives (`Bool`, `Int`, `Decimal`, `Float`, `String`, `Bytes`, `Void`,
`Never`), `Option<T>`, `List<T>`, `Map<K, V>`, `Set<T>`, `record`, `variant`,
and `newtype` wrapping data types. Standard-library nominal value types (such
as `Date`, `Instant`, and `Duration`) participate automatically through these
kinds; WIT resources and handles are outside this set. `Void` is allowed in
internal records and collections (WIT boundary restrictions live in
[values.void.1]). Unbounded generic type parameters accept data types only; function types
in generic argument positions fail with `error[castle/function-value-escape]`,
capability names fail with `error[castle/capability-value-escape]`
([cap.decl.1]), error leaves and sets fail with
`error[castle/error-value-escape]` ([errors.channel.1]), and any other
non-data type fails with `error[castle/non-data-type-arg]`.

**[types.data.2]** Data types may not refer to themselves directly or
indirectly through other declarations or type arguments
(`error[castle/recursive-data-type]`).

## Records

**[types.records.1]** A `record` is a nominal immutable collection of named,
typed fields, optionally parameterized by generic type arguments. Construction
requires every field explicitly (there are no record defaults); omitting a
field fails with `error[castle/missing-record-field]`. Shorthand
`User { id, name }` fills fields from identically named locals. Field reads use
`value.field`; reading a nonexistent field fails with
`error[castle/unknown-field]`.

```castle:valid
record User {
  id: Int,
  name: String,
}

fn make_user(id: Int, name: String): User {
  User { id, name }
}
```

## Record Spread & Deep-Path Spread

### Same-Type Spread

**[types.spread.1]** A record update literal may copy unchanged fields from a
single source value of the **exact same nominal record type and type
arguments**. Cross-type spread fails with `error[castle/cross-type-spread]`. At
most one spread entry is permitted, and it must appear first in the literal;
otherwise parsing fails with `error[castle/spread-must-be-first]`. The base
expression evaluates exactly once before any override expression.

### Deep-Path Updates

**[types.spread.2]** Overrides may use dotted paths to update nested record
fields (`Config { ...cfg, db.pool.size: 20 }`). Paths are grouped by prefix
before desugaring into nested same-type spreads so sibling updates both apply
without clobbering each other. Deep-path traversal walks record fields only;
stepping through `Option<R>`, variant payloads, or `newtype` `.value` fails with
`error[castle/invalid-spread-path]`. Rebuilding a field drops content
refinements on the rebuilt path.

```castle:valid
record PoolConfig {
  size: Int,
  timeout_ms: Int,
}

record DbConfig {
  host: String,
  port: Int,
  pool: PoolConfig,
}

record Config {
  env: String,
  db: DbConfig,
}

fn prod_config(cfg: Config): Config {
  Config {
    ...cfg,
    db.host: "db.internal",
    db.pool.size: 20,
  }
}
```

### Duplicate, Overlapping & Dead Spreads

**[types.spread.3]** Naming the same field twice fails with
`error[castle/duplicate-field]`, and combining a prefix with a nested path
(such as `db:` and `db.pool.size:`) fails with
`error[castle/overlapping-spread-path]`. A spread that leaves no surviving
field outside its written leaf paths fails with `error[castle/dead-spread]`;
deadness is checked over the written leaf paths, never over intermediate
desugared inner spreads.

## Closed Variants

**[types.variants.1]** A `variant` is a nominal closed tagged set of named
cases. Cases may carry zero fields, a single payload field, or multiple labeled
payload fields. Single-field cases take a positional argument with **no label**
(`Shape.Circle(2.0)`, `.Some(5)`); field names stay on declarations for
narrowed reads (`opt.value`, `order.payment.auth_id`). Multi-field cases
require labels on every argument in declaration order. Violations fail with
`error[castle/invalid-variant-payload]`. Variant constructors are not functions
and cannot be passed or piped into. At WIT boundaries, multi-field cases map to
a synthesized WIT record payload.

```castle:valid
variant Payment {
  Pending,
  Authorized(auth_id: String),
  Captured(payment_id: String, amount: Decimal),
}
```

**[types.variants.2]** A leading-dot constructor `.Upper` requires an expected
variant type from context (such as a binding or `with` state annotation,
parameter, return, field, list element, `==`/`!=` operand, branch or `match`
arm, or `break`/`continue` operand; [fn.types.1]). Without an expected type,
it fails with
`error[castle/untyped-leading-dot]`; write `TypeName.Case` instead.
Leading-dot lowercase names (`.lower`) in expression position are reserved for
queries.

## `newtype`

**[types.newtypes.1]** A `newtype` defines a distinct nominal single-field
wrapper (`newtype OrderId(Int)`) constructed positionally with no label
(`OrderId(42)`, never `OrderId(value: 42)`) and unwrapped solely via `.value`.
A `newtype` never delegates arithmetic or string interpolation, and its
constructor is not a function (neither passable nor pipeable).

```castle:valid
newtype OrderId(Int)

fn raw_id(id: OrderId): Int {
  id.value
}
```

## `Option<T>`

**[types.option.1]** Optional values use the built-in 2-case nominal variant
`Option<T>` with cases `.Some(value: T)` and `.None`, mapping 1-to-1 to WIT
`option<T>`. Types never flatten: `Option<Option<T>>` stays distinct from
`Option<T>`, so `List<Option<Int>>` and `Map<String, Option<Int>>` compose
without special generic rules. There is no implicit lift from `T` to
`Option<T>`, no `T?` syntax, and no `some`/`none` keyword. Write `.Some(v)` or
`.None` when the type is expected, or `Option.Some(v)` otherwise.

**[types.option.2]** Optional chaining (`?.`) traverses **record fields only**
and joins one `Option` layer per step: if `e: Option<R>` and field `f` has type
`F`, `e?.f` yields `Option<G>` when `F` is `Option<G>` and `Option<F>`
otherwise (inside generic code, an unresolved type parameter counts as
non-`Option`). Applying `?.` to a non-`Option` receiver, to
`Option<Option<R>>`, or to a non-field step fails with
`error[castle/invalid-optional-chain]`. Chaining applies per step, so `a?.b.c`
fails (use `a?.b?.c`).

```castle:valid
record Profile {
  name: String,
}

record User {
  profile: Option<Profile>,
}

fn display_name(user: Option<User>): String {
  user?.profile?.name or "anon"
}
```

**[types.option.3]** The `or` operator is lazy and right-associative, sitting
directly below `|>` and above comparisons, `&&`, and `||` [values.operators.1].
For a left-hand operand of type `Option<T>`, the right-hand operand must have
type `T` or `Never` (yielding `T`), so `a or b or "anon"` parses as
`a or (b or "anon")`. A non-`Option` left-hand operand (such as `Bool`) or
incompatible right-hand operand fails with `error[castle/invalid-or-operand]`.
A `|>` to the right of `or` in the same chain requires parentheses
(`error[castle/or-pipe-precedence]`), while `m |> Map.get(key: "k") or "x"` is
valid.

## Collections

**[types.collections.1]** Castle provides three immutable collection types:

- `List<T>` with literal `[a, b]`
- `Map<K, V>` with literal `["k": v]` (`Map.empty()` for empty maps) and
  **insertion-ordered** iteration; duplicate constant keys in a `Map` literal
  fail with `error[castle/duplicate-map-key]` (for dynamic keys evaluated left
  to right, the later entry overwrites the earlier entry at its position)
- `Set<T>` constructed via `Set.empty()` or `Set.from_list([...])` with
  **insertion-ordered** iteration (preserving each distinct element's first
  occurrence position)

`Map.insert` overwrites an existing key in place (preserving its insertion
position) and appends new keys at the end. Lookups use safe functions returning
`Option<T>` rather than trapping index syntax. Built-in
`record MapEntry<K, V> { key: K, value: V }` carries map entries in insertion
order for `for` iteration ([cf.for.1]) and list pipelines:

| Function | Signature |
|---|---|
| `List.len` | `pure fn List.len<T>(items: List<T>): Int` |
| `List.get` | `pure fn List.get<T>(items: List<T>, index: Int): Option<T>` |
| `List.push` | `pure fn List.push<T>(items: List<T>, value: T): List<T>` |
| `List.map` | `pure fn List.map<T, U>(items: List<T>, f: pure fn(T): U): List<U>` |
| `List.filter` | `pure fn List.filter<T>(items: List<T>, keep: pure fn(T): Bool): List<T>` |
| `List.filter_with` | `pure fn List.filter_with<T, C>(items: List<T>, ctx: C, keep: pure fn(T, C): Bool): List<T>` |
| `Map.empty` | `pure fn Map.empty<K, V>(): Map<K, V>` |
| `Map.get` | `pure fn Map.get<K, V>(map: Map<K, V>, key: K): Option<V>` |
| `Map.insert` | `pure fn Map.insert<K, V>(map: Map<K, V>, key: K, value: V): Map<K, V>` |
| `Map.entries` | `pure fn Map.entries<K, V>(map: Map<K, V>): List<MapEntry<K, V>>` |
| `Set.empty` | `pure fn Set.empty<T>(): Set<T>` |
| `Set.from_list` | `pure fn Set.from_list<T>(items: List<T>): Set<T>` |
| `Set.to_list` | `pure fn Set.to_list<T>(set: Set<T>): List<T>` |

## Universal Structural Equality & Tooling `Debug`

**[types.equality.1]** Every data type supports structural `==` and `!=` with
no user overrides:

- `Decimal` compares normalized values (`1.0 == 1.00`).
- `Float` compares canonicalized finite values (`-0.0f` is `+0.0f`).
- `{} == {}` evaluates to `true` (for `Void`).
- `Map` and `Set` equality **ignores insertion order**, even though iteration
  preserves insertion order.

Any data type may be a `Map` key or `Set` element; Castle exposes no
user-facing `Hash` method and freezes no hash algorithm. Built-in `Debug`
formatting is restricted to test and diagnostic tooling and is not available
for production string interpolation. Structured query adapters must preserve
Castle equality semantics (including collations and `NULL` handling) rather
than assuming raw backend `=` matches blindly.
