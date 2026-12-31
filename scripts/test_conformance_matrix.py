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
        "| Slug | Layer | Summary | Spec Rule |\n"
        "|---|---|---|---|\n"
        "| `closed-domain-else` | check | swallows closed row | [core.one.2] |\n"
        "| `method-syntax-unsupported` | parse | no methods | [core.one.1] |\n"
        "\n"
        "## Trap Registry\n"
        "| Slug | Layer | Summary | Spec Rule |\n"
        "|---|---|---|---|\n"
        "| `integer-overflow` | run | signed 64-bit overflow | [core.one.3] |\n",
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
                "// @stage check\n"
                "// @expect fail:closed-domain-else\n"
                "// @hint list every case\n"
                "// @why Swallowing hides newly added cases.\n\n"
                "drawbridge impl castle:test {}\n",
                encoding="utf-8",
            )
            (root / "conformance" / "trap.castle").write_text(
                "// @scenario Integer overflow traps at runtime\n"
                "// @rule [core.one.3]\n"
                "// @stage run\n"
                "// @expect trap:integer-overflow\n"
                "// @why Silent wraparound hides bugs.\n\n"
                "fn boom(): Int { 9223372036854775807 + 1 }\n",
                encoding="utf-8",
            )
            rendered, issues = conformance_matrix.build_matrix(root)
            self.assertEqual(issues, [])
            self.assertIn("| Total rules | 3 |", rendered)
            self.assertIn("| BDD scenarios | 3 |", rendered)
            self.assertIn("| `executed` | 0 |", rendered)
            self.assertIn("| `checked` | 0 |", rendered)
            self.assertIn("| `parsed` | 0 |", rendered)
            self.assertIn("| `authored` | 3 |", rendered)
            self.assertIn("| `spec-only` | 0 |", rendered)
            self.assertIn(
                "| `core.one.1` | `spec/a.md` | `authored` | `conformance/multi/main.castle` (`check`), `conformance/t1.castle` (`parse`) |",
                rendered,
            )
            self.assertIn(
                "| `core.one.2` | `spec/a.md` | `authored` | `conformance/multi/main.castle` (`check`) |",
                rendered,
            )
            self.assertIn(
                "| `core.one.3` | `spec/a.md` | `authored` | `conformance/trap.castle` (`run`) |",
                rendered,
            )

    def test_strict_bdd_header_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _seed_spec(root)
            (root / "conformance" / "bad.castle").write_text(
                "// @rule [core.missing.9]\n"
                "// @stage check\n"
                "// @expect fail:unknown-slug\n\n"
                "drawbridge impl castle:test {}\n",
                encoding="utf-8",
            )
            (root / "conformance" / "bad_trap.castle").write_text(
                "// @scenario Trap wrongly staged at check\n"
                "// @rule [core.one.3]\n"
                "// @stage check\n"
                "// @expect trap:unknown-trap\n"
                "// @why Traps only happen at run time.\n\n"
                "fn boom(): Int { 1 }\n",
                encoding="utf-8",
            )
            (root / "conformance" / "partial_header.castle").write_text(
                "// @stage check\n\n"
                "fn orphan(): Void {}\n",
                encoding="utf-8",
            )
            (root / "conformance" / "wrong_layer.castle").write_text(
                "// @scenario Parse diagnostic wrongly staged at check\n"
                "// @rule [core.one.1]\n"
                "// @stage check\n"
                "// @expect fail:method-syntax-unsupported\n"
                "// @hint List.len(items)\n"
                "// @why Stage must match registry layer.\n\n"
                "fn x(): Void {}\n",
                encoding="utf-8",
            )
            (root / "conformance" / "bad_directive.castle").write_text(
                "// @scenario Unknown and duplicate headers fail\n"
                "// @rule [core.one.1]\n"
                "// @rule [core.one.1]\n"
                "// @bogus value\n"
                "// @stage check\n"
                "// @expect pass\n"
                "// @why Directives must be valid and unique.\n\n"
                "fn y(): Void {}\n",
                encoding="utf-8",
            )
            (root / "conformance" / "indented_directive.castle").write_text(
                "  // @scenario Indented directive must not hide scenario\n"
                "// @rule [core.one.1]\n"
                "// @stage check\n"
                "// @expect pass\n"
                "// @why Indented headers must fail loudly.\n\n"
                "fn z(): Void {}\n",
                encoding="utf-8",
            )
            (root / "conformance" / "colon_directive.castle").write_text(
                "// @scenario: Malformed colon directive\n"
                "// @rule [core.one.1]\n"
                "// @stage check\n"
                "// @expect=pass\n"
                "// @why Punctuation typos must fail loudly.\n\n"
                "fn w(): Void {}\n",
                encoding="utf-8",
            )
            (root / "conformance" / "empty_values.castle").write_text(
                "// @scenario   \n"
                "// @rule [core.one.1]\n"
                "// @stage check\n"
                "// @expect fail:closed-domain-else\n"
                "// @hint   \n"
                "// @why   \n\n"
                "fn e(): Void {}\n",
                encoding="utf-8",
            )
            (root / "conformance" / "header_only.castle").write_text(
                "// @scenario Header only without code body\n"
                "// @rule [core.one.1]\n"
                "// @stage check\n"
                "// @expect pass\n"
                "// @why Scenarios must contain Castle code.\n",
                encoding="utf-8",
            )
            (root / "conformance" / "core").mkdir()
            (root / "conformance" / "core" / "valid_peer.castle").write_text(
                "// @scenario Valid peer scenario\n"
                "// @rule [core.one.1]\n"
                "// @stage check\n"
                "// @expect pass\n"
                "// @why Establishes core directory as having entrypoints.\n\n"
                "fn ok(): Void {}\n",
                encoding="utf-8",
            )
            (root / "conformance" / "core" / "lost_headers.castle").write_text(
                "fn dropped(): Void {}\n",
                encoding="utf-8",
            )
            (root / "conformance" / "standalone_no_headers.castle").write_text(
                "fn orphan(): Void {}\n",
                encoding="utf-8",
            )
            _, issues = conformance_matrix.build_matrix(root)
            self.assertTrue(any("missing @scenario" in i for i in issues))
            self.assertTrue(any("core.missing.9" in i for i in issues))
            self.assertTrue(any("unknown-slug" in i for i in issues))
            self.assertTrue(any("requires @hint" in i for i in issues))
            self.assertTrue(any("missing @why" in i for i in issues))
            self.assertTrue(any("unknown-trap" in i for i in issues))
            self.assertTrue(any("requires @stage run" in i for i in issues))
            self.assertTrue(any("partial_header.castle: missing @scenario" in i for i in issues))
            self.assertTrue(
                any("disagrees with diagnostic 'method-syntax-unsupported' layer 'parse'" in i for i in issues)
            )
            self.assertTrue(any("duplicate @rule '[core.one.1]'" in i for i in issues))
            self.assertTrue(any("unknown directive '@bogus'" in i for i in issues))
            self.assertTrue(any("indented_directive.castle: directive line must not be indented" in i for i in issues))
            self.assertTrue(any("colon_directive.castle: malformed directive" in i for i in issues))
            self.assertTrue(any("empty_values.castle: malformed or empty @scenario" in i for i in issues))
            self.assertTrue(any("empty_values.castle: malformed or empty @hint" in i for i in issues))
            self.assertTrue(any("empty_values.castle: malformed or empty @why" in i for i in issues))
            self.assertTrue(any("header_only.castle: scenario has no Castle code body" in i for i in issues))
            self.assertTrue(any("lost_headers.castle: missing @scenario" in i for i in issues))
            self.assertTrue(any("standalone_no_headers.castle: missing @scenario" in i for i in issues))

    def test_empty_or_missing_registry_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "spec").mkdir()
            (root / "conformance").mkdir()
            (root / "spec" / "a.md").write_text(
                "- **[core.one.1]** first.\n",
                encoding="utf-8",
            )
            (root / "conformance" / "t.castle").write_text(
                "// @scenario Missing registry must fail\n"
                "// @rule [core.one.1]\n"
                "// @stage check\n"
                "// @expect fail:some-error\n"
                "// @hint fix it\n"
                "// @why Empty registries must not pass silently.\n\n"
                "fn x(): Void {}\n",
                encoding="utf-8",
            )
            _, issues = conformance_matrix.build_matrix(root)
            self.assertTrue(any("some-error" in i for i in issues))

    def test_fenced_rule_ids_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "spec").mkdir()
            (root / "spec" / "a.md").write_text(
                "- **[real.rule.1]** real.\n"
                "```inline``` does not open a fence.\n"
                "- **[real.rule.2]** also real.\n"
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
            self.assertEqual([r.rule_id for r in rules], ["real.rule.1", "real.rule.2"])


if __name__ == "__main__":
    unittest.main()
