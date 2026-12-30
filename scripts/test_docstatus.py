"""Unit tests for scripts/docstatus.py."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts import docstatus


class DocstatusTests(unittest.TestCase):
    def test_collect_filter_and_render(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "spec").mkdir()
            (root / "spec" / "a.md").write_text(
                "<!-- doc: kind=explanation craft=ai-draft certainty=settled -->\n# A\n",
                encoding="utf-8",
            )
            (root / "spec" / "b.md").write_text(
                "<!-- doc: kind=reference craft=co-focused certainty=exploring -->\n# B\n",
                encoding="utf-8",
            )
            (root / "notes.md").write_text("# Untracked\n", encoding="utf-8")

            rows = docstatus.collect_statuses(root)
            self.assertEqual(len(rows), 2)
            full = docstatus.render_report(rows)
            self.assertIn("spec/a.md", full)
            self.assertIn("spec/b.md", full)
            self.assertIn("ai-draft=1", full)
            self.assertIn("co-focused=1", full)

            filtered = docstatus.render_report(rows, ("craft", "ai-draft"))
            self.assertIn("spec/a.md", filtered)
            self.assertNotIn("spec/b.md", filtered)
            self.assertIn("Total tracked docs: 2 (shown: 1)", filtered)

    def test_parse_filter_validation(self) -> None:
        self.assertEqual(docstatus.parse_filter("craft=ai-draft"), ("craft", "ai-draft"))
        with self.assertRaises(ValueError):
            docstatus.parse_filter("bogus")
        with self.assertRaises(ValueError):
            docstatus.parse_filter("owner=alice")


if __name__ == "__main__":
    unittest.main()
