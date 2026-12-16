"""Mechanism checks for shared-risk protection versus link-disjoint MADM."""

from __future__ import annotations

import unittest

import numpy as np

from src.protect import evaluate_failure, install_routes, shared_beam_graph


class SrcapMechanismTest(unittest.TestCase):
    def setUp(self):
        self.g = shared_beam_graph()
        # Critical pad flow, then a best-effort flow that will take a free cheap slot.
        self.flows = [("R", "P3", True, True), ("R", "P3", False, True)]

    def _install(self, policy: str):
        routes, used = install_routes(
            self.g,
            self.flows,
            policy,
            np.random.default_rng(0),
        )
        return routes, used

    def test_srcap_backup_leaves_the_radio_group(self):
        routes, _used = self._install("srcap")
        critical = routes[0]
        self.assertTrue(critical.admitted)
        self.assertIn("ran-0", critical.primary_srgs)
        self.assertIsNotNone(critical.backup)
        self.assertNotIn("ran-0", critical.backup_srgs)
        self.assertTrue(critical.backup_reserved)
        self.assertEqual(critical.srg_overlap, 0)

    def test_link_disjoint_backup_can_share_the_radio_group(self):
        routes, _used = self._install("link_disjoint")
        critical = routes[0]
        self.assertIn("ran-0", critical.primary_srgs)
        self.assertIsNotNone(critical.backup)
        self.assertIn("ran-0", critical.backup_srgs)
        self.assertGreater(critical.srg_overlap, 0)

    def test_radio_failure_splits_the_three_rules(self):
        cache = {}
        outcomes = {}
        for policy in ("link_disjoint", "srcap", "srcap_no_reserve"):
            routes, used = install_routes(
                self.g,
                self.flows,
                policy,
                np.random.default_rng(0),
                cache=cache,
            )
            outcomes[policy] = evaluate_failure(
                self.g,
                routes,
                used,
                "ran-0",
                policy,
                np.random.default_rng(1),
                cache,
            )
        self.assertEqual(outcomes["srcap"]["hit_saved"], 1)
        self.assertEqual(outcomes["link_disjoint"]["hit_saved"], 0)
        self.assertEqual(outcomes["srcap_no_reserve"]["hit_saved"], 0)
        # Best-effort took the unprotected LEO slot when SR-CAP did not reserve it.
        self.assertEqual(outcomes["srcap"]["non_admission"], 1.0)
        self.assertLess(outcomes["link_disjoint"]["crit_survival"], outcomes["srcap"]["crit_survival"])


if __name__ == "__main__":
    unittest.main()
