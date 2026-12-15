# NES-Bench release candidate

**93 fixed-start tasks · 54 NES games · ROMs included · Oracle and NOP baselines**

An agent studies a game, designs its own experiments, and submits either a sequence of controller inputs or a JavaScript policy that responds to RGB frames and game state. The verifier replays that controller in a separate network-disabled environment. Completion depends on an observed in-game event. Partial progress and completion speed distinguish attempts that would tie under a pass/fail metric.

## Local release directories

| Destination | Directory | Contents |
| --- | --- | --- |
| Harbor Hub, `infronai/nes-bench` | [harbor-hub](harbor-hub/README.md) | Dataset manifest, 93 complete task packages, integrity checks, baselines, component notices and task index |
| Hugging Face, `InfronAI/Nes-Bench` | [huggingface](huggingface/README.md) | The same task packages and supporting files, plus a dataset card that exposes one 93-row `test` split |

Each task includes `environment/game.nes`, `tests/game.nes`, `solution/solve.sh` and `solution/actions.json`. The two cartridges are byte-identical. All 93 tasks can run without a separate ROM import. The initial Docker build still installs pinned dependencies.

**Keep these full packages local until the necessary distribution rights have been confirmed.** See [copyright and third-party rights](#copyright-and-third-party-rights) below. No trial logs or replay videos are included in the two platform directories.

## What the benchmark measures

| Collection | Tasks | Example objectives | Distinct ROMs |
| --- | ---: | --- | ---: |
| Mario platformers | 35 | Clear all 32 original stages individually, two Super Mario Bros. 3 stages and one Lost Levels stage | 3 |
| NES Tetris | 4 | Clear 4, 8, 12 or 16 lines from a seeded start | 1 |
| Community games | 6 | Match cards, manage rising blocks, reach an exit or clear an arena | 4 |
| Stable Retro | 48 | Clear stages, rounds and dungeons, defeat bosses or win matches | 46 |

The [complete task index](huggingface/task-index.csv) records each objective, budget, seed, start state, scoring version, cartridge and Oracle digest, NOP expectations and package digest. The [ROM inventory](harbor-hub/ROM-SOURCES.md) documents the 54 included revisions.

### Why the evaluation is informative

- **Compare planning with feedback control.** A fixed sequence and a live policy face the same start, button vocabulary and frame budget. The benchmark measures optimization on those starts. Generalization requires separate experiments.
- **Inspect the result frame by frame.** Raw policy observations stay free of overlays. The recorded replay displays the controller, while a frame-indexed trace identifies every hold. An evaluator can reproduce a failure or compare routes through a level.
- **Separate evidence from self-reporting.** The agent owns its development tests and candidate selection. Only Harbor's independent final result contributes to the published evaluation.

## Reproduce the two baselines

From either platform directory, use Python 3.13, Harbor 0.28.0 and Docker.

```bash
python prepare.py --check
harbor run --jobs-dir ../nes-jobs -p ./mario-1-1 -a oracle
harbor run --jobs-dir ../nes-jobs -p ./mario-1-1 -a nop
```

- **Oracle** runs the packaged reference controller through the independent verifier. A successful test clears the objective on the reference frame.
- **NOP** uses Harbor's built-in empty agent. It produces no submission. Expect `missing_submission`, `passed=false`, reward 0 and no infrastructure exception. The in-game `no_op` action is a valid controller command with different behavior.

To check both baselines automatically, run `python baselines.py --task tetris-4-lines --jobs-dir ../nes-smoke` with a fresh output path. For all 186 trials, use `--all` in place of `--task tetris-4-lines`.

The Oracle is stored outside both Docker contexts. Keep the complete dataset and solutions out of evaluated agents' workspaces. Report any access to the reference inputs when publishing scores.

## Verify a result

The original 32 Mario stages use `mario-weighted-v2` with 50% completion, 30% progress, 15% efficiency and 5% game score. The other 61 tasks use `objective-v2` with 50% completion, 35% progress and 15% efficiency. Efficiency applies only to clears. Matching the reference duration earns half of its weight.

Read reward and exceptions from the trial's `result.json`. Use `verifier/summary.json` for the clear flag, terminal outcome, score breakdown and game metrics. Examine `verifier/replay.mp4` and `verifier/trace.json` for the episode itself. A valid Tetris clear at the reference speed earns 0.925.

## Rebuild and review

From the project root with Python 3.13, run the following commands after installing the tools in the [preflight guide](../docs/release-preflight.md).

```bash
python -m workbench build-release --rom-dir roms
python -m workbench.check_release
```

The generated task trees are ignored by Git. A fresh checkout needs the source ROMs, pinned emulator packages and the build step. The builder stages both outputs and verifies their digests before replacing existing generated directories. Edit `workbench/templates/` and the source game definitions for future builds.

## Copyright and third-party rights

Copyright © 2026 InfronAI for the original NES-Bench code, documentation and project-authored Oracle controllers. The [MIT license](../LICENSE) applies only to those components.

Game ROMs, game code, characters, graphics, music, sound, trademarks and other third-party materials belong to their respective rights holders. Their inclusion in this benchmark does not grant a license to reproduce, upload, distribute or sublicense them. No endorsement by or affiliation with the game publishers or rights holders is implied.

Use the included cartridges only where authorized. Before sharing this directory, a task, a container image or a replay, confirm the applicable rights and comply with each component's license, including source and attribution requirements where applicable. A copyright notice alone does not authorize redistribution. See the [cartridge inventory and community notices](harbor-hub/ROM-SOURCES.md).

[Local verification report](PREFLIGHT.md) · [Per-task Oracle and NOP checks](verification.csv) · [Publication steps and remaining checks](../docs/release-preflight.md)
