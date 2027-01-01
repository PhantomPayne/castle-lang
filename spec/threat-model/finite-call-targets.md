<!-- doc: kind=explanation craft=co-rough certainty=likely -->

# Finite Call Targets

Part of [`spec/THREAT_MODEL.md`](../THREAT_MODEL.md).

- **Governing charter section:** [`spec/00-charter.md`](../00-charter.md) (*Named, explicit logic*)
- **Governing spec rule:** [`spec/core/03-functions.md`](../core/03-functions.md) (`[fn.values.1]`), [`spec/core/04-errors.md`](../core/04-errors.md) (`[errors.channel.1]`), [`spec/core/05-capabilities.md`](../core/05-capabilities.md) (`[cap.decl.1]`)
- **Rationale:** [`ADR 0002`](../adrs/0002-named-functions-no-lambdas.md)

- **[threat.finite-call-targets.1]** **`finite-call-targets`
  (`compiler-checked`) — Finite, known call targets.** Every call in Castle
  code resolves statically to a known, finite set of named functions, declared
  capability operations, or declared imports.

**Enforcer:** `compiler-checked` — trusts `castlec` and the build machine
(`NG3`).

**Broken by:** a call whose executed target is missing from its statically
resolved target set.

## Trusts

`castlec` typechecker and call-graph builder.

## Dispositions

- **Eliminate structurally:** downward-only named function and capability
  operation passing (no anonymous lambdas, no nested function types, no storing
  or returning functions or capability operations, including via records,
  variants, error payloads, collections, or instantiating a type parameter with
  a function type, and no function types in capability-operation parameters,
  return types, or error payloads).
- **Accept limit:** dynamic dispatch inside host-provided custom adapters
  belongs to the host (`NG5`, `L2`).

## Falsifiers

*Evidence state: Specified.*

- Positive control: `xs |> List.filter_with(ctx: floor, keep: exceeds_min)`
  passes typechecking, its statically resolved target set contains **exactly**
  the expected targets, and executing it confirms the observed runtime calls
  match that resolved set.
- Negative probes: writing an anonymous lambda, storing a function or
  capability operation in a `let` binding, record, variant, error payload, or
  collection, returning a function, nesting a function type, instantiating a
  type parameter with a function type, or placing `fn(...)` in a capability
  operation signature each fail typechecking with
  `error[castle/function-value-escape]`.

Back to [`spec/THREAT_MODEL.md`](../THREAT_MODEL.md).
