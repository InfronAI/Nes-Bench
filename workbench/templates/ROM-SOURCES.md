# ROM inventory and third-party notices

Each task carries the same iNES cartridge in `environment/game.nes` and `tests/game.nes`. The table below gives the SHA-256 of the full file including the header. The [task index](task-index.csv) associates each copy with its task and Oracle input. These hashes identify the files used for reproducibility. They convey no permission to copy or distribute the games.

## Cartridge provenance

| Source | Games | Tasks | Revision check |
| --- | ---: | ---: | --- |
| Stable Retro 1.0.2 and local collection | 46 | 48 | Match the iNES payload SHA-1 in the catalog and bind the entire image by SHA-256 in both scenarios. |
| gym-super-mario-bros 9.1.0 | 3 | 35 | Match the locally installed cartridge to the game manifest and compare the bundled copy against the emulator image during the Docker build. |
| gym-tetris 4.0.0 | 1 | 4 | Apply the same full-file checks to the NES Tetris image. |
| Community games | 4 | 6 | Match the full-file SHA-256 supplied with the game's notice. |

The Stable Retro games come from the local cartridge collection. Inclusion of a game in an emulator integration or package does not establish redistribution rights. No blanket license for the commercial titles is asserted.

## Community cartridge notices

Both build contexts for these games include the original `ROM-LICENSE.txt`. Review each project and its applicable terms before distributing binaries. Check corresponding source obligations for GPL-covered software and separate terms for art and audio.

| Project | Original author | Pinned file | Notice supplied with this revision |
| --- | --- | --- | --- |
| [Concentration Room](https://github.com/pinobatch/croom-nes) | Damian Yerrick | croom.nes | [GPL v3 or later](https://www.gnu.org/licenses/gpl-3.0.en.html) |
| [From Below](https://github.com/mhughson/mbh-firstnes) | Matt Hughson | from_below_2020_09_16_v_1_0_0.nes | MIT, with Doug Fraker's library notice |
| [Nova the Squirrel](https://github.com/NovaSquirrel/NovaTheSquirrel) | NovaSquirrel | novathesquirrel.nes | GPL v3 or later for code and [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) for game assets |
| [Big City Sliding Blaster](https://github.com/NovaSquirrel/SlidingBlaster) | NovaSquirrel | blaster.nes | zlib |

## Cartridge inventory

| Game | Source | Full-file digest |
| --- | --- | --- |
