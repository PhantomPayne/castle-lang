<!-- doc: kind=explanation craft=co-focused certainty=settled -->

# Castle Charter

*An application language for the AI era.*

> Castle is in active design. This charter sets the goals and tiebreakers that
> guide the specification and compiler. For concrete illustrative examples, see
> [../README.md](../README.md).

## Mission

Agents now write code faster than people can review it. Castle shifts part of
that review into tooling in three steps. Code **declares** what it can do, the
compiler **exposes** its behavior as data, and automated checks **fortify**
those boundaries so humans and agents can inspect what changed, what it can
affect, and which guarantees still hold.

### Declare what code can do

Programs declare the capabilities they need, which functions can fail, the
error sets published boundaries can raise, and the invariants data must hold,
with no ambient I/O, hidden exceptions, or opaque closures. The compiler
infers error sets for internal helpers marked with bare `raises`.

### Expose behavior as data

The compiler emits queryable facts about each build — its call graph,
capability reach, and how its structural behavior changed since the last
version — and simulation hosts capture deterministic test traces.

### Fortify with automated guardrails

Rules that usually live in docs and PR comments become automated checks. The
compiler checks types and team rules, simulation hosts inject faults,
production hosts enforce the sandbox, and open tables support reviewable
codebase rewrites.

## Positioning

Castle is an application language first. Build CLIs, scripts, web services,
and workflows where you would normally reach for TypeScript or Python, and
embed it inside host apps for sandboxed event, rule, and policy hooks,
plugins, and agent tools (not 60 FPS resident mod heaps or long-lived in-guest
entity trees). Keep Rust, C, and Zig for engines, kernels, and drivers, and
Lean or Coq for formal proof scripts.

### Every program is a guest

Every Castle build compiles to a WebAssembly WIT component. The compiler
checks what the component asks for, and **the host enforces the sandbox at
runtime** — the WebAssembly runtime isolates guest memory, control flow, and
resource handles from the host and sibling components (Castle-shipped hosts
enforce Castle's runtime guarantees; custom hosts enforce their own grants and
resource policies and must uphold Castle's custom-host contract in
[THREAT_MODEL.md](THREAT_MODEL.md)). Castle never asks untrusted code to
police itself. The same host-and-guest split powers every environment:

- **CLI & single-file scripts.** Run a downloaded tool or agent-written script
  through a host that controls which folders, network hosts, or capabilities
  it may touch.
- **Web services & workflows.** A WebAssembly host owns HTTP routing and
  backend connections while stateless Castle handlers process each invocation,
  receiving only the host capabilities each component is granted. Long-lived
  state lives outside the guest behind explicit capabilities.
- **Embedded hooks & agent tools.** Custom WIT worlds let a host expose only
  its own narrow API for sandboxed event, rule, and policy hooks, plugins, or
  agent tools, while the runtime gives the host controls to bound memory and
  CPU with no OS access unless wired in.
- **Simulation & test host.** The test runner is another host, swapping
  external capabilities for deterministic simulated I/O, clocks, and scripted
  faults.

### Fresh state per invocation

An invocation is one top-level host call to a component export, ending when
its task completes (normal completion, error, trap, timeout, or cancellation).
Exports may receive resources scoped to the call; no exported resources,
streams, or futures outlive an invocation. Every invocation begins with fresh
guest state, so no mutable module globals or lingering in-guest heaps survive
across calls. Cross-invocation state is observable only through explicit
invocation inputs or granted host capabilities. Active invocations reject
nested callbacks, and no terminated invocation may resume or deliver late
results into another.

Invocation termination (normal completion, error, trap, timeout, or
cancellation) gives no implicit rollback, retry, atomicity, or durability for
external effects.

## Everyday Baseline

### Straightforward semantics

Values are immutable, invocations start fresh, errors are explicit, and there
is no `null` and no `async`/`await` color split (guest code calls capabilities
in direct style while hosts handle concurrency underneath).

### Eliminate style debates

One obvious way to write common code and one built-in auto-formatter keep both
humans and agents out of style debates and duplicate syntax.

## The Five Bets

### Sandboxed capabilities, controlled from outside

In most languages, a dependency ten calls deep inherits the whole process's
permissions silently. In Castle, a component starts with zero outside access:
the host enforces grants per component, while the compiler traces static
per-module reach so reviewers see which modules touch each capability.
Functions declare what they use, drawbridges declare what they request from
the host and wire locally, and Castle aims for shipped hosts to enforce
precisely scoped grants (such as specific folders, network destinations, and
query targets). The compiler traces capability reach statically across Castle
code and modules without forcing every helper to repeat annotations.

### Types that track checks and state

Whole classes of bugs come from unvalidated inputs or calling an action in the
wrong state (capturing a payment before authorizing it). Full theorem provers
like Lean and Coq are too heavy for everyday apps, while untyped discipline
and castable brand types rot during refactors. Castle takes the middle ground:
validate data once where it enters, let the type remember what passed, make
allowed state transitions explicit and checked at compile time, and forbid
catch-all branches in `match` and error-handling (`try`) that swallow new
error or closed-variant cases.

