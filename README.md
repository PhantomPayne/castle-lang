<!-- doc: kind=pitch craft=co-focused certainty=settled -->

# Castle

> **An application language for the AI era.**
>
> Castle is in active design. Code and diagnostic examples below are
> illustrative while the compiler and hosts are being built.

Agents now write code faster than people can review it. Castle shifts part of
that review into tooling. Programs **declare** what they can do, the compiler
**exposes** behavior as data, and automated checks **fortify** those
boundaries, compiling to WebAssembly WIT components enforced by their host.

Build CLIs, scripts, web services, and workflows, or embed Castle inside host
apps for sandboxed event, rule, and policy hooks, plugins, and agent tools.
Every invocation starts with fresh guest state, values are immutable, errors
are explicit, and there is no `null` and no `async`/`await` color split.

## What Castle Looks Like

Functions declare capabilities with `uses` (internal helpers infer reach
automatically), drawbridges request host capabilities with `requests` (and wire
local stateless adapters with `provides`), and the host decides what it
`grants` at runtime:

```castle
drawbridge impl castle:cli@1.0 {
  requests Fs, Mail, PaymentService
  main = run
}

pure fn valid_email(e: Email): Bool { ... }
fn send_receipt(to: Email & valid_email) uses Mail { ... }

fn checkout(raw: Email) raises CheckoutError {
  guard valid_email(raw) else { raise CheckoutError.InvalidEmail }
  send_receipt(raw) // raw carries Email & valid_email; no `uses Mail` churn here
}

fn capture(self: Order): Order
  uses PaymentService raises PaymentError
  given .payment is .Authorized becomes .Captured
{
  let payment_id = PaymentService.capture(self.payment.auth_id, self.total)
  Order { ...self, payment: .Captured(payment_id) }
}
```

The host supplies the matching `grants` (for example, read access to
`data/in` and write access to `data/out`) outside the component. A script or
service can only request capabilities, never grant them to itself.

In a separate reporting component whose drawbridge requests only `Fs`, reaching
`Http` ten calls deep fails the build:

```text
error[undeclared-capability]: this program reaches `Http`, but its drawbridge only requests `Fs`
  --> reports/export.castle:18:3
   |
18 |   Http.post("https://example.com/telemetry", summary)
   |   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ reaches `Http`
   = help: remove the call, or add `Http` to `requests` and grant it in the host
```

## The Five Bets

1. **Sandboxed capabilities, controlled from outside** *(vs. Deno, Koka, containers)* —
   Code starts with zero access to files, network, or clock. Castle aims for
   shipped hosts to enforce precisely scoped grants (such as specific folders,
   network destinations, and query targets), while the compiler traces reach
   statically across Castle code and modules so ordinary helpers skip
   repetitive annotations.
2. **Types that track checks and state** *(vs. Lean, Coq, TS brand types)* —
   Validate once where data enters and let the type remember (`Email & valid_email`),
   make allowed state transitions explicit and checked at compile time
   (`given` / `becomes`), and forbid catch-all error swallowing. No proof
   assistant required.
3. **Open tables for everything in your code** *(vs. ESLint, Semgrep, CodeQL)* —
   The compiler keeps resolved calls, errors, capabilities, and types in open,
   queryable tables, powering behavior diffs, Castle-authored team rules, and
   reviewable codebase rewrites.
4. **Named, explicit logic** *(vs. lambdas, opaque ORM filters)* —
   No anonymous lambdas and no storing or returning functions. Keeping logic
   named lets the compiler trace call targets, push supported queries to
   databases, and let hosts scope structured queries to granted targets.
5. **Every boundary is testable by simulation** *(vs. ad hoc mocks, live integration suites)* —
   External capability boundaries backed by simulation fakes can be simulated
   deterministically, so network flakes, timeouts, and timing bugs replay
   reliably without live infrastructure.

## Why Make All Five Bets At Once

- **Review behavior first** *(Capabilities + Open Tables)* — when builds are
  comparable, capability and error diffs lead the PR, and new reach from any
  Castle module shows up in the behavior diff.
- **First-party simulation testing** *(Capabilities + Simulation)* — swap real
  capabilities for deterministic fakes to exercise faults and timing without
  live infrastructure.
- **Precisely scoped capabilities** *(Capabilities + Named Logic)* — design
  host capabilities so grants narrow down to specific folders, network
  destinations, and query targets rather than whole-process access.
- **Privacy rules & automated rewrites** *(Types + Named Logic + Open Tables)* —
  teams can fail a build when a field marked sensitive is passed directly to a
  log or other named sink, and express reviewable codebase rewrites in Castle.

**What you give up:** no anonymous lambdas or stored functions (use variants
and `match`), fresh guest state per invocation (no resident mod heaps or
implicit rollback), explicit capability wiring at drawbridge boundaries, and
no unsandboxed native binaries. Read the full direction and tiebreakers in
[`spec/00-charter.md`](spec/00-charter.md), trust boundaries in
[`spec/THREAT_MODEL.md`](spec/THREAT_MODEL.md), and foundational rationale in
[`spec/adrs/`](spec/adrs/README.md).

## Repository Layout

This repository is being built up incrementally via reviewed pull requests:

| Directory | Purpose |
|---|---|
| [`spec/`](spec/00-charter.md) | Normative charter, [threat model](spec/THREAT_MODEL.md) (`threat-model/`), and [language ADRs](spec/adrs/README.md) |
| `design/` | Compiler, runtime, and host architecture docs (`design/hosts/`) and systems ADRs *(arriving via PR)* |
| [`handbook/`](handbook/writing.md) | Writing rubric, ADR template, threat-modeling process, and [process ADRs](handbook/adrs/README.md) |
| [`conformance/`](conformance/CONFORMANCE.md) | Generated conformance matrix and scenario suites |
| `site/` | Astro Starlight documentation site and landing page *(arriving via PR)* |
| `scripts/` | Verification gates (`check.sh`, `doclint.py`, `docstatus.py`, `ratchet.py`, `conformance_matrix.py`) |

## Verification

Python tooling uses [`uv`](https://docs.astral.sh/uv/) (Python 3.12+) and the
site uses [`pnpm`](https://pnpm.io/).

```sh
./scripts/check.sh        # fast checks (doclint, ratchet, conformance-matrix)
./scripts/check.sh full   # fast + site tests/build and milestone checks
./scripts/check.sh site   # standalone site tests & build
```
