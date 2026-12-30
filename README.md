# Castle

Castle is a verification-first application language compiling to WebAssembly
components. Currently in active design.

## Repository Layout

This repository is being built up incrementally via reviewed pull requests:

| Directory | Purpose |
|---|---|
| `spec/` | Normative language specification, charter, threat model, and language ADRs *(arriving via PR)* |
| `design/` | Compiler and runtime architecture docs and systems ADRs *(arriving via PR)* |
| `handbook/` | Writing rubric ([`writing.md`](handbook/writing.md)), ADR template, threat-modeling process, and process ADRs ([`adrs/`](handbook/adrs/README.md)) |
| `conformance/` | Generated conformance matrix (`CONFORMANCE.md`) and scenario suites |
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
