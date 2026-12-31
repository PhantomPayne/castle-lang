# 0011 — Expression Precedence, Newlines, and Operand Parentheses

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`
- **Compacted into:** [`spec/core/01-values.md`](../core/01-values.md), [`spec/core/02-types.md`](../core/02-types.md), [`spec/diagnostics.md`](../diagnostics.md)

## Decision

Castle ranks `|>` above `or`, `or` above non-associative comparisons and `is`,
and both above `&&`/`||`; rejects unparenthesized `|>` to the right of `or`;
uses next-token newline continuation that never continues on `-`, `(`, `[`,
`.`, or `{`; keeps `else` on the same line as `}`; and requires parentheses
for `if`/`match` binary operands and record literals in `if`/`match` heads. The
full precedence table lives in `spec/core/01-values.md`.

## Why

Placing `or` looser than `&&` causes silent logic bugs:
`cfg?.enabled or false && user.is_admin` parses as
`cfg?.enabled or (false && user.is_admin)`, skipping the admin check whenever
`cfg?.enabled` is `.Some(true)`. Placing `|>` looser than `==` and `&&` breaks
`raw |> String.trim() == "hi"` and forces parentheses in piped `if` conditions.
Left-associative comparisons permit misleading chains such as `a < b < c`.

## Against

- **`or` as the loosest operator:** silently skips `&& user.is_admin` in
  `cfg?.enabled or false && user.is_admin`.
- **`|>` looser than `==` and `&&`:** breaks `raw |> String.trim() == "hi"`
  and forces extra parentheses in piped conditions.
- **Left-associative comparisons and `is`:** allows misleading chains like
  `a < b < c` and `a == b is .Some`.
- **Unrestricted multiline continuation:** lets `[1\n -1]` silently become
  `[0]` and lets `lookup(id)\n.None` parse as field access.

## Consequences & Costs

- Prevents `cfg?.enabled or false && is_admin` from silently skipping the `&&`
  guard and prevents `[1\n -1]` from silently parsing as `[0]`.
- Accepted costs: `if`/`match` as binary operands and record literals in
  `if`/`match` heads require parentheses; `!(x is .Some)` requires parentheses;
  `name or ("anon" |> String.trim())` requires parentheses.

## Threat Check

No boundary impact, because precedence and newline rules govern parsing only
and introduce no new authority or runtime surface.
