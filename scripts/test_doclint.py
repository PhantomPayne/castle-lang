"""Unit tests for scripts/doclint.py."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts import doclint


class DoclintTests(unittest.TestCase):
    def test_no_amendment_filenames(self) -> None:
        paths = [
            "spec/00-charter.md",
            "spec/core/dispatch.md",
            "spec/core/01-syntax-amendment.md",
            "spec/draft-notes.md",
            "spec/patch-01.md",
            "spec/draft/types.md",
            "spec/amendments/x.md",
            "spec/drafts/x.md",
            "spec/patches/x.md",
            "design/draft-notes.md",
            "design/amendments/y.md",
            "spec/adrs/0001-draft-note.md",
            "design/adrs/0001-draft-note.md",
        ]
        issues = doclint.check_no_amendment_filenames(paths)
        self.assertEqual(len(issues), 9)
        self.assertTrue(any("01-syntax-amendment.md" in i for i in issues))
        self.assertTrue(any("spec/draft-notes.md" in i for i in issues))
        self.assertTrue(any("patch-01.md" in i for i in issues))
        self.assertTrue(any("draft/types.md" in i for i in issues))
        self.assertTrue(any("spec/amendments/x.md" in i for i in issues))
        self.assertTrue(any("drafts/x.md" in i for i in issues))
        self.assertTrue(any("patches/x.md" in i for i in issues))
        self.assertTrue(any("design/draft-notes.md" in i for i in issues))
        self.assertTrue(any("design/amendments/y.md" in i for i in issues))
        self.assertFalse(any("dispatch.md" in i for i in issues))

    def test_compacted_hygiene_and_html(self) -> None:
        text = (
            "Normal prose.\n"
            "This is TBD and has an open\nquestion.\n"
            "Also TBDs, TODOs, FIXMEs, and open questions.\n"
            "Inline `TODO` and `open question` and `` `TBD` `` are allowed.\n"
            "```castle:pseudo\n"
            "// FIXME inside fence is ignored\n"
            "```\n"
            "Later amended\nby someone, or superseded\nby another.\n"
            "<!-- TODO: clean up -->\n"
            "<details>FIXME inside html</details>\n"
        )
        issues_spec = doclint.check_compacted_hygiene("spec/core/01.md", text)
        self.assertEqual(len(issues_spec), 10, issues_spec)
        self.assertTrue(any("'open question'" in i for i in issues_spec))
        self.assertTrue(any("'TBDs'" in i for i in issues_spec))
        self.assertTrue(any("'TODOs'" in i for i in issues_spec))
        self.assertTrue(any("'FIXMEs'" in i for i in issues_spec))
        self.assertTrue(any("'amended by'" in i for i in issues_spec))
        self.assertTrue(any("'superseded by'" in i for i in issues_spec))
        self.assertTrue(any("'TODO'" in i for i in issues_spec))
        self.assertTrue(any("'FIXME'" in i for i in issues_spec))

        issues_design = doclint.check_compacted_hygiene(
            "design/hosts/cli.md", "TBD here.\n"
        )
        self.assertEqual(len(issues_design), 1)
        self.assertIn("design/", issues_design[0])

        self.assertEqual(
            doclint.check_compacted_hygiene("spec/adrs/0001.md", "TBD FIXME\n"), []
        )
        self.assertEqual(
            doclint.check_compacted_hygiene("design/adrs/0001.md", "TBD FIXME\n"), []
        )

    def test_unclosed_html_comments(self) -> None:
        self.assertEqual(
            doclint.check_unclosed_html_comments("spec/a.md", "<!-- ok -->\n"), []
        )
        issues_block = doclint.check_unclosed_html_comments(
            "spec/a.md", "<!-- unclosed\nprose hidden\n"
        )
        self.assertEqual(len(issues_block), 1, issues_block)
        self.assertIn("[html]", issues_block[0])
        issues_inline = doclint.check_unclosed_html_comments(
            "spec/a.md", "prefix <!-- unclosed\n"
        )
        self.assertEqual(len(issues_inline), 1, issues_inline)
        self.assertIn("[html]", issues_inline[0])

    def test_glossary_synonyms_and_malformed_table(self) -> None:
        glossary = (
            "## Banned Synonyms\n"
            "| Banned Term | Use Instead |\n"
            "|---|---|\n"
            "| struct | `record` |\n"
            "| enum | `variant` |\n"
            "| ambient authority | `requested capability` |\n"
        )
        banned = doclint.parse_banned_synonyms(glossary)
        self.assertEqual(
            banned,
            [
                ("struct", "`record`"),
                ("enum", "`variant`"),
                ("ambient authority", "`requested capability`"),
            ],
        )
        text = (
            "Avoid struct here, use `struct` only in code, never Enum.\n"
            "No ambient\nauthority either.\n"
        )
        issues = doclint.check_glossary_synonyms("spec/core/types.md", text, banned)
        self.assertEqual(len(issues), 3)
        self.assertEqual(
            doclint.check_glossary_synonyms("spec/glossary.md", text, banned), []
        )

        malformed = {
            "spec/glossary.md": (
                "## Banned Synonyms\n"
                "| Banned Term | Use Instead |\n"
                "|---|\n"
                "| struct | `record` |\n"
            )
        }
        malformed_banned = doclint.parse_banned_synonyms(malformed["spec/glossary.md"])
        self.assertEqual(malformed_banned, [])
        table_issues = doclint.check_glossary_table(malformed, malformed_banned)
        self.assertEqual(len(table_issues), 1)
        self.assertIn("zero rows", table_issues[0])

    def test_rule_ids_including_linked_refs(self) -> None:
        files = {
            "spec/a.md": (
                "- **[alpha.one.1]** rule one.\n"
                "- **[alpha.one.1]** dup.\n"
                "**See [alpha.bold.2] now.**\n"
                "```markdown\n- **[fence.bt.1]** ignored.\n```\n"
                "~~~markdown\n- **[fence.tilde.1]** ignored.\n~~~\n"
            ),
            "guide/g.md": (
                "See [alpha.one.1], [alpha.one.1](../spec/a.md), "
                "[alpha.two.9], and [alpha.typo.9](../spec/a.md).\n"
            ),
        }
        issues = doclint.check_rule_ids(files)
        self.assertEqual(len(issues), 4, issues)
        self.assertTrue(any("duplicate" in i and "alpha.one.1" in i for i in issues))
        self.assertTrue(any("alpha.bold.2" in i for i in issues))
        self.assertTrue(any("alpha.two.9" in i for i in issues))
        self.assertTrue(any("alpha.typo.9" in i for i in issues))

    def test_diagnostics_registry_malformed_and_linked(self) -> None:
        files = {
            "spec/diagnostics.md": (
                "## Diagnostic Registry\n"
                "| ID | Layer | Summary | Spec Rule |\n"
                "|---|---|---|---|\n"
                "| `castle/type-mismatch` | check | mismatch | [a.b.1] |\n"
                "\n"
                "## Trap Registry\n"
                "| ID | Layer | Summary | Spec Rule |\n"
                "|---|---|---|---|\n"
                "| `castle/integer-overflow` | run | overflow | [a.b.1] |\n"
            ),
            "guide/errors.md": (
                "Known error[castle/type-mismatch], custom warn[acme/no-pii-in-logs], trap[castle/integer-overflow].\n"
                "Bad `error[castle/unknown-slug]`, `trap[castle/unknown-trap]`, and legacy `E0201`.\n"
                "Malformed error[undeclared-capability], error[castle/a/b], error[], trap[], warning[castle/missing].\n"
                "Linked error[castle/linked-typo](../spec/diagnostics.md) and error[castle/type-mismatch](../spec/diagnostics.md).\n"
                "```text\nerror[castle/in-text-fence]\nE0999\n```\n"
                "```rust\n// E0123 inside code fence is ignored\n```\n"
            ),
        }
        issues = doclint.check_diagnostics(files)
        self.assertEqual(len(issues), 11, issues)
        self.assertTrue(any("castle/unknown-slug" in i for i in issues))
        self.assertTrue(any("castle/unknown-trap" in i for i in issues))
        self.assertTrue(any("E0201" in i for i in issues))
        self.assertTrue(any("invalid diagnostic ID 'undeclared-capability'" in i for i in issues))
        self.assertTrue(any("invalid diagnostic ID 'castle/a/b'" in i for i in issues))
        self.assertTrue(any("invalid diagnostic ID ''" in i for i in issues))
        self.assertTrue(any("castle/missing" in i for i in issues))
        self.assertTrue(any("castle/linked-typo" in i for i in issues))
        self.assertTrue(any("castle/in-text-fence" in i for i in issues))
        self.assertTrue(any("E0999" in i for i in issues))

        missing_registry = {
            "guide/errors.md": "See error[castle/undeclared-capability].\n"
        }
        missing_issues = doclint.check_diagnostics(missing_registry)
        self.assertEqual(len(missing_issues), 1)
        self.assertIn("missing diagnostic registry", missing_issues[0])

    def test_diagnostics_registry_validation(self) -> None:
        files = {
            "spec/diagnostics.md": (
                "## Error Registry\n"
                "| Slug | Layer | Summary | Spec Rule |\n"
                "|---|---|---|---|\n"
                "| `castle/method-syntax-unsupported` | check | dup1 | [a.b.1] |\n"
                "| `castle/method-syntax-unsupported` | parse | dup2 | [a.b.1] |\n"
                "| `bad` | check | missing namespace | [a.b.1] |\n"
                "| `castle/bad-layer` | `check` | backticked | [a.b.1] |\n"
                "| `castle/typo-layer` | chek | typo | [a.b.1] |\n"
                "| `castle/only-slug` |\n"
                "| castle/unquoted | check | unquoted | [a.b.1] |\n"
                "\n"
                "## Trap Registry\n"
                "| Slug | Layer | Summary | Spec Rule |\n"
                "|---|---|---|---|\n"
                "| `castle/bad-trap-layer` | check | wrong layer | [a.b.1] |\n"
            ),
        }
        issues = doclint.check_diagnostics_registry(files)
        self.assertTrue(any("duplicate diagnostic 'castle/method-syntax-unsupported'" in i for i in issues))
        self.assertTrue(any("malformed diagnostic ID '`bad`'" in i for i in issues))
        self.assertTrue(any("invalid layer '`check`' for 'castle/bad-layer'" in i for i in issues))
        self.assertTrue(any("invalid layer 'chek' for 'castle/typo-layer'" in i for i in issues))
        self.assertTrue(any("missing layer column" in i for i in issues))
        self.assertTrue(any("must be wrapped in backticks" in i and "castle/unquoted" in i for i in issues))
        self.assertTrue(any("invalid layer 'check' for 'castle/bad-trap-layer'" in i for i in issues))

    def test_castle_fences_case_insensitive_detection(self) -> None:
        text = (
            "```castle\nlet x = 1\n```\n"
            "```Castle\nlet u = 1\n```\n"
            "```castle:valid\nlet y = 2\n```\n"
            "```castle:error(E0201)\nlet a = 0\n```\n"
            "```castle:error(castle/type-mismatch)\nlet z = 3\n```\n"
            "```castle:error(castle/missing)\nlet w = 4\n```\n"
            "```castle:error(acme/no-pii-in-logs)\nlet c = 5\n```\n"
            "```castle:trap(castle/integer-overflow)\nlet t = 6\n```\n"
            "```castle:trap(castle/missing-trap)\nlet m = 7\n```\n"
        )
        issues = doclint.check_castle_fences(
            "spec/x.md",
            text,
            {"castle/type-mismatch"},
            registered_traps={"castle/integer-overflow"},
        )
        self.assertEqual(len(issues), 5, issues)
        self.assertTrue(any("untagged or invalid" in i and "'castle'" in i for i in issues))
        self.assertTrue(any("untagged or invalid" in i and "'Castle'" in i for i in issues))
        self.assertTrue(any("castle:error(E0201)" in i for i in issues))
        self.assertTrue(any("castle/missing" in i for i in issues))
        self.assertTrue(any("castle/missing-trap" in i for i in issues))

        no_reg_issues = doclint.check_castle_fences(
            "spec/x.md",
            "```castle:error(castle/type-mismatch)\nlet z = 3\n```\n",
            set(),
            has_diagnostics_file=False,
        )
        self.assertEqual(len(no_reg_issues), 1)
        self.assertIn("missing diagnostic registry", no_reg_issues[0])

    def test_markdown_links_images_anchors_case_and_boundaries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text("# Agents\n", encoding="utf-8")
            (root / "CLAUDE.md").symlink_to("AGENTS.md")
            (root / "exists.md").write_text(
                "# Top\n\n## My Heading\n\n## My Heading\n",
                encoding="utf-8",
            )
            (root / "code.py").write_text("print('hi')\n", encoding="utf-8")
            (root / "handbook").mkdir()
            (root / "handbook" / "b.md").write_text("# B\n", encoding="utf-8")
            (root / "spec").mkdir()
            (root / "spec" / "00-charter.md").write_text("# Charter\n", encoding="utf-8")
            (root / "design").mkdir()
            (root / "design" / "host.md").write_text("# Host\n", encoding="utf-8")

            text = (
                "# Local\n\n"
                "## Section One\n\n"
                "[good](exists.md#top) "
                "[root-abs](/spec/00-charter.md) "
                "[symlink](CLAUDE.md) "
                "[dup](exists.md#my-heading-1) "
                "[plain-line](exists.md?plain=1#L10) "
                "[bad-anchor](exists.md#nope) "
                "[bad-local](#missing) "
                "[good-local](#section-one) "
                "[code-line](code.py#L10) "
                "[ext](https://example.com) "
                "[ext-upper](HTTPS://example.com) "
                "[tel](tel:+15551234567) "
                "[empty](   ) "
                "[wrapped\ntext](exists.md#my-heading) "
                "[wrapped\nbroken](missing-wrap.md) "
                "[trailing-slash](exists.md/) "
                "[ref-ok][r1] "
                "[r2][] "
                "[ref-bad][r3] "
                "[wrong-case](EXISTS.md) "
                "[bad](missing.md) "
                "![missing-img](missing.png)\n"
                "`[ignored](nope.md)`\n\n"
                "[r1]: exists.md#top\n"
                "[r2]: exists.md\n"
                "[r3]: nope-ref.md\n"
            )
            issues = doclint.check_markdown_links("index.md", text, root)
            self.assertEqual(len(issues), 8, issues)
            self.assertTrue(any("#nope" in i for i in issues))
            self.assertTrue(any("#missing" in i for i in issues))
            self.assertTrue(any("missing-wrap.md" in i for i in issues))
            self.assertTrue(any("exists.md/" in i for i in issues))
            self.assertTrue(any("nope-ref.md" in i for i in issues))
            self.assertTrue(any("EXISTS.md" in i for i in issues))
            self.assertTrue(any("missing.md" in i for i in issues))
            self.assertTrue(any("missing.png" in i for i in issues))

            hb_text = (
                "[ok](b.md) [cross](../spec/00-charter.md) "
                "[bad-root](/adrs/README.md) ![img](../spec/x.png)\n"
            )
            hb_issues = doclint.check_markdown_links("handbook/a.md", hb_text, root)
            self.assertEqual(len(hb_issues), 3, hb_issues)
            self.assertTrue(all("[handbook-link]" in i for i in hb_issues))

            spec_text = "[no](../design/host.md) ![arch](../design/arch.svg)\n"
            spec_issues = doclint.check_markdown_links(
                "spec/00-charter.md", spec_text, root
            )
            self.assertEqual(len(spec_issues), 2, spec_issues)
            self.assertTrue(all("[spec-link]" in i for i in spec_issues))

    def test_traceability_nested_readme_and_adr_status(self) -> None:
        files = {
            "spec/00-charter.md": "# Charter\n",
            "spec/adrs/0001.md": "# ADR\n",
            "design/README.md": "# Design Index\n",
            "design/hosts/README.md": "# Hosts Index\n",
            "design/good.md": "Implements [charter](../spec/00-charter.md).\n",
            "design/missing.md": "No spec link here.\n",
            "design/only-adr.md": "Only [adr](../spec/adrs/0001.md).\n",
            "design/adrs/README.md": "# Design ADRs\n",
            "design/adrs/0001-ok.md": (
                "- **Status:** `accepted-compacted`\n"
                "Compacted into [good](../good.md).\n"
            ),
            "design/adrs/0002-bad.md": (
                "- **Status:** `accepted-compacted`\n"
                "Only [index](../README.md) and [hosts](../hosts/README.md).\n"
            ),
            "design/adrs/0003-draft.md": "- **Status:** `draft`\n",
            "design/adrs/0004-rejected.md": "* **Status:** `rejected`\n",
            "design/adrs/0005-superseded.md": "- **Status:** `superseded`\n",
            "design/adrs/0006-missing-status.md": "# No status line\n",
            "design/adrs/0007-bad-status.md": "- **Status:** `wobbly`\n",
        }
        exact_files = set(files.keys())
        issues = doclint.check_traceability(files, exact_files)
        self.assertEqual(len(issues), 3, issues)
        self.assertTrue(
            any("design/missing.md" in i and "[design-trace]" in i for i in issues)
        )
        self.assertTrue(
            any("design/only-adr.md" in i and "[design-trace]" in i for i in issues)
        )
        self.assertTrue(
            any("design/adrs/0002-bad.md" in i and "[design-adr-trace]" in i for i in issues)
        )
        self.assertFalse(any("design/hosts/README.md" in i for i in issues))

        status_issues = doclint.check_adr_statuses(files)
        self.assertEqual(len(status_issues), 3, status_issues)
        self.assertTrue(
            any("spec/adrs/0001.md" in i and "missing or malformed" in i for i in status_issues)
        )
        self.assertTrue(
            any("0006-missing-status.md" in i and "missing or malformed" in i for i in status_issues)
        )
        self.assertTrue(
            any("0007-bad-status.md" in i and "invalid ADR status" in i for i in status_issues)
        )

    def test_doc_meta_parsing_and_validation(self) -> None:
        self.assertEqual(len(doclint.check_doc_meta("spec/a.md", "# Title\n")), 1)
        self.assertEqual(len(doclint.check_doc_meta("design/a.md", "# Title\n")), 1)
        self.assertEqual(len(doclint.check_doc_meta("README.md", "# Castle\n")), 1)
        self.assertEqual(doclint.check_doc_meta("spec/adrs/0001.md", "# Title\n"), [])
        self.assertEqual(doclint.check_doc_meta("design/adrs/0001.md", "# Title\n"), [])
        self.assertEqual(doclint.check_doc_meta("handbook/adrs/0001.md", "# Title\n"), [])

        with_fm = (
            "---\nname: castle\ndescription: test\n---\n\n"
            "<!-- doc: kind=how-to craft=ai-draft certainty=likely -->\n\n# Title\n"
        )
        self.assertEqual(
            doclint.parse_doc_meta(with_fm),
            {"kind": "how-to", "craft": "ai-draft", "certainty": "likely"},
        )
        self.assertEqual(doclint.check_doc_meta("skills/castle/SKILL.md", with_fm), [])

        bad = "<!-- doc: kind=essay craft=polished certainty=maybe -->\n# Title\n"
        issues = doclint.check_doc_meta("spec/a.md", bad)
        self.assertEqual(len(issues), 3)

    def test_anti_slop_all_docs(self) -> None:
        sloppy = (
            "This document\ndefines Castle.\n\n"
            "We leverage robust, crucial, leveraged, seamless tooling. It's not\njust a compiler.\n"
        )
        ai_meta = {"kind": "explanation", "craft": "ai-draft", "certainty": "likely"}
        focused_meta = {
            "kind": "explanation",
            "craft": "co-focused",
            "certainty": "settled",
        }

        for label, path, meta in (
            ("ai-draft", "spec/a.md", ai_meta),
            ("co-focused", "spec/a.md", focused_meta),
            ("headerless-adr", "spec/adrs/0001.md", None),
        ):
            with self.subTest(label=label):
                issues = doclint.check_anti_slop(path, sloppy, meta)
                self.assertEqual(len(issues), 7, issues)
                self.assertTrue(any("meta-opener" in i for i in issues))
                self.assertTrue(any("'leverage'" in i for i in issues))
                self.assertTrue(any("'robust'" in i for i in issues))
                self.assertTrue(any("'crucial'" in i for i in issues))
                self.assertTrue(any("'leveraged'" in i for i in issues))
                self.assertTrue(any("'seamless'" in i for i in issues))
                self.assertTrue(any("binary-reframe" in i for i in issues))

        exempt = "Avoid `leverage` in prose.\n```text\nThis document defines X.\n```\n"
        self.assertEqual(doclint.check_anti_slop("spec/a.md", exempt, focused_meta), [])
        self.assertEqual(
            doclint.check_anti_slop("handbook/writing.md", sloppy, focused_meta), []
        )

    def test_spec_vendor_neutrality(self) -> None:
        flagged = [
            "Runs on wasmtime.",
            "Runs on `wasmtime`.",
            "Uses `wasmtime_config_t`.",
            "Runs on Wasmer.",
            "Runs on WasmEdge.",
            "Hosted by Fermyon.",
            "Deploy to Spin.",
            "Deploy to wasmCloud.",
            "Deploy to Rivet.",
            "Deploy to Cloudflare.",
            "Use wrangler.",
            "Deploy to Fastly.",
            "See [runtime docs](https://docs.wasmtime.dev).",
            "<https://docs.wasmtime.dev>",
            "![wasmtime logo](logo.png)",
            "![logo](wasmtime.png)",
            "<details>Runs on wasmtime</details>",
            "    wasmtime serve\n",
            "```text\n[wasmtime host]\n```\n",
            "```TEXT\n[wasmtime host]\n```\n",
            "```txt\n[wasmtime host]\n```\n",
            "```text title=wasmtime\n[host]\n```\n",
            "```wasmtime\n[host]\n```\n",
            "```mermaid\ngraph LR\n  A[wasmtime]\n```\n",
            "```Mermaid\ngraph LR\n  A[wasmtime]\n```\n",
            "```\n[wasmtime host]\n```\n",
            "```inline``` then wasmtime.\n",
        ]
        for sample in flagged:
            with self.subTest(flagged=sample):
                issues = doclint.check_spec_vendor_neutrality("spec/THREAT_MODEL.md", sample)
                self.assertEqual(len(issues), 1, issues)
                self.assertIn("[vendor-neutral]", issues[0])

        exempt = [
            "Avoid a tight spin loop.",
            "Spin up a fresh instance.",
            "Spin\nup a fresh instance.",
            "Spin-up latency is small.",
            "Spin-down cleanup runs.",
            "Spin-lock contention.",
            "Spin-loop overhead.",
            "## Spin locks",
            "Spin until ready.",
            "```rust\nwasmtime\n```\n",
            "~~~rust\nwasmtime\n~~~\n",
        ]
        for sample in exempt:
            with self.subTest(exempt=sample):
                self.assertEqual(
                    doclint.check_spec_vendor_neutrality("spec/THREAT_MODEL.md", sample),
                    [],
                )

        self.assertEqual(
            doclint.check_spec_vendor_neutrality("spec/adrs/0001.md", "wasmtime Spin\n"),
            [],
        )
        self.assertEqual(
            doclint.check_spec_vendor_neutrality("design/hosts/spin.md", "wasmtime Spin\n"),
            [],
        )
        self.assertEqual(
            doclint.check_spec_vendor_neutrality("README.md", "wasmtime Spin\n"),
            [],
        )

    def test_unclosed_fences(self) -> None:
        for ok in (
            "```text\nhi\n```\n",
            "```text\nhi\n```",
            "```text\n```\n",
            "> ```text\n> hi\n> ```\n",
            "- item\n\n  ```text\n  hi\n  ```\n",
        ):
            with self.subTest(ok=ok):
                self.assertEqual(doclint.check_unclosed_fences("spec/a.md", ok), [])

        for bad in (
            "line\n```text\nhi\n",
            "```text\nhi",
            "~~~rust\nfn main() {}\n",
            "```text\n",
            "````text\nhi\n```\n",
            "```text\nhi\n    ```\n",
            "```text\nhi\n> ```\n",
        ):
            with self.subTest(bad=bad):
                issues = doclint.check_unclosed_fences("spec/a.md", bad)
                self.assertEqual(len(issues), 1, issues)
                self.assertIn("unclosed fenced block", issues[0])

    def test_run_checks_clean_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "spec").mkdir()
            (root / "design" / "adrs").mkdir(parents=True)
            (root / "handbook").mkdir()
            (root / "AGENTS.md").write_text("# Agents\n", encoding="utf-8")
            (root / "CLAUDE.md").symlink_to("AGENTS.md")
            (root / "README.md").write_text(
                "<!-- doc: kind=pitch craft=co-focused certainty=settled -->\n"
                "# Castle\n\nSee [CLAUDE.md](CLAUDE.md) and [Charter](spec/00-charter.md).\n",
                encoding="utf-8",
            )
            (root / "spec" / "00-charter.md").write_text(
                "<!-- doc: kind=explanation craft=co-focused certainty=settled -->\n"
                "# Charter\n\n- **[core.one.1]** One rule (`error[castle/type-mismatch]`).\n",
                encoding="utf-8",
            )
            (root / "spec" / "glossary.md").write_text(
                "<!-- doc: kind=reference craft=co-focused certainty=settled -->\n"
                "## Banned Synonyms\n"
                "| Banned Term | Use Instead |\n"
                "|---|---|\n"
                "| struct | `record` |\n",
                encoding="utf-8",
            )
            (root / "spec" / "diagnostics.md").write_text(
                "<!-- doc: kind=reference craft=co-focused certainty=settled -->\n"
                "## Diagnostic Registry\n"
                "| ID | Layer | Summary | Spec Rule |\n"
                "|---|---|---|---|\n"
                "| `castle/type-mismatch` | check | mismatch | [core.one.1] |\n",
                encoding="utf-8",
            )
            (root / "design" / "hosts").mkdir()
            (root / "design" / "hosts" / "README.md").write_text(
                "<!-- doc: kind=explanation craft=co-rough certainty=likely -->\n# Hosts\n",
                encoding="utf-8",
            )
            (root / "design" / "hosts" / "cli.md").write_text(
                "<!-- doc: kind=explanation craft=co-rough certainty=likely -->\n"
                "# CLI Host\n\nImplements [Charter](../../spec/00-charter.md).\n",
                encoding="utf-8",
            )
            (root / "design" / "adrs" / "0001-cli.md").write_text(
                "- **Status:** `accepted-compacted`\n"
                "# CLI\n\nSee [CLI Host](../hosts/cli.md).\n",
                encoding="utf-8",
            )
            (root / "handbook" / "a.md").write_text(
                "<!-- doc: kind=process craft=co-focused certainty=settled -->\n"
                "# Process\n\nSee [core.one.1].\n",
                encoding="utf-8",
            )
            self.assertEqual(doclint.run_checks(root), [])

    def test_run_checks_integration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "spec" / "drafts").mkdir(parents=True)
            (root / "design" / "adrs").mkdir(parents=True)
            (root / "handbook").mkdir()
            (root / "README.md").write_text(
                "<!-- doc: kind=pitch craft=co-focused certainty=settled -->\n# Castle\n",
                encoding="utf-8",
            )
            (root / "spec" / "glossary.md").write_text(
                "<!-- doc: kind=reference craft=co-focused certainty=settled -->\n"
                "## Banned Synonyms\n"
                "| Banned Term | Use Instead |\n"
                "|---|---|\n"
                "| struct | `record` |\n",
                encoding="utf-8",
            )
            (root / "spec" / "diagnostics.md").write_text(
                "<!-- doc: kind=reference craft=co-focused certainty=settled -->\n"
                "## Diagnostic Registry\n"
                "| ID | Layer | Summary | Spec Rule |\n"
                "|---|---|---|---|\n"
                "| `castle/type-mismatch` | check | ok | [alpha.one.1] |\n",
                encoding="utf-8",
            )
            (root / "spec" / "drafts" / "bad.md").write_text(
                "This document defines a robust struct TBD on wasmtime.\n"
                "- **[alpha.one.1]** first.\n"
                "- **[alpha.one.1]** dup.\n"
                "See [alpha.missing.9], error[castle/unknown], [gone](nope.md), "
                "and [d](../../design/unlinked.md).\n"
                "<!-- unclosed comment\n",
                encoding="utf-8",
            )
            (root / "spec" / "drafts" / "fences.md").write_text(
                "```castle\nlet x = 1\n```\n"
                "```text\nunclosed\n",
                encoding="utf-8",
            )
            (root / "design" / "unlinked.md").write_text(
                "<!-- doc: kind=explanation craft=ai-draft certainty=likely -->\n"
                "# Unlinked\n",
                encoding="utf-8",
            )
            (root / "design" / "adrs" / "0001-bad.md").write_text(
                "- **Status:** `accepted-compacted`\n# Missing Link\n",
                encoding="utf-8",
            )
            (root / "handbook" / "a.md").write_text(
                "<!-- doc: kind=process craft=co-focused certainty=settled -->\n"
                "This document defines a robust rule.\n"
                "See [spec](../spec/glossary.md).\n",
                encoding="utf-8",
            )
            issues = doclint.run_checks(root)
            joined = "\n".join(issues)
            for tag in (
                "[filename]",
                "[doc-meta]",
                "[anti-slop]",
                "[hygiene]",
                "[vendor-neutral]",
                "[glossary]",
                "[rule-id]",
                "[error-code]",
                "[fence]",
                "[html]",
                "[link]",
                "[handbook-link]",
                "[spec-link]",
                "[design-trace]",
                "[design-adr-trace]",
            ):
                with self.subTest(tag=tag):
                    self.assertIn(tag, joined)
            self.assertIn("untagged or invalid", joined)
            self.assertIn("unclosed fenced block", joined)

    def test_ghost_history(self) -> None:
        bad_adr = (
            "Avoids `T?` in `castle2`.\n"
            "Also never mention castle1.\n"
        )
        issues = doclint.check_ghost_history("spec/adrs/0005.md", bad_adr)
        self.assertEqual(len(issues), 2, issues)
        self.assertTrue(all("[ghost-history]" in i for i in issues))
        self.assertTrue(any("castle2" in i for i in issues))
        self.assertTrue(any("castle1" in i for i in issues))

        spec_issues = doclint.check_ghost_history(
            "spec/core/01.md", "In castle2, values are immutable.\n"
        )
        self.assertEqual(len(spec_issues), 1, spec_issues)
        self.assertIn("castle2", spec_issues[0])

        self.assertEqual(
            doclint.check_ghost_history("handbook/writing.md", bad_adr), []
        )
        self.assertEqual(
            doclint.check_ghost_history(".greptile/rules.md", bad_adr), []
        )
        self.assertEqual(
            doclint.check_ghost_history(
                "spec/core/02.md", "There is no `T?` syntax.\n"
            ),
            [],
        )

    def test_python_uv_commands(self) -> None:
        md_bad = (
            "Run `python3 scripts/ratchet.py check`.\n"
            "```sh\npython scripts/doclint.py check\n```\n"
            "Good: `uv run python scripts/ratchet.py check`, "
            "`uv run --no-sync python scripts/doclint.py check`, and "
            "`uv run --locked python scripts/doclint.py check`.\n"
        )
        issues = doclint.check_python_uv_commands("handbook/a.md", md_bad)
        self.assertEqual(len(issues), 2, issues)
        self.assertTrue(all("[python-uv]" in i for i in issues))

        py_bad = "#!/usr/bin/env python3\n# Run: python3 scripts/foo.py\n"
        self.assertEqual(
            len(doclint.check_python_uv_commands("scripts/foo.py", py_bad)), 1
        )
        self.assertEqual(
            doclint.check_python_uv_commands("scripts/test_foo.py", py_bad), []
        )

    def test_diagnostic_rule_alignment(self) -> None:
        files = {
            "spec/core/a.md": (
                "**[core.a.1]** Emits `error[castle/bad-a]`.\n\n"
                "**[core.a.2]** Clean rule with no diagnostic.\n"
            ),
            "spec/diagnostics.md": (
                "## Error Registry\n"
                "| ID | Layer | Summary | Spec Rule |\n"
                "|---|---|---|---|\n"
                "| `castle/bad-a` | check | ok | [core.a.1] |\n"
                "| `castle/bad-b` | check | wrong rule | [core.a.2] |\n"
                "| `castle/bad-c` | check | missing rule | [core.a.9] |\n"
                "| `castle/bad-d` | check | missing column |\n"
                "\n"
                "## Trap Registry\n"
                "| ID | Layer | Summary | Spec Rule |\n"
                "|---|---|---|---|\n"
                "| `castle/trap-a` | run | missing trap mention | [core.a.1] |\n"
            ),
        }
        issues = doclint.check_diagnostic_rule_alignment(files)
        self.assertEqual(len(issues), 4, issues)
        self.assertTrue(any("error[castle/bad-b]" in i for i in issues))
        self.assertTrue(any("unknown rule '[core.a.9]'" in i for i in issues))
        self.assertTrue(any("row 'castle/bad-d' is missing a" in i for i in issues))
        self.assertTrue(any("trap[castle/trap-a]" in i for i in issues))

    def test_adr_statuses_and_rule_id_exemption(self) -> None:
        files = {
            "spec/core/a.md": "**[core.a.1]** Live rule.\n",
            "spec/adrs/README.md": "# ADRs\n",
            "spec/adrs/0001-ok.md": "- **Status:** `accepted-compacted`\nOld ref [core.old.9].\n",
            "spec/adrs/0002-bad.md": "# Missing status\n",
            "handbook/adrs/0001-invalid.md": "- **Status:** `wip`\n",
        }
        status_issues = doclint.check_adr_statuses(files)
        self.assertEqual(len(status_issues), 2, status_issues)
        self.assertTrue(any("spec/adrs/0002-bad.md" in i for i in status_issues))
        self.assertTrue(any("handbook/adrs/0001-invalid.md" in i for i in status_issues))
        self.assertEqual(doclint.check_rule_ids(files), [])


if __name__ == "__main__":
    unittest.main()
