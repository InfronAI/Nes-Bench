---
pretty_name: NES-Bench
license: other
license_name: nes-bench-component-licenses
language:
  - en
size_categories:
  - n<1K
tags:
  - benchmark
  - agent-evaluation
  - game-control
  - nes
  - harbor
configs:
  - config_name: default
    data_files:
      - split: test
        path: task-index.csv
---

# NES-Bench

**Hugging Face dataset · 93 tasks across 54 NES games · Harbor compatible**

NES-Bench tests whether a coding agent can turn emulator observations into a controller that completes a concrete gameplay objective. **All 93 tasks include a pinned ROM and an executable Oracle solution.** Run Harbor's built-in NOP agent to check how the verifier handles a missing submission. No separate cartridge setup is required.

> **Rights notice** — This package contains third-party games. The benchmark's MIT license excludes game content. See [Copyright and third-party rights](#copyright-and-third-party-rights) before use or distribution.

## What makes a task useful

- **Two ways to solve the same episode.** Search for a compact sequence of button holds or implement a live policy that reacts to raw pixels and state. Both face the same start, controls, time budget and scoring code.
- **Game events determine success.** A distance record can earn partial credit. For example, Nova must actually enter the exit, and the Zelda task checks collection of a Triforce piece. The agent can test hypotheses against the local simulator.
- **Reproducible evidence.** A fresh, network-disabled verifier replays only the final controller. The action trace, video, game metrics and versioned score breakdown let readers inspect where two approaches diverged.
- **Separate development and evaluation.** Agents choose their search, training setup, validation tests and checkpoint selection. A training report records these choices. The emulator independently measures the selected submission.

## Task collection

| Game or family | Tasks | What ends a successful episode | ROM source |
| --- | ---: | --- | --- |
| Super Mario Bros. | 32 | Clear each individual stage from 1-1 through 8-4 | Pinned emulator package |
| Super Mario Bros. 3 | 2 | Reach the goal roulette and return to the map alive in 1-1 or 1-2 | Pinned emulator package |
| The Lost Levels | 1 | Reach the flagpole in World 1-1 without losing a life | Pinned emulator package |
| NES Tetris | 4 | Clear 4, 8, 12 or 16 lines in seeded A-Type play | Pinned emulator package |
| From Below | 2 | Clear 4 or 8 lines under Kraken pressure | Community cartridge |
| Concentration Room | 2 | Match all pairs on a 10- or 20-card table | Community cartridge |
| Big City Sliding Blaster | 1 | Destroy all 20 enemies in Stage 1 | Community cartridge |
| Nova the Squirrel | 1 | Traverse both areas of 1-1 and enter the exit | Community cartridge |
| Stable Retro collection | 48 | Complete a stage, round, boss, match or dungeon across 46 games | Local cartridge collection |

The [task index](task-index.csv) lists each directory, goal, start, seed, frame budget, reference duration, score version, task version, ROM and Oracle digests, NOP expectations and package digest. For instance, `mario-1-1` gives 4,800 frames to clear the stage. `tetris-4-lines` gives 2,500 frames with seed 11. `the-legend-of-zelda-dungeon-one-clear` allows 18,000 frames to get the sword, enter the dungeon, defeat Aquamentus and collect the first Triforce piece.

## Run locally

Use Python 3.13 and Docker with Linux containers. Install Harbor with `python -m pip install harbor==0.28.0`. The first image build needs access to the pinned dependencies.

The Dataset Viewer displays the 93 rows of [task-index.csv](task-index.csv) as one `test` split. Each row describes a task. Download the repository to get the build contexts, instructions and verification code. Install the CLI with `python -m pip install huggingface_hub`. Replace the repository ID if you use a mirror.

```bash
hf download InfronAI/Nes-Bench --repo-type dataset --local-dir nes-bench
cd nes-bench
```

Run the checks from the dataset root. Only the first command reads the files without launching Docker.

```bash
python prepare.py --check
harbor run --jobs-dir ../nes-jobs -p ./mario-1-1 -a oracle
harbor run --jobs-dir ../nes-jobs -p ./mario-1-1 -a nop
```

### Reference and empty-submission baselines

| Harbor agent | What it does | Expected verdict |
| --- | --- | --- |
| `oracle` | Runs `solution/solve.sh` to submit the included `solution/actions.json` for the selected case. | `cleared`, `passed=true`, positive reward at the reference frame |
| `nop` | Takes no action and produces no submission. This agent is built into Harbor. | `missing_submission`, `passed=false`, reward 0 and no infrastructure exception |

The in-game `no_op` action holds the controller with all buttons released. A submitted sequence of these actions is a different experiment from the Harbor NOP agent.

To run both baselines and check the recorded verdicts automatically, choose a new results directory. Use the first command for a single task. The second schedules **186 trials** across the entire collection.

