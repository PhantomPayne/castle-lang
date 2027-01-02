<!-- doc: kind=process craft=co-focused certainty=settled -->

# Writing Guide & Doc Rubric

Good technical docs explain how Castle works with concrete code and honest
trade-offs. Cut warm-ups, slogans, and filler.

## 1. Diátaxis: One Job Per Page

Give every page a single reader mindset and cross-link to the other jobs instead
of writing "kitchen-sink" pages:

| `kind` | Reader Mindset | Castle Home | Rule |
|---|---|---|---|
| `pitch` | Deciding whether to care | `README.md`, `site/src/pages/index.astro` | Lead with the problem, real code, comparisons, and tradeoffs |
| `tutorial` | Learning by doing | `guide/tour.md`, `guide/tutorials/` | Linear, repeatable, zero dead ends |
| `how-to` | Solving one task | `guide/how-to/`, `skills/castle/SKILL.md` | Assume competence; jump straight to the steps |
| `reference` | Looking up an exact fact | `spec/core/`, `spec/diagnostics.md`, `spec/glossary.md`, `castle-card.md` | Dry, complete, consistent tables and rules |
| `explanation` | Understanding *why* and tradeoffs | `spec/00-charter.md`, `spec/THREAT_MODEL.md`, `design/*.md`, `spec/adrs/*.md`, `design/adrs/*.md`, `handbook/adrs/*.md` | Architecture, mental models, honest limits |
| `process` | Working on Castle itself | `handbook/` | Checklists, workflows, milestones, rubrics |

Do not pre-build empty folders for every quadrant. Add a folder only when a real
page goes in it. For languages, a short runnable Tour bridges the homepage to
the dry Reference.

## 2. Show, Don't Announce

Apply these rules whenever drafting or revising docs:

1. **Code and compiler output first.** Show a 10-line Castle snippet, an error
   message, or a `.facts.lock` diff before explaining the rule behind it. Skip
   `Hello, World!`; pick an example that shows what makes Castle different.
2. **Start on the subject.** Delete throat-clearing and meta-prose openers
   (`"This document defines..."`, `"This directory holds..."`, `"Before we dive
   in..."`, `"In this section..."`).
3. **Avoid AI syntactic tells.**
   - Drop binary reframes (`"It's not just X; it's Y"`). State what it does.
   - Drop dramatic three-word fragments (`"Fast. Safe. Clean."`).
   - Use commas or parentheses instead of stacking em-dashes.
   - Drop empty filler words: `leverage`, `utilize`, `delve`, `seamless`,
     `robust`, `comprehensive`, `crucial`, `fundamentally`.
4. **Name the real actor and enforcer.** Write *"the compiler checks the
   closure"*, not *"closure checking is ensured"*. Keep compiler, shipped host,
   custom host, toolchain, and optional policy distinct, and never claim a
   stronger outcome than that actor controls (for example, write *"gives the
   host controls"* rather than *"bounds every host"*, and *"checks passed"*
   rather than *"checks ran"*).
5. **Compare against tools readers already know.** When introducing an
   unfamiliar concept, anchor it in one or two sentences: Lean/Rattle for
   evidence, Koka/Blood/Deno for capabilities, Semgrep/CodeQL for rules,
   TigerBeetle for simulation.
