"""Unit tests for scripts/conformance_matrix.py."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts import conformance_matrix


def _seed_spec(root: Path, with_diagnostics: bool = True) -> None:
    (root / "spec").mkdir()
    (root / "conformance").mkdir()
    (root / "spec" / "a.md").write_text(
        "- **[core.one.1]** first.\n"
        "- **[core.one.2]** second.\n"
        "- **[core.one.3]** third.\n",
        encoding="utf-8",
    )
    if with_diagnostics:
        (root / "spec" / "diagnostics.md").write_text(
            "## Diagnostic Registry\n"
            "| ID | Layer | Summary | Spec Rule |\n"
            "|---|---|---|---|\n"
            "| `castle/swallowed-error` | check | swallows closed row | [core.one.2] |\n"
            "| `castle/method-syntax-unsupported` | parse | no methods | [core.one.1] |\n"
            "\n"
            "## Trap Registry\n"
            "| ID | Layer | Summary | Spec Rule |\n"
            "|---|---|---|---|\n"
            "| `castle/integer-overflow` | run | overflow | [core.one.3] |\n",
            encoding="utf-8",
        )


class ConformanceMatrixTests(unittest.TestCase):
    def test_valid_bdd_scenarios_stay_spec_only_until_executed(self) -> None:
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
            # Companion module file has no @-headers and must be ignored.
            (multi / "orders" / "mod.castle").write_text(
                "// Normal helper comment\n"
                "export record Order { id: Int }\n",
                encoding="utf-8",
            )
            (multi / "main.castle").write_text(
                "// @scenario Rejects swallowing a closed error row across modules\n"
                "// @rule [core.one.1]\n"
                "// @rule [core.one.2]\n"
                "// @stage check\n"
                "// @expect fail:castle/swallowed-error\n"
                "// @hint raise e\n"
                "// @why Swallowing hides newly added cases.\n\n"
                "drawbridge impl castle:test {}\n",
                encoding="utf-8",
            )
            (root / "conformance" / "trap.castle").write_text(
                "// @scenario Integer overflow traps at runtime\n"
                "// @rule [core.one.3]\n"
                "// @stage run\n"
                "// @expect trap:castle/integer-overflow\n"
                "// @why Silent wraparound hides bugs.\n\n"
                "fn scenario(): Bool { true }\n",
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

    def test_strict_bdd_header_validation_and_malformed_headers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _seed_spec(root)
            (root / "conformance" / "bad.castle").write_text(
                "// @rule [core.missing.9]\n"
                "// @rule [core.missing.9]\n"
                "// @stage check\n"
                "// @expect fail:castle/unknown\n\n"
                "drawbridge impl castle:test {}\n",
                encoding="utf-8",
            )
            (root / "conformance" / "legacy.castle").write_text(
                "// @scenario Rejects legacy diagnostic code\n"
                "// @rule [core.one.1]\n"
                "// @stage check\n"
                "// @expect fail:E0402\n"
                "// @hint use slug\n"
                "// @why Legacy numeric codes are banned.\n\n"
                "drawbridge impl castle:test {}\n",
                encoding="utf-8",
            )
            (root / "conformance" / "typo.castle").write_text(
                "// @Scenario Wrong case header\n"
                "// @rule core.one.1\n"
                "// @stage check\n"
                "// @expect pass\n"
                "// @why Malformed headers must fail loudly.\n\n"
                "drawbridge impl castle:test {}\n",
                encoding="utf-8",
            )
            (root / "conformance" / "bad_trap.castle").write_text(
                "// @scenario Trap wrongly staged at check\n"
                "// @rule [core.one.3]\n"
                "// @stage check\n"
                "// @expect trap:castle/unknown-trap\n"
                "// @why Traps happen at runtime.\n\n"
                "fn boom(): Int { 1 }\n",
                encoding="utf-8",
            )
            (root / "conformance" / "wrong_layer.castle").write_text(
                "// @scenario Parse diagnostic wrongly staged at check\n"
                "// @rule [core.one.1]\n"
                "// @stage check\n"
                "// @expect fail:castle/method-syntax-unsupported\n"
                "// @hint List.len(items)\n"
                "// @why Stage must match registry layer.\n\n"
                "fn x(): Void {}\n",
                encoding="utf-8",
            )
            (root / "conformance" / "indented_directive.castle").write_text(
                "  // @scenario Indented directive\n"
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
                "// @expect fail:castle/swallowed-error\n"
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
            rendered, issues = conformance_matrix.build_matrix(root)
            self.assertTrue(any("missing @scenario" in i for i in issues))
            self.assertTrue(any("duplicate @rule '[core.missing.9]'" in i for i in issues))
            self.assertTrue(any("core.missing.9" in i for i in issues))
            self.assertTrue(any("castle/unknown" in i for i in issues))
            self.assertTrue(any("requires @hint" in i for i in issues))
            self.assertTrue(any("missing @why" in i for i in issues))
            self.assertTrue(any("E0402" in i for i in issues))
            self.assertTrue(any("@Scenario Wrong case header" in i for i in issues))
            self.assertTrue(any("@rule core.one.1" in i for i in issues))
            self.assertTrue(any("castle/unknown-trap" in i for i in issues))
            self.assertTrue(any("requires @stage run" in i for i in issues))
            self.assertTrue(any("disagrees with diagnostic 'castle/method-syntax-unsupported' layer 'parse'" in i for i in issues))
            self.assertTrue(any("indented_directive.castle: directive line must not be indented" in i for i in issues))
            self.assertTrue(any("colon_directive.castle: unrecognized or malformed header" in i for i in issues))
            self.assertTrue(any("empty_values.castle: malformed or empty @scenario" in i for i in issues))
            self.assertTrue(any("empty_values.castle: malformed or empty @hint" in i for i in issues))
            self.assertTrue(any("empty_values.castle: malformed or empty @why" in i for i in issues))
            self.assertTrue(any("header_only.castle: scenario has no Castle code body" in i for i in issues))
            self.assertTrue(any("lost_headers.castle: missing @scenario" in i for i in issues))
            # Duplicate rule did not list the file twice.
            self.assertEqual(rendered.count("conformance/bad.castle"), 0)

    def test_duplicate_rule_does_not_duplicate_matrix_entry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _seed_spec(root)
            (root / "conformance" / "dup.castle").write_text(
                "// @scenario Duplicate rule header\n"
                "// @rule [core.one.1]\n"
                "// @rule [core.one.1]\n"
                "// @stage parse\n"
                "// @expect pass\n"
                "// @why Verify dedup.\n\n"
                "drawbridge impl castle:test {}\n",
                encoding="utf-8",
            )
            rendered, issues = conformance_matrix.build_matrix(root)
            self.assertTrue(any("duplicate @rule '[core.one.1]'" in i for i in issues))
            self.assertEqual(rendered.count("conformance/dup.castle"), 1)

    def test_missing_registry_fails_loudly_and_custom_namespace_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _seed_spec(root, with_diagnostics=False)
            (root / "conformance" / "builtin.castle").write_text(
                "// @scenario Requires spec/diagnostics.md for castle/*\n"
                "// @rule [core.one.2]\n"
                "// @stage check\n"
                "// @expect fail:castle/swallowed-error\n"
                "// @hint raise e\n"
                "// @why Built-in diagnostics must be registered.\n\n"
                "drawbridge impl castle:test {}\n",
                encoding="utf-8",
            )
            (root / "conformance" / "custom.castle").write_text(
                "// @scenario Allows custom namespace lint rule\n"
                "// @rule [core.one.3]\n"
                "// @stage check\n"
                "// @expect fail:acme/no-pii-in-logs\n"
                "// @hint redact email\n"
                "// @why Teams define custom rules in their own namespace.\n\n"
                "drawbridge impl castle:test {}\n",
                encoding="utf-8",
            )
            _, issues = conformance_matrix.build_matrix(root)
            self.assertEqual(len(issues), 1, issues)
            self.assertIn("missing diagnostic registry", issues[0])
            self.assertIn("builtin.castle", issues[0])

    def test_fenced_rule_ids_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "spec").mkdir()
            (root / "spec" / "a.md").write_text(
                "- **[real.rule.1]** real.\n"
                "```markdown\n"
                "- **[fake.bt.1]** fake.\n"
                "```\n"
                "~~~markdown\n"
                "- **[fake.tilde.1]** fake.\n"
                "~~~\n",
                encoding="utf-8",
            )
            (root / "spec" / "adrs").mkdir()
            (root / "spec" / "adrs" / "0001.md").write_text(
                "- **[adr.rule.1]** historical.\n",
                encoding="utf-8",
            )
            rules = conformance_matrix.discover_rules(root)
            self.assertEqual([r.rule_id for r in rules], ["real.rule.1"])

    def test_run_stage_requires_scenario_fn(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _seed_spec(root)
            (root / "conformance" / "missing_fn.castle").write_text(
                "// @scenario Run stage missing fn scenario(): Bool\n"
                "// @rule [core.one.3]\n"
                "// @stage run\n"
                "// @expect pass\n"
                "// @why Run scenarios need a standardized entrypoint.\n\n"
                "fn helper(): Bool { true }\n",
                encoding="utf-8",
            )
            _, issues = conformance_matrix.build_matrix(root)
            self.assertEqual(len(issues), 1, issues)
            self.assertIn("fn scenario(): Bool", issues[0])


if __name__ == "__main__":
    unittest.main()
