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
            "spec/core/01-syntax-amendment.md",
            "spec/draft-notes.md",
            "spec/adrs/0001-draft-note.md",
            "design/adrs/0001-draft-note.md",
        ]
        issues = doclint.check_no_amendment_filenames(paths)
        self.assertEqual(len(issues), 2)
        self.assertIn("01-syntax-amendment.md", issues[0])
        self.assertIn("draft-notes.md", issues[1])

    def test_spec_hygiene(self) -> None:
        text = (
            "Normal prose.\n"
            "This is TBD and has an open question.\n"
            "Inline `TODO` and `open question` are allowed.\n"
            "```castle:pseudo\n"
            "// FIXME inside fence is ignored\n"
            "```\n"
            "Later amended by someone.\n"
        )
        issues = doclint.check_spec_hygiene("spec/core/01.md", text)
        self.assertEqual(len(issues), 3)
        self.assertTrue(any("TBD" in i for i in issues))
        self.assertTrue(any("open question" in i for i in issues))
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
            text = (
                "[good](exists.md#top) "
                "[ext](https://example.com) "
                "[anchor](#local) "
                "[bad](missing.md)\n"
                "`[ignored](nope.md)`\n"
            )
            issues = doclint.check_markdown_links("index.md", text, root)
            self.assertEqual(len(issues), 1)
            self.assertIn("missing.md", issues[0])

    def test_doc_meta_parsing_and_validation(self) -> None:
        self.assertEqual(len(doclint.check_doc_meta("spec/a.md", "# Title\n")), 1)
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
            "We leverage seamless tooling. It's not just a compiler.\n"
        )
        ai_meta = {"kind": "explanation", "craft": "ai-draft", "certainty": "likely"}
        focused_meta = {"kind": "explanation", "craft": "co-focused", "certainty": "settled"}

        self.assertEqual(doclint.check_anti_slop("spec/a.md", sloppy, ai_meta), [])
        issues = doclint.check_anti_slop("spec/a.md", sloppy, focused_meta)
        self.assertEqual(len(issues), 4)
        self.assertTrue(any("meta-opener" in i for i in issues))
        self.assertTrue(any("leverage" in i for i in issues))
        self.assertTrue(any("seamless" in i for i in issues))
        self.assertTrue(any("binary-reframe" in i for i in issues))

        # Inline backticks and fenced code are exempt.
        exempt = "Avoid `leverage` in prose.\n```text\nThis document defines X.\n```\n"
        self.assertEqual(doclint.check_anti_slop("spec/a.md", exempt, focused_meta), [])


if __name__ == "__main__":
    unittest.main()
