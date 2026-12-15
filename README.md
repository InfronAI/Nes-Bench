# NES-Bench

**Can an AI agent clear a level, beat a boss, or solve a puzzle within a fixed number of frames?** NES-Bench tests agents on **93 tasks across 54 NES games**. Compare scores on the same task, then watch the replay to see where each agent gained or lost ground.

![One gameplay frame from each of the 54 NES games, arranged in six rows of nine](docs/images/nes-games.png)

[Identify each game in the grid](docs/gallery.md) · [Browse all 93 tasks](release/harbor-hub/task-index.csv)

## How NES-Bench scores a run

![An agent submits inputs or a policy. A separate emulator verifies the run and records a reward and replay. The Tetris reference solution clears four lines in 692 frames for a reward of 0.925 out of 1.](docs/images/evaluation.svg)

In the [Tetris reference run](release/verification.csv), the verifier awarded **0.50** for completion, **0.35** for progress and **0.075** for efficiency. The replay and frame-by-frame input trace let you inspect how the agent played. Compare rewards within the same task and scoring version.

## Games and setup

A clean setup can build 45 tasks across eight games using pinned emulator dependencies and open-licensed community cartridges. Building the full set also requires the matching cartridge files for the 46 Stable Retro games.

| Game | Tasks | Objective |
| --- | ---: | --- |
| [Super Mario Bros.](games/mario/README.md) | 32 | Clear the stages |
| [Super Mario Bros. 3](games/super-mario-bros-3/README.md) | 2 | Clear World 1-1 and World 1-2 |
| [Super Mario Bros. The Lost Levels](games/super-mario-bros-lost-levels/README.md) | 1 | Clear World 1-1 |
| [Tetris](games/tetris/README.md) | 4 | Clear a target number of lines |
| [From Below](games/from-below/README.md) | 2 | Clear lines under Kraken garbage pressure (MIT homebrew classic) |
| [Concentration Room](games/concentration-room/README.md) | 2 | Match and clear 10-card and 20-card memory tables (GPL-3.0) |
| [Big City Sliding Blaster](games/sliding-blaster/README.md) | 1 | Clear Stage 1 by destroying all 20 enemies (zlib) |
| [Nova the Squirrel](games/nova-the-squirrel/README.md) | 1 | Clear World 1-1 through both areas to unlock Level 1-2 (GPL-3.0) |

### Full release packages and copyright

The [Harbor Hub packages](release/harbor-hub/README.md) and [Hugging Face dataset](release/huggingface/README.md) each contain 93 tasks with ROMs, executable Oracle solutions and Harbor NOP baseline checks. Run `python -m workbench build-release --rom-dir roms` to regenerate both directories.

