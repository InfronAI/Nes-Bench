# Super Mario Bros.

This game contributes 32 standalone tasks named `mario-1-1` through `mario-8-4`. Its Harbor template, emulator and policy code, case definitions, and Oracle inputs are stored in this directory.

All cases use seed 0. The 2-3 case begins after 11 released-control frames and the others begin immediately. An attempt uses one life and up to 4,800 input frames. The agent can submit one of `/logs/artifacts/actions.json` and `/logs/artifacts/policy.js`. A policy receives 256 × 240 RGB frames and emulator state. Starting with task version 2.0.0, the separate verifier weights completion, progress, clear efficiency, and game score. [Task instructions and formula](template/instruction.md)

The case catalog records the reference finish frame and final RGB digest for every Oracle. The controls and fixed starts match the [original Mario Lab recordings](https://github.com/InfronAI/Mario-lab/tree/78cdcc1).
