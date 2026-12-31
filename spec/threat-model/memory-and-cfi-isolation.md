<!-- doc: kind=explanation craft=co-rough certainty=likely -->

# Memory and Control-Flow Isolation

Part of [`spec/THREAT_MODEL.md`](../THREAT_MODEL.md).

- **Governing charter section:** [`spec/00-charter.md`](../00-charter.md) (*Every program is a guest*)
- **Rationale:** [`ADR 0003`](../adrs/0003-wasm-wit-components-only.md)

- **[threat.memory-and-cfi-isolation.1]** **`memory-and-cfi-isolation`
  (`run-host`) — WebAssembly memory, control-flow, and resource-handle
  isolation.** On Castle-shipped hosts, a component cannot read or write the
  memory of the host or another component, cannot divert execution outside
  WebAssembly's typed control-flow and table targets, and cannot access
  another component's resource handles.

**Enforcer:** `run-host` — survives a subverted `castlec` or compromised build
environment without write access to the `run-host` TCB (`NG3`).

**Broken by:** linear-memory bounds bypass, invalid indirect-call or table
target dispatch, cross-instance resource-handle confusion, or unsafe host FFI.

## Trusts

WebAssembly runtime, memory-safe host bindings, and OS/hardware.

## Dispositions

- **Eliminate structurally** in Castle-shipped hosts: select a memory- and
  CFI-isolated WebAssembly runtime and write memory-safe host bindings.
  Source-level named call targets stay separate under
  [`finite-call-targets`](finite-call-targets.md).
- **Contract to custom hosts:** run on a memory- and CFI-isolated WebAssembly
  runtime with memory-safe host bindings.
- **Accept limit:** modules compiled into one component share its linear
  memory; timing and microarchitectural side channels remain `NG4`; runtime
  configuration flags live in `design/hosts/`; a WebAssembly runtime escape
  breaks this claim alongside all other `run-host` guarantees (`NG1`).

## Falsifiers

*Evidence state: Specified. Run using hand-written hostile `.wasm` binaries.*

- Out-of-bounds linear memory read/write triggers the specific out-of-bounds
  trap while sentinel values in host and sibling-instance memory remain
  unchanged; an in-bounds read/write succeeds as positive control.
- Indirect-call signature mismatch triggers the signature-mismatch trap, and
  out-of-bounds table access triggers the table-bounds trap, while an adjacent
  valid indirect call succeeds.
- Cross-instance handle probe: Instance B forging a handle index valid only in
  Instance A receives the specific invalid-handle error while Instance A's
  resource stays untouched, and Instance B's operation succeeds on B's own
  handle at the same index.
- Custom-host probe: run the OOB, CFI, and handle probes against custom hosts.

Back to [`spec/THREAT_MODEL.md`](../THREAT_MODEL.md).