6. **Skip committee legalese.** Plain, concrete English keeps full normative
   force with half the friction. Cut abstract filler nouns (*"trust
   projections"*, *"concrete instruments"*) even in `spec/`.
7. **Match detail to altitude — say less to fix over-claims.** Directional docs
   (`spec/00-charter.md`) state *what* and *why* in plain English (goals, bets,
   non-goals, and tiebreakers — never mechanisms); contracts belong in `spec/`;
   mechanisms belong in `design/` (compacted in place like `spec/` — no
   amendment files or `TBD`s). Traceability runs one way: every non-ADR,
   non-README `design/` doc links to the live `spec/` doc(s) it implements
   (with an optional link to `spec/adrs/` for rationale), every
   `accepted-compacted` `design/adrs/` doc links to the live `design/` doc it
   covers, and `spec/` (outside `spec/adrs/`) never links to `design/` (use
   inline backticks instead). Evaluation gates belong in `handbook/`. Keep `spec/` vendor- and
   runtime-neutral: specific host runtimes and deployment platforms (such as
   Wasmtime, Spin, wasmCloud, Rivet, or Cloudflare) belong strictly in
   `design/hosts/` and illustrative docs, never in normative `spec/` prose
   (checked via a maintained denylist in `scripts/doclint.py`). Lead headings
   with plain English (`What → Why → How`) before Castle-specific terms, and
   remove misplaced mechanisms instead of bolting on defensive footnotes.
8. **Make structure scannable, and split before hitting the 20 KB cap.**
   Promote dense multi-idea paragraphs into `###` subsections so the Table of
   Contents tells the story. Around 15–16 KB, split a growing doc into a
   scannable index plus focused sub-docs instead of compressing prose into
   shorthand (see
   [adrs/0001-compacted-spec-and-knowledge-altitudes.md](adrs/0001-compacted-spec-and-knowledge-altitudes.md)
   for why we use an overview index + linked sub-docs instead of raising caps or
   compressing prose).
9. **Write strictly for this repo's live state.** Name the language **Castle**
   — never working-directory or prototype codenames (`castle1`, `castle2`), PR
   numbers, or intra-PR revision history. Never narrate what was absent before
   a change, and never claim to delete things that did not exist on `main`. In
   compacted `spec/` and `design/` clauses, write timeless contracts instead
   of temporal filler (`"upcoming chapters"`, `"future WIT resources"`).
10. **Cut vacuous negatives; keep real boundaries.** Negative statements earn
    their place when they state a real language boundary a reader might
    otherwise assume (such as *"no implicit lift from `T` to `Option<T>`"*).
    Cut empty negatives that assert nothing (*"(none existed prior to this
    ADR)"*), and in ADRs keep rejected options in `## Against` rather than
    padding `## Consequences & Costs` with `"Avoids ..."` bullets.

## 3. Two-Axis Doc Tracking (`kind`, `craft`, `certainty`)

Every authored Markdown file under `spec/`, `design/`, `guide/`, `handbook/`,
and `skills/` (excluding `*/adrs/` files) begins with one HTML comment (placed
directly after closing `---` YAML frontmatter when a file has frontmatter, such
as `skills/castle/SKILL.md`):

```markdown
<!-- doc: kind=<kind> craft=<craft> certainty=<certainty> -->
```

| Axis | Values | Meaning |
|---|---|---|
| `kind` | `pitch`, `tutorial`, `how-to`, `reference`, `explanation`, `process` | Primary Diátaxis job of the page |
| `craft` | `ai-draft` | AI-generated scaffold with little or no human review; treat prose as placeholder |
| | `co-rough` | Quick pass together (direction checked, not line-edited) |
| | `co-focused` | Worked through closely together (examples, structure, wording reviewed) |
| | `hand-written` | Written or line-edited directly by the owner |
| `certainty` | `exploring` | Open idea; syntax or semantics may change substantially |
| | `likely` | Direction looks right, details still need probing or code |
| | `settled` | Ruled design; changes go through a decision record |
| | `implemented` | Built, executed, and passing conformance tests |

How tooling uses these tags:

- `uv run python scripts/docstatus.py` lists every tracked doc with
  counts per `craft` and `certainty` level (supports `--filter craft=ai-draft`).
- `scripts/doclint.py` validates header syntax on every authored doc and runs
  anti-slop checks on **all** authored docs (including `ai-draft` and ADRs);
  `craft` signals human-review depth to readers and Starlight banners.
- The Starlight site strips the comment and automatically displays a compact
  status notice on full-page embeds whose `craft` is `ai-draft` or whose
  `certainty` is `exploring`.
- **Intentional `co-rough` / `likely` is a feature.** Leave docs outside your
  deepest domain expertise (or awaiting implementation feedback) at `co-rough`
  / `likely` so `docstatus.py` keeps them visible for a dedicated pass.
- **Pilot new process docs before settling.** Start a new `handbook/` process
  guide at `certainty=likely` and bump it to `settled` only after it survives
  one real end-to-end run.
- **Keep verification evidence separate.** Execution evidence states (such as
  `Specified → Executable → Verified` falsifiers in
  [`threat-modeling.md`](threat-modeling.md)) stay independent of prose `craft`
  and `certainty`.

## 4. Laws in `spec/`, Corner Cases as BDD Scenarios

Keep `spec/core/*.md` short and principle-first: state each rule and *why* it
exists without sprawling "except when..." paragraphs. Put corner-case rulings
in `conformance/` as runnable `.castle` scenarios with `@scenario`, `@rule`,
`@stage`, `@expect`, `@hint`, and `@why` (`@stage run` scenarios define
`fn scenario(): Bool`), then surface them on the docs site with
`<Scenarios rule="section.topic.*" />`.

## 5. Spec Altitude & Promotion Checklist

### What Is a Spec (and What Isn't)

- **A spec IS:** observable external behavior, syntax/semantics, trust
  boundaries, and black-box tests that any conforming implementation must pass
  regardless of host language, runtime, or OS.
- **A spec IS NOT:** an implementation mechanism, runtime flag (GC, threads,
  Spectre), store or pooling strategy, file-loading tactic, cache/approval-store
  layout, or vendor choice. Those belong in `design/` and `design/hosts/`.
- **The two-host test:** if a rule breaks a valid JavaScript host or forces a
  Rust host into one specific store, pool, or artifact-loading mechanism, cut
  it from `spec/` and move it to `design/hosts/`.

### Spec & ADR Review Checklist

1. **Cut mechanisms, don't defend them.** Delete stores, pools, caches, runtime
   flags, and file-loading tactics from `spec/`; state only the observable
   property.
2. **Pass the two-host test.** Verify the contract holds across both Rust and
   JS/edge hosts without prescribing internals.
3. **No un-specced claims.** Cover only settled contracts; never invent
   adapters, formats, or verification kits to make a claim look concrete.
4. **No vacuous tests.** Assert the specific denial or outcome and pair with a
   positive control showing valid work succeeds.
5. **Say less to fix over-claims.** Narrow to the actual goal or cut the
   misplaced detail instead of bolting on disclaimers.
6. **No ghost history or codenames.** Flag `castle1`/`castle2`, PR numbers,
   intra-PR diff narration, or claims of deleting features absent from `main`.
7. **No vacuous negatives or padded consequences.** Flag empty negatives
   asserting nothing existed before, and verify ADR `Consequences & Costs`
   lists only real consequences, actual repo deletions, and accepted costs
   (rejected options belong in `Against`).
8. **No temporal filler in compacted specs.** Replace `"upcoming"` / `"future"`
   hedging in normative `spec/` clauses with timeless rules (roadmap items
   live outside compacted specs).
9. **Consistent diagnostic IDs and clean prose early.** Verify every
   diagnostic uses `<namespace>/<slug>` (`castle/<slug>`), and catch
   meta-openers, filler words, and em-dash stacking even on `co-rough` docs.
10. **Sweep enumerated lists across chapters.** When adding a block-headed
    form, pipe target, binding site, or diverging form, check every existing
    list across `spec/core/`, `spec/diagnostics.md`, and `spec/glossary.md` so
    new forms do not leave stale omissions.
11. **Hand-compile and mutate conformance scenarios.** Trace inferred error
    sets, expected-type flow, `Never` propagation, and `scenario()` return
    values; for runtime-observable constructs, confirm deleting the tested
    construct breaks the scenario (acceptance-only constructs need a paired
    negative scenario).
12. **Audit binding, `Never`, and handler `else` boundaries.** When touching
    bindings, blocks, or control flow, check legal same-block `let` rebinding,
    actual (synthesized) `Never` vs. annotated types on branches, lists, and
    `let` initializers, and interaction with `try` handler `else` blocks.

### Promotion: `ai-draft` → `co-rough`

A doc may move from `ai-draft` to `co-rough` after an interactive pass
together without extra ceremony once:

1. Direction, structure, and scope have been checked with the owner (not an
   untouched AI scaffold).
2. The page serves one Diátaxis `kind` and has no leftover placeholder stubs or
   un-specced mechanisms.
3. `certainty` stays honest (typically `exploring` or `likely` until closely
   reviewed).
4. `./scripts/check.sh` passes.

### Promotion: `co-rough` → `co-focused` / `hand-written`

Moving to `co-focused` or `hand-written` **requires explicit owner sign-off**
(agents never auto-promote a doc to either level). Prompt the owner to check
whether a doc is ready for `co-focused` when:

- You just completed a close pass together covering structure, tradeoffs, and
  wording.
- An unanchored fresh-context critique (`local-panel` or fresh subagent) ran
  and its findings were resolved with the owner.
- A doc is moving to `certainty=settled` as long-lived normative or process
  prose and already reads cleanly without anti-slop flags.

Before bumping:

1. Confirm the page serves exactly one Diátaxis `kind`.
2. Delete every throat-clearing or meta-prose opener.
3. Put real code, compiler output, or a concrete diff near the top (or link
   directly to it from directional docs).
4. For high-stakes docs, run an unanchored fresh-context critique
   (`local-panel` or fresh subagent without prior rationale), then filter every
   suggested addition against the **Don't Over-Promise** bar in
   [`threat-modeling.md`](threat-modeling.md) so theoretical attacks do not
   smuggle in unbuildable machinery.
5. Keep `certainty` honest: do not mark prose `settled` if the design is still
   moving, and do not mark anything `implemented` without passing tests.
6. Run `./scripts/check.sh` and confirm `doclint` passes with zero anti-slop
   flags.
