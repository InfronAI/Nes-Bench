"""Discover NES game definitions and resolve Harbor task names."""

import json
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

GAMES = Path(__file__).resolve().parent
NAMESPACE = "nes-bench"
RELEASE_NAMESPACE = "infronai"
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


@dataclass(frozen=True)
class Game:
    id: str
    directory: Path
    title: str
    defaults: dict
    cases: dict
    scenario_files: tuple
    files: dict
    base_template: Path | None = None
    rom_sha1: tuple[str, ...] = ()
    packaged_rom: dict | None = None

    def task_id(self, case):
        return f"{self.id}-{case}"

    def scenario(self, case):
        return {"game": self.id, "case": case} | self.defaults | self.cases[case].get("scenario", {})


class Catalog:
    def __init__(self, root=GAMES):
        self.games = {}
        self.tasks = {}
        for manifest in sorted(root.glob("*/game.toml")):
            directory = manifest.parent
            game_id = directory.name
            config = tomllib.loads(manifest.read_text(encoding="utf-8"))
            base = directory / config["extends"] if "extends" in config else None
            shared = tomllib.loads((base / "game.toml").read_text(encoding="utf-8")) if base else {}
            files = {name: Path(config["extends"]) / source for name, source in shared.get("files", {}).items()}
            cases = json.loads((directory / "cases.json").read_text(encoding="utf-8"))
            game = Game(
                game_id, directory, config["title"], shared.get("defaults", {}) | config.get("defaults", {}),
                cases, tuple(config.get("scenario_files", shared.get("scenario_files", ()))),
                files | config.get("files", {}), base / "template" if base else None,
                packaged_rom=config.get("packaged_rom"),
            )
            self.add(game)

        classics = root / "classics"
        index = classics / "catalog.json"
        if index.is_file():
            bundle = json.loads(index.read_text(encoding="utf-8"))
            template = tomllib.loads((classics / "game-template.toml").read_text(encoding="utf-8"))
            for game_id, entry in bundle["games"].items():
                for case, config in entry["cases"].items():
                    oracle = Path("oracles") / f"{game_id}-{case}.json"
                    if (classics / oracle).is_file():
                        config["files"] = {
                            "solution/solve.sh": "../shared/solve.sh",
                            "solution/actions.json": str(oracle),
                        } | config.get("files", {})
                self.add(Game(
                    game_id, classics, entry["title"],
                    {"seed": 0, "integration": entry["integration"], "tier": entry["tier"],
                     "start_state": entry["start_state"], "task_version": "3.0.0"},
                    entry["cases"],
                    tuple(template["scenario_files"]), template["files"], rom_sha1=tuple(entry["rom_sha1"]),
                ))

    def add(self, game):
        if not SLUG.fullmatch(game.id) or any(not SLUG.fullmatch(case) for case in game.cases):
            raise ValueError(f"invalid game or case ID in {game.directory}")
        if game.id in self.games:
            raise ValueError(f"duplicate game ID: {game.id}")
        self.games[game.id] = game
        for case in game.cases:
            task = game.task_id(case)
            if task in self.tasks:
                raise ValueError(f"duplicate Harbor task ID: {task}")
            self.tasks[task] = (game, case)

    def resolve(self, task_name):
        qualified_name = task_name.split("@", 1)[0]
        namespace, separator, name = qualified_name.partition("/")
        if separator and namespace not in (NAMESPACE, RELEASE_NAMESPACE):
            return None
        return self.tasks.get(name if separator else namespace)
