"""Build standalone Harbor tasks from the selected game definitions."""

import hashlib
import json
from pathlib import Path
from shutil import copy2, copytree, ignore_patterns
from string import Template

from games.catalog import Catalog

from .prepare import ines_payload_sha1

REQUIRED_FIELDS = ("game", "case", "task_id")


def _substitute(text, context, source):
    document = Template(text)
    rendered = document.safe_substitute(context)
    missing = document.pattern.findall(rendered)
    if missing:
        names = sorted({name for _, name, _, _ in missing if name})
        raise ValueError(f"missing template fields in {source}: {', '.join(names)}")
    return rendered


def package_task(game, case, output, *, rom=None):
    template = game.directory / "template"
    task = output / game.task_id(case)
    scenario = game.scenario(case)
    if rom is not None:
        rom_data = rom.read_bytes()
        if ines_payload_sha1(rom_data) not in game.rom_sha1:
            raise ValueError(f"ROM changed before packaging {game.id}: {rom}")
        scenario["rom_sha256"] = hashlib.sha256(rom_data).hexdigest()
    context = scenario | {"game": game.id, "case": case, "task_id": task.name, "title": game.title}
    missing = [field for field in REQUIRED_FIELDS if field not in context]
    if missing:
        raise ValueError(f"scenario for {game.id}/{case} is missing required fields: {', '.join(missing)}")

    ignore = ignore_patterns("__pycache__", "*.pyc", ".DS_Store")
    if game.base_template:
        copytree(game.base_template, task, dirs_exist_ok=True, ignore=ignore)
    if not game.base_template or template.is_dir():
        copytree(template, task, dirs_exist_ok=True, ignore=ignore)
    for name in ("task.toml", "instruction.md"):
        (task / name).write_text(_substitute((task / name).read_text(encoding="utf-8"), context, name),
                                  encoding="utf-8")
    for name in game.scenario_files:
        destination = task / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(scenario, indent=2) + "\n", encoding="utf-8")
    for name, source in (game.files | game.cases[case].get("files", {})).items():
        destination = task / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        copy2(game.directory / _substitute(str(source), context, name), destination)
    if rom is not None:
        for area in ("environment", "tests"):
            (task / area / "game.nes").write_bytes(rom_data)
    return task


def classic_roms(directory):
    """Index iNES files by the headerless SHA-1 used in Stable Retro."""
    if directory is None:
        return {}
    if not directory.is_dir():
        raise ValueError(f"ROM directory does not exist: {directory}")
    by_hash = {}
    for path in sorted(directory.rglob("*")):
        if path.suffix.lower() != ".nes" or not path.is_file():
            continue
        if digest := ines_payload_sha1(path.read_bytes()):
            by_hash.setdefault(digest, path)
    return by_hash


def build_tasks(output, *, games=None, cases=None, catalog=None, rom_dir=None, require_all=False):
    catalog = Catalog() if catalog is None else catalog
    selected_games = catalog.games.keys() if games is None else dict.fromkeys(games)
    if unknown := set(selected_games) - catalog.games.keys():
        raise ValueError(f"unknown games: {', '.join(sorted(unknown))}")
    roms = classic_roms(rom_dir)
    selected_cases = None if cases is None else set(cases)
    ready = {}
    missing_roms = []
    for name in selected_games:
        game = catalog.games[name]
        if require_all and selected_cases is not None and not game.cases.keys() & selected_cases:
            continue
        rom = next((roms[digest] for digest in game.rom_sha1 if digest in roms), None)
        if game.rom_sha1 and rom is None:
            if require_all or games is not None:
                expected = ", ".join(game.rom_sha1)
                missing_roms.append(f"{name} needs a matching .nes file in --rom-dir (payload SHA-1: {expected})")
            continue
        ready[name] = rom
    if missing_roms:
        raise ValueError("\n".join(missing_roms))
    available = {case for game in ready for case in catalog.games[game].cases}
    selected_cases = available if selected_cases is None else selected_cases
    if unknown := selected_cases - available:
        raise ValueError(f"unknown cases for the selected games: {', '.join(sorted(unknown))}")
    return [
        package_task(catalog.games[game], case, output, rom=rom)
        for game, rom in ready.items()
        for case in catalog.games[game].cases
        if case in selected_cases
    ]
