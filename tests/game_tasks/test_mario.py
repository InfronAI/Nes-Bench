import json
import subprocess
import sys
import tempfile
import tomllib
import unittest
from hashlib import blake2b
from pathlib import Path
from shutil import which

from games.catalog import Catalog
from workbench.tasks import build_tasks


class MarioTaskTest(unittest.TestCase):
    def test_weighted_reward_prioritizes_clear_and_distinguishes_efficiency(self):
        from games.mario.template.tests.scoring import score

        scenario = Catalog().games["mario"].scenario("1-1")
        state = {"outcome": "cleared", "start_x": 40, "max_x": 3161, "frame": 1429, "score": 400}
        reward, components = score(scenario, state)
        self.assertTrue(0.85 <= reward <= 1)
        self.assertEqual(reward, round(sum(components.values()), 6))
        self.assertGreater(score(scenario, {**state, "frame": 1200})[0], reward)
        self.assertGreater(score(scenario, {**state, "score": 800})[0], reward)
        failure, partial = score(scenario, {**state, "outcome": "death", "score": 50000})
        self.assertTrue(0 < failure <= 0.35)
        self.assertEqual(partial["efficiency"], 0)
        self.assertLess(score(scenario, {**state, "outcome": "death", "max_x": 400})[0], failure)
        self.assertEqual(score(scenario, {**state, "outcome": "policy_error"})[0], 0)

    def test_builds_all_stages_as_independent_tasks(self):
        with tempfile.TemporaryDirectory() as directory:
            tasks = build_tasks(Path(directory), games=["mario"])
            self.assertEqual(len(tasks), 32)
            for task in tasks:
                with self.subTest(task=task.name):
                    config = tomllib.loads((task / "task.toml").read_text())
                    stage = config["metadata"]["stage"]
                    self.assertEqual(config["task"]["name"], f"nes-bench/mario-{stage}")
                    self.assertEqual(config["agent"]["timeout_sec"], 7200)
                    self.assertEqual(config["verifier"]["timeout_sec"], 300)
                    self.assertEqual(config["verifier"]["environment_mode"], "separate")
                    self.assertEqual(config["verifier"]["environment"]["network_mode"], "no-network")
                    self.assertIn(f"World {stage}", (task / "instruction.md").read_text())
                    for name in ("nes.py", "policy.py", "scenario.json", "requirements.txt"):
                        self.assertEqual(
                            (task / "environment" / name).read_bytes(),
                            (task / "tests" / name).read_bytes(),
                        )
                    self.assertFalse((task / "environment" / "actions.json").exists())
                    self.assertTrue((task / "solution" / "actions.json").is_file())

    def test_all_oracles_match_historical_frames(self):
        with tempfile.TemporaryDirectory() as directory:
            task = build_tasks(Path(directory), games=["mario"], cases=["1-1"])[0]
            env = task / "environment"
            sys.path.insert(0, str(env))
            try:
                import importlib
                nes = importlib.import_module("nes")
                Episode, read_actions = nes.Episode, nes.read_actions
            finally:
                sys.path.pop(0)

            mario = Catalog().games["mario"]
            for stage, case in mario.cases.items():
                with self.subTest(stage=stage):
                    scenario = mario.scenario(stage)
                    expected = case["oracle"]
                    actions = read_actions(mario.directory / "oracles" / f"{stage}.json", scenario["frame_budget"])
                    with Episode(scenario) as game:
                        for action, frames in actions:
                            game.step(action, frames)
                        self.assertEqual(game.reason, "cleared")
                        self.assertEqual(game.frame, scenario["reference_frames"])
                        self.assertEqual(game.state["max_x"], scenario["reference_x"])
                        self.assertEqual(
                            blake2b(game.image.tobytes(), digest_size=16).hexdigest(),
                            expected["rgb_digest"],
                        )

    def test_verifier_grades_missing_and_malformed_actions_as_zero(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task, = build_tasks(root, games=["mario"], cases=["1-1"])
            submission = root / "actions.json"
            cases = (
                (None, "missing_submission"),
                ('[["right", true]]', "invalid_submission"),
                ('[["unknown", 1]]', "invalid_submission"),
                (json.dumps([["right", 60]] * 81), "invalid_submission"),
            )
            for payload, outcome in cases:
                with self.subTest(outcome=outcome, payload=payload and payload[:20]):
                    if payload is not None:
                        submission.write_text(payload)
                    output = root / outcome
                    subprocess.run(
                        [sys.executable, task / "tests" / "verify.py", "--submission",
                         submission, "--output", output],
                        check=True,
                    )
                    summary = json.loads((output / "summary.json").read_text())
                    self.assertEqual(summary["outcome"], outcome)
                    self.assertEqual((output / "reward.txt").read_text(), "0\n")
                    self.assertFalse((output / "replay.mp4").exists())

    @unittest.skipUnless(which("ffmpeg"), "ffmpeg is needed to verify replay output")
    def test_final_policy_uses_live_rgb_and_state_and_records_partial_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task, = build_tasks(root, games=["mario"], cases=["1-1"])
            submission = root / "actions.json"
            policy = root / "policy.js"
            output = root / "result"
            policy.write_text("""
                let decisions = 0;
                function decide(rgb, state) {
                    if (++decisions === 1 && rgb instanceof Uint8Array &&
                        rgb.length === 256 * 240 * 3 && state.frame === 0 &&
                        typeof process === "undefined" && typeof fetch === "undefined" &&
                        typeof os === "undefined") {
                        return ["right", 12];
                    }
                    while (true) {}
                }
            """)
            subprocess.run(
                [sys.executable, task / "tests" / "verify.py", "--submission", submission,
                 "--output", output],
                check=True,
                timeout=15,
            )
            summary = json.loads((output / "summary.json").read_text())
            self.assertEqual((summary["submission_type"], summary["outcome"], summary["frame"]),
                             ("policy", "policy_error", 12))
            self.assertEqual((output / "reward.txt").read_text(), "0\n")
            self.assertTrue((output / "replay.mp4").stat().st_size)
            trace = json.loads((output / "trace.json").read_text())
            self.assertEqual([(row["action"], row["start"], row["end"]) for row in trace],
                             [("right", 0, 12)])

    def test_verifier_rejects_ambiguous_submission(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task, = build_tasks(root, games=["mario"], cases=["1-1"])
            submission = root / "actions.json"
            submission.write_text("[]")
            (root / "policy.js").write_text('function decide() { return ["right", 12]; }')
            output = root / "result"
            subprocess.run(
                [sys.executable, task / "tests" / "verify.py", "--submission", submission,
                 "--output", output],
                check=True,
            )
            summary = json.loads((output / "summary.json").read_text())
            self.assertEqual(summary["outcome"], "invalid_submission")
            self.assertEqual((output / "reward.txt").read_text(), "0\n")
