# 0004 — Numeric Model: Trapping `Int`, Bounded `Decimal`, and Finite `Float`

- **Status:** `accepted-compacted`
- **Date:** 2026-12-31
- **Scope:** `spec/`
- **Compacted into:** [`spec/core/01-values.md`](../core/01-values.md), [`spec/diagnostics.md`](../diagnostics.md)

## Decision

Castle provides three numeric types with no implicit conversions: trapping
signed 64-bit `Int`, bounded 34-digit normalized `Decimal` as the default
fractional literal (exact `+ - *`, no bare `/`, explicit `Decimal.div` /
`Decimal.mul_round` with `Rounding`), and opt-in finite canonicalized `Float`
(`f64`, trapping on `NaN`/`±Inf`, canonicalizing `-0.0` to `+0.0`, validated at
every inbound WIT `f64` boundary). Exact rules and signatures live in
`spec/core/01-values.md`.

## Why

Application code handles money, quantities, and exact percentages far more
often than floating-point physics. Defaulting fractional literals to binary
float invites rounding bugs (`0.1 + 0.2 != 0.3`), while unbounded
arbitrary-precision decimals lack a bounded binary, SQL, or WIT footprint.
IEEE-754 `NaN` payloads also break deterministic replay and prevent total
structural equality across all data types.

## Against

- **Default fractional literals to `Float` (`f64`):** simpler at the WIT
  boundary, but forces business apps into binary-float rounding bugs unless
  every author remembers to opt into `Decimal`.
- **Unbounded arbitrary-precision `Decimal`:** removes `decimal128` overflow
  traps, but has no bounded memory, SQL column, or WIT wire footprint.
- **Bare `Decimal` `/` with implicit rounding:** hides precision and rounding
  policy at every division site instead of making scale and rounding explicit.
- **Full IEEE-754 `Float` with `NaN`, `±Inf`, and `-0.0`:** breaks universal
  structural `==`, introduces `NaN`-payload nondeterminism across engines, and
  excludes `Float` from `Map` keys and `Set` elements.
- **Silent wrapping `Int` arithmetic:** hides overflow bugs instead of failing
  loudly at runtime.

## Consequences & Costs

- Numeric conversions are explicit, integer overflow traps loudly, and
  universal structural equality (ADR 0005) applies cleanly to `Float` and
  `Decimal`.
- Accepted costs: `Decimal` requires software arithmetic in WebAssembly,
  explicit division/rounding calls, and a standard Castle encoding across WIT
  boundaries; `Int` overflow checks add instructions per checked operation
  (use `Int.wrapping_*` for hot loops); `price * 2` requires `price * 2.0` or
  `Decimal.from_int`; bare WebAssembly traps carry no slug or span, so
  trap-to-span reporting needs a dedicated runtime design.

## Threat Check

```text
Claims affected: fresh-invocation-isolation (deterministic replay)
New authority or data exposure: none (narrows Float domain and traps numeric hazards)
Who could exploit it, and what they control: external caller or host adapter supplying NaN/±Inf or -0.0 in an inbound WIT f64 (including nested inside lists or records)
Change to trusted code (TCB): WIT boundary adapter validates inbound f64 values and canonicalizes -0.0 before guest execution
Disposition and owner: eliminate structurally by trapping non-finite Float values inside the guest and rejecting non-finite f64 values (while canonicalizing -0.0) at every inbound WIT boundary
Falsifier (Specified | Executable | Verified): Specified
```
