"""Super Mario Bros. cartridge adapter for the shared NES controller."""

import gym_super_mario_bros  # registers the environments
import gymnasium as gym
from nes_py.wrappers import JoypadSpace

from controller_overlay import BUTTON_BITS

ACTION_BUTTONS = {
    "no_op": ["NOOP"],
    "right": ["right"],
    "right_jump": ["right", "A"],
    "right_run": ["right", "B"],
    "right_run_jump": ["right", "A", "B"],
    "left": ["left"],
    "down": ["down"],
}
ACTION_IDS = {action: index for index, action in enumerate(ACTION_BUTTONS)}
ACTIONS = {action: sum(BUTTON_BITS[button] for button in buttons) for action, buttons in ACTION_BUTTONS.items()}
MASK_TO_ACTION = {mask: action for action, mask in ACTIONS.items()}


class Cartridge:
    """Wrap gym_super_mario_bros behind the shared Cartridge interface."""

    def __init__(self, scenario):
        self.scenario = scenario
        self.env = JoypadSpace(
            gym.make(scenario.get("env_id", f"SuperMarioBros-{scenario['stage']}-v0"), render_mode="rgb_array"),
            list(ACTION_BUTTONS.values()),
        )
        self.buttons = 0
        self.reward = 0.0
        self.terminated = False
        self.truncated = False
        try:
            self.image, self.info = self.env.reset(seed=scenario["seed"])
            self.max_x = int(self.info["x_pos"])
        except BaseException:
            self.env.close()
            raise

    def close(self):
        self.env.close()

    def advance(self, mask):
        action = MASK_TO_ACTION[mask]
        self.image, reward, terminated, truncated, self.info = self.env.step(ACTION_IDS[action])
        self.buttons = mask
        self.reward += float(reward)
        self.max_x = max(self.max_x, int(self.info["x_pos"]))
        self.terminated = terminated
        self.truncated = truncated
        return mask

    def observe(self):
        info = self.info
        if info["flag_get"]:
            reason = "cleared"
        elif info["death"] or info["is_dying"] or info.get("is_dead"):
            reason = "death"
        elif self.truncated or info["timeout"]:
            reason = "timeout"
        elif self.terminated:
            reason = "terminated"
        else:
            reason = None
        state = {
            "stage": self.scenario["stage"],
            "x": int(info["x_pos"]),
            "max_x": self.max_x,
            "score": int(info["score"]),
            "time": int(info["time"]),
            "emulator_reward": self.reward,
        }
        if "coins" in info:
            state["coins"] = int(info["coins"])
        return self.image, state, reason
