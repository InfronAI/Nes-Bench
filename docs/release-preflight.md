# NES-Bench release preflight

Use the [release overview](../release/README.md) to choose the platform directory. Both full directories contain ROMs and Oracle solutions. Keep the source workspace, temporary copies, local jobs and recordings separate.

## 1. Build from local inputs

Use Python 3.13 in the project environment. Place the 46 matching Stable Retro cartridges in `roms/`. The four community cartridges and their notices live in their respective game directories. The other four revisions come from the exact locally installed emulator packages declared in the game manifests. Use only materials you are authorized to access.

```bash
source .venv/bin/activate
python -m pip install harbor==0.28.0 huggingface_hub==2.6.0
python -m pip install -r games/mario/template/environment/requirements.txt
python -m pip install -r games/tetris/template/environment/game-requirements.txt
python -m workbench list-classics --rom-dir roms
python -m workbench build-release --rom-dir roms
python -m workbench.check_release
```

The generator stages complete packages for `release/harbor-hub/` and `release/huggingface/`. It checks the cartridge revisions before replacing either directory. Each task has two identical `game.nes` files and one `solution/` directory. The solution stays outside both Docker contexts. NOP is the native Harbor agent and requires no solution file.

The audit checks the catalog, file allowlist, Harbor package content hashes, manifest pins, runtime configuration, ROM revisions, Oracle inputs, NOP expectations, README notices, Hugging Face metadata and strict Harbor lint. The proposed namespace is `infronai`. Use `--org` for another Harbor organization. Confirm the Hugging Face ID in its card independently.

## 2. Reproduce locally

Use Docker and FFmpeg for the regression suite and Harbor trials. Run from the project root. Each baseline command needs a new jobs directory.

```bash
python -m unittest discover -s tests -v
python release/harbor-hub/prepare.py --check
python release/huggingface/prepare.py --check
python release/harbor-hub/baselines.py --task contra-jungle-clear --jobs-dir jobs/.contra-baselines
python release/huggingface/baselines.py --task tetris-4-lines --jobs-dir jobs/.tetris-baselines
```

For a full Harbor run use `python release/harbor-hub/baselines.py --all --jobs-dir jobs/.all-baselines`. This starts 93 Oracle and 93 NOP trials. Check `result.json` for exceptions and rewards, and `verifier/summary.json` for the outcome, score version and frame count. Compare the task digests with [the local results table](../release/verification.csv). Revalidate the affected cases if the source changes.

The [Hugging Face card](../release/huggingface/README.md) configures a single CSV test split using the [dataset configuration format](https://huggingface.co/docs/hub/en/datasets-manual-configuration). For an optional offline load check, install `datasets` and run the following command.

```bash
HF_HUB_OFFLINE=1 python -c 'from datasets import load_dataset; ds = load_dataset("./release/huggingface", split="test"); print(len(ds), len(set(ds["game"])))'
```

Expect 93 rows and 54 games. Confirm both baseline commands work with the installed Harbor version.

## 3. Check rights and access before uploading

1. Review all [cartridge revisions and notices](../release/harbor-hub/ROM-SOURCES.md). Establish the right to upload every included ROM, even to a private destination. Review asset restrictions, attribution and any applicable [GPL corresponding source obligations](https://www.gnu.org/licenses/gpl-3.0.en.html#section6). A notice alone grants no distribution rights. This repository does not establish those rights for the commercial games.
2. The project's MIT license applies only to its original materials. Keep the [component-specific license](../release/huggingface/LICENSE) and the [Hugging Face license metadata](https://huggingface.co/docs/hub/en/repositories-licenses) consistent.
3. Confirm organization access, task names, versions, tags and existing package visibility. New-package privacy flags preserve existing visibility. Review the [Hugging Face terms](https://huggingface.co/terms-of-service) and the destination's requirements.
4. Ensure evaluated agents cannot read the reference files through mounted directories or repository access. When access cannot be ruled out, disclose that limitation alongside scores.
5. Run `python -m workbench.check_release` after the final edit. Compare the hash to the [local report](../release/PREFLIGHT.md).

## 4. Authorized staging and round trip

When the rights and destination checks are complete, use the [Harbor Hub instructions](https://hub.harborframework.com/) or [Hugging Face upload guide](https://huggingface.co/docs/hub/en/datasets-adding). Upload only the intended platform directory. Prefer a new private destination for the first test.

Download a fresh copy, compare its index with the reviewed local index, and run `python prepare.py --check`. Use `baselines.py` to exercise a downloaded task on each platform. Verify that the hosted viewer shows one test split and that the Harbor dataset resolves 93 unique tasks. Confirm audience and visibility before wider release.
