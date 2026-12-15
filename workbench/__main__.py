"""Prepare and package NES game tasks."""

import argparse
from pathlib import Path

from games.catalog import RELEASE_NAMESPACE, Catalog

from .release import build_release
from .tasks import build_tasks, classic_roms


def main():
    parser = argparse.ArgumentParser(prog="python -m workbench", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build_parser = commands.add_parser("build-tasks", help="build standalone Harbor tasks")
    build_parser.add_argument("--output", type=Path, default=Path("tasks"))
    build_parser.add_argument("--game", action="append", help="build only this game; repeat to select several")
    build_parser.add_argument("--case", "--stage", action="append", help="filter cases within the selected games")
    build_parser.add_argument("--rom-dir", type=Path, help="directory of local .nes files for classic games")
    build_parser.add_argument("--require-all", action="store_true",
                              help="fail before packaging if any selected task lacks its ROM")
    classics_parser = commands.add_parser("list-classics", help="list classic games and matching local ROMs")
    classics_parser.add_argument("--rom-dir", type=Path, help="check for matching .nes files in this directory")
    release_parser = commands.add_parser(
        "build-release", help="build release task packages for Harbor Hub and Hugging Face")
    release_parser.add_argument("--rom-dir", type=Path, default=Path("roms"),
                                help="local iNES collection for the complete release")
    release_parser.add_argument("--org", default=RELEASE_NAMESPACE, help="publishing organization namespace")
    release_parser.add_argument("--output", type=Path, default=Path("release"),
                                help="release root containing harbor-hub/ and huggingface/")
    args = parser.parse_args()
    try:
        if args.command == "build-tasks":
            tasks = build_tasks(args.output, games=args.game, cases=args.case, rom_dir=args.rom_dir,
                                require_all=args.require_all)
            print(f"Built {len(tasks)} Harbor tasks in {args.output.resolve()}")
        elif args.command == "list-classics":
            roms = classic_roms(args.rom_dir)
            for game in Catalog().games.values():
                if game.rom_sha1:
                    status = "ready" if any(digest in roms for digest in game.rom_sha1) else "needs ROM"
                    print(f"{game.id}\t{game.title}\t{status}\t{', '.join(game.rom_sha1)}")
        elif args.command == "build-release":
            count = build_release(args.output, org=args.org, rom_dir=args.rom_dir)
            print(f"Built {count} packages per platform in {args.output.resolve()}")
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
