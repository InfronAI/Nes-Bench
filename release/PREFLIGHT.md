# NES-Bench full-package verification

**93 Oracle clears · 93 expected NOP outcomes · 54 distinct ROMs · 29 regression tests passed**

The local checks ran on December 15, 2026 with Python 3.13, Harbor 0.28.0 and Linux ARM64 Docker containers. Both directories contain game files and reference answers. No remote upload or registry round trip was performed. Distribution rights for the commercial games have not been established.

[Per-task results](verification.csv) · [Cartridge inventory](harbor-hub/ROM-SOURCES.md) · [Release procedure](../docs/release-preflight.md)

## Package integrity

Both platform manifests have the same Harbor content hash.

```text
sha256:10848e611282ca34dc6119327652b489c89aee44e792592fa4a4ddadd2912fbb
```

The hash covers the 93 task digests and five supporting files. The platform-specific READMEs are separate. A clean second build reproduced every output file byte for byte.

| Check | Observed result per platform |
| --- | --- |
| Task inventory | 93 tasks for 54 games, with 2,628 files in the full directory |
| ROMs | 186 copies, one in each agent and verifier build context. Both copies matched for every task. All 54 full-file hashes matched their pinned revisions. |
| Oracle | 93 `solution/solve.sh` files and 93 matching `solution/actions.json` files, outside both Docker build contexts |
| NOP | All 93 index entries identify Harbor's native `nop` agent and its expected empty-submission outcome. Both platforms include `baselines.py`. |
| Harbor packaging | One dataset and 93 tasks discovered. A local export assembled from the 2,621 task files and five dataset attachments retained every ROM and Oracle. The exported helper verified 93 tasks without a source checkout. |
| Strict lint | Zero findings across both task trees with all built-in Harbor lint rules enabled |
| Hugging Face | Offline Datasets 5.2.0 loading produced exactly one `test` split with 93 rows and 24 columns. All Oracle paths resolved and all 54 ROM hashes were present. |
| Scope | No trial logs, model submissions or replay videos in either platform directory |

## Full verifier sweep

We built six verifier images covering the different games and dependency groups. Each trial mounted its own release verifier and solution directories read-only. Containers ran on Linux ARM64 with one CPU, 1,024 MiB of memory and networking disabled. The test packages matched the final published-file digests.

For every task the verifier first received an empty artifacts directory, reproducing the NOP submission condition. We then ran the task's actual `solution/solve.sh` and submitted its output to a fresh verifier process.

| Check | Result |
| --- | --- |
| Oracle | 93 of 93 cleared on the recorded reference frame. Mean reference reward was 0.914766. |
| Empty submission | 93 of 93 returned `missing_submission`, `passed=false` and reward 0. |
| Replay | FFprobe verified 93 videos at 256 × 240 and 60 fps. All 404,989 frames, including the initial observations, matched the expected lengths. |
| Trace | 43,856 contiguous holds of 1–60 frames. The final trace endpoints matched the reference finish frames. |
| Regression | Every Oracle summary and action trace matched the corresponding previously verified private build. |

These results measure the reference controllers and empty submissions. They provide a reproducibility check for the benchmark. They do not measure AI model performance.

## End-to-end Harbor sample

We also launched both native Harbor agents on the following four tasks. All eight trials finished without an infrastructure exception. The Tetris sample used the new Hugging Face `baselines.py` helper. The other three used the Harbor task copies directly.

| Task | Oracle finish | Oracle reward | NOP outcome | NOP reward |
| --- | ---: | ---: | --- | ---: |
| `mario-1-1` | 1,223 | 0.891667 | `missing_submission` | 0 |
| `contra-jungle-clear` | 5,821 | 0.925 | `missing_submission` | 0 |
| `sliding-blaster-stage-1-clear` | 2,397 | 0.925 | `missing_submission` | 0 |
| `tetris-4-lines` | 692 | 0.925 | `missing_submission` | 0 |

## Before any upload

Review the [copyright declaration](README.md#copyright-and-third-party-rights) and all cartridge notices. The project's MIT license applies only to original benchmark components. Confirm the necessary permissions for each game and any source or attribution obligations. The package documentation and content hashes do not grant redistribution rights.

Check the destination, existing visibility and evaluator access to solutions. If authorized, test a staged download and both baselines before wider release. The hosted dataset viewer, remote permissions and native AMD64 execution of this full revision remain unverified.
