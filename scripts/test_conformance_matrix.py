"""Unit tests for scripts/conformance_matrix.py."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts import conformance_matrix


def _seed_spec(root: Path) -> None:
    (root / "spec").mkdir()
    (root / "conformance").mkdir()
    (root / "spec" / "a.md").write_text(
        "- **[core.one.1]** first.\n"
        "- **[core.one.2]** second.\n"
        "- **[core.one.3]** third.\n",
        encoding="utf-8",
    )
    (root / "spec" / "diagnostics.md").write_text(
        "## Error Registry\n"
        "| Code | Layer | Summary | Spec Rule |\n"
        "|---|---|---|---|\n"
        "| `E0402` | errors | swallows closed row | [core.one.2] |\n",
        encoding="utf-8",
    )


class ConformanceMatrixTests(unittest.TestCase):
    def test_valid_bdd_scenarios_and_multi_module_companion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _seed_spec(root)
            (root / "conformance" / "t1.castle").write_text(
                "// @scenario Parsing a minimal test drawbridge succeeds\n"
                "// @rule [core.one.1]\n"
                "// @stage parse\n"
                "// @expect pass\n"
                "// @why Inline drawbridges avoid a separate test-file special case.\n\n"
                "drawbridge impl castle:test {}\n",
                encoding="utf-8",
            )
            multi = root / "conformance" / "multi"
            (multi / "orders").mkdir(parents=True)
            # Companion module file has no @scenario/@rule and must be ignored.
            (multi / "orders" / "mod.castle").write_text(
                "export record Order { id: Int }\n",
                encoding="utf-8",
            )
            (multi / "main.castle").write_text(
                "// @scenario Rejects swallowing a closed error row across modules\n"
                "// @rule [core.one.1]\n"
                "// @rule [core.one.2]\n"
                "// @stage run\n"
                "// @expect fail:E0402\n"
                "// @hint raise e\n"
                "// @why Swallowing hides newly added cases.\n\n"
                "drawbridge impl castle:test {}\n",
                encoding="utf-8",
            )
            rendered, issues = conformance_matrix.build_matrix(root)
            self.assertEqual(issues, [])
            self.assertIn("| Total rules | 3 |", rendered)
            self.assertIn("| BDD scenarios | 2 |", rendered)
            self.assertIn("| `core.one.1` | `spec/a.md` | `executed` |", rendered)
            self.assertIn("| `core.one.2` | `spec/a.md` | `executed` |", rendered)
            self.assertIn("| `core.one.3` | `spec/a.md` | `spec-only` |", rendered)

    def test_strict_bdd_header_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _seed_spec(root)
            (root / "conformance" / "bad.castle").write_text(
                "// @rule [core.missing.9]\n"
                "// @stage check\n"
                "// @expect fail:E0999\n\n"
                "drawbridge impl castle:test {}\n",
                encoding="utf-8",
            )
            _, issues = conformance_matrix.build_matrix(root)
            self.assertTrue(any("missing @scenario" in i for i in issues))
            self.assertTrue(any("core.missing.9" in i for i in issues))
            self.assertTrue(any("E0999" in i for i in issues))
            self.assertTrue(any("requires @hint" in i for i in issues))
            self.assertTrue(any("missing @why" in i for i in issues))

    def test_fenced_rule_ids_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "spec").mkdir()
            (root / "spec" / "a.md").write_text(
                "- **[real.rule.1]** real.\n"
                "```markdown\n"
                "- **[fake.rule.1]** fake.\n"
                "```\n",
                encoding="utf-8",
            )
            (root / "spec" / "adrs").mkdir()
            (root / "spec" / "adrs" / "0001.md").write_text(
                "- **[adr.rule.1]** historical.\n",
                encoding="utf-8",
            )
            rules = conformance_matrix.discover_rules(root)
            self.assertEqual([r.rule_id for r in rules], ["real.rule.1"])


if __name__ == "__main__":
    unittest.main()
