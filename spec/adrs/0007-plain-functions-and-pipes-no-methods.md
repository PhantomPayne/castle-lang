# 0007 — Plain Functions and `|>` Pipes (No Methods or Type-Attached `impl` Blocks)

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`

## One Decision

Castle has no methods, no type-attached `impl` blocks, no `self` receiver
parameter, and no extension methods; all callable logic is plain named
functions called directly (`List.get(items: xs, index: 0)`) or chained with
`|>` (`xs |> List.get(index: 0)`, binding the piped value to parameter 0, RHS
always a call), and `.` strictly means record field access or qualified
namespace lookup.

## Context & Motivation

Method syntax creates two call spellings (`x.m(a)` vs `x |> f(a)`), drags in
`impl` blocks and `self` receiver rules, and hits the extension-method wall
where built-in helpers use dot syntax while user-defined helpers cannot.

With Castle's emphasis on one obvious spelling, minimal context-window size,
and inspectable named symbols (ADR 0002), plain functions paired with `|>`
avoid an entire subsystem while composing standard library and user functions
uniformly.

## Decision

1. **No methods:** Type-attached `impl` blocks, dot-method calls (`x.m()`),
   `self` receiver parameters, and extension methods are forbidden
   (`error[castle/method-syntax-unsupported]`). (`drawbridge impl` remains the
   composition-root syntax.)
2. **One uniform pipe operator (`|>`):** `x |> f(...)` evaluates `x` first,
   binds `x` to parameter 0, and validates the remaining arguments against
   `f`'s remaining parameters under ADR 0010. The right-hand side must be a
   call (`x |> f()`, never bare `x |> f` — `error[castle/invalid-pipe-target]`).
   Variant cases and `newtype` constructors are not functions and cannot
   appear as pipe targets.
3. **Strict meaning of `.`:**
   - `expr.lower` is a record field access.
   - `Name.lower` is a qualified function or capability call (reserved in core
     for built-in namespaces and capabilities; user module qualification
     arrives with the modules chapter).
   - `Name.Upper` is a qualified variant case constructor.
   - `Name.UPPER_CASE` is a built-in constant (such as `Int.MIN`).
   - Casing violations are compile errors.
4. **No line-leading `.` continuation:** A line-leading `.` never continues
   the previous expression (preventing `lookup(id)\n.None` from parsing as
   member access). Line-leading `?.` and `|>` always continue.
5. **State transitions without `self`:** Transition clauses name their root
   parameter explicitly, e.g.,
   `given order.payment is .Authorized becomes .Captured`.

## Against (Alternatives Considered)

- **Inherent `impl` methods plus `|>`:** gives left-to-right chaining inside
  boolean guards (`email.trim().contains("@")`), but maintains two call
  spellings, requires `impl`/`self`, and still blocks dot-calling user helpers
  without extension methods.
- **Per-entry extension methods:** solves the dot-call wall at the cost of
  complex import rules, shadowing checks, and ambiguity diagnostics.
- **Unrestricted UFCS (`x.f(a)` ≡ `f(x, a)`):** collides on common names
  (`len`, `map`, `get`) unless Castle adds type-directed overloading, and
  duplicates `|>`.

## 6-Question Decision Gate

1. **One decision:** rule out methods, type-attached `impl`, `self`, and
   extension methods in favor of plain functions, strict `.` casing/field rules,
   and `|>`.
2. **Affected surfaces:** `spec/core/03-functions.md`, `spec/core/01-values.md`,
   `spec/diagnostics.md`, `README.md`,
   `conformance/core/method-call-error.castle`, and
   `conformance/core/pipe-and-match-valid.castle`.
3. **Status & dependencies:** settled and compacted into
   `spec/core/03-functions.md` and `README.md`.
4. **Failure modes:** method syntax fails with
   `error[castle/method-syntax-unsupported]`; bare non-call pipe targets fail with
   `error[castle/invalid-pipe-target]`; ambiguous line-leading `.` fails with
   `error[castle/ambiguous-leading-dot]`.
5. **Executable falsifier:** `conformance/core/method-call-error.castle`
   rejecting `items.len()`, and `conformance/core/pipe-and-match-valid.castle`
   executing `|>` chains.
6. **Surface visibility:** every call in compiler facts is a plain direct or
   qualified call; zero method-dispatch tables or `impl` namespaces exist.

## Threat Check

No boundary impact, because ruling out methods simplifies static call
resolution and reinforces `finite-call-targets`.

## Consequences & Deletions

- Removes `self: Order` from the illustrative example in `README.md`.
- Avoids type-attached `impl` blocks, method-resolution fallback,
  extension-method import rules, and `x.m()` vs `x |> m()` ambiguity (none
  existed in `castle2` prior to this ADR).
- Standard library helpers and user helpers compose identically in `|>` chains.
- Accepted costs: short inline conditions write nested qualified calls (e.g.,
  `String.contains(text: String.trim(email), needle: "@")`) instead of
  dot-chains; transition clauses name the root parameter (`given order.payment ...`);
  configured or stateful `provides` adapters cannot rely on `self` or closures
  and will need explicit wiring design in the capabilities chapter.

## Compaction Checklist

- [x] `spec/core/03-functions.md` defines plain calls, `|>`, and casing rules
- [x] `spec/diagnostics.md` registers `method-syntax-unsupported`, `invalid-pipe-target`, and `ambiguous-leading-dot`
- [x] `README.md` updated to remove `self: Order` and use `given order.payment`
- [x] `conformance/core/method-call-error.castle` and `pipe-and-match-valid.castle` added
- [x] `python3 scripts/conformance_matrix.py check && ./scripts/check.sh` passed

## Implementation Follow-Ups

- [ ] Modules chapter defining user module qualification (`Orders.capture`)
- [ ] Capabilities chapter defining wiring for configured `provides` adapters without `self` or closures
