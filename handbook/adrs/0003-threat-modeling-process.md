# 0003 — Claim-First Threat-Modeling Process

- **Status:** `accepted-compacted`
- **Date:** 2026-12-28
- **Scope:** `handbook/`

## One Decision

Adopt a claim-first, four-step threat-modeling process in
[`../threat-modeling.md`](../threat-modeling.md) built on Shostack's Four
Questions, one shared core model with environment deltas, six language/runtime
failure classes, the 5-question **Don't Over-Promise** filter, and executable
falsifiers — explicitly rejecting STRIDE grids, numeric risk scores, fictional
personas, and separate per-environment models.

## Context & Motivation

Narrow CI-only threat checks (*"an agent optimizing for exit code `0`"*) miss
CLI, web, and embedded hosts and give contributors no repeatable way to model
new features. At the same time, copying enterprise web-app threat-modeling
templates buries a programming language repo in compliance grids that
contributors skip or let rot.

We surveyed six reference language and runtime threat models to see what
actually holds up in practice:

| Reference | Core Focus | Lesson Adopted |
|---|---|---|
| **Rattle** (`THREAT_MODEL.md`) | Verified systems language | Blunt Guarantees / TCB / Non-Goals split; vacuity caveat on stack overflow/OOM; stale cache warnings |
| **Wasmtime** (`SECURITY.md` + Component Model) | Actively malicious WASM guest | Host-enforced SFI/CFI containment floor, Spectre awareness, fuel/epoch DoS caps, resource handle ownership |
| **Luau** (`luau.org/sandbox`) | Untrusted scripts in a game engine | Host-binding cliff (sandbox collapses if host API is over-broad), interrupt hooks, artifact trust boundary |
| **Austral** | Compile-time linear capabilities | Supply-chain blast-radius containment without ambient dependency authority |
| **Deno** | Deny-by-default CLI/web permissions | Process-wide external flags leave dependencies unrestricted inside a grant; per-component and compiler-tracked reach closes that gap |
| **SES, Starlark & Cedar** | Multi-component plugins, deterministic scripts, decidable policy | No shared mutable globals (SES), determinism as a security/replay property (Starlark), analyzable policy distinct from core enforcement (Cedar) |

## Decision

Organize threat modeling around **12–15 concrete security claims** extracted
from `spec/00-charter.md`, each labeled by its real enforcer (`run-host`,
`build-host`, `compiler-checked`, `tested`, or `convention`) and tested
against *"If the compiler lied, would this still hold?"*

Filter every candidate defense through the 5-question **Don't Over-Promise**
check in [`../threat-modeling.md`](../threat-modeling.md) before it enters
`spec/` so theoretical attacks do not smuggle in unbuildable host machinery.

## Against (Why We Cut Common Patterns)

Several standard threat-modeling patterns look authoritative in textbooks but
fail in a language repository. We explicitly rejected them for the following
reasons:

- **Full STRIDE-per-element matrices:** Multiplying 6 STRIDE letters across
  every DFD box and arrow produces large, repetitive tables full of filler rows
  that hide the real language/compiler attacks (like build-time upgrade
  rewrites or diff-by-omission). *What we kept:* one lightweight STRIDE sweep
  per trust boundary recording **only** new findings missed by our six failure
  classes.
- **DREAD, CVSS, or numeric risk scores:** Assigning 1–10 scores during
  language design creates false precision and invites arguing over scores
  instead of boundaries. *What we kept:* four binary, honest dispositions
  (eliminate structurally, detect & surface, contract to the host with a test,
  or accept bluntly as a non-goal).
- **Fictional attacker personas ("Mallory", "nation-state APT"):** Personas
  blur the actual attack surface. *What we kept:* defining adversaries strictly
  by **what inputs or artifacts they control** (a PR, a dependency, a package
  rewrite/fake, request data, a guest component, or a neighboring tenant).
- **Four separate environment threat models (Build, CLI, Web, Embedded):**
  Running four full models duplicates 80% of the compiler and WASM core and
  drifts immediately. *What we kept:* one shared Build-to-Run model joined at
  the deployed `.wasm`, plus concise deltas per host environment.
- **Unchecked "Contract to the host" / "Out of scope" hand-waving:** Letting
  specs dump hard problems onto "the host" turns host contracts into a silent
  graveyard. *What we kept:* every host contract must name the exact obligation
  and a test for it — and for hosts Castle ships, Castle owns that test.
- **Lumping Resource Exhaustion with Vacuity:** Infinite loops and frame-budget
  starvation are availability/DoS failures; vacuity (passing a check only
  because nothing meaningful ran) is specification gaming. Splitting them keeps
  defenses clear.

## 6-Question Decision Gate

1. **One decision:** define Castle's repeatable claim-first threat-modeling
   process and retire ad-hoc/exit-0-only threat checks.
2. **Affected surfaces:** [`../threat-modeling.md`](../threat-modeling.md),
   [`../adr-template.md`](../adr-template.md), [`README.md`](README.md), and
   any subsequent `spec/THREAT_MODEL.md` work.
3. **Status & dependencies:** piloted and settled in
   [`../threat-modeling.md`](../threat-modeling.md).
4. **Failure modes:** process turns bureaucratic (mitigated by 12–15 claim cap,
   no STRIDE grids, 1-line ADR exit) or misses new attack classes (mitigated by
   escaped-bug-to-claim tracing and fresh-context red-teaming).
5. **Executable falsifier:** running the process end-to-end surfaces concrete
   claims, TCB boundaries, and testable attack probes without producing
   repetitive filler tables.
6. **Surface visibility:** each accepted claim maps to testable falsifiers in
   `conformance/` or `stories/adversarial/` and explicit TCB/limit entries in
   `spec/THREAT_MODEL.md`.

## Threat Check

No boundary impact, because this ADR governs documentation and design-review
process rather than compiler, ABI, or runtime behavior.

## Consequences & Deletions

- Retired the narrow *"optimizing for exit code `0`"* framing from ADR threat
  checks.
- Moved prior-art rationale here so
  [`../threat-modeling.md`](../threat-modeling.md) stays a tight field guide.
- Accepted cost: every authority-touching ADR must either state why it has no
  boundary impact or fill out the 6-line Claim-First Threat Check.

## Compaction Checklist

- [x] [`../threat-modeling.md`](../threat-modeling.md) written and settled (including the 5-question **Don't Over-Promise** filter)
- [x] [`../adr-template.md`](../adr-template.md) updated to use the Claim-First Threat Check
- [x] [`README.md`](README.md) indexed with `0003-threat-modeling-process.md`
- [x] `./scripts/check.sh full` passed
