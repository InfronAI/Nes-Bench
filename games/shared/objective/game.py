"""Read objective progress from a cartridge's original NES RAM."""

import json
from pathlib import Path

from nes_py import NESEnv

HERE = Path(__file__).parent
ACTIONS = json.loads((HERE / "scenario.json").read_text())["actions"]


def read_metric(ram, source):
    if isinstance(source, int):
        if not 0 <= source < len(ram):
            raise ValueError(f"RAM address {source} is out of range for {len(ram)}-byte RAM")
        return int(ram[source])
    addr, kind, size = source
    if not 0 <= addr < len(ram) or addr + size > len(ram):
        raise ValueError(f"RAM range [{addr}:{addr + size}] is out of range for {len(ram)}-byte RAM")
    values = [int(byte) for byte in ram[addr:addr + size]]
    if kind == "decimal":
        return int("".join(str(value) for value in values))
    if kind == "decimal_le":
        return sum(value * (10 ** index) for index, value in enumerate(values))
    if kind == "little_endian":
        return int.from_bytes(bytes(values), "little")
    if kind == "half_byte_count":
        return values[0] // 2
    if kind == "max_tile":
        exponent = max(value & 15 for value in values)
        return (1 << exponent) if exponent else 0
    if kind == "nonzero_count":
        return sum(1 for value in values if value != 0)
    raise ValueError(f"unsupported RAM metric encoding {kind}")


class Cartridge:
    def __init__(self, scenario):
        self.scenario = scenario
        self.env = NESEnv(str(HERE / "game.nes"), render_mode="rgb_array")
        self.high_water = 0
        try:
            self.image, _ = self.env.reset(seed=scenario["seed"])
            for mask, frames in scenario["boot"]:
                for _ in range(frames):
                    self.advance(mask)
            if "ready" in scenario and not self.matches(scenario["ready"]):
                raise RuntimeError("cartridge did not reach its configured starting state")
        except BaseException:
            self.env.close()
            raise

    def close(self):
        self.env.close()

    def advance(self, action):
        self.image, *_ = self.env.step(action)
        return action

    def matches(self, condition):
        address, value = condition
        return int(self.env.ram[address]) == value

    def observe(self):
        scenario = self.scenario
        state = {key: read_metric(self.env.ram, source) for key, source in scenario["metrics"].items()}
        value = state[scenario["objective"]]
        if "objective_start" in scenario:
            value = scenario["objective_start"] - value
            state["completed"] = value
        self.high_water = max(self.high_water, value)
        target = scenario["target"]
        if "clear_condition" in scenario:
            cleared = self.matches(scenario["clear_condition"])
        else:
            cleared = self.high_water >= target
        loss = scenario.get("loss")
        reason = "cleared" if cleared else "death" if loss and self.matches(loss) else None
        progress = 1.0 if cleared else min(1.0, self.high_water / target) if target else 0.0
        state.update(target=target, progress=progress)
        return self.image, state, reason
