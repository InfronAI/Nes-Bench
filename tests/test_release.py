import json
import shutil
import tempfile
import tomllib
import unittest
from collections import Counter
from dataclasses import replace
from pathlib import Path

from games.catalog import Catalog, GAMES
from workbench.prepare import ines_payload_sha1, prepare, read_index, sha256
from workbench.release import PLATFORMS, build_release


class ReleaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.root = Path(temporary.name)
        cls.release = cls.root / "release"
        cls.roms = cls.root / "roms"
        cls.roms.mkdir()
        # Test release assembly without requiring the developer's commercial ROM collection.
        cls.catalog = Catalog(cls.root / "empty")
        for game in Catalog().games.values():
            if game.rom_sha1:
                fixture = b"NES\x1a" + bytes(12) + game.id.encode()
                (cls.roms / f"{game.id}.NES").write_bytes(fixture)
                game = replace(game, rom_sha1=(ines_payload_sha1(fixture),))
            cls.catalog.add(game)
        build_release(cls.release, org="test-org", catalog=cls.catalog, rom_dir=cls.roms)
        cls.hub = cls.release / "harbor-hub"
        cls.hf = cls.release / "huggingface"

    def test_platforms_share_the_catalog_and_baselines(self):
        rows = read_index(self.hub)
        self.assertEqual(rows, read_index(self.hf))
        self.assertEqual({r["path"] for r in rows}, self.catalog.tasks.keys())
        self.assertEqual(Counter(r["rom_source"] for r in rows), {
            "gym-super-mario-bros": 35, "gym-tetris": 4, "community": 6, "stable-retro": 48,
        })
        self.assertEqual(Counter(r["score_version"] for r in rows), {"objective-v2": 61, "mario-weighted-v2": 32})
        self.assertIn("path: task-index.csv", (self.hf / "README.md").read_text())
        self.assertIn("license: other", (self.hf / "README.md").read_text())
        for platform in PLATFORMS:
            root = self.release / platform
            manifest = tomllib.loads((root / "dataset.toml").read_text())
            self.assertEqual(manifest["dataset"]["name"], "test-org/nes-bench")
            self.assertEqual(prepare(root), 93)
            self.assertEqual(len(list(root.rglob("game.nes"))), 186)
            self.assertEqual(len(list(root.rglob("solution/solve.sh"))), 93)
            for row in rows:
                task = root / row["path"]
                config = tomllib.loads((task / "task.toml").read_text())
                self.assertEqual(config["task"]["name"], "test-org/" + task.name)
                self.assertEqual(config["agent"]["user"], "agent")
                self.assertEqual(config["verifier"]["environment"]["network_mode"], "no-network")
                self.assertTrue((root / row["oracle_path"]).is_file())
                self.assertEqual(row["nop_agent"], "nop")
                self.assertEqual(row["nop_expected_reward"], "0")
                self.assertEqual(row["nop_expected_outcome"], "missing_submission")
                for area in ("environment", "tests"):
                    context = task / area
                    dockerfile = (context / "Dockerfile").read_text()
                    self.assertRegex(dockerfile, r"^FROM [^ ]+@sha256:[0-9a-f]{64}\n")
                    self.assertIn(row["rom_hash"].split(":")[1], dockerfile)
                    self.assertFalse((context / "actions.json").exists())
                    self.assertFalse((context / "solution").exists())

    def test_selected_copies_are_ready_without_a_rom_directory(self):
        task = "sliding-blaster-stage-1-clear"
        classic = "contra-jungle-clear"
        output = self.root / "selected"
        with self.assertRaisesRegex(ValueError, "outside"):
            prepare(self.hub, self.hub / "private", tasks=[task])
        self.assertEqual(prepare(self.hub, output, tasks=[task, classic]), 2)
        for area in ("environment", "tests"):
            self.assertEqual((output / task / area / "game.nes").read_bytes(),
                             (GAMES / "sliding-blaster/game.nes").read_bytes())
            context = output / classic / area
            self.assertEqual(json.loads((context / "scenario.json").read_text())["rom_sha256"],
                             sha256((context / "game.nes").read_bytes()))
        self.assertTrue((output / classic / "solution/actions.json").is_file())

    def test_missing_cartridge_keeps_previous_build(self):
        empty = self.root / "missing"
        empty.mkdir()
        with self.assertRaisesRegex(ValueError, "needs a matching"):
            build_release(self.release, catalog=self.catalog, rom_dir=empty)
        self.assertEqual(prepare(self.hub), 93)

    def test_tampering_and_unrelated_files_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "harbor-hub"
            target.mkdir()
            name = "mario-1-1"
            shutil.copytree(self.hub / name, target / name)
            shutil.copyfile(self.hub / "task-index.csv", target / "task-index.csv")
            self.assertEqual(prepare(target, tasks=[name]), 1)
            for path in ("tests/game.nes", "environment/game.nes", "solution/actions.json", "solution/solve.sh"):
                src = target / name / path
                src.write_bytes(b"Edited")
                with self.assertRaisesRegex(ValueError, "digest mismatch"):
                    prepare(target, tasks=[name])
                shutil.copyfile(self.hub / name / path, src)
            extra = target / name / "solution/private.txt"
            extra.write_text("Unrelated")
            with self.assertRaisesRegex(ValueError, "Unexpected release file"):
                build_release(root, catalog=self.catalog, rom_dir=self.roms)
            self.assertTrue(extra.exists())
