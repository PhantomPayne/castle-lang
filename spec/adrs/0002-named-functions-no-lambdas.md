# 0002 — Named Functions Only (No Lambdas or Stored Functions)

- **Status:** `accepted-compacted`
- **Date:** 2026-12-30
- **Scope:** `spec/`

## One Decision

Castle allows only named functions passed strictly downward as call arguments;
anonymous lambdas, capturing closures, and storing or returning functions
(including inside records, variants, collections, or generic type arguments)
are forbidden.

## Context & Motivation

Anonymous lambdas and first-class stored closures obscure call graphs, create
hidden capability capture inside values, complicate readable query pushdown and
host-side structured-plan inspection, and defeat straightforward automated
rewrites.

Castle's core bets — static capability reach, open queryable tables, scoped
structured queries, and readable cold code review — favor simple, precise
static call targets mapped to human-readable symbols.

## Decision

1. **Named functions only:** All callable logic is declared as named
   functions. There is no anonymous lambda syntax and no capturing closure
   value.
2. **Downward-only function passing:** Higher-order helpers (such as `map` or
   `filter`) may accept named function parameters solely for direct invocation
   within that call; functions cannot be returned, stored in fields or
   collections, or used to instantiate a type parameter.
3. **Explicit data for dynamic dispatch:** Deferred or selectable behavior is
   modeled with closed `variant` values and exhaustive `match` branches.

## Against (Alternatives Considered)

- **Full first-class closures (JS/Python/Rust style):** a closed program can
  still enumerate finite creation sites, yet closures degrade call-graph
  precision, allow capability-carrying values to escape into data structures,
  add points-to and capture complexity to `castlec`, and make behavior diffs
  and automated rewrites harder for humans and agents to read cold.
- **Non-escaping downward-only closures:** avoids escaping values into records
  or collections, yet still requires lexical capture semantics (and hidden
  captured capabilities) inside higher-order calls, and leaves unnamed inline
  logic blocks out of named symbol tables.
- **Non-capturing anonymous lambdas:** avoids captured state (and compilers
  could synthesize names), yet encourages large anonymous inline blocks and
  invites constant debates over trivial capture. Requiring a real name gives
  tools, tables, and reviewers one concrete symbol.
- **String-dispatched callbacks:** shifts dispatch errors to runtime and turns
  call-graph analysis into string analysis, losing both precision and
  straightforward reach tracking.

## 6-Question Decision Gate

1. **One decision:** forbid anonymous lambdas, closures, and storing or
   returning functions; permit only downward-only named function passing.
2. **Affected surfaces:** `spec/00-charter.md`,
   `spec/threat-model/finite-call-targets.md`, and future `spec/core/`
   function, type, capability-reach, and query-plan chapters.
3. **Status & dependencies:** settled and compacted into `spec/00-charter.md`
   and `spec/threat-model/finite-call-targets.md`.
4. **Failure modes:** writing an anonymous lambda, storing a function in a
   record/variant/collection, returning a function, or instantiating a type
   parameter with a function type fails frontend checking with a specific
   diagnostic.
5. **Executable falsifier:** positive scenario passing a named function
   downward (`map(xs, named_fn)`) verifying the statically resolved target set
   matches the observed runtime calls, plus negative scenarios verifying
   specific diagnostics for each forbidden form.
6. **Surface visibility:** every call edge in compiler facts maps to a named
   function or declared import, with no opaque closure nodes.

## Threat Check

```text
Claims affected: finite-call-targets
New authority or data exposure: none (eliminates hidden closure capability capture and opaque dynamic dispatch)
Who could exploit it, and what they control: guest author or PR attempting to smuggle indirect calls or capability reach past static review
Change to trusted code (TCB): trusts castlec typechecker and call-graph builder (simplifies static call-graph analysis)
Disposition and owner: eliminate structurally in castlec typechecker and call-graph builder
Falsifier (Specified | Executable | Verified): Specified
```

## Consequences & Deletions

- No closure representation, closure-capture diagnostics, or higher-order
  points-to analysis in `castlec`.
- Future capability-reach and structured-query specs build directly on named,
  inspectable call targets.
- Accepted costs: small one-off predicates and transforms must be named;
  predicates cannot capture local values (such as filtering orders for *this*
  tenant) and must receive context explicitly; callback and strategy tables
  use explicit `variant` + `match` data.

## Compaction Checklist

- [x] `spec/00-charter.md` states the named, explicit logic bet and tradeoffs
- [x] `spec/threat-model/finite-call-targets.md` updated cleanly
- [x] Applicable existing companion surfaces updated (`spec/glossary.md`, `spec/diagnostics.md`, `spec/grammar/` — N/A, not yet created)
- [x] `uv run --no-sync python scripts/conformance_matrix.py write && ./scripts/check.sh` passed

## Implementation Follow-Ups

- [ ] `spec/core/` function and type chapters
- [ ] Positive (executing `map(xs, named_fn)`) and negative `conformance/` scenarios
