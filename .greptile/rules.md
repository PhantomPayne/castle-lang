# Castle Review Rules

- `spec/` and `design/` are compacted, never patched — flag amendment files, `TBD`/`TODO`/`FIXME`, or contradictory live overrides.
- Never weaken a test, law, or assertion to hide a bug; tests change only when `spec/` changes explicitly.
- Do not overpromise host-enforced business logic beyond settled threat-model limits.
- Keep `AGENTS.md` strictly under 4,096 bytes and respect `scripts/ratchet.py` budgets.
- Keep TypeScript files in `site/` compatible with Node native type-stripping (use `import type` for type-only imports; avoid TS enums and parameter properties).
- Never skip checks silently in `scripts/check.sh`.
- Flag ghost history, prototype/worktree codenames (`castle1`, `castle2`), PR numbers, vacuous negatives (such as "none existed prior to this ADR"), and ADR `Consequences & Costs` entries that repeat `Against` or claim to delete features absent from the base branch.
- When specs add block-headed forms, pipe targets, bindings, or diverging forms, check enumerated lists across `spec/core/`, `spec/diagnostics.md`, and `spec/glossary.md`, audit same-block `let` rebinding, synthesized `Never`, and `try` handler `else` interactions, and hand-trace `conformance/` scenarios (inferred error sets, labels, and for runtime-observable constructs, whether deleting the tested construct breaks the scenario; acceptance-only constructs need a paired negative scenario).
