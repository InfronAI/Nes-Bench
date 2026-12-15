# $title

$goal

Nova the Squirrel is an open-source NES action-platformer by NovaSquirrel
inspired by Super Mario Bros. 3 and Kirby Super Star. Enter the Exit door before health
reaches 0 or the $frame_budget-frame limit expires. Horizontal tile column
$target is the reference for partial progress. Entering the door is required
for a clear.

Use `no_op`, `left`, `right`, `up`, `down`, `jump` (A), `ability` (B),
`right_jump`, `left_jump`, `right_ability`, or `right_jump_ability`. The
observation includes the raw 256 × 240 RGB frame plus RAM metrics (`x`, `y`,
`health`, and `progress`). Use `python play.py` to inspect the opening and read
`/app/CONTROLLER.md` for the Python API, submission formats, and `objective-v2`
reward formula.

The independent Harbor verifier replays your final candidate from the same
opening and scores completion, continuous horizontal tile progress, and frame
efficiency.
