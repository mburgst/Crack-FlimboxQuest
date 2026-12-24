# Flimbo's Quest – Ultimate Edition (C64 crack)

A from-scratch crack and conversion of **Flimbo's Quest** (System 3, 1990) for the
Commodore 64. The game is rebuilt from a preserved original disk capture, the
TIMEX-SYSTEM 3.0 protected loader is replaced by a modern IRQ loader, and a
trainer menu, game guide and an NTSC adaptation are added.

No other group's crack, patch, trainer or asset was used. All game code, graphics,
sound, story and levels come from the unchanged original.

![Trainer menu of the Flimbo's Quest crack with some trainers switched on](Docs/trainer-menu.png)

## Releases

| Disk | Description |
|------|-------------|
| `Dist/FlimbosQuest-Ultimate-Krill-PAL-NewMenu-r4.d64` / `.d81` | **Newest PAL disk:** the Krill edition with the trainer menu, in-game trainer keys and the eight-page guide |
| `Dist/FlimbosQuest-Ultimate-Krill-NTSC-NewMenu-r4.d64` / `.d81` | The same for NTSC |
| `Dist/FlimbosQuest-Ultimate-Krill-PAL.d64` / `.d81` | Krill edition with the earlier question-wizard menu; the NewMenu disks are built from it |
| `Dist/FlimbosQuest-Ultimate-Krill-NTSC.d64` / `.d81` | The same for NTSC |

The `.d81` images are exact DOS-file repacks of the D64s for 1581 drives. Older disks
(Bitfire editions, NewMenu up to r3, tester packs, the October backup) were removed from
the repository on 2026-12-24; they are in the Git history.

Checksums are in `Dist/*SHA256SUMS.txt`.

**Start:** `LOAD"*",8,1` and `RUN`, joystick in port 2. The Krill disks use the
native loader on 1541/1571/1581 and fall back to KERNAL loading on other devices
(for example SD2IEC). The Bitfire disks need a 1541 or true-drive emulation.

### New trainer menu (`-NewMenu` disks)

`Dist/FlimbosQuest-Ultimate-Krill-PAL-NewMenu.d64` / `.d81` and the NTSC pair are
the Krill releases above with only the frontend file (`FP`) exchanged for the shared
[TrainerMenuKit](https://github.com/mburgst/TrainerMenuKit) menu. The question wizard is gone: one
page with master switch (T), the six trainers (1–6), start world (7), story (F3),
guide (D) and start (F1), usable by keyboard or joystick. The screen is built once
and afterwards only changed lines are redrawn. All other DOS files are byte-identical
to the qualified Krill builds; the frontend keeps the old ABI and the `$2000-$3fff`
allocation.

Build with `python TrainerMenu/build_newmenu.py` (it first proves that the disk step
reproduces the released images exactly). Headless VICE checks via
`TrainerMenu/qualify_newmenu.py`, which runs the existing game and story
qualifications with the new menu: PAL/NTSC with and without trainers, story and
return, 1581 (PAL/NTSC) and the KERNAL fallback all passed
(`TrainerMenu/qualification-summary.json`). Checksums: `Dist/NEWMENU-SHA256SUMS.txt`.

### Keys as in the other cracks (`-NewMenu-r4` disks)

r4 moves the two letter keys of the in-game trainer to keys that are easier to find:
**SPACE** switches rapid/automatic fire (was S), **RETURN** finishes the spell word (was W).
F1, F3, F5, F7, C= and left arrow stay. The guide reader now works like the readers of the
other cracks: joystick or cursor keys turn the pages (both ends wrap), SPACE goes on, fire,
RETURN, D, RUN/STOP or left arrow go back to the menu. Only `FP` (menu, guide) and `FQ`
(low trainer, every address kept) differ from r3. Build: `python TrainerMenu/build_newmenu.py`.
Tests: `bash TrainerMenu/run_wordkey.sh` (PAL/NTSC, 1541/1581, story, game start with and
without trainers, KERNAL fallback, then RETURN, SPACE and left arrow in the game) and
`python TrainerMenu/test_guide.py pal|ntsc`. Passed in hidden VICE. Not tested: real hardware.
Checksums: `Dist/NEWMENU-R4-SHA256SUMS.txt`.

### W key: finish the spell word (`-NewMenu-r2` and `-r3` disks, RETURN since r4)

`Dist/FlimbosQuest-Ultimate-Krill-PAL-NewMenu-r2.d64` / `.d81` and the NTSC pair add one
trainer key to the new-menu disks: **W** completes the current spell word at once. The
world goes on; walk to Dazz's door as usual to finish it. Left arrow still skips the world
directly. W needs TRAINERS AVAILABLE = YES, like the other keys.

Only two files differ from the `-NewMenu` disks: the menu (`FP`, help texts) and the low
trainer (`FQ`). Passed in hidden VICE: boot, menu,
story and game start on PAL and NTSC with 1541 and 1581, the KERNAL fallback (PAL), and W
itself (PAL world 3 and 4, NTSC world 6 and 7, and no effect with trainers off). The walk to
the door is replaced by a call of the game's own door routine. Not tested: real hardware, a
complete run with W. Checksums: `Dist/NEWMENU-R2-SHA256SUMS.txt`.

### Updated game guide (`-NewMenu-r3` disks)

The eight-page guide on menu key **D** now describes the current trainer menu and every
trainer key including W. Only the menu file (`FP`) differs from `-r2`. The menu frontend,
the guide (`TrainerMenu/game-docs.asm`) and the in-game trainer (`TrainerMenu/trainer-engine.asm`)
are now KickAssembler sources; before the text changes they gave exactly the `-r2` disks.

Build: `python TrainerMenu/build_newmenu.py` (output `Build/Guide`, needs the Krill builds in
`Build/`, Java and KickAssembler 5; set `KICKASS` to the path of `KickAss.jar` if needed).
Tests, all passed in hidden VICE: `bash TrainerMenu/run_wordkey.sh` (PAL/NTSC, 1541/1581, story,
game start with and without trainers, KERNAL fallback, W key) and
`python TrainerMenu/test_guide.py pal|ntsc` (every page, stick control, choices kept). Not
tested: real hardware. Checksums: `Dist/NEWMENU-R3-SHA256SUMS.txt`.

## Features

- Trainer menu: master switch plus six separate options (infinite lives, infinite
  time, free purchases, invulnerability, longer shooting range, rapid fire),
  starting world 1–7.
- In-game hotkeys: F1 lives, F3 time, F5 free purchases, F7 invulnerability,
  C= range, S rapid fire, ← next world, W finishes the word (`-NewMenu-r2` and `-r3` disks).
- Original animated story and an eight-page game guide in the frontend.
- NTSC adaptation: fixes the PAL title deadlock on NTSC and runs game logic,
  timer and music on five of six fields; note tables are scaled for the NTSC clock.

Full player documentation: [`README.txt`](README.txt) and `Docs/GAME-GUIDE.txt`.

## Protection

The original uses TIMEX-SYSTEM 3.0 (Ivo Herzeg), whose initializer decrypts with
raster/CIA timing. The preserved original was run natively in VICE, its loader and
depacker were captured and the resource streams reconstructed and checked against
native RAM. The new startup loads the decoded resources directly, so the protected
initializer is never executed. Details: `Analysis/protection-analysis.md`.

## Building

Requirements: Windows, Python 3.9+, py65, Pillow, ACME (loader and older editions), Java with KickAssembler 5 (trainer, menu, guide), MSYS2 GCC, VICE 3.10
(`c1541`, `x64sc`). Tool paths are set explicitly in the scripts (see
`tools/TOOLING.md`).

```bat
Build.cmd
```

`Build.cmd` audits the original NIB/G64, reconstructs the resource streams with the
original depacker, builds both Bitfire profiles, the regional disks and verifies
each disk. Native VICE qualification (`tests/`) runs separately.

**The original disk images are not part of this repository.** To rebuild, place
your own copy of the preservation capture in `Original/` with the file names and
hashes listed in `Original/provenance.json` (C64 Preservation Project, UK PAL).

The cc65 snapshot used by the Krill builds is not included either; download it
from <https://cc65.github.io/> and adjust the path in `tools/`.

## Repository layout

| Path | Contents |
|------|----------|
| `Source/` | 6502 sources: boot, loader wrappers, trainer engine/menu, NTSC support, Krill adapters |
| `tools/` | Python build, packaging, audit and qualification tools |
| `tools/vendor/` | Pinned third-party tools: Bitfire, Dali 0.3.5, Krill r194, nibtools |
| `tests/` | VICE-driven qualification and probe scripts |
| `Docs/` | Game guide, development notes, Krill integration notes |
| `research/` | Preservation audit, trainer catalogue, loader research |
| `Analysis/` | Analysis reports and qualification summaries (bulk VICE captures are kept locally only) |
| `Build/Regional-*/manifest.json` | Build manifests of the regional releases |
| `Dist/` | Release disk images, tester packs and checksums |
| `Original/` | Provenance metadata of the original capture (images not included) |

## Credits

- Original game: System 3 / Euphoria and its credited authors.
- Loader: Bitfire by Tobias Bindhammer (Bitbreaker) and contributors, commit `5a3964b5`.
- Loader: Krill's loader r194 by Gunnar Ruthenberg.
- Packer: Dali 0.3.5 by Tobias Bindhammer, based on Salvador by Emmanuel Marty.
- Third-party tools keep their own licenses under `tools/vendor/`.

This repository contains no license grant for the original game. It is a
preservation and hobby project.
