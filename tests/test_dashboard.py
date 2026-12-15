import json
import tempfile
import unittest
from pathlib import Path

from webui.results import MAX_PROCESS_REPORT_BYTES, read_process_report, result_file, trial_page
from webui.server import byte_range


class DashboardTest(unittest.TestCase):
    def test_weighted_clear_does_not_require_full_reward(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            trial = root / "job" / "trial"
            (trial / "verifier").mkdir(parents=True)
            (trial / "result.json").write_text(json.dumps({
                "task_name": "nes-bench/mario-1-1", "trial_name": "trial",
                "verifier_result": {"rewards": {"reward": 0.91}},
            }))
            (trial / "verifier" / "summary.json").write_text(json.dumps({
                "schema_version": 1, "stage": "1-1", "passed": True,
                "score_version": "mario-weighted-v1", "reward_components": {"completion": 0.65},
            }))
            page = trial_page(root, {}, 1, 25)
            self.assertEqual(page["counts"]["cleared"], 1)
            row, = page["trials"]
            self.assertEqual(row["score_version"], "mario-weighted-v1")
            self.assertEqual(row["reward_components"], {"completion": 0.65})

    def test_pagination_filters_and_clear_rate_denominator(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for index, (reward, error) in enumerate([(1, None), (0, None), (None, {"exception_type": "Timeout"})]):
                trial = root / "job" / str(index)
                trial.mkdir(parents=True)
                (trial / "result.json").write_text(json.dumps({
                    "task_name": "nes-bench/mario-1-1",
                    "trial_name": str(index),
                    "agent_info": {"name": "agent", "model_info": {"provider": "provider", "name": "model"}},
                    "verifier_result": {"rewards": {"reward": reward}},
                    "exception_info": error,
                    "finished_at": f"2026-12-09T00:00:0{index}Z",
                }))
            (root / "job" / "unrelated").mkdir()
            (root / "job" / "unrelated" / "result.json").write_text("partial")
            data = trial_page(root, {"model": "provider/model"}, 2, 1)
            self.assertEqual((data["scored"], data["total"]), (2, 3))
            self.assertEqual(data["counts"], {"cleared": 1, "failed": 1, "error": 1, "unscored": 0})
            self.assertEqual(data["trials"][0]["status"], "failed")
            self.assertIsNone(result_file(root, "job/0", "result.json"))
            self.assertIsNone(result_file(root, "..", "result.json"))
            (root / "link").symlink_to(root / "job")
            self.assertIsNone(result_file(root, "link", "0", "result.json"))

    def test_replay_range_supports_seeking(self):
        self.assertEqual(byte_range("bytes=3-5", 10), (3, 5))
        self.assertEqual(byte_range("bytes=3-", 10), (3, 9))
        self.assertEqual(byte_range("bytes=-3", 10), (7, 9))
        self.assertIsNone(byte_range("bytes=10-", 10))
        self.assertIsNone(byte_range("bytes=0-1,3-5", 10))

    def test_process_report_is_optional_and_does_not_supply_final_scores(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            trial = root / "job" / "trial"
            (trial / "agent").mkdir(parents=True)
            (trial / "result.json").write_text(json.dumps({
                "task_name": "nes-bench/mario-1-1",
                "trial_name": "trial",
                "verifier_result": {"rewards": {"reward": 0}},
            }))
            self.assertIsNone(read_process_report(trial))
            report = trial / "agent" / "process-evaluation.json"
            report.write_text(json.dumps({
                "schema_version": 1,
                "reward": 1,
                "approach": "Imitation learning",
                "evaluations": [
                    {"label": "Checkpoint", "metrics": {"clears": 3, "loss": float("nan")}},
                ],
            }))
            self.assertEqual(read_process_report(trial), {
                "approach": "Imitation learning",
                "evaluations": [{"label": "Checkpoint", "metrics": {"clears": 3}}],
            })
            self.assertEqual(trial_page(root, {}, 1, 25)["trials"][0]["reward"], 0)
            report.write_text(" " * (MAX_PROCESS_REPORT_BYTES + 1))
            self.assertIsNone(read_process_report(trial))
