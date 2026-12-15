"""Run both built-in Harbor baselines and check the per-trial verdicts."""

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path


def check_results(directory, agent, expected):
    observed = set()
    for path in sorted(directory.glob("*/result.json")):
        trial = json.loads(path.read_text(encoding="utf-8"))
        name = trial["task_name"].split("@", 1)[0].split("/")[-1]
        if trial.get("exception_info") or name not in expected or name in observed:
            raise ValueError(f"Unexpected or failed trial in {path}")
        observed.add(name)
        summary = json.loads((path.parent / "verifier/summary.json").read_text(encoding="utf-8"))
        reward = trial["verifier_result"]["rewards"]["reward"]
        if agent == "oracle":
            valid = summary["passed"] and summary["outcome"] == "cleared" and 0 < reward <= 1
            valid = valid and summary.get("frame") == int(expected[name]["reference_frames"])
        else:
            valid = not summary["passed"] and summary["outcome"] == "missing_submission" and reward == 0
        if not valid or summary["score_version"] != expected[name]["score_version"]:
            raise ValueError(f"Unexpected {agent} result in {path}")
    if missing := expected.keys() - observed:
        raise ValueError(f"Missing {agent} results for {', '.join(sorted(missing))}")
    print(f"{agent} passed {len(observed)} baseline checks")


def main():
    root = Path(__file__).resolve().parent
    with (root / "task-index.csv").open(encoding="utf-8", newline="") as stream:
        rows = {row["path"]: row for row in csv.DictReader(stream)}
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--task", choices=sorted(rows), metavar="ID")
    choice.add_argument("--all", action="store_true", help="run two trials for every task")
    parser.add_argument("--jobs-dir", type=Path, required=True, help="new directory outside the dataset")
    args = parser.parse_args()
    jobs = args.jobs_dir.resolve()
    if jobs.is_relative_to(root) or jobs.exists():
        parser.error("Choose a new jobs directory outside the dataset")
    selected = rows if args.all else {args.task: rows[args.task]}
    path = root if args.all else root / args.task
    check = [sys.executable, root / "prepare.py", "--check"]
    if args.task:
        check.extend(["--task", args.task])
    subprocess.run(check, check=True)
    for agent in ("oracle", "nop"):
        subprocess.run(["harbor", "run", "-p", path, "-a", agent, "-n", "2",
                        "--jobs-dir", jobs, "--job-name", agent], check=True)
        check_results(jobs / agent, agent, selected)


if __name__ == "__main__":
    main()
