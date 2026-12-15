# Clear $target_lines lines in NES Tetris

Play the original NES Tetris in A-Type from seed $seed. Clear at least
$target_lines lines before topping out or using $frame_budget frames.
A simultaneous clear can take the line count past the goal.

Use `no_op`, `left`, `right`, `down` (soft drop), `rotate_cw`, or
`rotate_ccw`. The observation includes the RGB frame, current and next
piece, stack height, lines cleared, and game score. Read
`/app/CONTROLLER.md` for the Python API, submission formats, and reward.

Choose your approach. Search placements or input sequences, build a reactive
controller, or train a policy on observations if adaptive play helps. Combine
techniques freely. If you train a policy, build and run your own process
evaluator to compare candidates and select a checkpoint.

Save a valid baseline early. Keep comparing candidate scripts or live
policies and replace the submission only after verifying a higher reward.
Treat the first line target completion as a baseline for improving speed.
Keep optimizing until you have concrete evidence that no practical
improvement remains or the Harbor experiment time limit expires. Keep the
best verified submission on disk during the experiment, and explain the
evidence if stopping early.
