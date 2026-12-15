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

{{download}}
The Dataset Viewer displays the 93 rows of [task-index.csv](task-index.csv) as one `test` split. Each row describes a task. Download the repository to get the build contexts, instructions and verification code. Install the CLI with `python -m pip install huggingface_hub`. Replace the repository ID if you use a mirror.

```bash
hf download InfronAI/Nes-Bench --repo-type dataset --local-dir nes-bench
cd nes-bench
```
