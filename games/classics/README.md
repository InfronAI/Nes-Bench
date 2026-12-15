# Classic NES catalog

This catalog defines 48 full-stage completion objectives across 46 recognizable commercial NES releases using fixed opening save states and verified NES RAM completion checks. The tasks run on [Stable Retro 1.0.2](https://pypi.org/project/stable-retro/1.0.2/) with per-game `retro_data` RAM overlays where upstream `data.json` does not expose a stage-clear counter.

| Objective type | Examples | Completion criterion |
| --- | --- | --- |
| Full stage / level / act clear | Adventure Island II, Batman, Castlevania, Contra, Gradius, Kung Fu, Ninja Gaiden, Super Mario Bros. 2, Vice: Project Doom | Stage, area, floor, or clear-flag RAM variable advances on full stage completion |
| Full round / maze / wave clear | Balloon Fight, Battle City, Bubble Bobble, Dig Dug II, Donkey Kong, Donkey Kong 3, Donkey Kong Jr., Galaga, Mario Bros., Pac-Man, Wrecking Crew | All enemies/pellets cleared or round/phase RAM counter increments |
| Full boss / match / dungeon clear | Mega Man, Mega Man 2, Metroid, Punch-Out!!, The Legend of Zelda | Boss defeated, weapon/Triforce acquired, or bout won |
| Opening level-up milestone (RPGs) | Dragon Warrior, Final Fantasy | Lead character reaches Level 2 |

Each task also reports continuous in-stage partial progress (`progress_metric`) so agents receive informative progress credit up to 0.35 while full stage completion awards 0.85–1.00 under `objective-v2`.

## Build and run

```sh
python -m workbench list-classics --rom-dir roms
python -m workbench build-tasks --rom-dir roms --require-all
harbor run -p tasks/contra-jungle-clear -a "$AGENT" -m "$MODEL"
```

Use a directory of local iNES `.nes` files. Matching compares the ROM payload SHA-1, so filenames are arbitrary. The selected ROM is copied into both independent task build contexts and pinned by full-file SHA-256. Use `--require-all` to report all missing ROMs before packaging, or add `--game` to build a subset.

## Verification coverage

All **48 of 48** classic tasks are verified on pinned ROMs inside the Linux Stable Retro verifier container (boot check, `retro_data` RAM read check, NOP `passed == False` check, and full-stage Oracle `passed == True` check). Every classic task bundles a cold-verified full-stage controller reference (`solution/solve.sh` and `solution/actions.json`) calibrated with exact `reference_frames` in `catalog.json`:

- **Action / Platformers & Boss Stages**: `adventure-island-ii-fern-island-clear`, `batman-the-video-game-stage-1-1-clear`, `castlevania-stage-one-clear`, `castlevania-iii-draculas-curse-stage-one-clear`, `contra-base-one-clear`, `contra-jungle-clear`, `ghostsn-goblins-stage-one-clear`, `kid-icarus-stage-1-1-clear`, `kirbys-adventure-stage-1-1-clear`, `kung-fu-floor-one-clear`, `mega-man-stage-one-clear`, `mega-man-2-stage-one-clear`, `ninja-gaiden-act-1-1-clear`, `ninja-gaiden-ii-the-dark-sword-of-chaos-act-1-1-clear`, `ninja-gaiden-iii-the-ancient-ship-of-doom-act-1-1-clear`, `super-c-area-one-clear`, `super-mario-bros-2-first-stage`, `vice-project-doom-stage-1-1-clear`
- **Beat-'em-ups & Isometric Action**: `battletoads-stage-one-clear`, `cobra-triangle-stage-one-clear`, `double-dragon-mission-one-clear`, `double-dragon-ii-the-revenge-mission-one-clear`, `mighty-final-fight-round-one-clear`, `snake-rattle-n-roll-level-one-clear`, `teenage-mutant-ninja-turtles-area-one-clear`, `teenage-mutant-ninja-turtles-ii-the-arcade-game-scene-one-clear`, `teenage-mutant-ninja-turtles-iii-the-manhattan-project-scene-one-clear`
- **Classic Shooters, Arcade & Vertical Climbers**: `balloon-fight-phase-one-clear`, `bubble-bobble-round-one-clear`, `bubble-bobble-round-two-clear`, `dig-dug-ii-round-one-clear`, `donkey-kong-stage-one-clear`, `donkey-kong-3-round-one-clear`, `donkey-kong-jr-stage-one-clear`, `galaga-stage-one-clear`, `gradius-stage-one-clear`, `gradius-ii-stage-one-clear`, `ice-climber-mountain-one-clear`, `life-force-stage-one-clear`, `mario-bros-phase-one-clear`, `punch-out-match-one-clear`
- **Maze / Strategy / Puzzle**: `battle-city-stage-one-clear`, `pac-man-maze-one-clear`, `wrecking-crew-phase-one-clear`
- **Action-Adventure & Classic RPGs**: `dragon-warrior-level-two`, `final-fantasy-level-two`, `metroid-kraid-clear`, `the-legend-of-zelda-dungeon-one-clear`
