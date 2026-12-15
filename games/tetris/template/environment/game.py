"""Adapter for Nintendo's NES Tetris cartridge via gym-tetris."""

import gym_tetris

ACTIONS = {"no_op": 0, "left": 64, "right": 128, "down": 32, "rotate_cw": 1, "rotate_ccw": 2}


class Cartridge:
    def __init__(self, scenario):
        self.env = gym_tetris.TetrisEnv(
            b_type=False, reward_score=False, reward_lines=False, penalize_height=False,
            render_mode="rgb_array",
        )
        self.target = scenario["target_lines"]
        try:
            self.image, self.info = self.env.reset(seed=scenario["seed"])
        except BaseException:
            self.env.close()
            raise
        self.lost = False

    def close(self):
        self.env.close()

    def advance(self, action):
        self.image, _, terminated, truncated, self.info = self.env.step(action)
        self.lost = terminated or truncated
        return action

    def observe(self):
        lines = int(self.info["number_of_lines"])
        cleared = lines >= self.target
        reason = "cleared" if cleared else "top_out" if self.lost else None
        state = {
            "lines": lines, "target_lines": self.target, "score": int(self.info["score"]),
            "board_height": int(self.info["board_height"]),
            "current_piece": self.info["current_piece"], "next_piece": self.info["next_piece"],
            "progress": min(1.0, lines / self.target),
        }
        return self.image, state, reason
