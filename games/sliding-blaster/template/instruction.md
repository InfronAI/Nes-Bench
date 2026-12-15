# $title

$goal

Big City Sliding Blaster is an open-source NES overhead momentum arena shooter
by NovaSquirrel. Rotate your aim, slide across the arena with thrust, collect
ammo crates, dodge incoming fire, and destroy $target enemies before health
drops to 0 or the $frame_budget-frame limit expires.

Use `no_op`, `left` / `right` (rotate aim), `thrust` (A, accelerate forward),
`shoot` (B, fire bullet), or their combinations (`left_thrust`, `right_thrust`,
`left_shoot`, `right_shoot`, `thrust_shoot`, `left_thrust_shoot`,
`right_thrust_shoot`). The observation includes the raw 256 × 240 RGB frame plus
RAM metrics (`enemies_left`, `completed`, `health`, `ammo`, and `progress`).
Read `/app/CONTROLLER.md` for the Python API, submission formats, and
`objective-v2` reward formula.

The independent Harbor verifier replays your final candidate from the same
opening and scores completion, continuous enemy-destruction progress, and frame
efficiency.
