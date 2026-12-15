import hashlib
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from games.catalog import Catalog
from workbench.tasks import build_tasks


class ClassicTasksTest(unittest.TestCase):
    def test_classic_catalog_diagnoses_missing_cartridge(self):
        catalog = Catalog()
        self.assertIn("jungle-clear", catalog.games["contra"].cases)
        for canonical in ("mario", "tetris", "castlevania", "mega-man-2", "the-legend-of-zelda"):
            self.assertIn(canonical, catalog.games)
        for retired in ("lan-master", "lawn-mower", "opennes-snake"):
            self.assertNotIn(retired, catalog.games)
        with TemporaryDirectory() as temporary:
            output = Path(temporary) / "tasks"
            with self.assertRaisesRegex(ValueError, "contra needs a matching .nes file"):
                build_tasks(output, games=["contra"], catalog=catalog)
            self.assertFalse(output.exists())

    def test_matching_cartridge_is_pinned_in_both_contexts(self):
        upstream = Path(importlib.util.find_spec("gym_super_mario_bros").origin).parent
        source = upstream / "_roms" / "super-mario-bros-2.nes"
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            rom = directory / "arbitrary-filename.NES"
            rom.write_bytes(source.read_bytes())
            task, = build_tasks(directory / "tasks", games=["super-mario-bros-2"],
                                cases=["first-stage"], rom_dir=directory)
            self.assertEqual(task.name, "super-mario-bros-2-first-stage")
            self.assertTrue((task / "solution" / "actions.json").is_file())
            for context in ("environment", "tests"):
                cartridge = task / context / "game.nes"
                scenario = json.loads((task / context / "scenario.json").read_text())
                self.assertEqual(cartridge.read_bytes(), source.read_bytes())
                self.assertEqual(scenario["rom_sha256"], hashlib.sha256(source.read_bytes()).hexdigest())

    def test_complete_build_preflights_every_selected_rom(self):
        with TemporaryDirectory() as temporary:
            output = Path(temporary) / "tasks"
            with self.assertRaises(ValueError) as error:
                build_tasks(output, games=["mario", "contra", "battle-city"], require_all=True)
            self.assertIn("contra needs a matching .nes file", str(error.exception))
            self.assertIn("battle-city needs a matching .nes file", str(error.exception))
            self.assertFalse(output.exists())

    def test_objective_scoring_clamps_progress_and_long_classics_expose_partial_progress(self):
        from games.shared.objective.scoring import score

        scenario = {"frame_budget": 1000, "start_delay": 0}
        self.assertEqual(score(scenario, {"outcome": "frame_limit", "frame": 500, "progress": -0.5})[0], 0.0)
        self.assertEqual(score(scenario, {"outcome": "frame_limit", "frame": 500, "progress": 1.8})[0], 0.35)
        self.assertEqual(score(scenario, {"outcome": "cleared", "frame": 500, "progress": 0.0})[0], 0.925)
        calibrated = {**scenario, "reference_frames": 500}
        self.assertEqual(score(calibrated, {"outcome": "cleared", "frame": 500, "progress": 1.0})[0], 0.925)
        self.assertEqual(score(calibrated, {"outcome": "cleared", "frame": 250, "progress": 1.0})[0], 0.95)

        catalog = Catalog()
        for game_id, case_id in (
            ("super-mario-bros-2", "first-stage"),
            ("metroid", "kraid-clear"),
            ("dragon-warrior", "level-two"),
            ("adventure-island-ii", "fern-island-clear"),
            ("pac-man", "maze-one-clear"),
        ):
            sc = catalog.games[game_id].scenario(case_id)
            self.assertIn("progress_metric", sc)
            self.assertGreater(sc["progress_target"], 0)
        self.assertIn("retro_data", catalog.games["adventure-island-ii"].scenario("fern-island-clear"))
        self.assertEqual(catalog.games["pac-man"].scenario("maze-one-clear")["metric_mode"], "eq")
