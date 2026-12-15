# NES Tetris

The four tasks use the original NES game in A-Type, with a fixed initial piece seed for each objective. A trial ends at the required line count, top-out, or its frame limit.

| Task | Line target | Seed | Frame limit |
| --- | ---: | ---: | ---: |
| `tetris-4-lines` | 4 | 11 | 2500 |
| `tetris-8-lines` | 8 | 29 | 5000 |
| `tetris-12-lines` | 12 | 71 | 7500 |
| `tetris-16-lines` | 16 | 131 | 10000 |

The verifier reads the line count from the emulator. Reward comprises 70% for completing the objective, 20% proportional to lines cleared up to the target, and up to 10% for completing the objective early. Game score and stack height are recorded separately.

The cartridge is loaded from the pinned `gym-tetris==4.0.0` dependency. [gym-tetris release](https://pypi.org/project/gym-tetris/4.0.0/)
