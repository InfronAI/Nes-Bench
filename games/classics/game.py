"""Run a pinned Stable Retro NES integration with a local cartridge."""

import hashlib
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import stable_retro as retro

from controller_overlay import BUTTON_BITS

DIRECTIONS = ("up", "down", "left", "right")
DIAGONALS = ("up_left", "up_right", "down_left", "down_right")
FACE_BUTTONS = ("a", "b", "a_b")
KEYS = {key.lower(): mask for key, mask in BUTTON_BITS.items()}
ACTIONS = {"no_op": 0, "start": KEYS["start"], "select": KEYS["select"]}
for direction in ("", *DIRECTIONS, *DIAGONALS):
    for face in ("", *FACE_BUTTONS):
        name = "_".join(part for part in (direction, face) if part)
        if name:
            ACTIONS[name] = sum(KEYS[key] for key in name.split("_"))

TIERS = {
    "stable": retro.data.Integrations.STABLE,
    "experimental": retro.data.Integrations.EXPERIMENTAL_ONLY,
    "contrib": retro.data.Integrations.CONTRIB_ONLY,
}


def full_frame(image):
    """Fit the core's uncropped framebuffer to the shared preview and policy size."""
    height, width = image.shape[:2]
    if (height, width) == (240, 256):
        return image
    rows, columns = min(height, 240), min(width, 256)
    source_y, source_x = (height - rows) // 2, (width - columns) // 2
    target_y, target_x = (240 - rows) // 2, (256 - columns) // 2
    output = np.zeros((240, 256, 3), dtype=np.uint8)
    output[target_y:target_y + rows, target_x:target_x + columns] = image[
        source_y:source_y + rows, source_x:source_x + columns
    ]
    return output


class Cartridge:
    def __init__(self, scenario):
        self.scenario = scenario
        self.total = self.best = self.progress = 0.0
        self.frame = 0
        self.done = False
        path = Path(__file__).with_name("game.nes")
        if hashlib.sha256(path.read_bytes()).hexdigest() != scenario["rom_sha256"]:
            raise ValueError("cartridge does not match the task's pinned ROM digest")
        self.env = self.open_rom(path)
        try:
            self.env.reset(seed=scenario["seed"])
            self.info = self.env.data.lookup_all()
            self.initial = dict(self.info)
            self.image = full_frame(self.env.em.get_screen())
            self.button_masks = {
                mask: np.array([bool(mask & KEYS.get((button or "").lower(), 0))
                                for button in self.env.buttons], dtype=np.int8)
                for mask in set(ACTIONS.values())
            }
        except BaseException:
            self.close()
            raise

    def open_rom(self, path):
        integration = self.scenario["integration"]
        tier = TIERS[self.scenario["tier"]]
        tiers = retro.data.Integrations.CUSTOM_ONLY | tier
        scenario = self.scenario.get("retro_scenario")
        if scenario:
            scenario = str(path.with_name(scenario))
        with TemporaryDirectory() as directory:
            custom = Path(directory) / integration
            custom.mkdir()
            (custom / "rom.nes").symlink_to(path.resolve())
            kwargs = {}
            if extra_data := self.scenario.get("retro_data"):
                base_path = retro.data.get_file_path(integration, "data.json", inttype=tier)
                merged = json.loads(Path(base_path).read_text(encoding="utf-8")) if base_path else {"info": {}}
                merged.setdefault("info", {}).update(extra_data)
                data_file = custom / "data.json"
                data_file.write_text(json.dumps(merged), encoding="utf-8")
                kwargs["info"] = str(data_file)
            retro.data.Integrations.add_custom_path(directory)
            try:
                return retro.make(
                    integration, state=self.scenario["start_state"], inttype=tiers,
                    scenario=scenario, use_restricted_actions=retro.Actions.ALL, render_mode="rgb_array",
                    **kwargs,
                )
            finally:
                retro.data.Integrations.CUSTOM_PATHS.remove(directory)

    def close(self):
        self.env.close()

    def advance(self, action):
        _, reward, terminated, truncated, self.info = self.env.step(self.button_masks[action])
        self.frame += 1
        self.done = terminated or truncated
        self.image = full_frame(self.env.em.get_screen())
        if not math.isfinite(reward):
            raise RuntimeError("the emulator reported a non-finite scenario reward")
        self.total += float(reward)
        return action

    def _requirements_met(self):
        if self.frame < self.scenario.get("min_clear_frame", 0):
            return False
        for key, rule in self.scenario.get("require_metrics", {}).items():
            current = self.info[key]
            if isinstance(rule, dict):
                if "eq" in rule and current != rule["eq"]:
                    return False
                if "neq" in rule and current == rule["neq"]:
                    return False
                if "gte" in rule and current < rule["gte"]:
                    return False
                if "lte" in rule and current > rule["lte"]:
                    return False
                if "gt" in rule and current <= rule["gt"]:
                    return False
                if "lt" in rule and current >= rule["lt"]:
                    return False
            elif current != rule:
                return False
        return True

    def _progress_value(self, extra):
        mode = self.scenario.get("progress_mode", "gain")
        if mode == "composite":
            now = sum(self.info[k] * w for k, w in extra)
            start = sum(self.initial[k] * w for k, w in extra)
            return now - start
        if mode == "drop":
            return self.initial[extra] - self.info[extra]
        if mode == "value":
            return self.info[extra]
        return self.gain(extra)

    def observe(self):
        metric = self.scenario.get("metric")
        mode = self.scenario.get("metric_mode", "gain")
        target = self.scenario["target"]
        if not metric:
            value = self.total
            self.best = max(self.best, value)
            passed = self.best >= target and self._requirements_met()
            progress = self.best / target if target else 0.0
        elif mode == "gain":
            value = self.gain(metric)
            self.best = max(self.best, value)
            passed = self.best >= target and self._requirements_met()
            progress = self.best / target if target else 0.0
        elif mode == "drop":
            value = self.initial[metric] - self.info[metric]
            self.best = max(self.best, value)
            passed = self.best >= target and self._requirements_met()
            progress = self.best / target if target else 0.0
        elif mode == "value":
            value = self.info[metric]
            self.best = max(self.best, value)
            passed = self.best >= target and self._requirements_met()
            progress = self.best / target if target else 0.0
        elif mode == "eq":
            passed = self.info[metric] == target and self._requirements_met()
            self.best = max(self.best, 1.0 if passed else 0.0)
            progress = 1.0 if passed else 0.0
        elif mode == "lte":
            passed = self.info[metric] <= target and self._requirements_met()
            self.best = max(self.best, 1.0 if passed else 0.0)
            progress = 1.0 if passed else 0.0
        elif mode == "neq":
            passed = self.info[metric] != self.initial[metric] and self._requirements_met()
            self.best = max(self.best, 1.0 if passed else 0.0)
            progress = 1.0 if passed else 0.0
        else:
            raise ValueError(f"unsupported metric_mode: {mode}")

        if extra := self.scenario.get("progress_metric"):
            progress = max(progress, self._progress_value(extra) / self.scenario["progress_target"])
        self.progress = 1.0 if passed else min(1.0, max(self.progress, progress))
        metrics = {**self.info, "scenario_return": self.total, "objective_value": self.best,
                   "objective_target": target, "progress": self.progress}
        return self.image, metrics, "cleared" if passed else "terminated" if self.done else None

    def gain(self, key):
        return self.info[key] - self.initial[key]
