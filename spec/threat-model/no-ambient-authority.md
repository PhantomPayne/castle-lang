<!-- doc: kind=explanation craft=co-rough certainty=likely -->

# No Ambient Authority

Part of [`spec/THREAT_MODEL.md`](../THREAT_MODEL.md).

- **Governing charter section:** [`spec/00-charter.md`](../00-charter.md) (*Every program is a guest*, *Sandboxed capabilities, controlled from outside*)
- **Rationale:** [`ADR 0003`](../adrs/0003-wasm-wit-components-only.md)

- **[threat.no-ambient-authority.1]** **`no-ambient-authority` (`run-host`) —
  Zero ambient authority on Castle-shipped hosts.** On Castle-shipped hosts,
  a component has no access to the OS, files, network, clock, or host services
  except through imports independently authorized by operator grant config and
  allowed by a deny-by-default host linker.

**Enforcer:** `run-host` — survives a subverted `castlec` or compromised build
environment without write access to the `run-host` TCB (`NG3`).

**Broken by:** linker accepting a component's declared world as a grant or
linking ambient imports by default.

## Trusts

WebAssembly runtime, Castle-shipped host and its deny-by-default linker,
operator grant config, and OS/hardware.

## Dispositions

- **Eliminate structurally** in Castle-shipped hosts: grant nothing by
  default; define only imports independently authorized by operator grant
  config in a deny-by-default linker so any unresolved import fails
  instantiation before guest code runs.
- **Contract to custom hosts:** define only imports independently chosen by
  the host (never derived from the component's world) in a deny-by-default
  linker; any unresolved import fails instantiation. A component's declared
  world is a request, never a grant.
- **Accept limit:** write access to a granted project folder still lets a
  guest edit files later executed by unsandboxed tools (`L5`). Concrete
  artifact-loading strategies and adapter-level scoping belong in `design/`
  and `design/hosts/`.

## Falsifiers

*Evidence state: Specified. Run using hand-written hostile `.wasm` binaries.*

- Supply a hostile component importing filesystem under an independently
  configured clock-only host grant and assert instantiation fails with an error
  naming the ungranted filesystem import (including imports used during
  initialization); granting filesystem succeeds as positive control.
- Custom-host probe: run the same clock-only denial and granted-filesystem
  positive control against custom hosts.

Back to [`spec/THREAT_MODEL.md`](../THREAT_MODEL.md).
