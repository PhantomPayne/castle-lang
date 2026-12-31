# 0004 — Numeric Model: Trapping `Int`, Bounded `Decimal`, and Finite `Float`

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`

## One Decision

Castle provides three core numeric types with no implicit conversions:
signed 64-bit trapping `Int`, bounded 34-digit `Decimal` as the default type
for fractional literals (with exact `+ - *` and named rounded division), and
opt-in finite IEEE-754 `Float` (trapping on `NaN`/`±Inf`, canonicalizing
`-0.0` to `+0.0`, and validated at every inbound WIT `f64` boundary).

## Context & Motivation

Application code handles money, quantities, and exact percentages far more
often than floating-point physics. Defaulting fractional literals to IEEE-754
binary float invites subtle rounding bugs (`0.1 + 0.2 != 0.3`), while
unbounded arbitrary-precision decimals lack a clean binary encoding or bounded
SQL/WIT footprint.

Meanwhile, IEEE-754 `NaN` payloads break deterministic replay and prevent a
total structural equality relation across all data types.

## Decision

1. **`Int` (signed 64-bit):** `+`, `-`, `*`, `/`, and unary `-` trap on
   overflow (`trap[castle/integer-overflow]`, including negating the minimum value)
   and division by zero (`trap[castle/divide-by-zero]`). `Int.rem` also traps on a
   zero divisor (`Int.rem(dividend: Int.MIN, divisor: -1)` returns `0`). Explicit
   `Int.checked_*` (including `Int.checked_rem`), `Int.wrapping_*`, and
   `Int.saturating_*` handle non-trapping arithmetic.
2. **`Decimal` (default fractional literal):** Written literals such as
   `19.99` and `1e3` have type `Decimal`, bounded to IEEE `decimal128` limits
   (34 significant digits, exponent −6143 to +6144). Scale is unobservable
   (`1.0 == 1.00`, normalized display; use a named formatter for fixed-scale
   strings such as `"19.90"`). `+`, `-`, and `*` are exact or trap
   (`trap[castle/decimal-overflow]`, `trap[castle/decimal-precision-loss]`). Bare `/` is a
   compile error (`error[castle/decimal-bare-division]`); callers use
   `Decimal.div(dividend: ..., divisor: ..., scale: ..., rounding: ...)` (with
   the `Rounding` variant) and `Decimal.mul_round` for bounded rounding between
   steps.
3. **`Float` (opt-in finite `f64`):** Written literals carry the `f` suffix
   (`1.5f`, `1e3f`). `-0.0` canonicalizes to `+0.0`. Any operation producing
   `NaN` or `±Inf` traps (`trap[castle/non-finite-float]`). Every inbound WIT `f64`
   value — including values nested inside records, variants, and collections —
   is validated at the component boundary (`trap[castle/invalid-wit-float]` if
   non-finite) and canonicalizes `-0.0` to `+0.0`.
4. **No implicit conversions:** Mixing `Int`, `Decimal`, and `Float` in an
   operator or argument position fails compilation
   (`error[castle/implicit-numeric-conversion]`); write `price * 2.0` or
   `price * Decimal.from_int(quantity)`. Explicit conversions are
   `Decimal.from_int`, `Float.from_int`, `Float.from_decimal`, and
   `Int.from_decimal_trunc`.
5. **WIT representation:** WIT has no native decimal type. `Decimal` crosses
   WIT boundaries via a standard Castle WIT encoding specified in the WIT
   interop chapter; `Int` maps to `s64` and `Float` maps to validated `f64`.

## Against (Alternatives Considered)

- **Default fractional literals to `Float` (`f64`):** simpler at the WIT
  boundary, but forces business apps into binary-float rounding bugs unless
  every author remembers to opt into `Decimal`.
- **Unbounded arbitrary-precision `Decimal`:** avoids `decimal128` overflow
  traps, but has no bounded memory, SQL column, or WIT wire footprint.
- **Bare `Decimal` `/` with implicit rounding:** hides precision and rounding
  policy at every division site instead of making scale and rounding explicit.
- **Full IEEE-754 `Float` with `NaN`, `±Inf`, and `-0.0`:** breaks universal
  structural `==`, introduces NaN-payload nondeterminism across WebAssembly
  engines during replay, and forces `Float` out of `Map` keys and `Set`
  elements.
- **Silent wrapping `Int` arithmetic:** hides overflow bugs silently instead
  of failing loudly at runtime.

## 6-Question Decision Gate

1. **One decision:** adopt trapping `Int`, bounded normalized `Decimal` as the
   default fractional type (with no bare `/`), and finite canonicalized `Float`
   with no implicit conversions.
2. **Affected surfaces:** `spec/core/01-values.md`, `spec/diagnostics.md`,
   `conformance/core/int-overflow-trap.castle`,
   `conformance/core/float-nan-trap.castle`,
   `conformance/core/decimal-bare-div-error.castle`, and the future WIT
   interop chapter.
3. **Status & dependencies:** settled and compacted into
   `spec/core/01-values.md` and `spec/diagnostics.md`.
4. **Failure modes:** overflow, divide-by-zero, precision loss, non-finite
   float results, and inbound non-finite WIT floats trap loudly with named
   trap slugs; bare `Decimal` division and mixed-type arithmetic fail at
   compile time.
5. **Executable falsifier:** runtime trap scenarios for `integer-overflow`,
   `non-finite-float`, and inbound WIT `invalid-wit-float`, plus compile-time
   negative scenarios for `decimal-bare-division` and
   `implicit-numeric-conversion`.
6. **Surface visibility:** arithmetic traps appear in runtime traces;
   `Decimal` uses a standard Castle WIT encoding at component boundaries;
   zero hidden rounding policy or implicit casts.

## Threat Check

```text
Claims affected: fresh-invocation-isolation (deterministic replay)
New authority or data exposure: none (narrows Float domain and traps numeric hazards)
Who could exploit it, and what they control: external caller or host adapter supplying NaN/±Inf or -0.0 in an inbound WIT f64 (including nested inside lists or records)
Change to trusted code (TCB): WIT boundary adapter validates inbound f64 values and canonicalizes -0.0 before guest execution
Disposition and owner: eliminate structurally by trapping non-finite Float values inside the guest and rejecting non-finite f64 values (while canonicalizing -0.0) at every inbound WIT boundary
Falsifier (Specified | Executable | Verified): Specified
```

## Consequences & Deletions

- Avoids implicit numeric coercions and silent integer wraparound.
- Universal structural equality (ADR 0005) works cleanly on `Float` and
  `Decimal`.
- Accepted costs: `Decimal` requires software arithmetic when targeted to
  WebAssembly, explicit division and rounded multiplication calls, and a
  standard Castle encoding across WIT boundaries; `Int` overflow checks add
  extra instructions per checked operation (with `Int.wrapping_*` for hot
  loops); `price * 2` requires `price * 2.0` or `Decimal.from_int`; bare
  WebAssembly traps carry no slug or span, so trap slug/span reporting needs
  a dedicated design.

## Compaction Checklist

- [x] `spec/core/01-values.md` specifies `Int`, `Decimal`, `Float`, traps, and conversions
- [x] `spec/diagnostics.md` registers all numeric error and trap slugs
- [x] `conformance/core/` includes starter numeric scenarios
- [x] `python3 scripts/conformance_matrix.py check && ./scripts/check.sh` passed

## Implementation Follow-Ups

- [ ] WIT interop chapter defining the standard Castle `Decimal` encoding
- [ ] Design for mapping runtime traps to slugs and source spans
- [ ] Inbound WIT `f64` (and nested `list<f64>`) validation and `-0.0` canonicalization probe
