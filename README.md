# Flimbo's Quest Ultimate (C64 crack, NewMenu-r4)

A from-scratch crack of **Flimbo's Quest** (System 3, 1990) for the Commodore 64,
rebuilt from a preserved original disk capture. The TIMEX-SYSTEM 3.0 protected loader
is replaced by Krill's loader, and a trainer menu, trainer keys during play, a game
guide and an NTSC adaptation are added. No other group's crack, patch, trainer or asset
was used; all game code, graphics, sound, story and levels are the original ones.

![Trainer menu](Docs/trainer-menu.png)

## Features

- **Trainer menu**: master switch, six trainers and start world 1-7.
- **Trainer keys during play** for all six trainers, plus next world and finish the
  spell word.
- **PAL and NTSC disks**, for 1541 (D64) and 1581 (D81). On other devices such as SD2IEC
  the loader falls back to KERNAL loading.
- **NTSC adaptation**: the PAL title deadlock is fixed; game logic, timer and music run
  at PAL speed on five of six fields, the note tables are scaled for the NTSC clock.
- **Original animated story** from the menu, and an **eight-page guide**.

## Disks

| File in `Dist/` | Content |
|------|---------|
| `FlimbosQuest-Ultimate-Krill-PAL-NewMenu-r4.d64` / `.d81` | PAL, 1541 / 1581 |
| `FlimbosQuest-Ultimate-Krill-NTSC-NewMenu-r4.d64` / `.d81` | NTSC, 1541 / 1581 |
| `NEWMENU-R4-SHA256SUMS.txt` | Checksums |
| `FlimbosQuest-Ultimate-Krill-PAL.d64` / `NTSC` | Krill builds with the older menu; the r4 disks are built from them |

`LOAD"*",8,1` and `RUN`, joystick in port 2.

## Keys

| Trainer menu | |
|---|---|
| T | trainers on/off; off is the original game without trainer keys |
| 1 to 6 | infinite lives, infinite time, free shop purchases, invulnerability, longer shooting range, rapid fire |
| 7 | start world 1-7 |
| F3 | original animated story (down or RUN/STOP returns) |
| D | guide: cursor keys or stick turn the page, SPACE goes on; fire, RETURN, D, RUN/STOP or ← go back |
| F1 | start the game |

| During play (trainers on) | |
|---|---|
| F1, F3, F5, F7 | infinite lives, infinite time, free purchases, invulnerability |
| C= | longer shooting range |
| SPACE | rapid fire (hold fire) |
| RETURN | finish the current spell word; walk to Dazz's door as usual |
| ← (top left) | next world |

The game has no high score table, so there is nothing to lock or save.

![The game](Docs/game.png)

## Compared with other releases

Only release pages on CSDb were compared; no foreign code was read.

| | This version | ATC / Illusion +6F 1991 | F4CG +3D | Master [1581] |
|---|---|---|---|---|
| Trainers | 6 + start world | 6 | 3 | not documented |
| Switch trainers during play | yes, plus next world and finish word | not documented | not documented | not documented |
| NTSC | own NTSC disks, game at PAL speed | NTSC fix | not documented | not documented |
| 1581 | D81 for PAL and NTSC | not documented | not documented | yes |
| Guide | 8 pages in the menu | not documented | docs | not documented |

![The guide](Docs/guide.png)

## Tests

Hidden VICE 3.10, PAL and NTSC, 1541 and 1581: boot, menu, story and return, game start
with and without trainers, the KERNAL fallback, every guide page with stick and keys,
RETURN, SPACE and ← in the game, the word key in several worlds and with trainers off.
A complete playthrough (`python TrainerMenu/test_playthrough.py pal|ntsc d64|d81`) plays
all seven worlds in one run, switches all six trainer keys off and on in every world,
finishes each word with RETURN, leaves with ← and reaches the closing story screen.
Not tested: real hardware.

Also checked in VICE: loading from the bus-level file system device (an SD2IEC stand-in)
with the KERNAL fallback, a second drive on the bus and booting from drive 9.

A checklist for tests on real hardware (in German): [HARDWARE-TESTS.md](HARDWARE-TESTS.md).

## Building

```bat
Build.cmd
python TrainerMenu/build_newmenu.py
bash TrainerMenu/run_wordkey.sh
python TrainerMenu/test_guide.py pal
```

`Build.cmd` audits the original NIB/G64, reconstructs the resource streams with the
original depacker and builds and verifies the regional disks; `build_newmenu.py` adds the
menu, guide and trainer (KickAssembler) and first proves that its disk step reproduces
the released images. Needs Windows, Python 3.9+ with py65 and Pillow, ACME, Java with
KickAssembler 5 (`KICKASS`), MSYS2 GCC, VICE 3.10 and
[TrainerMenuKit](https://github.com/mburgst/TrainerMenuKit) next to this folder. Tool
paths are listed in `tools/TOOLING.md`. The cc65 snapshot for the Krill builds is not
included; get it from <https://cc65.github.io/>.

**The original disk images are not part of this repository.** Put your own copy of the
preservation capture in `Original/` with the names and hashes from
`Original/provenance.json` (C64 Preservation Project, UK PAL).

How the protection was handled: the original was run in VICE, its loader and depacker
were captured and the resource streams rebuilt and checked against native RAM, so the
protected initializer is never executed (`Analysis/protection-analysis.md`).

## Repository layout

| Path | Contents |
|------|----------|
| `Dist/` | Current disks and checksums |
| `TrainerMenu/` | Menu definition, guide, in-game trainer (KickAssembler), build and tests |
| `Source/` | Boot, loader wrappers, NTSC support, Krill adapters |
| `tools/` | Build, packaging, audit and qualification tools; `tools/vendor/` pinned third-party tools |
| `tests/` | VICE qualification scripts |
| `Docs/` | Game guide text, pictures, development and Krill notes |
| `research/`, `Analysis/` | Preservation audit, trainer catalogue, protection and loader research |
| `Original/` | Provenance of the original capture (images not included) |
| `CHANGELOG.md` | All versions |

Player documentation as text: [`README.txt`](README.txt) and `Docs/GAME-GUIDE.txt`.

## Credits and license

- Original game: System 3 / Euphoria and its credited authors.
- Loader: Krill's loader r194 by Gunnar Ruthenberg; earlier editions used Bitfire by
  Tobias Bindhammer (Bitbreaker).
- Packer: Dali 0.3.5 by Tobias Bindhammer, based on Salvador by Emmanuel Marty.
- Third-party tools keep their own licenses under `tools/vendor/`.

Our own code (crack, loader glue, trainers, menu, guide, fixes, build and test tools) is under the MIT license, see [LICENSE](LICENSE). It does not cover the original game, its graphics, music and data, or the third-party tools, which keep their own rights. This is a preservation and hobby project.
