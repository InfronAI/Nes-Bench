"""Frame-budgeted controller for a game-specific NES adapter."""

import json
import os
import stat
from pathlib import Path

from controller_overlay import controller_frame
from game import ACTIONS, Cartridge

MAX_HOLD = 60
MAX_SUBMISSION_BYTES = 512 * 1024
SUBMISSION = Path("/logs/artifacts/actions.json")


class InvalidActions(ValueError):
    pass


def validate_hold(action, frames):
    if not isinstance(action, str) or action not in ACTIONS:
        raise InvalidActions("unknown action")
    if type(frames) is not int or not 1 <= frames <= MAX_HOLD:
        raise InvalidActions(f"hold must be an integer from 1 to {MAX_HOLD}")


def read_submission(path, max_bytes):
    # Treat the submission as bounded data, including when it is a special file.
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as source:
        if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
            raise ValueError(f"{path.name} must be a regular file")
        payload = source.read(max_bytes + 1)
    if len(payload) > max_bytes:
        raise ValueError(f"{path.name} exceeds {max_bytes} bytes")
    return payload


def read_actions(path, frame_budget):
    payload = read_submission(Path(path), MAX_SUBMISSION_BYTES)
    try:
        actions = json.loads(payload)
    except (ValueError, RecursionError) as error:
        raise InvalidActions("actions.json must contain valid JSON") from error
    if not isinstance(actions, list) or len(actions) > frame_budget:
        raise InvalidActions("expected an array of [action, frames] pairs within the frame budget")
    requested = 0
    for index, hold in enumerate(actions, 1):
        if not isinstance(hold, list) or len(hold) != 2:
            raise InvalidActions(f"entry {index} must be [action, frames]")
        try:
            validate_hold(*hold)
        except InvalidActions as error:
            raise InvalidActions(f"entry {index}: {error}") from error
        requested += hold[1]
    if requested > frame_budget:
        raise InvalidActions(f"submitted holds exceed the {frame_budget}-frame budget")
    return actions


class Episode:
    """Run one cartridge episode from its configured start."""

    def __init__(self, scenario=None, *, on_frame=None, overlay=False):
        self.scenario = scenario if scenario is not None else load_scenario()
        self.cartridge = Cartridge(self.scenario)
        self.frame = 0
        self.reason = None
        self.on_frame = on_frame
        self.overlay = overlay
        self.buttons = 0
        self.observe()
        self.emit_frame()
        start_delay = self.scenario.get("start_delay", 0)
        while self.frame < start_delay and not self.reason:
            self.step("no_op", min(MAX_HOLD, start_delay - self.frame))

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.cartridge.close()

    def emit_frame(self):
        if self.on_frame:
            image = controller_frame(self.image, self.buttons) if self.overlay else self.image
            self.on_frame(self.frame, image)

    def observe(self):
        self.image, state, reason = self.cartridge.observe()
        budget = self.scenario["frame_budget"] + self.scenario.get("start_delay", 0)
        self.reason = reason or ("frame_limit" if self.frame >= budget else None)
        self.state = {**state, "frame": self.frame, "outcome": self.reason, "done": self.reason is not None}

    def step(self, action, frames=1):
        validate_hold(action, frames)
        for _ in range(frames):
            if self.reason:
                break
            self.buttons = self.cartridge.advance(ACTIONS[action])
            self.frame += 1
            self.observe()
            self.emit_frame()
        return self.image, self.state


def load_scenario():
    return json.loads(Path(__file__).with_name("scenario.json").read_text())
