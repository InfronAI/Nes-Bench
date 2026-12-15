import json
import tempfile
import unittest
from pathlib import Path

from games.catalog import Catalog
from webui.pages import archive_run, detail, detail_tag, run_directory, runs


class DashboardPagesTest(unittest.TestCase):
    def test_running_trial_and_final_artifacts_use_native_harbor_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            job = root / "job"
            trial = job / "mario-1-1__abc"
            (trial / "agent").mkdir(parents=True)
            (job / "result.json").write_text(json.dumps({"started_at": "2026-12-09T01:00:00Z"}))
            (trial / "config.json").write_text(json.dumps({
                "task": {"path": "tasks/mario-1-1"},
                "agent": {"name": "test-agent", "model_name": "provider/model"},
            }))
            catalog = Catalog()
            record, = runs(root, catalog)
            self.assertEqual((record["status"], record["model"], record["started"]),
                             ("running", "provider/model", "2026-12-09T01:00:00Z"))
            tag = detail_tag(trial)

            (trial / "agent" / "trajectory.json").write_text(json.dumps({"steps": [
                {"step_id": 1, "source": "agent", "message": "Test observation", "tool_calls": None},
            ]}))
            (trial / "agent" / "process-evaluation.json").write_text(json.dumps({
                "schema_version": 1, "approach": "Test process",
            }))
            (trial / "result.json").write_text(json.dumps({
                "task_name": "nes-bench/mario-1-1", "trial_name": trial.name,
                "finished_at": "2026-12-09T01:00:01Z",
                "verifier_result": {"rewards": {"reward": 1}},
            }))
            artifacts = trial / "artifacts" / "logs" / "artifacts"
            artifacts.mkdir(parents=True)
            (artifacts / "actions.json").write_text('[["right", 1]]')
            report = detail(trial, catalog)
            self.assertNotEqual(detail_tag(trial), tag)
            self.assertFalse(report["liveTrajectory"])
            self.assertEqual(report["report"]["reward"], 1)
            self.assertEqual(report["steps"][0]["message"], "Test observation")
            self.assertEqual(report["process"]["approach"], "Test process")
            self.assertEqual(report["submissions"][0]["name"], "actions.json")
            self.assertIsNone(run_directory(root, "..", trial.name))

    def test_archive_moves_only_finished_trial(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            job = root / "job"
            selected = job / "selected"
            ongoing = job / "ongoing"
            for trial in (selected, ongoing):
                trial.mkdir(parents=True)
                (trial / "config.json").write_text(json.dumps({"task": {"path": "tasks/mario-1-1"}}))
            catalog = Catalog()
            self.assertFalse(archive_run(root, "job", "ongoing", catalog))
            (selected / "result.json").write_text(json.dumps({
                "task_name": "nes-bench/mario-1-1", "trial_name": selected.name,
                "finished_at": "2026-12-09T01:00:01Z",
            }))
            self.assertTrue(archive_run(root, "job", "selected", catalog))
            self.assertFalse(selected.exists())
            self.assertTrue(ongoing.is_dir())
            self.assertEqual([row["trial"] for row in runs(root, catalog)], ["ongoing"])
            archived, = (root / ".trash").glob("job-*/selected/result.json")
            self.assertTrue(archived.is_file())
