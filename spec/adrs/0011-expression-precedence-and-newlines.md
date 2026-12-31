# 0011 — Expression Precedence, Newlines, and Operand Parentheses

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`

## One Decision

Castle ranks `|>` above `or`, `or` above non-associative comparisons and `is`
(`error[castle/comparison-chain]`), and both above `&&`/`||`; narrows
`error[castle/or-pipe-precedence]` to reject only `|>` to the right of `or`; uses
next-token newline continuation that never continues on `-`, `(`, `[`, `.`, or
`{`; keeps `else` on the same line as `}`; and requires parentheses for
`if`/`match` binary operands and record literals in `if`/`match`/`guard` heads.

## Context & Motivation

Placing `or` looser than `&&` causes silent logic bugs:
`cfg?.enabled or false && user.is_admin` parses as
`cfg?.enabled or (false && user.is_admin)`, skipping the admin check whenever
`cfg?.enabled` is `.Some(true)`. Placing `|>` looser than `==` and `&&`
breaks `raw |> String.trim() == "hi"` and forces parentheses in piped `if`
conditions. Left-associative comparisons permit nonsensical chains such as
`a == b == true` or `a == b is .Some`.

## Decision

1. **Precedence table (tightest to loosest):**
   1. Postfix: `e.field`, `e?.field`, `f(...)` (left; callee is a name or
      `Name.member`)
   2. Unary: `-`, `!` (prefix)
   3. `*`, `/` (left)
   4. `+`, `-` (left)
   5. `|>` (left)
   6. `or` (right; `|>` to the right of `or` without parens fails with
      `error[castle/or-pipe-precedence]`, while `m |> Map.get(key: "k") or "x"` is
      valid)
   7. `<`, `<=`, `>`, `>=`, `==`, `!=`, `is` (non-associative; chaining fails
      with `error[castle/comparison-chain]`)
   8. `&&` (left)
   9. `||` (left)
2. **Newline continuation:** a newline ends a statement after any token that
   can end an expression unless the next token (ignoring comments and blank
   lines) is a continuing operator (`?.`, `|>`, `or`, `&&`, `||`, `is`, `==`,
   `!=`, `<`, `<=`, `>`, `>=`, `+`, `*`, `/`). Lines starting with `-`, `(`,
   `[`, `.`, or `{` never continue — including inside `()` and `[]` (so
   `[1\n -1]` fails with `error[castle/syntax-error]`, never `[0]`).
3. **Braces and heads:** `else` must sit on the same line as the closing `}` of
   the `then` block. `if` and `match` used as binary operands require
   parentheses, and record literals in `if`/`match`/`guard` heads require
   parentheses.

## Against (Alternatives Considered)

- **`or` as the loosest operator:** silently skips `&& user.is_admin` in
  `cfg?.enabled or false && user.is_admin`.
- **`|>` looser than `==` and `&&`:** breaks `raw |> String.trim() == "hi"`
  and forces extra parentheses in piped conditions.
- **Left-associative comparisons and `is`:** allows misleading chains like
  `a == b == true` and `a == b is .Some`.
- **Unrestricted multiline continuation:** lets `[1\n -1]` silently become
  `[0]` and lets `lookup(id)\n.None` parse as field access.

## 6-Question Decision Gate

1. **One decision:** finalize Castle's expression precedence, non-associative
   comparisons, newline continuation, and head/operand parenthesization.
2. **Affected surfaces:** `spec/core/01-values.md`, `spec/core/02-types.md`,
   `spec/adrs/0006-option-builtin-variant.md`, `spec/diagnostics.md`, and
   `conformance/core/`.
3. **Status & dependencies:** settled and compacted into `spec/core/01-values.md`.
4. **Failure modes:** chained comparisons fail with `error[castle/comparison-chain]`;
   `|>` right of `or` fails with `error[castle/or-pipe-precedence]`; ambiguous
   line-leading `.` fails with `error[castle/ambiguous-leading-dot]`; other malformed
   continuations fail with `error[castle/syntax-error]`.
5. **Executable falsifier:** `conformance/core/or-precedence-valid.castle` and
   `conformance/core/comparison-chain-error.castle`.
6. **Surface visibility:** deterministic, unambiguous parse trees without
   line-width heuristics.

## Threat Check

No boundary impact, because precedence and newline rules govern parsing only
and introduce no new authority or runtime surface.

## Consequences & Deletions

- Reorders precedence in `spec/core/01-values.md` and narrows
  `error[castle/or-pipe-precedence]` in `spec/adrs/0006-option-builtin-variant.md`.
- Avoids silent `or`/`&&` short-circuit bugs and accidental `[1\n -1]` parsing.
- Accepted costs: `if`/`match` as binary operands and record literals in
  `if`/`match`/`guard` heads require parentheses; `!(x is .Some)` requires
  parentheses; `name or ("anon" |> String.trim())` requires parentheses.

## Compaction Checklist

- [x] `spec/core/01-values.md` and `02-types.md` updated cleanly
- [x] Consequences & Deletions only claims removing things that existed in this repo prior to this ADR (use "Avoids" / "Rules out" for rejected alternatives)
- [x] `spec/diagnostics.md` registers `comparison-chain` and `syntax-error`
- [x] `python3 scripts/conformance_matrix.py check && ./scripts/check.sh` passed

## Implementation Follow-Ups

- [ ] P1 formal grammar specification and parser round-trip tests
