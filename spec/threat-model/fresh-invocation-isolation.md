<!-- doc: kind=explanation craft=co-rough certainty=likely -->

# Fresh Invocation Isolation

Part of [`spec/THREAT_MODEL.md`](../THREAT_MODEL.md).

- **Governing charter section:** [`spec/00-charter.md`](../00-charter.md) (*Fresh state per invocation*)
- **Rationale:** [`ADR 0001`](../adrs/0001-fresh-one-shot-invocation-semantics.md)

- **[threat.fresh-invocation-isolation.1]** **`fresh-invocation-isolation`
  (`run-host`) — Fresh guest state per invocation & non-re-entrant execution.**
  On Castle-shipped hosts, an invocation is one top-level host call to a
  component export, ending when its task completes (normal completion, error,
  trap, timeout, or cancellation). No exported resources, streams, or futures
  outlive an invocation; no guest memory, mutable globals, tables,
  nested-instance state, or handles from one invocation are observable in
  another (however the first ended); cross-invocation state is observable only
  through explicit inputs or granted capabilities; suspension and resumption
  belong strictly to the same invocation; no terminated invocation may resume
  or deliver late results into another; and nested callbacks into an active
  invocation are rejected.

**Enforcer:** `run-host` — survives a subverted `castlec` or compromised build
environment without write access to the `run-host` TCB (`NG3`).

**Broken by:** guest state leaking from one invocation into another, late
completion from a cancelled invocation landing in another invocation, nested
callback re-entering an active invocation, or exported
resources/streams/futures outliving an invocation.

## Trusts

Castle-shipped hosts, the WebAssembly runtime, and OS/hardware.

## Dispositions

- **Eliminate structurally** in Castle-shipped hosts: isolate guest state on
  the host side (never via guest epilogue resets) so each invocation observes
  clean initial state regardless of how the prior invocation ended.
  Invalidate any exported resources, streams, or futures when an invocation's
  task completes, reject nested callbacks into an active invocation, and
  prevent any terminated invocation from resuming or delivering delayed
  results into another. Specific instantiation and isolation tactics live in
  `design/hosts/`.
- **Contract to custom hosts:** ensure no guest memory, globals, tables, or
  handles from one invocation are observable in another (however the first
  ended), ensure no exported resources, streams, or futures outlive an
  invocation, prevent any terminated invocation from resuming or delivering
  late results into another, and reject nested callbacks into an active
  invocation.
- **Accept limit:** cross-invocation state inside explicitly granted
  capabilities (including any host-wired stateful WIT services) belongs to
  application logic and host security (`NG5`, `NG8`, `L2`, `L3`); timing side
  channels remain `NG4`; invocation termination gives no implicit rollback for
  external effects and partial or uncertain outcomes remain possible (`L6`);
  long-running multi-event loops keep guest state for the duration of that
  top-level call (`L7`).

## Falsifiers

*Evidence state: Specified. Run using hand-written hostile `.wasm` binaries.*

- Two-invocation marker probe: run across **each** exit path (`normal
  completion`, `error`, `trap`, `timeout`, and `cancellation`); Invocation A
  writes markers to linear memory, mutable globals, tables, nested-instance
  state, and an invocation-scoped handle, reads them back to confirm they were
  written, and exits; Invocation B observes clean initial state and cannot
  access Invocation A's handle.
- Overlapping cancelled A/B probe: suspend Invocation A on a controlled
  hostcall, cancel A, start Invocation B, then deliver A's delayed completion;
  assert A does not resume, B observes zero bytes or results from A, and B
  completes its own work (with an uncancelled control confirming the harness
  delivers completions).
- Nested-callback rejection probe: have a host capability attempt to call back
  into an active invocation and assert the specific re-entrancy rejection
  (distinct from an unrelated trap or error), plus a positive control where
  the same callback succeeds as a separate top-level invocation.
- Export-lifetime probe: confirm access to an exported resource, stream, or
  future succeeds *during* the invocation, then fails or invalidates once the
  invocation's task completes.
- Custom-host probes: run the two-invocation marker, overlapping-cancellation,
  nested-callback, and export-lifetime probes against custom hosts.

Back to [`spec/THREAT_MODEL.md`](../THREAT_MODEL.md).
