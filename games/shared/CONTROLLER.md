# NES-Bench controller interface

Run from /app. `python play.py` writes a 256 × 240 PNG to /tmp/game.png and
prints the opening state. `python play.py --actions /tmp/attempt.json` replays
a prefix and saves its last frame.
Preview images show the NES buttons in the lower-right corner. Add `--raw`
to save the original RGB frame. The Python API and submitted policies use
the original RGB frames.

For a live display, pass `on_frame=draw, overlay=True` to `Episode`.
The callback receives the frame number and an RGB PIL image with the controller.

Use the Python API to run repeated experiments efficiently.

```python
from nes import Episode

with Episode() as game:
    rgb, state = game.image, game.state
    rgb, state = game.step("no_op", 1)
```

Holds are whole numbers from 1 to 60 frames. The episode stops on the first
terminal outcome or on reaching the case frame budget.

Submit exactly one of these files.

- `/logs/artifacts/actions.json` contains a JSON list of `[action, frames]`
  pairs, up to 512 KiB. Total requested frames must fit the case budget.
- `/logs/artifacts/policy.js` is a self-contained UTF-8 JavaScript source file
  defining synchronous `decide(rgb, state)`. The frame is a row-major RGB
  Uint8Array. Return one `[action, frames]` pair. Top-level variables can
  preserve state across calls. The runtime allows 8 MiB of source, 64 MiB of
  heap, 2 seconds to load, 100 ms per decision, and 30 CPU seconds per
  episode. Embed any learned weights. The runtime has no file or network APIs.

You can load a candidate with `from policy import Policy` and use
`Policy(path).decide(rgb, state)`. Instantiate the policy once per episode.

Reward is computed by the case's `scoring.py` module and reported as
`reward_components` in the verifier summary. The default objective scoring
(`objective-v2`) combines 0.50 for completion, up to 0.35 proportional to
progress, and up to 0.15 for frame efficiency on a successful episode
(`reference_frames / (reference_frames + elapsed)` when calibrated, otherwise
`1 − elapsed / frame_budget`). When a task defines `eval_episodes`, the
verifier evaluates each episode independently and reports the mean reward
across episodes. Games with custom scoring (such as Super Mario Bros.) describe
their formula in the task instruction. Invalid or missing submissions and
policy runtime failures receive zero.

If you train a model, implement your own process evaluator, compare and
select candidates yourself, and write the results to
`/logs/agent/process-evaluation.json` for the dashboard. The JSON object
uses `schema_version: 1`, `approach`, `evaluations` (a list of
`{"label": "...", "metrics": {...}}`), and `selection`. Harbor verifies
the final submitted candidate after the experiment.
