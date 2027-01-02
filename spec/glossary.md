<!-- doc: kind=reference craft=co-rough certainty=likely -->

# Glossary

Canonical terminology for Castle specifications and diagnostics.

## Canonical Terms

| Term | Meaning |
|---|---|
| `capability` | A nominal, non-generic, first-order, host-provided or locally `provides`-wired authority interface declared with `capability` |
| `data type` | A value type built from Castle's closed set of value kinds supporting structural `==`, internal hashing, and tooling-only `Debug` (excludes WIT resources and handles) |
| `deep-path spread` | A same-type record update literal modifying nested record fields by dotted path (`Config { ...cfg, db.pool.size: 20 }`) |
| `drawbridge` | The composition-root boundary declaration connecting Castle exports and `requests`/`provides` capabilities to a WIT world |
| `error leaf` | A nominal typed failure declared with `error` (carrying optional structured payload fields) with one canonical declaring path |
| `error set` | A flat, acyclic set of error leaves tracked on the `raises` channel (never a first-class value) |
| `external effect` | An observable action outside the guest executed across a capability boundary |
| `invocation` | One top-level host call to a component export, beginning with fresh guest state and ending when its task completes |
| `named reach` | The least fixed point of canonical nominal capability operations referenced by a function's body through calls and callback arguments, stopping at capability-operation boundaries ([cap.reach.1]) |
| `Never` | The bottom type inhabited by diverging expressions that never produce a value |
| `newtype` | A nominal single-field wrapper type with positional construction and `.value` unwrap |
| `Option` | The built-in 2-case nominal variant `Option<T>` with cases `.Some(value: T)` and `.None` |
| `path narrowing` | Binding-attached type refinement of an immutable local root followed by record-field selections after a positive `is .Case` test in `if` or `guard` |
| `pipe` | The `\|>` operator evaluating its left operand first and piping it into parameter 0 of a call (`m \|> Map.get(key: k)`) or as the iterable of a `for` loop (`xs \|> for x { ... }`) |
| `pure function` | A function declared `pure fn` with empty named reach and zero open callback parameters (may declare `raises`, [cap.pure.1]) |
| `record` | A nominal immutable collection of named, typed fields |
| `spread` | The `...base` clause inside a same-type record update literal |
| `trap` | An unrecoverable runtime termination triggered by a language hazard (such as integer overflow or non-finite float) or host limit |
| `variant` | A nominal closed tagged set of named cases |
| `Void` | The single-value type representing the absence of a meaningful return value, whose sole value is `{}` |

## Banned Synonyms

| Banned Term | Use Instead |
|---|---|
| struct | `record` |
| enum | `variant` |
| effect row | `capability reach` or `error set` |
| sum type | `variant` |
| product type | `record` |
| nullable | `Option<T>` |
