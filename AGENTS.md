# AGENTS.md — Castle

Contributor and agent router for working *on* Castle. `CLAUDE.md` is a symlink
to this file. Keep it strictly under **4,096 bytes**.

Castle is a verification-first application language compiling to WebAssembly
components.

## Knowledge Altitudes

| Path | Altitude | Authority |
|---|---|---|
| `spec/` | Normative language truth | Governs implementation; compacted in place |
| `design/` | Compiler & systems architecture | Governs internal implementation & tables; compacted in place |
| `handbook/` | Workflows, rubrics, milestones | Governs how we design, grade, and build |
| `*/adrs/` | Historical ADRs (`spec/`, `design/`, `handbook/`) | Rationale ("why"); never overrides `spec/` |
| `guide/` | Human learning docs | Illustrative; never overrides `spec/` |
| `skills/castle/` | Shippable user-agent skill | Illustrative; synced from `spec/` |

## Non-Negotiable Disciplines

1. **`spec/` and `design/` are compacted, never patched.** No amendment files,
   no `TBD`s, no live decision overrides. When a decision is accepted, rewrite
   the affected doc cleanly in place and delete superseded wording.
2. **Never silently contradict `spec/`.** If code and `spec/` disagree, stop,
   record an ADR in `spec/adrs/` (language) or `design/adrs/` (systems), and
   settle it before coding.
3. **One decision per session.** Cross as many layers as one settled decision
   forces; split into a second session when a second design choice appears.
4. **Never weaken a test, law, or assertion to hide a bug.** Tests change only
   when `spec/` changes explicitly.
5. **One definition per concept.** Share columnar facts and unified graphs
   (`OpGraph`, `TypeShape`, `PlanExpr`); never duplicate reachability, shape, or
   classification walks.
6. **Execution is the oracle.** Language behavior is done when emitted WASM
   executes and passes positive and negative conformance tests.
7. **No silent skips.** `./scripts/check.sh` fails on any unplanned skip inside
   the requested tier (`fast`, `full`, `deep`).
8. **Stay inside context-window budgets.** `scripts/ratchet.py` enforces file
   limits and aggregate `spec/` and `skills/castle/` budgets.

## Process Guides

- [`handbook/writing.md`](handbook/writing.md) — Diátaxis kinds, doc tags, anti-slop rules, and 15–16 KB split pattern
- [`handbook/adr-template.md`](handbook/adr-template.md) — ADR template and 6-question gate
- [`handbook/threat-modeling.md`](handbook/threat-modeling.md) — claim-first threat-modeling process and **Don't Over-Promise** check
- [`handbook/adrs/README.md`](handbook/adrs/README.md) — documentation and process ADRs

## Verification Gate

Run before ending any session (see [README.md](README.md) and
[scripts/check.sh](scripts/check.sh)):

```sh
./scripts/check.sh
```

Heavy tiers (`full`, `deep`, `site`, `mutate`, `eval`, `bench`) are explicit
opt-in modes; see `./scripts/check.sh help`.
