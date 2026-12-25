# Changelog

Newest first. Older disks (Bitfire editions, NewMenu up to r3, tester packs) are in the
Git history.

## Tests (2026-12-25, disks unchanged)

New `TrainerMenu/test_playthrough.py`: a complete playthrough of r4 in one hidden VICE
run, without snapshots. In all seven worlds it switches SPACE, C=, F1, F3, F5 and F7
off and on, finishes the word with RETURN and leaves with left arrow; after world 7 the
closing story screen comes up. Passed on PAL and NTSC, D64 (1541) and D81 (1581).

## NewMenu-r4 (2026-12-24): keys as in the other cracks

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

## NewMenu-r3: updated game guide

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

## NewMenu-r2: W finishes the spell word (RETURN since r4)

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

## NewMenu: TrainerMenuKit menu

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

## Krill and Bitfire editions

The protected TIMEX-SYSTEM 3.0 loader was replaced, first by Bitfire (1541 only), then by
Krill's loader with a KERNAL fallback for other devices. The Krill editions came with a
question-wizard menu; the NewMenu disks are built from them. NTSC adaptation: the PAL
title deadlock on NTSC is fixed, game logic, timer and music run on five of six fields,
note tables are scaled for the NTSC clock.
