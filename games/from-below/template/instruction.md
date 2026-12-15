# $title

$goal

From Below is a modern NES falling-block puzzle game where a Kraken attacks from
below the fortress well, periodically pushing garbage rows upward. Clear lines
efficiently while keeping the stack under control. The episode has a
$frame_budget-frame limit and ends upon reaching $target cleared lines or
topping out.

Use `no_op`, `left`, `right`, `down` (soft drop), `hard_drop` (Up, instant drop),
`rotate_cw` (A), or `rotate_ccw` (B). The observation includes the raw 256 × 240
RGB frame plus RAM metrics (`lines`, `score`, `state`, and `progress`). Use
`python play.py` to inspect the opening state and read `/app/CONTROLLER.md` for
the Python API, submission formats, and `objective-v2` reward formula.

Choose your own approach. Search piece placements, build a reactive controller,
or train a live policy from observations. Save a valid baseline early and keep
only your highest-scoring verified submission on disk.

The independent Harbor verifier replays your final candidate from the same
opening and scores objective completion, continuous line progress, and frame
efficiency.
