import json
import tempfile
import tomllib
import unittest
from pathlib import Path

from games.catalog import Catalog, GAMES
from webui.results import trial_page
from workbench.tasks import build_tasks


class GameCatalogTest(unittest.TestCase):
    def test_published_task_names_resolve_to_the_local_game(self):
        catalog = Catalog()
        self.assertEqual(catalog.resolve("infronai/mario-1-1@latest"), catalog.resolve("nes-bench/mario-1-1"))
        self.assertIsNone(catalog.resolve("unrelated/mario-1-1"))

    def test_another_game_can_define_tasks_and_results_without_core_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            games = root / "games"
            game = games / "test-game"
            game.mkdir(parents=True)
            (games / "mario").symlink_to(GAMES / "mario", target_is_directory=True)
            (game / "game.toml").write_text(
                'title = "Test Game"\nscenario_files = ["environment/settings.json"]\n'
                '[defaults]\nlimit = 50\n'
            )
            (game / "cases.json").write_text(json.dumps({"speed-trial": {"scenario": {"limit": 25}}}))
            template = game / "template"
            (template / "environment" / "data").mkdir(parents=True)
            (template / "environment" / "data" / "level.txt").write_text("fixture")
            (template / "task.toml").write_text('[task]\nname = "nes-bench/$task_id"\n')
            (template / "instruction.md").write_text("Run $case with a limit of $limit.")
            catalog = Catalog(games)
            task, = build_tasks(root / "tasks", games=["test-game"], cases=["speed-trial"], catalog=catalog)
            self.assertEqual(task.name, "test-game-speed-trial")
            self.assertEqual(tomllib.loads((task / "task.toml").read_text())["task"]["name"],
                             "nes-bench/test-game-speed-trial")
            self.assertEqual((task / "instruction.md").read_text(), "Run speed-trial with a limit of 25.")
            self.assertEqual(json.loads((task / "environment" / "settings.json").read_text()),
                             {"game": "test-game", "case": "speed-trial", "limit": 25})
            self.assertEqual((task / "environment" / "data" / "level.txt").read_text(), "fixture")

            jobs = root / "jobs"
            for task_name in ("mario-1-1", "test-game-speed-trial", "unrelated"):
                trial = jobs / "job" / task_name
                trial.mkdir(parents=True)
                (trial / "result.json").write_text(json.dumps({
                    "task_name": f"nes-bench/{task_name}",
                    "trial_name": task_name,
                    "verifier_result": {"rewards": {"reward": 1}},
                }))
            verifier = jobs / "job" / "test-game-speed-trial" / "verifier"
            verifier.mkdir()
            (verifier / "summary.json").write_text(json.dumps({
                "schema_version": 1, "game": "test-game", "case": "speed-trial", "metrics": {"lap time": 12},
            }))
            data = trial_page(jobs, {"game": "test-game"}, 1, 25, catalog)
            self.assertEqual(data["total"], 1)
            self.assertEqual(data["cases"], ["speed-trial"])
            self.assertEqual(data["games"], [
                {"id": "mario", "title": "Super Mario Bros."},
                {"id": "test-game", "title": "Test Game"},
            ])
            self.assertEqual(data["trials"][0]["metrics"], {"lap time": 12})
            self.assertEqual(trial_page(jobs, {}, 1, 25, catalog)["total"], 2)
