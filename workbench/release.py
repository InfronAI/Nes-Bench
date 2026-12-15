"""Build complete local Harbor and Hugging Face packages from game sources."""

import csv
import re
import shutil
import tempfile
import tomllib
from importlib.metadata import distribution, PackageNotFoundError
from pathlib import Path

from games.catalog import RELEASE_NAMESPACE, Catalog, SLUG

from .prepare import harbor_digest, ines_payload_sha1, prepare, sha256
from .tasks import build_tasks

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE / "templates"
LICENSE = HERE.parent / "LICENSE"
PLATFORMS = ("harbor-hub", "huggingface")
DATA_FILES = ("LICENSE", "ROM-SOURCES.md", "prepare.py", "baselines.py", "task-index.csv")
CONTEXT_FILES = {
    "Dockerfile", "game.nes", "CONTROLLER.md", "ROM-LICENSE.txt", "NES-BENCH-LICENSE.txt",
    "controller_overlay.py", "game.py", "mario_cartridge.py", "nes.py",
    "play.py", "policy.py", "scoring.py", "verify.py", "test.sh",
    "requirements.txt", "game-requirements.txt", "scenario.json", "double-dragon-ii.json",
}


def check_files(task):
    """Fail closed on new files until their distribution has been reviewed."""
    for path in task.rglob("*"):
        parts = path.relative_to(task).parts
        allowed = (
            parts in (("instruction.md",), ("task.toml",))
            or (parts == ("solution",) and path.is_dir())
            or (parts in (("solution", "solve.sh"), ("solution", "actions.json")) and path.is_file())
            or (parts[0] in ("tests", "environment") and (
                (len(parts) == 1 and path.is_dir()) or (len(parts) == 2 and parts[1] in CONTEXT_FILES)
            ))
        )
        if not allowed or path.is_symlink():
            raise ValueError(f"Unexpected release file: {path}")
        if path.is_file() and path.name != "game.nes":
            path.read_text(encoding="utf-8")


def packaged_rom(game):
    """Use the exact ROM revision from the locally installed emulator package."""
    pin = game.packaged_rom
    try:
        dist = distribution(pin["distribution"])
    except PackageNotFoundError as exc:
        raise ValueError(f"Missing local dependency for {game.id}: {pin['distribution']}") from exc
    path = dist.locate_file(pin["path"])
    if dist.version != pin["version"] or not path.is_file():
        raise ValueError(f"Expected {pin['distribution']}=={pin['version']} with {pin['path']}")
    data = path.read_bytes()
    if sha256(data) != pin["sha256"]:
        raise ValueError(f"Unexpected dependency cartridge for {game.id}")
    return data


def check_cartridge(game, data):
    if game.rom_sha1:
        if ines_payload_sha1(data) not in game.rom_sha1:
            raise ValueError(f"Incorrect iNES payload for {game.id}")
        return "stable-retro"
    if game.packaged_rom:
        if sha256(data) != game.packaged_rom["sha256"]:
            raise ValueError(f"Incorrect emulator cartridge for {game.id}")
        return game.packaged_rom["distribution"]
    notice = (game.directory / "ROM-LICENSE.txt").read_text(encoding="utf-8")
    if not re.search(rf"^SHA-256: {sha256(data)}$", notice, re.MULTILINE):
        raise ValueError(f"Incorrect community cartridge for {game.id}")
    return "community"


def release_task(task, game, case, org):
    if not (task / "solution/solve.sh").is_file() or not (task / "solution/actions.json").is_file():
        raise ValueError(f"Missing Oracle for {task.name}")
    data = packaged_rom(game) if game.packaged_rom else (task / "tests/game.nes").read_bytes()
    source = check_cartridge(game, data)
    for context in ("environment", "tests"):
        folder = task / context
        shutil.copyfile(task.parent / "LICENSE", folder / "NES-BENCH-LICENSE.txt")
        if game.packaged_rom:
            (folder / "game.nes").write_bytes(data)
        if (folder / "game.nes").read_bytes() != data:
            raise ValueError(f"Cartridge mismatch in {folder}")
        with (folder / "Dockerfile").open("a", encoding="utf-8") as stream:
            stream.write("COPY game.nes ./game.nes\n")
            stream.write(f"RUN echo '{sha256(data)}  game.nes' | sha256sum -c -\n")
            if pin := game.packaged_rom:
                # Gym opens its installed copy. Refuse to run if it differs from the supplied ROM.
                stream.write('RUN python -c "from importlib.metadata import distribution; '
                             f"rom = distribution('{pin['distribution']}').locate_file('{pin['path']}'); "
                             "from pathlib import Path; "
                             "raise SystemExit(rom.read_bytes() != Path('game.nes').read_bytes())" + '"\n')
    config_path = task / "task.toml"
    text = config_path.read_text(encoding="utf-8")
    name = f"{org}/{task.name}"
    text = text.replace(f'name = "nes-bench/{task.name}"', f'name = "{name}"')
    config_path.write_text(text, encoding="utf-8")
    config = tomllib.loads(text)
    check_files(task)
    scenario = game.scenario(case)
    objective = scenario.get("goal", config["task"]["description"])
    if "target_lines" in scenario:
        objective = f"Clear at least {scenario['target_lines']} lines in NES Tetris A-Type before topping out."
    scoring = (task / "tests/scoring.py").read_text(encoding="utf-8")
    version = re.search(r'^VERSION = "([^"]+)"$', scoring, re.MULTILINE)
    if not version or config["task"]["name"] != name:
        raise ValueError(f"Invalid package metadata for {task.name}")
    return {
        "task": name, "game": game.id, "title": game.title, "case": case,
        "version": config["task"]["version"], "description": objective,
        "frame_budget": scenario["frame_budget"], "seed": scenario["seed"],
        "start_delay": scenario.get("start_delay", 0), "start_state": scenario.get("start_state", ""),
        "reference_frames": scenario["reference_frames"], "score_version": version[1],
        "agent_timeout_sec": config["agent"]["timeout_sec"],
        "verifier_timeout_sec": config["verifier"]["timeout_sec"],
        "setup": "bundled", "rom_source": source, "rom_hash": f"sha256:{sha256(data)}",
        "oracle_path": f"{task.name}/solution/solve.sh",
        "oracle_hash": "sha256:" + sha256((task / "solution/actions.json").read_bytes()),
        "nop_agent": "nop", "nop_expected_outcome": "missing_submission", "nop_expected_reward": 0,
        "digest": f"sha256:{harbor_digest(task)}", "path": task.name,
    }


