"""Read completed NES-Bench trials from Harbor's jobs directory."""

import json
import math
from functools import lru_cache
from pathlib import Path

from games.catalog import Catalog

STATUS = ("cleared", "failed", "error", "unscored")
MAX_PROCESS_REPORT_BYTES = 128 * 1024


def result_file(directory, *parts):
    """Resolve only direct, non-symlink entries within the selected result tree."""
    for part in parts:
        if part != Path(part).name or part in ("", ".", ".."):
            return None
        directory = directory / part
        if directory.is_symlink():
            return None
    return directory if directory.is_file() else None


@lru_cache(maxsize=32768)
def read_cached(path, _revision):
    return json.loads(path.read_text(encoding="utf-8"))


def read_json(path, default=None):
    if path is None:
        return default
    try:
        info = path.stat()
        return read_cached(path, (info.st_ino, info.st_mtime_ns, info.st_size))
    except (OSError, ValueError, RecursionError):
        return default


def object_or_empty(value):
    return value if isinstance(value, dict) else {}


def read_metrics(values):
    metrics = {}
    for key, value in list(object_or_empty(values).items())[:16]:
        if isinstance(value, str):
            metrics[key[:80]] = value[:200]
        elif type(value) in (int, bool) or (type(value) is float and math.isfinite(value)):
            metrics[key[:80]] = value
    return metrics


def read_process_report(directory):
    """Read the agent's optional development report for the trial detail page."""
    path = result_file(directory, "agent", "process-evaluation.json")
    if path is None:
        return None
    try:
        with path.open("rb") as source:
            payload = source.read(MAX_PROCESS_REPORT_BYTES + 1)
        if len(payload) > MAX_PROCESS_REPORT_BYTES:
            return None
        report = object_or_empty(json.loads(payload))
    except (OSError, ValueError, RecursionError):
        return None
    if report.get("schema_version") != 1:
        return None
    result = {
        key: report[key][:2000]
        for key in ("approach", "selection")
        if isinstance(report.get(key), str) and report[key].strip()
    }
    rows = report.get("evaluations")
    if isinstance(rows, list):
        evaluations = []
        for row in rows[:100]:
            row = object_or_empty(row)
            label = row.get("label")
            if not isinstance(label, str) or not label.strip():
                continue
            evaluations.append({"label": label[:200], "metrics": read_metrics(row.get("metrics"))})
        if evaluations:
            result["evaluations"] = evaluations
    return result or None


def read_trial(directory, catalog):
    result = object_or_empty(read_json(result_file(directory, "result.json")))
    task = catalog.resolve(str(result.get("task_name", "")))
    if not task or "trial_name" not in result:
        return None
    game, case = task
    agent = object_or_empty(result.get("agent_info"))
    model = object_or_empty(agent.get("model_info"))
    provider, model_name = model.get("provider"), model.get("name")
    if model_name and provider and "/" not in model_name:
        model_name = f"{provider}/{model_name}"
    error = object_or_empty(result.get("exception_info"))
    rewards = object_or_empty(object_or_empty(result.get("verifier_result")).get("rewards"))
    reward = rewards.get("reward")
    if type(reward) not in (int, float) or not 0 <= reward <= 1:
        reward = None
    summary = object_or_empty(read_json(result_file(directory, "verifier", "summary.json")))
    if (
        summary.get("schema_version") != 1
        or summary.get("game", game.id) != game.id
        or summary.get("case", summary.get("stage")) != case
    ):
        summary = {}
    passed = summary.get("passed")
    if type(passed) is not bool:
        passed = reward == 1
    if error:
        status = "error"
    elif reward is None:
        status = "unscored"
    else:
        status = "cleared" if passed else "failed"
    detail = {
        key: summary.get(key)
        for key in ("seed", "start_delay", "frame_budget", "frame", "x", "max_x", "score",
                    "coins", "time", "emulator_reward", "replay_fps", "frame_stride")
    }
    for key, value in detail.items():
        if type(value) not in (int, float) or (type(value) is float and not math.isfinite(value)):
            detail[key] = None
    return {
        "job": directory.parent.name,
        "id": directory.name,
        "game": game.id,
        "game_title": game.title,
        "case": case,
        "stage": case,
        "agent": agent.get("name") or "—",
        "model": model_name,
        "finished_at": result.get("finished_at"),
        "reward": reward,
        "score_version": summary.get("score_version") or ("legacy" if reward is not None else None),
        "reward_components": read_metrics(summary.get("reward_components")),
        "status": status,
        "outcome": summary.get("outcome"),
        "submission_type": summary.get("submission_type"),
        "metrics": read_metrics(summary.get("metrics")),
        "message": str(error.get("exception_message") or summary.get("detail") or "")[:2000],
        "exception": error.get("exception_type"),
        "replay": bool(summary and result_file(directory, "verifier", "replay.mp4")),
        "controller_overlay": summary.get("controller_overlay") is True,
        **detail,
    }


def directories(path):
    try:
        return [child for child in path.iterdir() if not child.is_symlink() and child.is_dir()]
    except OSError:
        return []


def trial_page(root, filters, page, size, catalog=None):
    catalog = Catalog() if catalog is None else catalog
    jobs = set()
    agents = set()
    models = set()
    games = {}
    cases = set()
    matches = []
    for job in directories(root):
        for directory in directories(job):
            trial = read_trial(directory, catalog)
            if trial is None:
                continue
            jobs.add(trial["job"])
            agents.add(trial["agent"])
            if trial["model"]:
                models.add(trial["model"])
            games[trial["game"]] = trial["game_title"]
            if "game" not in filters or trial["game"] == filters["game"]:
                cases.add(trial["case"])
            if all(trial[key] == value for key, value in filters.items()):
                matches.append(trial)
    matches.sort(key=lambda row: (row["finished_at"] or "", row["job"], row["id"]), reverse=True)
    counts = {status: 0 for status in STATUS}
    for row in matches:
        counts[row["status"]] += 1
    scored = counts["cleared"] + counts["failed"]
    start = (page - 1) * size
    return {
        "trials": matches[start : start + size],
        "total": len(matches),
        "counts": counts,
        "scored": scored,
        "jobs": sorted(jobs, reverse=True),
        "agents": sorted(agents),
        "models": sorted(models),
        "games": [{"id": game, "title": title} for game, title in sorted(games.items())],
        "cases": sorted(cases),
        "stages": sorted(cases),
    }
