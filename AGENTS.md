# NES-Bench contributor guide

## Repository layout

- `games/<game-id>/` owns that game's simulator, dependencies, controls, grading, scenarios, and Oracle inputs. The catalog discovers `game.toml` and `cases.json`. Add a new game definition here.
- `games/shared/` provides reusable controller and verifier files. Map the files a game uses into its task via the manifest so the generated task carries them in its build contexts.
- `workbench/` prepares game cases and packages their standalone Harbor tasks. `webui/` reads Harbor results and serves the dashboard. Use English in all project documentation, code, comments, prompts, and interface text.
- `tasks/` and `jobs/` are generated local outputs. Edit the source game files, then rebuild with `python -m workbench build-tasks --rom-dir roms --require-all`. Each generated task carries its own Harbor build contexts and can run independently.

## Distribution

- Build the two platform directories with `python -m workbench build-release` and audit them with `python -m workbench.check_release`. The builder renders both platform READMEs from `workbench/templates/`.
- Use `nes-bench/` for local tasks and the configured registry organization for release packages. The dashboard also recognizes the default `infronai/` registry namespace.
- Preserve both cartridge copies and the Oracle solution in each full release task. Keep solutions outside the agent and verifier build contexts. Test Harbor's built-in NOP agent as an empty-submission baseline. Keep trial data separate. Document component rights and review redistribution permissions before uploading. See [release preflight](docs/release-preflight.md).

## Game tasks

- Use lowercase letters, digits, and hyphens for game and case IDs. Use `nes-bench/$task_id` as the task package name, where the generator combines the game and case IDs as `<game-id>-<case-id>`.
- Keep simulation and scoring rules local to the game. The agent owns development experiments, including any process evaluator, validation scenarios, metrics, and checkpoint selection when it trains a policy. The final verifier owns the reported emulator result and reward. Store Oracle files in the generated task's `solution/`.
- Preserve established inputs and outcomes when restructuring a game. Update task package versions for intentional changes to the evaluation contract.
- A cartridge can extend `games/shared/objective/` for boot inputs, controller actions, and RAM-based objectives. Pin the original ROM version, include its attribution and license notice, and verify an Oracle in the independent task build.
- `games/classics/catalog.json` defines ROM-backed Stable Retro tasks for recognized commercial NES releases. Use publisher collections or original manuals to confirm each release, choose a measurable gameplay objective, and check state names, objective variables, and ROM payload hashes against the pinned runtime. Keep local cartridges in `roms/`. Store validated classic reference inputs at `games/classics/oracles/<game-id>-<case>.json`.

## Dashboard data

- Read final rewards and trial errors from Harbor `result.json`. Keep rewards in [0, 1]. A verifier can report a separate `passed` flag for success, a `score_version` for comparable rewards, and `reward_components` for the score breakdown. Rank runs using the same scoring version.
- For verification details, write `verifier/summary.json` with `schema_version: 1`, the matching `case` ID, and the outcome. `game` can identify the game explicitly. Put game-specific scalars in `metrics`. Continue to accept older Mario summaries with `stage`.
- For replay, use `verifier/replay.mp4`. For action seeking, the summary supplies `replay_fps` and `frame_stride`, and `verifier/trace.json` provides records with `action`, `start`, and `end` frame numbers. The dashboard supports trials without those artifacts.
- Task previews and new replay videos share the NES controller display. Keep the RGB returned to policies clean. Set `controller_overlay` in the verifier summary when the video includes the render, and retain the action trace for seeking and older videos.
- The development report comes from `agent/process-evaluation.json` in the trial logs. The UI labels it as agent-reported. Use Harbor's final verdict for aggregate counts and rates. Render report strings as text and restrict reads to the trial directory.
- The run directory can move finished trials into `jobs/.trash/` after local confirmation. Keep active trials and task definitions outside the archive operation.

## Verification

Use Python 3.13. The emulator tests use the dependencies below and FFmpeg for replay tests.

```bash
python -m pip install -r games/mario/template/environment/requirements.txt
python -m pip install -r games/tetris/template/environment/game-requirements.txt
python -m unittest discover -s tests -v
python -m workbench build-tasks --rom-dir roms --require-all
harbor run -p tasks/mario-1-1 -a oracle
python -m webui --jobs-dir jobs
```

For generator or dashboard changes, exercise more than one game definition and check existing Harbor jobs. For game-specific changes, run that game's Oracle or relevant verifier smoke tests.
