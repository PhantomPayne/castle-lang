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
            "spec/adrs/0001-draft-note.md",
            "design/adrs/0001-draft-note.md",
        ]
        issues = doclint.check_no_amendment_filenames(paths)
        self.assertEqual(len(issues), 7)
        self.assertTrue(any("01-syntax-amendment.md" in i for i in issues))
        self.assertTrue(any("draft-notes.md" in i for i in issues))
        self.assertTrue(any("patch-01.md" in i for i in issues))
        self.assertTrue(any("draft/types.md" in i for i in issues))
        self.assertTrue(any("amendments/x.md" in i for i in issues))
        self.assertTrue(any("drafts/x.md" in i for i in issues))
        self.assertTrue(any("patches/x.md" in i for i in issues))
        self.assertFalse(any("dispatch.md" in i for i in issues))

    def test_spec_hygiene(self) -> None:
        text = (
            "Normal prose.\n"
            "This is TBD and has an open question.\n"
            "Also TBDs, TODOs, FIXMEs, and open questions.\n"
            "Inline `TODO` and `open question` and `` `TBD` `` are allowed.\n"
            "```castle:pseudo\n"
            "// FIXME inside fence is ignored\n"
            "```\n"
            "Later amended by someone.\n"
        )
        issues = doclint.check_spec_hygiene("spec/core/01.md", text)
        self.assertEqual(len(issues), 7)
        self.assertTrue(any("TBDs" in i for i in issues))
        self.assertTrue(any("TODOs" in i for i in issues))
        self.assertTrue(any("FIXMEs" in i for i in issues))
        self.assertTrue(any("open questions" in i for i in issues))
        self.assertTrue(any("amended by" in i for i in issues))

    def test_glossary_synonyms(self) -> None:
        glossary = (
            "## Banned Synonyms\n"
            "| Banned Term | Use Instead |\n"
            "|---|---|\n"
            "| struct | `record` |\n"
            "| enum | `variant` |\n"
        )
        banned = doclint.parse_banned_synonyms(glossary)
        self.assertEqual(banned, [("struct", "`record`"), ("enum", "`variant`")])
        text = "Avoid struct here, use `struct` only in code, never Enum.\n"
        issues = doclint.check_glossary_synonyms("spec/core/types.md", text, banned)
        self.assertEqual(len(issues), 2)
        self.assertEqual(
            doclint.check_glossary_synonyms("spec/glossary.md", text, banned), []
        )

    def test_rule_ids(self) -> None:
        files = {
            "spec/a.md": "- **[alpha.one.1]** rule one.\n- **[alpha.one.1]** dup.\n",
            "guide/g.md": "See [alpha.one.1] and [alpha.two.9].\n",
        }
        issues = doclint.check_rule_ids(files)
        self.assertEqual(len(issues), 2)
        self.assertTrue(any("duplicate" in i for i in issues))
        self.assertTrue(any("alpha.two.9" in i for i in issues))

    def test_error_codes_and_ranges(self) -> None:
        files = {
            "spec/diagnostics.md": (
                "Ranges `E0001`–`E0099` are ok.\n"
                "## Error Registry\n"
                "| Code | Layer | Summary | Spec Rule |\n"
                "|---|---|---|---|\n"
                "| `E0201` | types | mismatch | [a.b.1] |\n"
            ),
            "guide/errors.md": "Known E0201 and unknown `E0999`.\n",
        }
        issues = doclint.check_error_codes(files)
        self.assertEqual(len(issues), 1)
        self.assertIn("E0999", issues[0])

    def test_castle_fences(self) -> None:
        text = (
            "```castle\nlet x = 1\n```\n"
            "```castle:valid\nlet y = 2\n```\n"
            "```castle:error(E0201)\nlet z = 3\n```\n"
            "```castle:error(E0999)\nlet w = 4\n```\n"
        )
        issues = doclint.check_castle_fences("spec/x.md", text, {"E0201"})
        self.assertEqual(len(issues), 2)
        self.assertTrue(any("untagged" in i for i in issues))
        self.assertTrue(any("E0999" in i for i in issues))

    def test_markdown_links(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "exists.md").write_text("ok\n", encoding="utf-8")
            (root / "handbook").mkdir()
            (root / "handbook" / "b.md").write_text("ok\n", encoding="utf-8")
            (root / "spec").mkdir()
            (root / "spec" / "00-charter.md").write_text("ok\n", encoding="utf-8")
            text = (
                "[good](exists.md#top) "
                "[ext](https://example.com) "
                "[anchor](#local) "
                "[empty](   ) "
                "[bad](missing.md)\n"
                "`[ignored](nope.md)`\n"
            )
            issues = doclint.check_markdown_links("index.md", text, root)
            self.assertEqual(len(issues), 1)
            self.assertIn("missing.md", issues[0])

            hb_text = "[ok](b.md) [cross](../spec/00-charter.md)\n"
            hb_issues = doclint.check_markdown_links("handbook/a.md", hb_text, root)
            self.assertEqual(len(hb_issues), 1)
            self.assertIn("[handbook-link]", hb_issues[0])

    def test_doc_meta_parsing_and_validation(self) -> None:
        self.assertEqual(len(doclint.check_doc_meta("spec/a.md", "# Title\n")), 1)
        self.assertEqual(len(doclint.check_doc_meta("README.md", "# Castle\n")), 1)
        self.assertEqual(doclint.check_doc_meta("spec/adrs/0001.md", "# Title\n"), [])
        self.assertEqual(doclint.check_doc_meta("design/adrs/0001.md", "# Title\n"), [])
        self.assertEqual(doclint.check_doc_meta("handbook/adrs/0001.md", "# Title\n"), [])
        self.assertEqual(doclint.check_spec_hygiene("spec/adrs/0001.md", "TBD FIXME\n"), [])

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

    def test_anti_slop_progressive_enforcement(self) -> None:
        sloppy = (
            "This document defines Castle.\n"
            "We leverage robust, crucial, leveraged, seamless tooling. It's not just a compiler.\n"
        )
        ai_meta = {"kind": "explanation", "craft": "ai-draft", "certainty": "likely"}
        focused_meta = {"kind": "explanation", "craft": "co-focused", "certainty": "settled"}

        self.assertEqual(doclint.check_anti_slop("spec/a.md", sloppy, ai_meta), [])
        issues = doclint.check_anti_slop("spec/a.md", sloppy, focused_meta)
        self.assertEqual(len(issues), 7)
        self.assertTrue(any("meta-opener" in i for i in issues))
        self.assertTrue(any("leverage" in i for i in issues))
        self.assertTrue(any("robust" in i for i in issues))
        self.assertTrue(any("crucial" in i for i in issues))
        self.assertTrue(any("leveraged" in i for i in issues))
        self.assertTrue(any("seamless" in i for i in issues))
        self.assertTrue(any("binary-reframe" in i for i in issues))

        # Inline backticks and fenced code are exempt.
        exempt = "Avoid `leverage` in prose.\n```text\nThis document defines X.\n```\n"
        self.assertEqual(doclint.check_anti_slop("spec/a.md", exempt, focused_meta), [])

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
            "```text\n[wasmtime host]\n```\n",
            "```text title=diagram\n[wasmtime host]\n```\n",
            "```mermaid\ngraph LR\n  A[wasmtime]\n```\n",
            "```mermaid title=arch\ngraph LR\n  A[wasmtime]\n```\n",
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
            "## Spin locks",
            "Spin until ready.",
            "```rust\nwasmtime\n```\n",
            "~~~rust\nwasmtime\n~~~\n",
            "See [host guide](design/hosts/wasmtime.md).",
        ]
        for sample in exempt:
            with self.subTest(exempt=sample):
                self.assertEqual(
                    doclint.check_spec_vendor_neutrality("spec/THREAT_MODEL.md", sample),
                    [],
                )

        # ADRs, design/hosts/, and README.md are exempt from normative spec rules.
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
        self.assertEqual(
            doclint.check_unclosed_fences("spec/a.md", "```text\nhi\n```\n"),
            [],
        )
        issues_bt = doclint.check_unclosed_fences("spec/a.md", "line\n```text\nhi\n")
        self.assertEqual(len(issues_bt), 1)
        self.assertIn("unclosed fenced block", issues_bt[0])
        issues_tilde = doclint.check_unclosed_fences("spec/a.md", "~~~rust\nfn main() {}\n")
        self.assertEqual(len(issues_tilde), 1)
        self.assertIn("unclosed fenced block", issues_tilde[0])

    def test_run_checks_integration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "spec" / "drafts").mkdir(parents=True)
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
                "## Error Registry\n"
                "| Code | Layer | Summary | Spec Rule |\n"
                "|---|---|---|---|\n"
                "| `E0201` | types | ok | [alpha.one.1] |\n",
                encoding="utf-8",
            )
            (root / "spec" / "drafts" / "bad.md").write_text(
                "This document defines a robust struct TBD on wasmtime.\n"
                "- **[alpha.one.1]** first.\n"
                "- **[alpha.one.1]** dup.\n"
                "See [alpha.missing.9], `E0999`, and [gone](nope.md).\n"
                "```castle\nlet x = 1\n```\n"
                "```text\nunclosed\n",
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
                "[link]",
                "[handbook-link]",
            ):
                with self.subTest(tag=tag):
                    self.assertIn(tag, joined)


if __name__ == "__main__":
    unittest.main()
