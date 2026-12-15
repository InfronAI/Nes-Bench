# $title

$goal

Concentration Room is an NES memory card-matching puzzle game by Damian Yerrick.
Move the cursor across the 9 × 8 tabletop and flip two face-down cards to reveal
their emblems. Matching pairs are removed from the table; mismatches flip back
and cost sanity points. The episode ends when all cards are cleared, sanity
reaches 0, or the $frame_budget-frame limit expires.

Use `no_op`, `up`, `down`, `left`, `right`, or `flip` (A). The observation
includes the raw 256 × 240 RGB frame plus RAM metrics (`remaining`, `completed`,
`sanity`, `cursor_x`, `cursor_y`, and `progress`). Use `python play.py` to
inspect the opening tabletop and read `/app/CONTROLLER.md` for the Python API,
submission formats, and `objective-v2` reward formula.

The independent Harbor verifier replays your final candidate from the same
opening and scores completion, continuous matched-card progress, and frame
efficiency.
