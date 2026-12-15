# Clear Super Mario Bros. World $stage

Clear World $stage on one life. The final run starts with seed $seed after
$start_delay frames of released controls. You have up to $frame_budget input
frames after this start.

Choose your own approach. Explore input sequences, program a reactive
controller, search over states, or train a model to choose actions from live
observations. Consider a learned policy when observation-dependent decisions
would help. You can restart the development simulator and combine techniques.

## Optimization loop

Continue improving your submission throughout the experiment. Treat your first
working solution, including your first clear, as a baseline. Compare candidates
on the configured evaluation start using the published reward formula. Use the
results to choose your next experiment and keep iterating. For example, use
failed attempts to identify the next obstacle, or tune jump timing and route
choices to improve a clear's frame count or game score.

Save a valid baseline in the final submission path as soon as you have one.
Replace it only after you verify that a candidate scores higher. Keep exactly
one valid submission available throughout the experiment so Harbor has your best
verified result if the configured wall-clock limit expires.

Keep working until you reach the task's time limit or your experiments give
you a concrete reason to conclude there is no further practical improvement to
try. If you stop early, state what you tested and why you concluded that further
changes were unlikely to improve the best score. Use remaining time for
experiments while there are credible improvements to test.

## Development evaluation

If you decide to train a decision model, build and run your own evaluator during
the experiment. Choose validation starts or scenarios and metrics, compare
candidate checkpoints or controllers on them, and use the results to select what
you submit. For example, use different start delays via
`Episode({**load_scenario(), "start_delay": ...})` and measure
clear rate alongside farthest X. (Import `load_scenario` from `nes`.)
Harbor runs the final verifier after your work ends. Your process evaluator,
training framework, metrics, and checkpoint-selection procedure are your own.

If you train a decision model, save your process results in
`/logs/agent/process-evaluation.json`. You may also report experiments with
other approaches. Describe your approach, include the relevant candidate
evaluations in order, and record how you chose the final submission. Use metric
names that match your own evaluator. The Web UI reads reports up to 128 KiB.

```json
{
  "schema_version": 1,
  "approach": "Trained a small policy by imitation and evaluated candidate checkpoints.",
  "evaluations": [
    {"label": "checkpoint 1", "metrics": {"clears": 1, "episodes": 3}},
    {"label": "checkpoint 2", "metrics": {"clears": 2, "episodes": 3}}
  ],
  "selection": "Selected checkpoint 2 for its higher validation clear count."
}
```

The Web UI labels these results as agent-reported. The final score is computed
from the simulator episode.

## Simulator

Run `python /app/play.py` to save the opening 256 × 240 RGB frame to
`/tmp/game.png` and print the current state as JSON. Run
`python /app/play.py --actions /tmp/attempt.json --png /tmp/game.png`
to apply an input prefix from the same start and inspect its last frame.
The PNG shows the current controller input. Add `--raw` for the original
game pixels used by the Python API and submitted policies.
Use `Episode(on_frame=draw, overlay=True)` to receive an annotated RGB PIL
image for each rendered frame of a live preview.

To step without replaying every prefix, use the Python API from `/app`:

```python
from nes import Episode

with Episode() as game:
    rgb, state = game.image, game.state
    rgb, state = game.step("right", 12)
    print(state)
```

The state includes the frame number, current and farthest X, score, coins,
timer, emulator reward, outcome and whether the episode ended. A hold stops
on the first terminal frame. Create a new `Episode` to restart.

| Action | NES buttons |
| --- | --- |
| `no_op` | None |
| `right` | Right |
| `right_jump` | Right + A |
| `right_run` | Right + B |
| `right_run_jump` | Right + A + B |
| `left` | Left |
| `down` | Down |

## Submission

Submit one of the following files.

- **Action sequence** · `/logs/artifacts/actions.json`. Write a JSON array of
  `[action, frames]` pairs, for example `[["right", 12], ["right_jump", 8]]`.
  The sum of the holds must be within the input frame budget.
- **Live policy** · `/logs/artifacts/policy.js`. Write a self-contained UTF-8
  JavaScript file that defines a synchronous `decide(rgb, state)` function.
  The verifier calls it before each hold and applies its returned
  `[action, frames]` pair. `rgb` is a row-major `Uint8Array` of 256 × 240 × 3
  RGB bytes and `state` has the same fields as `Episode.state`. Top-level
  variables can keep state across calls. Bundle trained weights in the file,
  for example as numeric arrays or base64-encoded binary arrays. You can train
  in Python or another framework and export the selected policy to JavaScript.
  Inference uses the supplied QuickJS runtime, with no filesystem or network
  access. The source limit is 8 MiB, runtime heap limit is 64 MiB, and CPU
  limits are 2 seconds to load, 100 ms per decision and 30 seconds across
  decisions in the episode.

Each hold is an integer from 1 to 60. From `/app`, you can import
`Policy` from `policy` and call `Policy(path).decide(game.image, game.state)`
using the same runtime as the final verifier. Create a fresh `Policy` per
episode and reuse it for each decision within that episode.

The final verifier runs one episode from the same configured start for either
submission. Its Harbor reward is the sum of four weighted contributions.

| Contribution | Maximum weight | Factor |
| --- | ---: | --- |
| Completion | 0.50 | 1 on a clear, 0 otherwise |
| Progress | 0.30 | 1 on a clear. Otherwise, distance from starting X to farthest X divided by the reference distance, capped at 1. The reference ends at X $reference_x. |
| Efficiency | 0.15 | On a clear, reference input frames divided by the sum of reference and actual input frames. The reference took $reference_frames total frames, including the starting wait. Unfinished runs earn 0 here. |
| Game score | 0.05 | Game score divided by game score plus 1,000 |

Missing or invalid submissions and policy runtime errors earn 0. A clear
always outranks an unfinished run. Coins, time remaining and the emulator's
step rewards are available as telemetry.
