# Story-to-title border sprite correction

The optional story-return path in this conversion allowed the story's sprite
multicolor register to reach the original title unchanged. This is a conversion
state-handoff defect, not a newly established bug in the original game.

The original story executes `STA $d01c` at `$1539` with A=`$ff` in a later scene.
The new exit bridge disabled sprites at `$d015` but did not reset `$d01c`.
The frontend also left that register unchanged. The original title assumes the
cold-start value: at `$acaf` it enables sprites 0 through 6 with `$d015=$7f`,
sets horizontal expansion with `$d01d=$7f`, but never writes `$d01c`.
Consequently the border's hires sprite data was interpreted as multicolor.

`Source/story-exit.asm` now adds exactly one three-byte `STA $d01c` alongside
the bridge's existing A=0 sprite shutdown. Story initialization and all game
sprite routines remain original. The change executes after SEI, before the
replacement frontend is loaded. It does not touch CIA2/IEC state. The bridge
still fits below the original variables at `$02a7`; its `story_setup` symbol
moves from `$027e` to `$0281` and the builder uses the generated symbol.

The targeted test is `tests/qualify_title_sprite_mode.py`. Its cold story-first
case runs the real original story up to `$1539`, observes `$d01c=$ff`, exits
with joystick2 DOWN, selects the game through the real frontend, then inspects
the VIC I/O register at the first title sprite enable and after twelve title
raster IRQs. A non-stopping store checkpoint proves the title did not change
`$d01c` during that interval. No game RAM or CPU register fixture is used.

The unmodified PAL and NTSC editions reproduce the reported defect:

| Native report under `Analysis/Native/` | Image | Story | Returned frontend | First title sprites / twelve IRQs |
|---|---|---|---|---|
| `story-title-sprite-leak-pal-02` | PAL `ee436076...` | `$ff` | `$ff` | `$ff` / `$ff` |
| `story-title-sprite-leak-ntsc-01` | NTSC `dc7a8031...` | `$ff` | `$ff` | `$ff` / `$ff` |
| `story-title-sprite-direct-pal-01` | PAL `ee436076...`, qualified direct-title snapshot | not entered | not applicable | `$00` / `$00` |

The first exploratory restored-frontend probe (`story-title-sprite-leak-pal-01`)
timed out on snapshot-restored drive loading and is not positive evidence.
The fresh cold cases above avoid that fixture limitation. An earlier story
regression had exited after about 120 fields, before this later all-multicolor
scene, and therefore did not cover the reported handoff state.

Both fixed candidates passed fresh cold story-first execution:

| Native report under `Analysis/Native/` | Exact D64 SHA-256 | Story / exit entry | Frontend / first title sprites / twelve IRQs |
|---|---|---|---|
| `story-title-sprite-fixed-pal-01` | `604a6f0e46e359711d2ab42854e2fa42b62b79c1d93e05f0b841a0c5bfd00ce7` | `$ff` / `$ff` | `$00` / `$00` / `$00` |
| `story-title-sprite-fixed-ntsc-01` | `6371c239a9388d19a430569f32edd58ae0c5db24d680f1307eb0aa58feebedae` | `$ff` / `$ff` | `$00` / `$00` / `$00` |

The story therefore retains its intended multicolor scene until exit. Both
titles receive hires mode before enabling their seven border sprites, and
their original title IRQs leave that mode unchanged. The working media remained
byte-identical and both exact owned VICE processes exited gracefully. These
results qualify the three-byte fix on the recorded Bitfire r2 candidates;
they do not certify a later loader replacement without rerunning that image.
