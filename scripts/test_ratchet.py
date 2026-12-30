"""Unit tests for scripts/ratchet.py."""

from __future__ import annotations

import unittest

from scripts import ratchet


BASE_CONFIG = {
    "file_limits": {"AGENTS.md": 4096},
    "prefix_limits": [{"prefix": "spec/", "suffix": ".md", "max_bytes": 20000}],
    "budget_caps": {"spec_total_bytes": 50000, "skills_castle_total_bytes": 10000},
    "oversized_files": {},
}


class RatchetTests(unittest.TestCase):
    def test_file_and_prefix_limits(self) -> None:
        files = {"AGENTS.md": 5000, "spec/a.md": 25000}
        issues, _ = ratchet.check_sizes(files, BASE_CONFIG)
        self.assertEqual(len(issues), 2)
        self.assertTrue(any("AGENTS.md" in i for i in issues))
        self.assertTrue(any("spec/a.md" in i for i in issues))

    def test_budget_caps(self) -> None:
        files = {
            "spec/a.md": 18000,
            "spec/b.md": 18000,
            "spec/c.md": 18000,
            "spec/adrs/0001.md": 19000,
        }
        issues, usage = ratchet.check_sizes(files, BASE_CONFIG)
        self.assertEqual(usage["spec_total_bytes"], 54000)
        self.assertEqual(len(issues), 1)
        self.assertIn("spec_total_bytes", issues[0])

    def test_spec_adrs_respect_per_file_cap_not_budget(self) -> None:
        files = {"spec/adrs/0001.md": 25000}
        issues, usage = ratchet.check_sizes(files, BASE_CONFIG)
        self.assertEqual(usage["spec_total_bytes"], 0)
        self.assertEqual(len(issues), 1)
        self.assertIn("spec/adrs/0001.md", issues[0])

    def test_oversized_ratchet_blocks_growth_and_nudges_lower(self) -> None:
        cfg = dict(BASE_CONFIG)
        cfg["oversized_files"] = {"spec/big.md": 40000}
        # Growth over ceiling fails.
        issues_grow, _ = ratchet.check_sizes({"spec/big.md": 40001}, cfg)
        self.assertEqual(len(issues_grow), 1)
        self.assertIn("exceeds ratchet ceiling", issues_grow[0])
        # Shrinking past a step nudges `lower`.
        issues_shrink, _ = ratchet.check_sizes({"spec/big.md": 29000}, cfg)
        self.assertEqual(len(issues_shrink), 1)
        self.assertIn("lower", issues_shrink[0])

    def test_lower_never_raises_or_adds(self) -> None:
        cfg = dict(BASE_CONFIG)
        cfg["oversized_files"] = {
            "spec/big.md": 40000,
            "spec/fixed.md": 30000,
            "spec/gone.md": 30000,
        }
        files = {
            "spec/big.md": 28500,
            "spec/fixed.md": 15000,
            "spec/new_big.md": 50000,
        }
        result = ratchet.lowered_oversized(files, cfg)
        self.assertEqual(result, {"spec/big.md": 30000})


if __name__ == "__main__":
    unittest.main()