def write_manifest(root, org, rows):
    lines = [
        "[dataset]", f'name = "{org}/nes-bench"', 'version = "1.0.0"',
        f'description = "Evaluate NES controllers on {len(rows)} fixed-start tasks with independent emulator replay."',
        'keywords = ["nes", "agent-evaluation", "game-control", "harbor"]', "",
    ]
    for row in rows:
        lines.extend(["[[tasks]]", f'name = "{row["task"]}"', f'digest = "{row["digest"]}"', ""])
    for name in DATA_FILES:
        digest = sha256((root / name).read_bytes())
        lines.extend(["[[files]]", f'path = "{name}"', f'digest = "sha256:{digest}"', ""])
    (root / "dataset.toml").write_text("\n".join(lines), encoding="utf-8")


def write_docs(root, platform, org, rows):
    page = (TEMPLATES / "README.md").read_text(encoding="utf-8")
    intro = (TEMPLATES / f"{platform}.md").read_text(encoding="utf-8")
    header, download = intro.split("{{download}}")
    body = page.replace("{{platform}}", header.strip()).replace("{{download}}", download.strip())
    body = body.replace("{{org}}", org)
    (root / "README.md").write_text(body, encoding="utf-8")
    sources = (TEMPLATES / "ROM-SOURCES.md").read_text(encoding="utf-8")
    pins = {r["title"]: (r["rom_source"], r["rom_hash"]) for r in rows}
    table = "".join(f"| {title} | {source} | {pin} |\n" for title, (source, pin) in sorted(pins.items()))
    (root / "ROM-SOURCES.md").write_text(sources + table, encoding="utf-8")


def check_existing(root):
    if root.is_symlink() or (root.exists() and not root.is_dir()):
        raise ValueError(f"Invalid release directory: {root}")
    if not root.exists():
        return
    for path in root.iterdir():
        if path.is_file() and path.name in (*DATA_FILES, "README.md", "dataset.toml"):
            continue
        if path.is_dir() and not path.is_symlink() and (path / "task.toml").is_file():
            check_files(path)
            continue
        raise ValueError(f"Refusing to overwrite unrecognized release content: {path}")


def build_release(output, *, org=RELEASE_NAMESPACE, catalog=None, rom_dir=Path("roms")):
    """Stage both distributions before replacing any previously built packages."""
    if not SLUG.fullmatch(org):
        raise ValueError("Use a lowercase Harbor organization slug")
    catalog = Catalog() if catalog is None else catalog
    if not catalog.tasks:
        raise ValueError("Cannot release an empty catalog")
    output.mkdir(parents=True, exist_ok=True)
    for platform in PLATFORMS:
        check_existing(output / platform)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp)
        hub = stage / "harbor-hub"
        hub.mkdir()
        notice = (TEMPLATES / "LICENSE-HEADER.txt").read_text(encoding="utf-8")
        (hub / "LICENSE").write_text(notice + "\n" + LICENSE.read_text(encoding="utf-8"), encoding="utf-8")
        tasks = build_tasks(hub, catalog=catalog, rom_dir=rom_dir, require_all=True)
        rows = [release_task(task, *catalog.tasks[task.name], org) for task in sorted(tasks)]
        if len(rows) != len(catalog.tasks):
            raise ValueError("Release task set differs from the catalog")
        with (hub / "task-index.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        for tool in ("prepare.py", "baselines.py"):
            shutil.copyfile(HERE / tool, hub / tool)
        write_docs(hub, "harbor-hub", org, rows)
        write_manifest(hub, org, rows)
        hf = stage / "huggingface"
        shutil.copytree(hub, hf)
        write_docs(hf, "huggingface", org, rows)
        for platform in PLATFORMS:
            prepare(stage / platform)
        for platform in PLATFORMS:
            target = output / platform
            if target.exists():
                target.rename(stage / f"previous-{platform}")
            (stage / platform).rename(target)
    return len(rows)
