"""Run single-stage Mario variant cartridges for full-stage clear or distance goals."""

from mario_cartridge import ACTIONS, Cartridge as MarioCartridge

__all__ = ["ACTIONS", "Cartridge"]


class Cartridge(MarioCartridge):
    def __init__(self, scenario):
        super().__init__(scenario)
        self.start_x = self.max_x

    def observe(self):
        image, state, outcome = super().observe()
        distance = self.max_x - self.start_x
        target = self.scenario["target"]
        clear_mode = self.scenario.get("clear_mode", "distance")
        progress = min(1.0, distance / target) if target else 0.0
        state.update(distance=distance, target=target, progress=progress)
        if clear_mode == "stage":
            min_dist = self.scenario.get("min_clear_distance", 0)
            if outcome == "cleared" and distance >= min_dist:
                state["progress"] = 1.0
                return image, state, "cleared"
            return image, state, "terminated" if outcome == "cleared" else outcome
        if distance >= target:
            state["progress"] = 1.0
            return image, state, "cleared"
        return image, state, "terminated" if outcome == "cleared" else outcome