### Open tables for everything in your code

Compilers already figure out the ground truth of a codebase — resolved calls,
errors, capabilities, and types — and then throw it away, leaving teams with
regex linters, separate analysis tools, and prose migration guides. Castle
keeps those facts in open, queryable tables so teams can inspect behavior
diffs, enforce architecture rules, and write reviewable codebase rewrites in
Castle itself.

### Named, explicit logic

Anonymous lambdas and stored closures feel handy until static analyzers, query
optimizers, and human reviewers hit a black box. Castle keeps logic named and
inspectable (no anonymous lambdas, and no returning or storing functions) so
tools and reviewers can trace call targets, push supported queries down to
databases, and let hosts scope structured queries to granted targets.

### Every boundary is testable by simulation

The worst application bugs live in network flakes, retries, timeouts, and
unlucky timing. External capability boundaries backed by simulation fakes can
be simulated deterministically, so network flakes, timeouts, and timing bugs
replay reliably without live infrastructure.

## Why Make All Five Bets At Once

Each bet pulls its weight alone, and combining them makes behavior auditable,
scoped, and testable:

- **Review behavior first** *(Capabilities + Open Tables)* — when builds are
  comparable, capability and error diffs lead the PR, and new reach from any
  Castle module shows up in the behavior diff.
- **First-party simulation testing** *(Capabilities + Simulation)* — swap real
  capabilities for deterministic fakes to exercise faults and timing without
  live infrastructure.
- **Precisely scoped capabilities** *(Capabilities + Named Logic)* — design
  host capabilities so grants narrow down to specific folders, network
  destinations, and query targets rather than whole-process access.
- **Lightweight verification that scales** *(Types + Simulation)* —
  lightweight types check invariants and allowed transitions at compile time;
  simulation hunts the I/O, timing, and state bugs types do not check.
- **Privacy rules teams can write** *(Types + Open Tables)* — teams can fail a
  build when a field marked sensitive is passed directly to a log or other
  named sink.
- **Automated codebase rewrites** *(Named Logic + Open Tables)* — inspectable
  call sites plus semantic rules support reviewable refactors and migrations
  expressed directly in Castle.

## What Castle Is Not

- **Not a proof assistant.** No dependent types or proof tactics — writing and
  reviewing proofs is too expensive for everyday application code.
- **No systems escape hatches in guest code.** No raw pointers, `unsafe`
  blocks, or direct OS syscalls. Systems work stays in the host behind a typed
  WIT interface.
- **No ambient authority.** Code never reaches the OS, network, or clock
  behind the host's back, and Castle does not build unsandboxed native
  binaries.
- **No hidden cross-invocation guest state or resident scripting heaps.** Not
  built for 60 FPS resident game-mod heaps, persistent in-guest caches, or
  mutable module globals surviving across calls.
- **No implicit rollback, retry, or transparent replay.** Invocation
  termination never rewinds external effects; retries, transactions, and
  persistence are explicit.
- **No `null` and no catch-all error swallowing.** Missing values are
  explicit, and catch-all branches in `match` and error-handling (`try`)
  cannot silently hide newly added error or closed-variant cases.

## How We Decide (Doctrine)

When two designs compete, these six tiebreakers decide in order:

1. **Simplicity wins — explicit beats clever machinery.** Solve edge cases with
   fewer mechanisms and explicit code rather than clever semantic inference,
   solvers, flags, or hidden state. AI makes explicit code cheap to write and update;
   clever machinery costs spec budget, predictability, and cold readability
   forever. If ordinary functions and variants already solve a problem, don't
   add a language feature.
2. **Readable by machines, still readable cold by humans.** When shorter
   syntax clashes with making code explicit and queryable, explicit wins, as
   long as a human who did not write the file can still read it cold without a
   decoder ring.
3. **Every extra word must buy a real fact.** Naming functions, checks,
   capabilities, and states pays rent because each gives the compiler, tables,
   and rules something concrete to check. If a piece of syntax yields no
   useful fact, cut it.
4. **The spec fits in one context window.** Agents often learn Castle straight
   from the spec with little training data, so we enforce a hard size budget
   in CI. Duplicate spellings, macros, and convenience sugar that add no new
   facts get cut.
5. **Errors and diffs are first-class features.** Structured errors that name
   the missing fact and the fix, plus behavior diffs, are designed alongside
   every language rule and never bolted on later.
6. **Put guardrails in the language, not a style guide.** Whenever we can
   enforce a rule through syntax, sealing, or the host boundary, we do,
   instead of hoping humans and agents remember a note in docs or PR comments.

See [THREAT_MODEL.md](THREAT_MODEL.md) for trust boundaries and honest limits,
[adrs/README.md](adrs/README.md) for foundational decision rationale, and
[../README.md](../README.md) for concrete code examples.