```bash
python baselines.py --task tetris-4-lines --jobs-dir ../nes-smoke
python baselines.py --all --jobs-dir ../nes-baselines
```

### Evaluate an agent

Set `AGENT` and `MODEL` to the configured Harbor identifiers. The first command evaluates one task. The second uses the entire directory.

```bash
harbor run --jobs-dir ../nes-jobs -p ./contra-jungle-clear -a "$AGENT" -m "$MODEL"
harbor run --jobs-dir ../nes-jobs -p . -a "$AGENT" -m "$MODEL" -n 2
```

Optionally copy a verified subset with `python prepare.py --task mario-1-1 --task tetris-4-lines --output ../nes-pair`. The copy retains both ROMs and solutions. Keep reference inputs outside the evaluated agent's workspace. For comparable results, disclose any access to the task repository or published solutions. An agent with access to these inputs could replay the answers directly.

## Inside a trial

Each task includes `instruction.md`, `task.toml`, an agent workspace in `environment/` and independent verification code in `tests/`. The agent has 7,200 seconds, one CPU and 2,048 MiB of memory. From `/app`, run `python play.py` to inspect the opening, use `nes.Episode` for repeated experiments and consult the instruction for the game's button names. Each hold lasts 1–60 whole emulator frames.

Submit exactly **one** file under `/logs/artifacts/`.

| File | Contract |
| --- | --- |
| `actions.json` | JSON array of `[action, frames]` pairs, such as `[["no_op", 1]]`. At most 512 KiB. The sum of requested holds must fit the frame budget. |
| `policy.js` | Synchronous `decide(rgb, state)` returns one pair per decision. The RGB input is a row-major 256 × 240 × 3 `Uint8Array` without an overlay. State exposes game-specific observations. Embed weights in the source. |

The QuickJS policy runtime allows 8 MiB of source, a 64 MiB heap, 2 seconds to initialize, 100 ms per decision and 30 CPU seconds across decisions. It has no filesystem or network APIs. Agents that train a model document candidate evaluations and selection in `/logs/agent/process-evaluation.json`.

## Verification and scoring

The separate verifier has 300 seconds, one CPU, 1,024 MiB of memory and no network. It resets the emulator and evaluates one episode from the configured start. Missing or invalid submissions and policy errors score zero. The verifier uses the game state and scoring rules to grade the submission. It never compares the agent's button sequence to the Oracle.

| Score version | Tasks | Normalized reward |
| --- | ---: | --- |
| `objective-v2` | 61 | `0.50 C + 0.35 P + 0.15 E` |
| `mario-weighted-v2` | 32 | `0.50 C + 0.30 P + 0.15 E + 0.05 S / (S + 1000)` |

- `C` is 1 on a clear and 0 otherwise. `P` is 1 on a clear. Otherwise the task adapter measures progress in [0, 1]. Original Mario uses the farthest horizontal distance from the start divided by the reference distance, capped at 1.
- `E` is 0 on unfinished episodes. A clear earns `reference / (reference + elapsed)`, measured in input frames after subtracting any configured opening wait. `S` is the nonnegative in-game score in the original Mario tasks.
- A Tetris clear at its 692-frame reference earns `0.50 + 0.35 + 0.15 × 0.5 = 0.925`. Use `passed` to count clears. A successful episode can score below 1.

Read the trial's `result.json` for `verifier_result.rewards.reward` and `exception_info`. Inspect `verifier/summary.json` for `passed`, `outcome`, `metrics`, `score_version` and `reward_components`. For replayed runs, `verifier/trace.json` records button holds and frame boundaries, and `verifier/replay.mp4` shows the run at 60 fps with a controller overlay.

## Interpreting results

These are fixed-start optimization tasks. A memorized trace can clear a case, so performance alone does not establish generalization to unseen seeds or levels. Report the task subset, versions, agent and model, mean reward, clear rate and infrastructure exceptions separately. Compare runs on matching task and scoring versions. Repeated stages give some games more weight in a task average.

## Copyright and third-party rights

Copyright © 2026 InfronAI for the original NES-Bench code, documentation and project-authored Oracle controllers. The [MIT license](LICENSE) applies only to those components.

Game ROMs, game code, characters, graphics, music, sound, trademarks and other third-party materials belong to their respective rights holders. Their inclusion in this benchmark does not grant a license to reproduce, upload, distribute or sublicense them. No endorsement by or affiliation with the game publishers or rights holders is implied.

Use the included cartridges only where authorized. Before sharing this directory, a task, a container image or a replay, confirm the applicable rights and comply with each component's license, including source and attribution requirements where applicable. A copyright notice alone does not authorize redistribution. See the [cartridge inventory and community notices](ROM-SOURCES.md).