Copyright © 2026 InfronAI for original benchmark materials. The project's MIT license covers its original code, documentation and project-authored reference controllers. Third-party games, ROM files, code, art, music and trademarks remain subject to their respective owners' rights. This notice grants no right to distribute those materials. Confirm permissions and applicable license obligations before uploading the [complete packages](release/README.md#copyright-and-third-party-rights).

See the [release overview](release/README.md) for the benchmark design, verification results and reproducible build commands. The [preflight guide](docs/release-preflight.md) covers local validation and private staging.

### Layout

```text
games/           Game catalog and evaluation source
  mario/         Super Mario Bros. template, cases, verifier, and Oracle inputs
  tetris/        NES Tetris line-clear cases
  classics/      Curated NES game profiles and ROM matching data
  shared/        Emulator controller, policy runtime, and verifier for reusable objectives
workbench/       NES game preparation and standalone task packaging
webui/           Results API and dashboard
tests/           Shared integration tests and game regressions
tasks/           Generated standalone Harbor tasks
jobs/            Local Harbor job results
release/         Separate upload directories for Harbor Hub and Hugging Face
```

### Workbench and Harbor tasks

Use Python 3.13, Docker, and the Harbor evaluation CLI.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install harbor==0.28.0

python -m workbench build-tasks
harbor run -p tasks/mario-1-1 -a oracle --job-name mario-oracle
```

To recreate the development environment on Apple Silicon with Python 3.13.18, run [the setup script](setup-macos.sh) from a fresh checkout with `sh setup-macos.sh`. It installs the [pinned packages](requirements-macos-arm64.lock) into a new `.venv`. Docker and FFmpeg are separate system dependencies.

A generated task carries its own Docker build contexts and instructions. Copy its directory to run it on another Harbor installation. Harbor accepts one task directory or a directory of tasks for parallel evaluation. [Harbor task format](https://docs.harborframework.com/tasks/overview)

For all 93 tasks, run `python -m workbench build-tasks --rom-dir roms --require-all`. The full build checks the cartridge files before writing task packages. Put the matching `.nes` files in `roms/` or point `--rom-dir` to your local collection. Both the ROM cache and generated packages are ignored by Git. Run `python -m workbench build-tasks` to build 45 tasks from this checkout. Of these, 39 use pinned dependencies alone and six use the four local community cartridges.

To verify the 46 local cartridges against the [SHA-256 manifest](docs/roms.sha256), run `shasum -a 256 -c docs/roms.sha256` from the repository root. Use `python -m workbench list-classics --rom-dir roms` to check compatible revisions with other filenames.

Each trial allows up to 120 minutes for the agent experiment and 5 minutes for final verification.

To build a subset, use `--game` and `--case`. Both flags can be repeated. Use a separate output directory when the resulting directory should contain only that subset.

```bash
python -m workbench build-tasks --game mario --case 1-1 --case 8-4 --output /tmp/nes-bench-smoke
harbor run -p /tmp/nes-bench-smoke -a oracle -n 2
harbor run -p tasks -a "$AGENT" -m "$MODEL" -n 8 --job-name nes-agent-eval
```

For a model evaluation, set `AGENT` and `MODEL` to Harbor identifiers and configure the model provider's credentials. The Oracle checks the evaluation pipeline with a known solution.

### View experiments and final results

```bash
python -m webui --jobs-dir jobs
```

Open the [local dashboard](http://127.0.0.1:8791/) to browse run logs and trajectories, inspect generated tasks, or compare models within a task. The leaderboard ranks models by mean valid Harbor reward. The dashboard uses the standard library on the host.

The detail page displays the agent's process report when present, along with the final verdict and any replay and action trace produced by the verifier. An agent that chooses to train a model runs its own process evaluator and records its method, candidate results, and selection in `/logs/agent/process-evaluation.json`. The independent final verifier runs after the agent finishes. [Harbor separate verifier](https://docs.harborframework.com/tasks/separate-verifier)

The run menu groups experiments by task, Agent, and model. Simulator previews and new replays display the controller buttons. Policy observations remain raw RGB, and `play.py --raw` saves that view for inspection.

### Classic NES catalog

The workbench packages 48 full-stage tasks across 46 additional classic NES games using [Stable Retro 1.0.2](https://pypi.org/project/stable-retro/1.0.2/). They cover games such as Contra, Castlevania, Mega Man, Metroid, The Legend of Zelda, Bubble Bobble, Battle City, Pac-Man, and Batman: The Video Game. See the [classic catalog guide](games/classics/README.md) for objectives, ROM matching, and verification coverage.

```bash
python -m workbench list-classics --rom-dir /path/to/roms
python -m workbench build-tasks --game contra --rom-dir /path/to/roms
harbor run -p tasks/contra-jungle-clear -a "$AGENT" -m "$MODEL"
```

### Add a game

Create `games/<game-id>/` with a `game.toml` title and a `cases.json` mapping case IDs to case data. IDs use lowercase letters, digits, and hyphens. Each case can provide a `scenario` object merged with `[defaults]` in the game manifest. Put the game's standalone Harbor layout in `template/`. The builder supplies `$game`, `$case`, `$task_id`, and scenario fields to the `task.toml` and `instruction.md` templates. Use `nes-bench/$task_id` as the Harbor task name. The game and case produce a flat, unique `<game-id>-<case-id>` directory in the dataset.

The optional `scenario_files` list writes the merged configuration into the selected build contexts. The optional `[files]` table maps task-relative destinations to game-relative source paths such as `oracles/$case.json` and `../shared/verify.py`. Define game-specific dependencies, controls, objectives, and Oracle inputs in the game's directory. The generator and dashboard discover the game through its manifest. [Tetris manifest](games/tetris/game.toml)

Cartridges with RAM-based objectives can use `extends = "../shared/objective"`. Define the boot inputs, allowed controls, RAM metrics, and objective in the manifest. Provide the pinned ROM, its license notice, and an Oracle for each case.

The dashboard reads the final normalized reward from Harbor's `result.json`. A game can also provide `verifier/summary.json` with `schema_version = 1`, `case`, an optional `game` ID, an `outcome`, and optional game-specific `metrics`. A verifier can add `replay.mp4` and `trace.json` for playback. See [AGENTS.md](AGENTS.md) for the output contract and verification commands.
