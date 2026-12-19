# Native transition qualification

The final playable disk SHA-256 is
`fd2bc736bb502a04de391b35659bd24f59d2d6b3aaed6f6943c422d464bb2f63`.
`Native/bitfire-transitions-stable-01/qualification.json` records a **pass**
from a cold boot using PAL VICE 3.10 and true 1541 emulation. The owned emulator
closed normally; no forced process termination was required.

The test selects the original game branch, uses actual joystick fire for the
picture and attract screen, and reaches native level-0 gameplay. For subsequent
progression it invokes the original shop full-word action `$2a2b` and goal-success
routine `$25de`, then restores the foreground CPU context and lets the original
IRQ and mainline execute. These are controlled progression fixtures, not a
manual playthrough. No loader or goal flags are patched by the fixture.

| Resource | Exact original bytes at load return | Transition IRQ calls | Music calls |
| --- | ---: | ---: | ---: |
| 01 | 19,840 | 106 | 106 |
| 02 | 19,840 | 133 | 133 |
| 03 | 19,840 | 109 | 109 |
| 04 | 19,840 | 115 | 115 |
| 05 | 19,840 | 112 | 112 |
| 06 | 19,840 | 122 | 122 |
| 07 (ending) | 19,840 | 114 | 114 |
| 00 (ending wrap) | 19,840 | 0 | 0 |

All seven prefetches enter and return with IRQs enabled. The ending's original
return path deliberately executes `SEI`, so the resource-0 wrap correctly runs
with IRQs disabled. The test advances the ending animation to its fire prompt,
uses actual joystick fire, verifies that wrap's exact resource bytes, and reaches
stable level-0 gameplay again.

Stable gameplay captures count 120 actual `$16ad` gameplay raster-IRQ entries
before taking screenshots at the original foreground location `$15c4`. This
avoids interpreting a fade or a host-time sampling interval as a presentation
failure. The original G64 baseline `Native/original-transitions-fresh-05` also
passes from a cold boot: resources 01–07 and ending-wrap 00 all match exactly,
the real ending fire input works, and level-0 gameplay resumes. Original
IRQ/music counts during resources 01–07 are 775, 904, 821, 830, 725, 913, and
907 respectively. The ending-wrap count is zero, matching its IRQ-off contract.
Both owned emulators closed normally and both working media copies remain
byte-identical to their source images. The older fresh-04 baseline waited at
the normal ending fire prompt without providing fire; its timeout was an
incomplete ending-input test, not an original-media failure.

An image comparison of the fresh-05 baseline against the final build finds
identical initial level-0, level-3, ending-fire-prompt, and wrapped-level-0
captures. For levels 1, 2, 4, 5, and 6, differences
are confined to 4–256 pixels in the HUD region (union bounds x=292–365,
y=202–230), containing the animated centre indicator and timer. The visible level
scenery matches. Gameplay is not globally synchronized to identical animation
and random timing, and this is not a claim of complete pixel equivalence.
Per-capture hashes, difference bounds, and source/working-image immutability
checks are retained in `native-transition-comparison.json`.

The native tests establish the observed PAL/1541 paths. They do not certify
physical drives, NTSC gameplay, every gameplay interaction, SD2IEC, 1581, or
preservation of physical flux and weak-bit behaviour in the original capture.
