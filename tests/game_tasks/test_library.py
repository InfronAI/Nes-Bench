import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from games.catalog import Catalog, GAMES
from workbench.tasks import build_tasks


class GameLibraryTest(unittest.TestCase):
    def test_standalone_tasks_replay_their_pinned_roms_to_the_goal(self):
        catalog = Catalog()
        template = GAMES / "shared" / "mario-variants" / "template"
        games = [game.id for game in catalog.games.values()
                 if game.base_template and game.base_template.resolve() == template]
        self.assertEqual(len(games), 2)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for task in build_tasks(root / "tasks", games=games):
                with self.subTest(task=task.name):
                    environment, verifier = task / "environment", task / "tests"
                    self.assertEqual((environment / "mario_cartridge.py").read_bytes(),
                                     (verifier / "mario_cartridge.py").read_bytes())
                    self.assertTrue((verifier / "controller_overlay.py").is_file())
                    attempt = subprocess.run(
                        [sys.executable, "play.py", "--actions", "../solution/actions.json", "--png", str(root / "preview.png")],
                        cwd=environment, check=True, capture_output=True, text=True, timeout=30,
                    )
                    self.assertEqual(json.loads(attempt.stdout)["outcome"], "cleared")

    def test_policy_accepts_every_sliding_blaster_combination(self):
        with tempfile.TemporaryDirectory() as directory:
            task, = build_tasks(Path(directory), games=["sliding-blaster"])
            code = """
from pathlib import Path
from game import ACTIONS
from nes import Episode
from policy import Policy
path = Path("policy.js")
with Episode() as episode:
    for action in ACTIONS:
        path.write_text('function decide() { return ["' + action + '", 1]; }')
        assert Policy(path).decide(episode.image, episode.state) == (action, 1), action
"""
            for area in ("environment", "tests"):
                with self.subTest(area=area):
                    subprocess.run([sys.executable, "-c", code], cwd=task / area, check=True, timeout=30)

    def test_objective_cartridges_replay_to_goal_and_include_license(self):
        catalog = Catalog()
        template = GAMES / "shared" / "objective" / "template"
        games = [game.id for game in catalog.games.values()
                 if game.base_template and game.base_template.resolve() == template]
        for expected in ("from-below", "concentration-room", "sliding-blaster", "nova-the-squirrel"):
            self.assertIn(expected, games)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for task in build_tasks(root / "tasks", games=games):
                with self.subTest(task=task.name):
                    environment, verifier = task / "environment", task / "tests"
                    self.assertEqual((environment / "game.nes").read_bytes(),
                                     (verifier / "game.nes").read_bytes())
                    self.assertTrue((environment / "ROM-LICENSE.txt").is_file())
                    self.assertTrue((verifier / "ROM-LICENSE.txt").is_file())
                    attempt = subprocess.run(
                        [sys.executable, "play.py", "--actions", "../solution/actions.json", "--png", str(root / "preview.png")],
                        cwd=environment, check=True, capture_output=True, text=True, timeout=30,
                    )
                    self.assertEqual(json.loads(attempt.stdout)["outcome"], "cleared")
