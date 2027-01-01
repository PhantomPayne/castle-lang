<!-- doc: kind=explanation craft=co-rough certainty=likely -->

# Castle Threat Model & Trust Boundaries

Castle separates three security properties and never conflates them:
**possessing authority** (a component holds an import or grant), **exercising
authority** (a taken runtime path invokes it), and **disclosing data** (data
reaches a destination). Every claim names its real enforcer — answering
*"If the compiler lied, would this still hold?"*:

- **`run-host`** — enforced by the WebAssembly runtime and host at execution
  time; survives a subverted `castlec` or compromised build environment that
  lacks write access to the `run-host` TCB.
- **`compiler-checked`** — enforced by `castlec`; trusts `castlec` and the
  build machine.
- **`tested` / `convention`** — dynamic verification or human review.

**Two-altitude scope:** `spec/threat-model/` holds only black-box contract
claims backed by live normative `spec/` docs (citing settled sections of
`spec/00-charter.md` until dedicated `spec/` chapters exist, with optional
links to `spec/adrs/` for rationale). Feature-specific claims enter alongside
their `spec/` chapters, and mechanism-level threats (such as runtime flags,
pooling, DNS pinning, symlink handling, caches, or lockfiles) live in
`design/` and `design/hosts/`.

## Explicit Non-Goals (With Consequences)

1. **NG1 — Malicious host, OS, or hardware.** A compromised host can read,
   alter, or lie to everything inside a guest.
2. **NG2 — Over-broad operator grants.** A guest can exercise everything
   granted *(Castle-shipped hosts grant nothing by default)*.
3. **NG3 — Subverted `castlec` or compromised build environment without write
   access to the `run-host` TCB.** Every `compiler-checked` claim is void;
   `run-host` claims still hold. If an attacker gains write access to the
   `run-host` TCB (such as the host binary, grant or resource config, or
   runtime state), those `run-host` guarantees are also void. Unsandboxed
   build-time tools, rules, and codebase rewrites run with developer/CI
   authority.
4. **NG4 — Timing and microarchitectural side channels.** A guest may infer
   sibling-tenant data via latency or cache timing.
5. **NG5 — Custom or third-party host adapters and external services.**
   Guarantees stop at the WIT boundary. Host-wired stateful WIT services must
   be threat-modeled, secured, and tenant-partitioned by the host
   *(Castle-shipped hosts and adapters remain in scope)*.
6. **NG6 — Misuse inside an approved grant.** Modules compiled into one
   component share its full grant and can send readable data to any reachable
   destination.
7. **NG7 — Reviewer judgment.** Castle surfaces behavior and proposed edits; an
   approved bad change ships. For checked-in grant configs, independence from a
   code change depends on review.
8. **NG8 — Host-side business logic, automatic host log redaction, and implicit
   effect rollback.** Castle hosts do not own app authentication, redact raw
   host logs or dumps, or provide implicit rollback, retry, atomicity, or
   durability for external effects when an invocation completes, errors, traps,
   times out, or is cancelled.
9. **NG9 — Cross-tenant latency or performance fairness.** Shared OS threads,
   CPU schedulers, and backing services can still experience noisy-neighbor
   latency within hard resource counts.

## Trusted Computing Base (TCB)

- **`run-host` claims** ([`no-ambient-authority`](threat-model/no-ambient-authority.md),
  [`memory-and-cfi-isolation`](threat-model/memory-and-cfi-isolation.md), and
  [`fresh-invocation-isolation`](threat-model/fresh-invocation-isolation.md))
  trust the WebAssembly runtime, Castle-shipped hosts and their
  deny-by-default linker, OS/hardware, and operator grant config. They do
  **not** trust `castlec` (assuming build-side code lacks write access to the
  `run-host` TCB); a WebAssembly runtime escape breaks all of them at once.
- **`compiler-checked` claims**
  ([`finite-call-targets`](threat-model/finite-call-targets.md) and
  [`static-capability-reach`](threat-model/static-capability-reach.md)) trust
  `castlec` and the build machine.

## Build + Run Trust Boundaries

```text
  ======== BUILD & REVIEW SIDE ========  ||  ============= RUN SIDE =============
  [Source / Deps /] -TB1-> [castlec] --TB3a (.wasm)-> +-> [CLI Host]
  [PR / Modules   ]            |         ||           +-> [Web Host]
                               v         ||           +-> [Embedded Host]
                        [Facts / Diags]  || [Operator] -TB3b (grant cfg)-^
                              TB2        ||                 |
                               v         ||                TB4 (Host + Adapters <-> Guest
                        [Human/Agent/CI] ||                     & host-composed components)
                                         ||                 v
                                         ||          [Castle Guest]
                                         ||                 |
                                         ||                TB5 (Adapters <-> External World)
                                         ||                TB6 (Invocation <-> Invocation)
```

| ID | Boundary |
|---|---|
| **TB1** | Source, third-party dependencies, workspace modules, and PR/agent input → `castlec` *(unsandboxed build-time tooling runs with developer/CI authority)* |
| **TB2** | `castlec` output (facts, diagnostics) → human, agent, or CI |
| **TB3a** | `.wasm` binary from build → host |
| **TB3b** | Independent operator grant config → host |
| **TB4** | Host + native adapters ↔ Castle guest (and any host-composed components, across typed WIT boundaries) |
| **TB5** | Host adapters ↔ external world & inbound requests |
| **TB6** | Invocation ↔ Invocation boundary (fresh guest state, cancellation, non-re-entrancy) |

