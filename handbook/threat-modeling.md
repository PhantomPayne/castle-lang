<!-- doc: kind=process craft=co-focused certainty=settled -->

# Threat-Modeling Process

Castle threat models start from **named security claims** pulled from
`spec/00-charter.md`, not from generic threat grids. A threat counts only when
it breaks a named claim, and every claim carries one compact record:

```text
C-XX  A component cannot open files outside its granted folders.
Enforced by:  run-host
Trusts:       WASM runtime, filesystem adapter
Broken by:    symlink swap between check and open
Disposition:  eliminate structurally (open relative to a directory handle)
Falsifier:    swap the symlink during open; expect a grant-denied error
Limit:        does not restrict what is done with data inside the folder
```

See [`adrs/0003-threat-modeling-process.md`](adrs/0003-threat-modeling-process.md)
for why we cut STRIDE grids, numeric risk scores, and fictional personas, and
what we borrowed from Rattle, Wasmtime, Luau, Austral, Deno, and SES.

## Four Rules

1. **Organize by claims, cap the list.** Keep the top-level model around 12–15
   claims; merge or replace before adding more.
2. **One core model plus environment deltas.** Model one shared build-and-run
   architecture joined at the deployed `.wasm`, then record only what differs
   for CLI/scripts, web services/workflows, and embedded hosts (game engines,
   plugins, agent tools).
3. **Separate three security properties.** Never conflate *possessing
   authority*, *exercising authority*, and *disclosing data*.
4. **Ask "If the compiler lied, would this still hold?"** Tag every claim as
   `run-host` (survives a subverted `castlec`), `build-host` (toolchain
   sandbox confining hostile packages, not a subverted `castlec`),
   `compiler-checked`, `tested`, or `convention`. Never word a claim more
   strongly than its enforcer supports.

## The Four-Step Process

### Step 1 — Map Claims and Boundaries (*What are we working on?*)

1. Extract candidate security claims from `spec/00-charter.md` and label who
   enforces each.
2. Name the protected assets (host OS/memory, host app state and CPU/frame
   budget, credentials, tenant data, dependency integrity, and verification
   artifacts/caches).
3. Draw one two-sided data-flow diagram — **Build side** (source, deps,
   compiler, facts, rules, caches) feeding the **Run side** (deployed `.wasm`,
   WASM runtime, host adapters, foreign components, external services) — and
   mark every trust boundary.
