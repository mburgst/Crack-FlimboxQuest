# Krill qualification adaptation audit — 2026-10-27

The user selected Krill for the SD2IEC route during the Bitfire r2 regression.
Further Bitfire dispatch stopped. No game source or test implementation was
changed by this audit.

## Preserved partial r2 results

Four cold gameplay foundations passed; each used its exact build manifest and
finished with acknowledged QUIT, return code0, no kill, and its owned VICE
process closed. These are backup-candidate results, not a completed r2 suite.

| Case in Analysis/Native | Region | Initial choices |
| --- | --- | --- |
| r2-pal-master-no-01 | PAL | Master NO; six off |
| r2-pal-master-yes-01 | PAL | Master YES; six individual NO answers |
| r2-ntsc-master-no-01 | NTSC | Master NO; six off |
| r2-ntsc-master-yes-01 | NTSC | Master YES; six individual NO answers |

PAL disk SHA256: `604a6f0e46e359711d2ab42854e2fa42b62b79c1d93e05f0b841a0c5bfd00ce7`.
NTSC disk SHA256: `6371c239a9388d19a430569f32edd58ae0c5db24d680f1307eb0aa58feebedae`.

## Existing test assumptions

| Test/helper | Current assumption | Krill adaptation |
| --- | --- | --- |
| qualify_ultimate_game.py | Replays runtime writes by parsing Source/bitfire-state-copy.asm | Export runtime initialization/copy mutations in the new manifest, or use a backend-specific replay source. Keep byte-exact main RAM comparison. |
| qualify_ultimate_game.py, qualify_trainers.py, qualify_transitions.py | In-game entry7660 has X=logical resource; return checkpoint7638 | Keep the original logical adapter ABI, or export adapter entry and original-call return checkpoints. These are logical resource IDs, not a requirement for numeric disk filenames. |
| qualify_story_return.py | Protects installed Bitfire core0403..0601 from writes while story runs | Replace with the actual Krill immutable resident segments, exported by the build. Keep bridge0200..story_exit_end protection independently. |
| qualify_story_return.py | Runtime story patch104e JMP0200 and legal bank immediates02/03 | Retain comparisons if new adapter installs exactly these changes; otherwise describe intended runtime story mutations in the manifest. |
| All integration fixtures | Force1541, true-drive emulation, TrapDeviceN=0 | Add explicit native and KERNAL-fallback fixture modes. The current setup proves only native emulated1541 loading. |
| Trainers, transitions | Require IRQ entry enabled and music/transition-IRQ calls during level loads | Preserve strict assertions for native Krill. Measure and state fallback's ROM/vector/interrupt policy separately; do not silently weaken native checks. |
| Cadence, trainer CPU effects, keyboard helpers, frontend helpers, header check | Original game PCs, trainer symbols/options and generated frontend labels | Backend independent if current logical game/menu ABI is preserved. Supply new image/build folder and fresh qualified snapshots. |
| Old qualify_game.py / qualify_story.py | Historic Build/Game and Bitfire/bootstrap layout | Retain as old diagnostics; use the current regional integration harnesses for the new release. |

The generated PRG resource filenames in Build are test-side lookup names;
Krill's disk files can have normal zero-terminated PETSCII names. Keep a
manifest mapping from logical resource ID to each named packed/raw file and
its expected original-derived payload/hash.

## Essential integration observations

* NTSC SFX currently reclaims767e..7688 from the inactive converted Bitfire
  music hook. `tools/ntsc_patches.py` guards Bitfire-specific bytes there and
  redirects original2a6f to767e. A Krill resident must not overwrite this gate;
  relocate it deliberately if the new memory map needs the space. The cadence
  test observes actual original5104 calls and remains useful after relocation.
* Story return currently calls Bitfire04d9 with numeric files17/15, and the
  startup adapter transfers Bitfire resident state. These are source integration
  changes, not changes to the original game payload. Tests must use symbols and
  the new manifest rather than treating those internals as universal.
* The pinned Krill configuration already selects raw loading, NTSC support and
  LOAD_VIA_KERNAL_FALLBACK. Raw loading plus the version-matched Dali memory
  depacker avoids the old incompatible streaming Dali decoder.
* Krill install reads active C64 deviceBA. Its fallback resultsFB/FC differ from
  fatal installation errors; record the actual install result and the load
  backend used. A fallback test should reach an exported fallback checkpoint,
  not infer fallback solely from disabling true-drive emulation.
* KERNAL fallback maps ROMs, uses CIA1 timerA, may execute CLI and can delay
  raster IRQs. Validate0314/FFFE vector and memory mapping for each phase.
  Ending IRQs9196/96bb are in ROM-covered space; suspend/safely bridge them if
  fallback loading occurs in that state. Keep active device and other attached
  drives intact through story return, gameover/restart and ending wrap.
* VICE virtual-device fallback is an emulator compatibility test. It does not
  certify a physical SD2IEC firmware/drive or its uninterrupted IRQ timing.

## Proposed new qualification sequence

1. Hash-bind new PAL/NTSC artifacts and fresh native masterNO/YES foundations.
2. Run NO hotkey gate, YES six effects/held/chord inputs and actual left-arrow
   progression through all levels/ending/wrap; run regional120-field cadence.
3. Check story-to-title sprite mode, expanded docs, BASIC directory header,
   original death/restart and multi-device isolation on the new native loader.
4. Obtain equivalent fallback foundations through a genuine failed native
   install/selected fallback path; record installation status, named-file
   requests and success/error returns. Verify all payload bytes after load and
   Dali depack, original game continuation and active/passive device state.
5. Repeat the affected trainer, story/restart, ending/wrap and regional timing
   gates with explicit fallback expectations. State measured IRQ delays and
   hardware limits in release evidence.

Only new output directories and new build/image paths should be used. Previous
snapshots cannot qualify the Krill candidate because their image hashes and
resident protocols belong to Bitfire.
