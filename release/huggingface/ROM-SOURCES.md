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
| Adventure Island II | stable-retro | sha256:7f37e676473a3fd46b20a993f0e0b14709a5b4827293c69424226d90cd26b9de |
| Balloon Fight | stable-retro | sha256:fa67d603ea17ef677e57b2d2e6b47c5d6de5721539f731a6a7062d22433fb3b3 |
| Batman: The Video Game | stable-retro | sha256:39adc19806dbe88224a07eda0ae6382a28c13b62deb3e5f3acf914f4bc109a21 |
| Battle City | stable-retro | sha256:166ec235b062aa337045832843e2916f96f12dcf08972ad747016dbe77db761c |
| Battletoads | stable-retro | sha256:2cc2a9afae9b9e875f0fd2f36affb615d81ce4301dbf530336fc23add999e63d |
| Big City Sliding Blaster | community | sha256:ae7bc6a44c58ca4895de10a9838cebc58db7de9bcac8060cd4542bf7a4f878bf |
| Bubble Bobble | stable-retro | sha256:e34901acf6917495890ef79ddb33e4641ea309a803d777a27a198e8802c9b4a0 |
| Castlevania | stable-retro | sha256:5df6631baa3c979720df938807af5fb9101f1df7174dbbfc0d73ba0a31a99f82 |
| Castlevania III: Dracula's Curse | stable-retro | sha256:085ec6395681c7ebfda19c2986069c21a3d27738cc61ada76249de70a07ed7d3 |
| Cobra Triangle | stable-retro | sha256:1e7b5be831deb01f76b080843d2f53171e9e86631e85e07db617ca1c9556c0aa |
| Concentration Room | community | sha256:2ce17df1ad66a8a0533c0a8739f5b5ebe275c264924bbe350c42c5ac0394f20e |
| Contra | stable-retro | sha256:1f4a9b3f04e2f828688512c0b83611a87c3fc1bd4f85ed91da1b19abc5816d73 |
| Dig Dug II: Trouble in Paradise | stable-retro | sha256:dcd720295e5b597204b3913171d5df6a0f0243c8faf199dd57228f4e71879b54 |
| Donkey Kong | stable-retro | sha256:226c6f698f60b0a07157bd031004820789469884615fef7bdd862c3157e89d27 |
| Donkey Kong 3 | stable-retro | sha256:0d5438d520859d33c867d596cb081037b8f61f142fd6779341c3b2d87a2dc69d |
| Donkey Kong Jr. | stable-retro | sha256:1bc7fdc98c29b2c51438c3ce92ca37fac61b939a7cf100c644fed37206cf2cf6 |
| Double Dragon | stable-retro | sha256:0fb38127f0df4345d91895e3ea582ac07907671090da798f6f465fa570041e4d |
| Double Dragon II: The Revenge | stable-retro | sha256:34a818c16e87875a512f78af8055a126fc3b588eac4a5b65a52248fdffdb1078 |
| Dragon Warrior | stable-retro | sha256:fc87483cbf5554c00022aff777d2dad453ee159964cfe20c5a84c25a7c5f427a |
| Final Fantasy | stable-retro | sha256:2f5d5ff2e22fb31c64d92dc783af443f94340b365595cd6b8d77e8c9b3a54820 |
| From Below | community | sha256:1a3ac4faf4b35640505344059ae5d91dae07cd47e1fb4d9d2a33c76391f1c555 |
| Galaga: Demons of Death | stable-retro | sha256:116ff51eabad94da0c3bf32de9d50cc84becf73814fa2bf5574676b058a0a09a |
| Ghosts 'n Goblins | stable-retro | sha256:a263db625853b563aca356a8651f69c9092428dd2b665b6fd5c75ea5b1439d31 |
| Gradius | stable-retro | sha256:38c44e0e6f531a2779271f10cd4daa08ee2616c59c49d476b6f4e9dc482bf5f3 |
| Gradius II | stable-retro | sha256:859bbc0fc5fa31dad15a4d24cd1df19140b55a2c4b4b5936eec439f035166cf7 |
| Ice Climber | stable-retro | sha256:491898c9b0bf6b242d08bb0841141ca404f8e54383a1814cdb7feab451da8701 |
| Kid Icarus | stable-retro | sha256:931786d6920dea7f9e183d907d3c4cff123197fcd14ae4066f1e817df32fd02f |
| Kirby's Adventure | stable-retro | sha256:a7a742f5288cd4ab220f530ee7c8d0e3714b8bf107e89c9bf03039217fec5829 |
| Kung Fu | stable-retro | sha256:2275213352411a23df7428496ad03991348ddee3034ac6db83d2d16f0d1f8554 |
| Life Force | stable-retro | sha256:c725a0c6b3eb52f542c10cf40538b69d0b163e5884ced7530dd250dbc02749b4 |
| Mario Bros. | stable-retro | sha256:a2a0aa437a735cd36ed29a8e7c5b3dfa10590c6203e893f1668c7995bad2b309 |
| Mega Man | stable-retro | sha256:6f74e8a7575ab43a36ea4cb337114ca1af8b1955b7e8ee4a6088a3824e736e34 |
| Mega Man 2 | stable-retro | sha256:9f5fa21062933e89c4f923d7755b6df185b054e84d9b5a6ef54216ac4dd67070 |
| Metroid | stable-retro | sha256:88ad02b0b53012712f3c773a62073847551cec191aeda5d3ec19b22b594640eb |
| Mighty Final Fight | stable-retro | sha256:5e70be9de1c0d272c456873216a568eb2377f5c211456c8f8330c601f3920b26 |
| Ninja Gaiden | stable-retro | sha256:ce3245591dd63e535287851e5e7a6881d81f7f74c7e22152903fbd6e9a2585cd |
| Ninja Gaiden II: The Dark Sword of Chaos | stable-retro | sha256:9b7ebd1d6fd2a162a3f73eb2ddee5920e7eaa20343bcf9dd5cedee7687d935a0 |
| Ninja Gaiden III: The Ancient Ship of Doom | stable-retro | sha256:c04c5c03653d1611ba9164ce5276748347f5fd3baeb867101b2a06b9b249a9b4 |
| Nova the Squirrel | community | sha256:818877d6fe0d935d9531abb369d03aa45e58db03718dda4a032d7f478985b69b |
| Pac-Man | stable-retro | sha256:a72c6f56b14be0f89ac08a3417b424565cdf0e7b53a501b786b25fa704643d80 |
| Punch-Out!! | stable-retro | sha256:2f06867500d5bc105cfa30f041fcb6bf5934d6b464779fbc4b041203af72b052 |
| Snake Rattle 'n' Roll | stable-retro | sha256:d0457f7dccedaf9eb4475b69800765a3aa5d4172abcdc2935473a4983fdc3740 |
| Super C | stable-retro | sha256:d291f87376798251cc96828b91ec36c884594194cea1d90cee7f3c103f943a25 |
| Super Mario Bros. | gym-super-mario-bros | sha256:ec299b990e8bfee8ba46e3f61d63b2e1ae5b8a2e431de84e2e4bbd692dc53586 |
| Super Mario Bros. 2 | stable-retro | sha256:47ba60fad332fdea5ae44b7979fe1ee78de1d316ee027fea2ad5fe3c0d86f25a |
| Super Mario Bros. 3 | gym-super-mario-bros | sha256:6ea0777ca520ba7ad7b0ea0f6452140d59aa0b1dffe5045cb1e8020dde10c267 |
| Super Mario Bros. The Lost Levels | gym-super-mario-bros | sha256:d133358f74e8ac78b7f61259866428770da6b84bf5dcd3645e47fc962c5ba45f |
| Teenage Mutant Ninja Turtles | stable-retro | sha256:15e112c3790add361157dfa42854c3159c956f72e6acd8fabc518615f1ce8525 |
| Teenage Mutant Ninja Turtles II: The Arcade Game | stable-retro | sha256:d4540da6c0ad508a1bb46e01c8724b43d7a03e973e79e011f1816fd79bd6e51f |
| Teenage Mutant Ninja Turtles III: The Manhattan Project | stable-retro | sha256:58631128884e7d5066c84eb2e1b9aa18d84c00ff562f8c38a6a0708a1a92b3da |
| Tetris (NES) | gym-tetris | sha256:acab10f2dbad4d4ef5d56b31cd4cea208bb6e2e2c5dba5eb339d711ec04e3535 |
| The Legend of Zelda | stable-retro | sha256:1dff2d002168e0234d206938afc5189a79eb0ec055ada12f2cd4e105f713fc7d |
| Vice: Project Doom | stable-retro | sha256:4ce488710acc6ba9aba812c69ab7a7c2a08587f9fef95ec6e5a67b50792e2cf2 |
| Wrecking Crew | stable-retro | sha256:2ff140b5c71cd75495f3d446695758dc9dc0575fac8c73e8783d0a1948bdadfe |
