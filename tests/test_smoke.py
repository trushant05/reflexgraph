"""Smoke tests for ReflexGraph core and safety gates."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from reflexgraph.core import deploy_policy, execute_workflow, get_status, init_scene


class TestSmoke(unittest.TestCase):
    """Fast baseline smoke tests covering sim mode and hardware safety gates."""

    def test_sim_status_ok(self) -> None:
        res = get_status(mode="sim")
        self.assertEqual(res.status, "ok")
        self.assertEqual(res.mode, "sim")
        self.assertEqual(res.metrics["cloud_credits_used"], 0)
        self.assertGreaterEqual(res.metrics["vram_total_gb"], 1.0)

    def test_sim_run_ok(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            scene_res = init_scene(mode="sim", out_dir=tmp)
            self.assertEqual(scene_res.status, "ok")
            self.assertTrue((Path(tmp) / "graph_v0.json").exists())

    def test_hardware_requires_confirm(self) -> None:
        res = execute_workflow(mode="hardware", confirm=False)
        self.assertEqual(res.status, "blocked")
        self.assertEqual(res.metrics["safety_gate"], "active")

    def test_hardware_deploy_blocks_without_confirm(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            init_scene(mode="sim", out_dir=tmp)
            g0 = Path(tmp) / "graph_v0.json"
            blocked = deploy_policy(g0, bay_id="bay2_sfp", mode="hardware", confirm=False, out_dir=tmp)
            self.assertEqual(blocked.status, "blocked")
            self.assertEqual(blocked.metrics["safety_gate"], "active")


if __name__ == "__main__":
    unittest.main()
