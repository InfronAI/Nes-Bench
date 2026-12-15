"""Render a submitted action prefix from the task's fixed start."""

import argparse
import json

from PIL import Image

from controller_overlay import controller_frame
from nes import Episode, load_scenario, read_actions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--actions", help="JSON file of [action, frames] pairs")
    parser.add_argument("--png", default="/tmp/game.png", help="output image path")
    parser.add_argument("--raw", action="store_true", help="omit the controller display")
    args = parser.parse_args()
    scenario = load_scenario()
    try:
        actions = read_actions(args.actions, scenario["frame_budget"]) if args.actions else []
    except (ValueError, OSError) as error:
        parser.error(str(error))
    with Episode(scenario) as game:
        for action, frames in actions:
            _, state = game.step(action, frames)
            if state["done"]:
                break
        image = Image.fromarray(game.image) if args.raw else controller_frame(game.image, game.buttons)
        image.save(args.png)
        print(json.dumps(game.state))


if __name__ == "__main__":
    main()
