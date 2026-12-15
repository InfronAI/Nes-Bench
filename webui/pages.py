"""Read-only adapters for the run browser and generated task catalog."""

import json
from hashlib import sha256
from pathlib import Path
from tempfile import mkdtemp

from games.catalog import GAMES, NAMESPACE

from .results import directories, object_or_empty, read_json, read_process_report, read_trial, result_file

TASKS = GAMES.parent / "tasks"
PHASES = ("environment_setup", "agent_setup", "agent_execution", "verifier")
LOGS = ("trial.log", "agent/oracle.txt", "agent/mini-swe-agent.txt", "verifier/test-stdout.txt",
        "verifier/test-stderr.txt")
ARTIFACTS = ("actions.json", "policy.js")


def text_file(directory, parts, limit=256_000):
    path = result_file(directory, *parts)
    if path is None:
        return None
    try:
        with path.open("rb") as handle:
            text = handle.read(limit + 1)
    except OSError:
        return None
    return text[:limit].decode(errors="replace") + ("\n…" if len(text) > limit else "")


def run_record(directory, catalog):
    result = object_or_empty(read_json(result_file(directory, "result.json")))
    config = object_or_empty(result.get("config") or read_json(result_file(directory, "config.json")))
    task = object_or_empty(config.get("task"))
    identity = catalog.resolve(result.get("task_name") or task.get("name") or Path(task.get("path") or "").name)
    if not identity:
        return None
    game, case = identity
    trial = read_trial(directory, catalog) or {}
    agent = object_or_empty(config.get("agent"))
    exception = trial.get("exception")
    if exception:
        status = "timeout" if "timeout" in exception.lower() else "error"
    else:
        status = "done" if result.get("finished_at") or trial else "running"
    started = result.get("started_at")
    if not started and status == "running":
        job = object_or_empty(read_json(result_file(directory.parent, "result.json")))
        started = job.get("started_at")
    return {
        "job": directory.parent.name,
        "trial": directory.name,
        "task": f"{NAMESPACE}/{game.task_id(case)}",
        "game": game.id,
        "case": case,
        "agent": trial.get("agent") or agent.get("name") or "—",
        "model": trial.get("model") or agent.get("model_name"),
        "status": status,
        "started": started,
        "finished": result.get("finished_at"),
        "reward": trial.get("reward"),
        "score_version": trial.get("score_version"),
        "passed": trial.get("status") == "cleared",
        "max_x": trial.get("max_x"),
        "frame": trial.get("frame"),
    }


def runs(root, catalog):
    records = (
        run_record(trial, catalog) for job in directories(root) if not job.name.startswith(".")
        for trial in directories(job)
    )
    return sorted((row for row in records if row), key=lambda row: (
        row["status"] == "running", row["started"] or "", row["job"]
    ), reverse=True)


def run_directory(root, job, trial):
    for part in (job, trial):
        if not part or part.startswith(".") or part != Path(part).name:
            return None
        root = root / part
        if root.is_symlink() or not root.is_dir():
            return None
    return root


def archive_run(root, job, trial, catalog):
    directory = run_directory(root, job, trial)
    if directory is None or run_record(directory, catalog) is None:
        raise FileNotFoundError(trial)
    result = object_or_empty(read_json(result_file(directory, "result.json")))
    if not result.get("finished_at"):
        return False

    trash = root / ".trash"
    trash.mkdir(exist_ok=True)
    if trash.is_symlink():
        raise OSError("The archive directory must not be a symlink")
    destination = Path(mkdtemp(prefix=f"{job}-", dir=trash))
    try:
        directory.rename(destination / trial)
    except OSError:
        destination.rmdir()
        raise
    return True


def trajectory(directory):
    content = text_file(directory, ("agent", "trajectory.json"), limit=25_000_000)
    try:
        trace = json.loads(content) if content else None
    except (ValueError, RecursionError):
        return []
    steps = object_or_empty(trace).get("steps")
    if not isinstance(steps, list):
        return []
    return [
        {
            "id": step.get("step_id"), "timestamp": step.get("timestamp"),
            "source": step.get("source"), "message": step.get("message"),
            "calls": [{"id": call.get("tool_call_id"), "name": call.get("function_name"),
                       "args": call.get("arguments")} for call in records(step.get("tool_calls"))],
            "results": [
                {"call": row.get("source_call_id"), "content": row.get("content"),
                 "error": object_or_empty(object_or_empty(row.get("extra")).get("tool_result_metadata")).get("is_error")}
                for row in records(object_or_empty(step.get("observation")).get("results"))
            ],
        }
        for step in steps if isinstance(step, dict)
    ]


def records(value):
    return [record for record in value if isinstance(record, dict)] if isinstance(value, list) else []


def detail(directory, catalog):
    run = run_record(directory, catalog)
    if not run:
        return None
    result = object_or_empty(read_json(result_file(directory, "result.json")))
    trial = read_trial(directory, catalog) or {}
    trace = read_json(result_file(directory, "verifier", "trace.json"), [])
    logs = []
    for path in LOGS:
        content = text_file(directory, path.split("/"))
        if content is not None:
            logs.append({"path": path, "text": content})
    submissions = []
    for name in ARTIFACTS:
        for location in (("artifacts", "logs", "artifacts", name), ("artifacts", name)):
            content = text_file(directory, location)
            if content is not None:
                submissions.append({"name": name, "text": content})
                break
    return {
        "report": trial, "process": read_process_report(directory),
        "trace": trace if isinstance(trace, list) else [],
        "logs": logs, "steps": trajectory(directory), "submissions": submissions,
        "phases": {key: result.get(key) for key in PHASES},
        "exception": trial.get("message"), "liveTrajectory": run["status"] == "running",
    }


def detail_tag(directory):
    files = ("result.json", "config.json", "agent/process-evaluation.json", "agent/trajectory.json",
             "verifier/summary.json", "verifier/trace.json", "verifier/replay.mp4", *LOGS,
             *(f"artifacts/{name}" for name in ARTIFACTS),
             *(f"artifacts/logs/artifacts/{name}" for name in ARTIFACTS))
    versions = []
    for name in files:
        path = result_file(directory, *name.split("/"))
        try:
            info = path.stat() if path else None
        except OSError:
            info = None
        versions.append((info.st_ino, info.st_mtime_ns, info.st_size) if info else None)
    return '"' + sha256(repr(versions).encode()).hexdigest() + '"'


def tasks(catalog):
    result = []
    for id, (game, _case) in catalog.tasks.items():
        directory = TASKS / id
        if directory.is_symlink() or not directory.is_dir():
            continue
        instruction = text_file(directory, ("instruction.md",))
        config = text_file(directory, ("task.toml",))
        if instruction and config:
            result.append({"id": id, "project": game.title, "instruction": instruction, "config": config})
    return result
