"""Audit both complete release directories locally using Harbor and Hugging Face tooling."""

import argparse
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from harbor.agents.nop import NopAgent
from harbor.models.dataset.manifest import DatasetManifest
from harbor.models.task.config import TaskConfig
from harbor.publisher.packager import Packager
from huggingface_hub import DatasetCard

from games.catalog import Catalog
from .prepare import prepare, read_index
from .release import DATA_FILES, PLATFORMS, check_cartridge, check_files


def check_platform(root, catalog):
    manifest = DatasetManifest.from_toml_file(root / "dataset.toml")
    rows = read_index(root)
    expected = set(catalog.tasks) | set(DATA_FILES) | {"README.md", "dataset.toml"}
    if root.is_symlink() or {p.name for p in root.iterdir()} != expected:
        raise ValueError(f"Unexpected or missing entries in {root}")
    if {row["path"] for row in rows} != set(catalog.tasks):
        raise ValueError(f"Task index disagrees with catalog in {root}")
    if {ref.path for ref in manifest.files} != set(DATA_FILES):
        raise ValueError(f"Dataset files disagree with manifest in {root}")
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Found a symbolic link: {path}")
        if not path.is_file() or path.name == "game.nes":
            continue
        if re.search(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", path.read_text(encoding="utf-8")):
            raise ValueError(f"Review non-English content in {path}")
    prepare(root)
    for row in rows:
        path = root / row["path"]
        game, case = catalog.tasks[path.name]
        check_files(path)
        source = check_cartridge(game, (path / "tests/game.nes").read_bytes())
        if (row["nop_agent"] != NopAgent.name() or row["nop_expected_outcome"] != "missing_submission"
                or row["nop_expected_reward"] != "0"):
            raise ValueError(f"Invalid NOP baseline for {path}")
        if row["oracle_path"] != f"{path.name}/solution/solve.sh":
            raise ValueError(f"Invalid Oracle path for {path}")
        config = TaskConfig.model_validate_toml((path / "task.toml").read_text(encoding="utf-8"))
        if (config.task.name != f"{manifest.dataset.org}/{path.name}"
                or row["game"] != game.id or row["case"] != case or row["rom_source"] != source):
            raise ValueError(f"Metadata mismatch for {path}")
        digest, files = Packager.compute_content_hash(path)
        if "sha256:" + digest != row["digest"] or len(files) != sum(p.is_file() for p in path.rglob("*")):
            raise ValueError(f"Harbor would publish different task contents for {path}")
    harbor = Path(sys.executable).with_name("harbor")
    lint = subprocess.run([harbor, "lint", "--select", "ALL", "--json",
                           *(root / row["path"] for row in rows)], capture_output=True, text=True)
    if lint.returncode or lint.stdout.strip() != "[]":
        raise ValueError(f"Harbor lint failed for {root}\n{lint.stdout}\n{lint.stderr}")
    print(f"{root.name} verified {len(rows)} tasks, {dict(Counter(r['rom_source'] for r in rows))}")
    readme = (root / "README.md").read_text(encoding="utf-8")
    for required in ("Copyright", "-a oracle", "-a nop", "ROM-SOURCES.md"):
        if required not in readme:
            raise ValueError(f"Missing {required} in {root}/README.md")
    return manifest.compute_content_hash()


def check_release(output):
    catalog = Catalog()
    hashes = [check_platform(output / name, catalog) for name in PLATFORMS]
    if len(set(hashes)) != 1:
        raise ValueError("Platform contents differ")
    card = DatasetCard.load(output / "huggingface/README.md")
    config = [{"config_name": "default", "data_files": [{"split": "test", "path": "task-index.csv"}]}]
    if card.data.get("configs") != config or card.data.get("language") != ["en"]:
        raise ValueError("Check the Hugging Face card configuration and language")
    if card.data.get("license") != "other" or not card.data.get("license_name"):
        raise ValueError("The dataset contains separately licensed components")
    print(f"Harbor dataset content hash: sha256:{hashes[0]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("release"))
    try:
        check_release(parser.parse_args().output)
    except (ValueError, OSError) as error:
        parser.error(str(error))