**Environment deltas:**
- **CLI & scripts:** Untrusted downloaded `.wasm` or single-file scripts; launch grants are supplied explicitly outside the component (the component requests, never grants); local project-folder traps (`L5`). On a developer machine, unsandboxed build tools often run as the same user who owns the host binary and grant config, which voids `NG3`'s build/host separation.
- **Web services & workflows:** Fresh guest state per invocation; hosts handle concurrent invocations across suspending capability calls (`L3`).
- **Embedded hooks & agent tools:** Narrow custom WIT worlds for sandboxed event, rule, and policy hooks, plugins, and agent tools (not 60 FPS resident mod heaps); nested callbacks into an active invocation are rejected.

## Host-Controlled Resource Bounds

Resource bounds (CPU, memory, stack, binary size, and timeouts) are controlled
and enforced by the **host**, not the guest. Concrete limits and DoS defenses
belong to each host design under `design/hosts/` and `design/`. Hitting a host
limit terminates the invocation (vacuous safety — no progress guarantee) and
leaves prior or in-flight external effects intact or uncertain (`L6`).

## Claims Index

Each foundational claim lives in its own slug-named file under
`spec/threat-model/`. `run-host` falsifiers execute **hand-written hostile
`.wasm` binaries**, because a correct `castlec` will not emit these.

| Claim | Summary | Enforcer |
|---|---|---|
| [`no-ambient-authority`](threat-model/no-ambient-authority.md) | On Castle-shipped hosts, zero ambient access; only independently authorized host grants are linked | `run-host` |
| [`memory-and-cfi-isolation`](threat-model/memory-and-cfi-isolation.md) | On Castle-shipped hosts, WebAssembly memory, typed control-flow, and resource-handle isolation | `run-host` |
| [`fresh-invocation-isolation`](threat-model/fresh-invocation-isolation.md) | On Castle-shipped hosts, no guest state observable across invocations, no exported state outliving an invocation, and no nested re-entry | `run-host` |
| [`finite-call-targets`](threat-model/finite-call-targets.md) | Every call in Castle code resolves statically to a known, finite set of named functions, declared capability operations, or declared imports | `compiler-checked` |
| [`static-capability-reach`](threat-model/static-capability-reach.md) | For every closed entry point, reported named reach contains every nominal capability operation invoked through Castle code without first passing through another capability operation | `compiler-checked` |

## Custom Host Contract

Custom embedders (host apps, plugin hosts, agent tool runners) carry **three
mandatory requirements**, verified by custom-host probes:

1. **Never link ungranted imports**
   ([`no-ambient-authority`](threat-model/no-ambient-authority.md)): define
   only imports independently chosen by the host (never derived from the
   component's world) in a deny-by-default linker; any unresolved import fails
   instantiation. A component's declared world is a request, never a grant.
2. **Isolate every invocation**
   ([`fresh-invocation-isolation`](threat-model/fresh-invocation-isolation.md)):
   ensure no guest memory, globals, tables, or handles from one invocation are
   observable in another (however the first ended), ensure no exported
   resources, streams, or futures outlive an invocation, prevent any
   terminated invocation from resuming or delivering late results into another,
   and reject nested callbacks into an active invocation.
3. **Run on an isolated WebAssembly runtime**
   ([`memory-and-cfi-isolation`](threat-model/memory-and-cfi-isolation.md)):
   enforce WebAssembly memory, typed control-flow, and resource-handle
   isolation with memory-safe host bindings.

Host-provided stateful WIT services remain outside Castle's guest state: the
host owns threat-modeling, securing, and tenant-partitioning them (`NG5`,
`L2`). Concrete runtime flags, instantiation strategies, and embedding tips
live in `design/hosts/`.

## Honest Limits (Attacks That Break No Claim)

These real-world failures succeed while every claim above still holds:

| Limit | Scenario | Consequence & Practical Mitigation |
|---|---|---|
| **L1 — Misuse inside an approved grant** | A module sends readable data to an already-approved capability or destination | Valid call inside the grant (`NG6`). Isolate untrusted modules into narrower components with smaller grants. |
| **L2 — Over-broad or insecure custom host binding** | A custom host exposes an overly broad API or an unisolated stateful host WIT service | Outside Castle-shipped hosts (`NG2`, `NG5`). Keep custom bindings narrow and threat-modeled by the host. |
| **L3 — Cross-invocation interleaving & persisted replay** | A capability call suspends while another invocation updates external state, or concurrent calls redeem one stored action | Every claim holds; any capability call may suspend. Re-check state, use transactions, unique keys, or host idempotency. |
| **L4 — Host LLM acting on tool output** | A network-free agent tool convinces the host LLM to invoke a network tool | The host model exercises its own authority, outside every guest claim. Enforce approval in the agent host. |
| **L5 — CLI write access to a project folder** | A CLI tool with write access edits `.git/hooks`, `Makefile`, or `.envrc` later run by unsandboxed tools | Valid write inside the granted folder (`NG6`). Grant read-only access when writes are unnecessary, or isolate untrusted tools. |
| **L6 — Partial external effects & uncertain outcomes** | Guest performs an external action, then errors, traps, times out, or is cancelled before finishing | Every claim holds and nothing rolls back (`NG8`). An in-flight call at exit may or may not take effect. Use idempotency keys, transactions, or explicit persistence. |
| **L7 — Long-running multi-event invocation** | A host exposes an event-pull loop so one top-level invocation serves multiple callers in one heap | Freshness applies between top-level invocations. Hosts needing per-event isolation must invoke the component once per event. |

See [00-charter.md](00-charter.md) for Castle's goals and tiebreakers,
[adrs/README.md](adrs/README.md) for foundational decision rationale, and
[`handbook/threat-modeling.md`](../handbook/threat-modeling.md) for how this
model is maintained.