4. State trusted components (TCB) and explicit non-goals up front, with
   concrete consequences (for example: *"a malicious host can read and alter
   everything in the guest"*).

### Step 2 — Break Claims (*What can go wrong?*)

Define adversaries strictly by **what they control** — a PR, a dependency, a
package rewrite or fake, request data, a guest component, or a neighboring
tenant — never by fictional personas.

Walk one end-to-end attack story across authoring, review, build, deployment,
and runtime first (for example, a malicious dependency upgrade reaching a
multi-tenant web service), then layer on only the deltas for CLI and embedded
hosts. **Do not design fixes during Step 2**; park open design questions in an
ADR queue.

Record **Limit-passers** alongside broken claims — realistic attacks that
succeed without violating any claim — so their consequences stay visible.
*Exit check:* verify each **broken attack** violates its claim's wording and is
not excluded by a Non-Goal, and each **Limit-passer** violates no claim and
names its consequence.

Give each analysis tool one strict job:

| Tool | Job | What gets recorded |
|---|---|---|
| **Failure classes** | Primary lens to break claims | Short tag on the broken claim |
| **STRIDE** | One quick sweep per trust boundary for missed attacks | Only new findings missed above (never full grids or scores) |
| **Attack trees** | Multi-step chains for the 3–5 worst outcomes | Only the concrete paths that matter |

Check six language-and-runtime failure classes:

1. **Confused deputy & host leaks** — symlink escapes, SSRF, queries reaching
   ungranted tables, reused guest memory or unreset pooled connections, or
   overly broad embedded host APIs.
2. **Ambient authority & forgery** — hidden globals, shared WASI interfaces
   exposing extra powers, foreign components passing unchecked values across
   boundaries, stale checks, or replayed state handles.
3. **Build-time & supply-chain attacks** — third-party upgrade rewrites editing
   the repo with developer authority, library rules suppressing findings,
   prompt injection in package docs or diagnostics, and self-grading library
   simulation fakes.
4. **Artifact & boundary drift (TOCTOU)** — compiler facts diverging from
   deployed `.wasm`, stale build caches, diff-by-omission where compiler
   crashes or opaque foreign calls appear as *"no change"* instead of
   `unknown`, and simulation fakes differing from production hosts.
5. **Specification gaming & vacuity** — authors or agents technically passing
   checks, diffs, or tests while defeating intent (weakening predicates or
   config, deleting annotations, catch-all error hiding, vacuous safety when an
   OOM or stack overflow aborts before meaningful work runs).
6. **Resource exhaustion** — infinite loops, memory or stack exhaustion, and
   frame-budget starvation in embedded hosts.

### Step 3 — Choose Dispositions (*What are we going to do about it?*)

Accepting a limit is a normal outcome, not a failure. Before a claim or
defense enters `spec/`, answer all five **Don't Over-Promise** questions:

1. **Do we control the enforcer?** Name the exact API, hook, or check. If it
   belongs to an OS, database, CI service, or someone else's engine, promise
   only what our side does.
2. **Is this the app's job?** If the host must understand users, tenants, or
   business rules, make it an optional pattern, not a claim.
3. **Are we rebuilding another product?** If it needs a SQL proxy, taint
   engine, transaction system, or package manager, narrow the claim.
4. **What ordinary work does it break?** Test it against a corporate proxy,
   a piped binary, a compiler upgrade, and a renamed function.
5. **Can the falsifier pass on a real machine?** Name the mechanism that
   makes it pass. If none exists yet, mark the claim `planned`.

Assign every broken attack exactly one honest disposition and record any
change to the TCB (one claim may eliminate one attack structurally and accept
another as a limit):

- **Eliminate structurally** — non-suppressible compiler core or WASM/host
  runtime check.
- **Detect & surface** — behavior diff, independent artifact oracle (such as
  `wasmparser`), simulation test, or dynamic check.
- **Contract to the host** — must name a concrete obligation an embedder can
  meet without redesigning their engine *and* a test verifying it. For hosts
  Castle ships, Castle owns that obligation and test.
- **Accept / Non-Goal** — document bluntly under Honest Limits with the
  resulting consequence.

### Step 4 — Falsify and Keep Alive (*Did we do a good enough job?*)

1. **Attach an executable falsifier to every claim** — a negative BDD scenario
   in `conformance/` or an adversarial probe in `stories/adversarial/`. If you
   cannot write a falsifier, narrow the claim or record an accepted limit.
2. **Test the falsifier itself.** Disable the defense and verify the probe
   fails, and assert the specific denial (a "blocked" read might otherwise pass
   because the file was missing).

   Track each falsifier's evidence state independently of doc `craft` and
   `certainty`: **Specified** (concrete attack and expected observation
   written) → **Executable** (runnable probe checked in) → **Verified**
   (passes with the defense and fails when the defense is disabled).
3. **Red-team with fresh context.** Hand a fresh reviewer (or `local-panel`)
   the claim and artifact *without* the design rationale and ask them to break
   it.
4. **Trace every escaped bug to a claim.** If none fits, the model missed a
   claim or boundary.
5. **Loop back to the Charter.** Whenever threat modeling narrows a guarantee,
   update `spec/00-charter.md` so the wording never outruns enforcement.

## ADR Threat Check (Living Trigger)

Run a threat check in any ADR that adds or changes capabilities or grants,
host/WIT boundaries, ABI or binary formats, type/evidence/lifecycle soundness,
`with` overrides, lockfiles or behavior diffs, semantic rules/rewrites, or
compiler caches.

Trivial ADRs with no boundary impact may exit in one line:
`No boundary impact, because <reason>.` Otherwise include:

```text
Claims affected:
New authority or data exposure:
Who could exploit it, and what they control:
Change to trusted code (TCB):
Disposition and owner:
Falsifier:
```
