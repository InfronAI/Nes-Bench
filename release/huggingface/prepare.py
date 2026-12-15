"""Check complete NES-Bench packages or copy selected tasks to a new directory."""

import argparse
import csv
import hashlib
import json
import re
import shutil
import tempfile
import tomllib
from pathlib import Path


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def ines_payload_sha1(rom):
    if len(rom) > 16 and rom.startswith(b"NES\x1a"):
        return hashlib.sha1(rom[16:]).hexdigest()
    return None


def harbor_digest(task_dir):
    """Hash the files of a task package in Harbor's relative-path order."""
    root = Path(task_dir)
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*"), key=lambda p: p.relative_to(root).as_posix()):
        if path.is_symlink():
            raise ValueError(f"Unexpected symbolic link in task: {path}")
        if path.is_file():
            name = path.relative_to(root).as_posix()
            digest.update(f"{name}\0{sha256(path.read_bytes())}\n".encode())
    return digest.hexdigest()


def read_index(root):
    with (root / "task-index.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    paths = {r["path"] for r in rows}
    if not rows or len(paths) != len(rows) or any(not re.fullmatch("[a-z0-9-]+", p) for p in paths):
        raise ValueError("Empty, invalid or duplicate task paths")
    # Harbor can export dataset files and task directories without dataset.toml.
    manifest = root / "dataset.toml"
    if manifest.exists():
        data = tomllib.loads(manifest.read_text(encoding="utf-8"))
        for entry in data["files"]:
            name = entry["path"]
            if Path(name).name != name or "sha256:" + sha256((root / name).read_bytes()) != entry["digest"]:
                raise ValueError(f"Dataset file digest mismatch: {name}")
        if sorted((r["task"], r["digest"]) for r in rows) != sorted(
            (ref["name"], ref["digest"]) for ref in data["tasks"]
        ):
            raise ValueError("The task index and dataset manifest disagree")
    return rows


def verify_task(root, row):
    package = root / row["path"]
    if package.is_symlink() or "sha256:" + harbor_digest(package) != row["digest"]:
        raise ValueError(f"Task digest mismatch: {package.name}")
    config = tomllib.loads((package / "task.toml").read_text(encoding="utf-8"))
    if config["task"]["name"] != row["task"] or row["task"].split("/")[-1] != package.name:
        raise ValueError(f"Task name mismatch: {package.name}")
    if (package / "environment/scenario.json").read_bytes() != (package / "tests/scenario.json").read_bytes():
        raise ValueError(f"Scenario mismatch: {package.name}")
    scenario = json.loads((package / "tests/scenario.json").read_text(encoding="utf-8"))
    for area in ("environment", "tests"):
        data = (package / area / "game.nes").read_bytes()
        if row["rom_hash"] != "sha256:" + sha256(data) or ines_payload_sha1(data) is None:
            raise ValueError(f"Invalid cartridge in {package.name}/{area}")
        if "rom_sha256" in scenario and scenario["rom_sha256"] != sha256(data):
            raise ValueError(f"Cartridge and scenario disagree in {package.name}")
    solution = package / "solution"
    actions = (solution / "actions.json").read_bytes()
    if row["oracle_hash"] != "sha256:" + sha256(actions) or not (solution / "solve.sh").is_file():
        raise ValueError(f"Invalid Oracle in {package.name}")
    holds = json.loads(actions)
    if (not isinstance(holds, list) or not holds
            or any(not isinstance(pair, list) or len(pair) != 2 or not isinstance(pair[0], str)
                   or type(pair[1]) is not int or not 1 <= pair[1] <= 60 for pair in holds)
            or sum(pair[1] for pair in holds) > scenario["frame_budget"]):
        raise ValueError(f"Invalid Oracle action sequence in {package.name}")


def prepare(root, output=None, *, tasks=()):
    root = root.resolve()
    rows = read_index(root)
    if unknown := set(tasks) - {row["path"] for row in rows}:
        raise ValueError(f"Unknown tasks: {', '.join(sorted(unknown))}")
    if tasks:
        rows = [r for r in rows if r["path"] in tasks]
    for row in rows:
        verify_task(root, row)
    if output is None:
        return len(rows)
    output = output.resolve()
    if output.is_relative_to(root) or output.exists():
        raise ValueError("Choose a new output directory outside this dataset")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp) / "tasks"
        for row in rows:
            shutil.copytree(root / row["path"], staged / row["path"])
        staged.rename(output)
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="check packages, ROMs and Oracle inputs")
    mode.add_argument("--output", type=Path, help="copy verified packages outside this release")
    parser.add_argument("--task", action="append", default=[], help="select a directory name, repeat as needed")
    args = parser.parse_args()
    try:
        count = prepare(Path(__file__).resolve().parent, args.output, tasks=args.task)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    print(f"Verified {count} packages" if args.check else f"Copied {count} tasks to {args.output}")


if __name__ == "__main__":
    main()
