import json
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

from workbench.tasks import build_tasks


class ExpandedGamesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.root = Path(directory.name)
        cls.tasks = build_tasks(cls.root / "tasks", games=["tetris"])

    def verify(self, task, submission, output):
        subprocess.run(
            [sys.executable, "-c",
             "from verify import verify, load_scenario; from pathlib import Path; import sys\n"
             "verify(load_scenario(), Path(sys.argv[1]), Path(sys.argv[2]))",
             str(submission), str(output)],
            cwd=task / "tests", check=True, capture_output=True, text=True, timeout=45,
        )
        return json.loads((output / "summary.json").read_text())

    def test_generated_oracles_clear_each_objective(self):
        self.assertEqual(len(self.tasks), 4)
        for task in self.tasks:
            with self.subTest(task=task.name):
                config = tomllib.loads((task / "task.toml").read_text())
                self.assertEqual(config["task"]["name"], f"nes-bench/{task.name}")
                self.assertEqual(config["agent"]["timeout_sec"], 7200)
                self.assertEqual(config["verifier"]["environment_mode"], "separate")
                output = self.root / task.name
                summary = self.verify(task, task / "solution" / "actions.json", output)
                self.assertEqual(summary["outcome"], "cleared")
                self.assertTrue(summary["passed"])
                self.assertGreater(float((output / "reward.txt").read_text()), 0.9)
                self.assertGreater((output / "replay.mp4").stat().st_size, 0)
                trace = json.loads((output / "trace.json").read_text())
                self.assertEqual(trace[-1]["end"], summary["frame"])

    def test_policy_can_read_live_observations_and_earn_partial_credit(self):
        task = self.root / "tasks" / "tetris-4-lines"
        first = task / "solution" / "actions.json"
        submission = self.root / "policy.js"
        submission.write_text(
            f"const holds = {first.read_text().strip()};\n"
            "let index = 0;\n"
            "function decide(rgb, state) {\n"
            "  if (rgb.length !== 256 * 240 * 3) throw new Error('unexpected frame');\n"
            "  if (state.lines === 0) return holds[index++];\n"
            "  return ['no_op', 60];\n"
            "}\n"
        )
        output = self.root / "partial"
        summary = self.verify(task, submission.with_name("actions.json"), output)
        self.assertEqual(summary["submission_type"], "policy")
        self.assertIn(summary["outcome"], {"frame_limit", "top_out"})
        self.assertFalse(summary["passed"])
        self.assertEqual(summary["metrics"]["lines"], 1)
        self.assertAlmostEqual(float((output / "reward.txt").read_text()), 0.35 / 4, places=6)

    def test_multi_episode_eval_reports_mean_reward(self):
        task = self.root / "tasks" / "tetris-4-lines"
        scenario = json.loads((task / "tests" / "scenario.json").read_text())
        multi_scenario = {
            **scenario,
            "eval_episodes": [
                {"seed": scenario["seed"]},
                {"seed": scenario["seed"] + 1},
            ],
        }
        output = self.root / "multi-episode"
        subprocess.run(
            [sys.executable, "-c",
             "from verify import verify; from pathlib import Path; import json, sys\n"
             "verify(json.loads(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))",
             json.dumps(multi_scenario), str(task / "solution" / "actions.json"), str(output)],
            cwd=task / "tests", check=True, capture_output=True, text=True, timeout=60,
        )
        summary = json.loads((output / "summary.json").read_text())
        self.assertEqual(summary["evaluation_mode"], "mean_reward")
        self.assertEqual(summary["episode_count"], 2)
        self.assertEqual(len(summary["episodes"]), 2)
        self.assertTrue(summary["episodes"][0]["passed"])
        expected_mean = round(sum(ep["reward"] for ep in summary["episodes"]) / 2, 6)
        self.assertAlmostEqual(float((output / "reward.txt").read_text()), expected_mean, places=6)

    def test_preview_marks_actual_buttons_and_can_save_raw_pixels(self):
        from PIL import Image, ImageChops

        task = self.root / "tasks" / "tetris-4-lines"
        actions = self.root / "controller-input.json"
        images = {}
        for action in ("no_op", "right"):
            actions.write_text(json.dumps([[action, 1]]))
            for raw in (False, True):
                output = self.root / f"controller-{action}-{raw}.png"
                subprocess.run(
                    [sys.executable, "play.py", "--actions", str(actions), "--png", str(output)]
                    + (["--raw"] if raw else []),
                    cwd=task / "environment", check=True, capture_output=True, timeout=20,
                )
                with Image.open(output) as image:
                    images[action, raw] = image.copy()
        difference = ImageChops.difference(images["right", False], images["right", True])
        left, top, right, bottom = difference.getbbox()
        self.assertGreaterEqual(left, 146)
        self.assertGreaterEqual(top, 203)
        self.assertLessEqual(right, 252)
        self.assertLessEqual(bottom, 236)
        self.assertEqual(images["right", False].getpixel((177, 219)), (255, 220, 120))
        self.assertEqual(images["no_op", False].getpixel((177, 219)), (52, 61, 81))
