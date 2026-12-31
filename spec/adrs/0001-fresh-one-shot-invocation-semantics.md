# 0001 — Fresh One-Shot Invocation Semantics

- **Status:** `accepted-compacted`
- **Date:** 2026-12-30
- **Scope:** `spec/`

## One Decision

Every Castle invocation begins with fresh guest state with no exported state
outliving the call; cross-invocation state is observable only through explicit
inputs or granted capabilities, active invocations reject nested callbacks,
and termination gives no implicit rollback, retry, atomicity, or durability
for external effects.

## Context & Motivation

Long-lived guest instances blur security boundaries, hide state leaks across
requests or hooks, and let traps corrupt subsequent calls. Prescribing
runtime internals (stores, pooling, memory reclamation, or snapshotting) inside
the language spec would also lock Castle to one host architecture and exclude
valid embedders such as JavaScript hosts.

Setting one black-box invocation contract gives every host a clear, verifiable
property while keeping instantiation and reuse tactics in `design/hosts/`.

## Decision

1. **Invocation boundary:** An invocation is one top-level host call to a
   component export, ending when its task completes (normal completion, error,
   trap, timeout, or cancellation). Suspension and resumption belong strictly
   to the same invocation, and no terminated invocation may resume or deliver
   late results into another invocation.
2. **Fresh guest state per invocation:** No guest memory, mutable globals,
   tables, nested-instance state, or handles from one invocation are
   observable in another, however the prior invocation ended.
3. **Export lifetime:** No exported resources, streams, or futures outlive an
   invocation (resources scoped strictly inside a single call remain
   compatible with host APIs that pass them as parameters).
4. **Explicit cross-invocation state only:** State persisting across
   invocations is observable only through explicit invocation inputs or granted
   host capabilities.
5. **No implicit effect recovery:** Normal return, error, trap, timeout, and
   cancellation provide no implicit rollback, retry, atomicity, or durability
   for external effects. Retries, transactions, and persistence are explicit.
6. **Non-re-entrancy:** Nested callbacks into an active invocation are
   rejected; follow-up events run as separate top-level invocations.
7. **Host internals live in `design/`:** Memory reclamation, store topology,
   drop-on-exit vs. internally pooled reuse, and vendor-specific host guides
   live strictly in `design/` and `design/hosts/`.

## Against (Alternatives Considered)

- **Long-lived resident guest instances (Lua-style mod heaps):** simplifies
  in-memory caches and 60 FPS entity trees, but allows leaked state across
  calls, turns traps into corrupted instance state, requires hot-reload memory
  migration, and complicates simulation replay.
- **Guest epilogue reset (zeroing state on return):** fails completely on
  WebAssembly traps, fuel exhaustion, timeout, cancellation, and OOM, and fails
  the `run-host` test (*"if the compiler lied, would this still hold?"*).
- **Mandating a dedicated store dropped on exit in `spec/`:** breaks
  JavaScript/edge hosts where all instances in an agent share one store and
  over-specifies an internal tactic better kept in `design/hosts/`.
- **Banning all resource parameters on exports:** breaks direct compatibility
  with standard WASI 0.2 HTTP handlers whose parameters are resources and
  streaming responses whose work completes as part of the invocation's task;
  ending invocations at task completion and scoping export lifetimes to the
  invocation preserves compatibility while forbidding state that outlives the
  call.
- **Implicit Unit of Work / transparent durable replay:** couples language
  semantics to a single database or journal model and breaks when calling
  arbitrary non-transactional HTTP APIs or third-party host capabilities.
- **Synchronous nested callbacks into an active invocation:** introduces
  nesting-depth caps, held-transaction deadlocks, and subtle state-sharing
  bugs; running follow-up events as separate top-level invocations is simpler.

## 6-Question Decision Gate

1. **One decision:** define Castle's black-box fresh one-shot invocation
   contract (fresh state, bounded export lifetime, non-re-entrancy, no
   implicit effect recovery).
2. **Affected surfaces:** `spec/00-charter.md`, `spec/THREAT_MODEL.md`,
   `spec/threat-model/fresh-invocation-isolation.md`, and future
   `design/hosts/` docs.
3. **Status & dependencies:** settled and compacted into `spec/00-charter.md`
   and `spec/THREAT_MODEL.md`; host enforcement and probes land with host
   implementations.
4. **Failure modes:** normal return, error, trap, timeout, cancellation, and
   partial completion all end guest state cleanly and leave prior or in-flight
   external effects intact or uncertain (`L6`).
5. **Executable falsifier:** two-invocation marker probe across each exit
   path (normal completion, error, trap, timeout, and cancellation);
   overlapping cancelled A/B delayed-completion probe with uncancelled
   control; nested-callback rejection probe with separate-invocation control;
   and export-lifetime probe confirming access succeeds during the call and
   fails once the invocation's task completes.
6. **Surface visibility:** no implicit transaction wrapper or persistent guest
   state exists; cross-invocation state enters exclusively through explicit
   invocation inputs or granted capabilities.

## Threat Check

```text
Claims affected: fresh-invocation-isolation
New authority or data exposure: none (narrows lifetime of guest state and exported handles to a single non-re-entrant invocation)
Who could exploit it, and what they control: prior invocation or malicious guest writing memory/globals/handles or triggering a trap/cancellation mid-effect; custom host exposing state across invocations or re-entering an active invocation
Change to trusted code (TCB): custom hosts invoking a component more than once join the contract for fresh invocation isolation, export lifetime, and non-re-entrancy
Disposition and owner: eliminate structurally on the host side in Castle-shipped hosts; contract to custom hosts with custom-host probes; accept partial external effects (L6), host-wired stateful services (NG5, L2), and custom multi-event loops (L7)
Falsifier (Specified | Executable | Verified): Specified
```

## Consequences & Deletions

- Fresh invocation isolation can be implemented across CLI, web, embedded
  hook, and JavaScript/edge hosts without prescribing stores or pooling.
- Streaming responses and session state cannot outlive the invocation that
  created them; long-lived connections live in the host layer.
- Accepted costs: per-invocation setup cost (benchmark in `design/hosts/`),
  explicit application idempotency, and handling partial or uncertain external
  effects on exit (`L6`).

## Compaction Checklist

- [x] `spec/00-charter.md` rewritten cleanly with fresh one-shot semantics, invocation definition, and export-lifetime rule
- [x] `spec/THREAT_MODEL.md` and `spec/threat-model/fresh-invocation-isolation.md` updated cleanly
- [x] Applicable existing companion surfaces updated (`spec/glossary.md`, `spec/diagnostics.md`, `spec/grammar/` — N/A, not yet created)
- [x] `uv run --no-sync python scripts/conformance_matrix.py write && ./scripts/check.sh` passed

## Implementation Follow-Ups

- [ ] `design/hosts/` concrete store topology, instantiation/pooling tactics, and benchmarks
- [ ] Two-invocation, overlapping cancellation, nested-callback, and export-lifetime host probes
