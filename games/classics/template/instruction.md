# $title

$goal

The emulator starts from the Stable Retro save state `$start_state` in the
`$integration` integration. The final episode has a $frame_budget-frame limit.
The environment exposes the full NES RGB frame and the integration's state values.
Use `python play.py` to inspect the opening. From `/app`, import `ACTIONS`
from `game` to see the allowed controller actions. Combo names combine the
buttons they list. Holds are measured in emulator frames.

Choose your own approach. Search controller inputs, write a reactive controller,
or train a policy from live observations. Combine techniques if useful. If you
train a policy, build and run your own evaluator to compare candidates and
select a checkpoint. See `/app/CONTROLLER.md` for the interface, development
report, and final submission formats.

Save a valid baseline early. Compare candidates against the published objective
and keep the best verified submission on disk. Continue improving it until the
experiment time limit expires or your results give concrete evidence that no
practical improvement remains.

The independent Harbor verifier replays your final candidate from the same
opening and scores objective completion, partial progress, and frame efficiency.
