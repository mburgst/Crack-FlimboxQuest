# Original story and return-stack contract

Inspected original resources `12-0800-cfff.prg`, `11-6000-6bff.prg`, and
`13-0803-9a7f.prg`. No external crack implementation was used.

The original selection program copies its keyboard/loader branch to
`$01c0..$01fb`. Story selection at `$01d3` loads resource `$12`, selects
`$01=$37`, calls KERNAL `$fda3`, masks CIA1 IRQs, and jumps to `$1000`.
Game selection at `$01ef` loads picture resource `$10` and jumps to `$ac00`.
The existing replacement startup deliberately establishes **SP=$20** before
entering this original menu.

The story starts at `$1000`, installs its own IRQ/NMI vectors, and dispatches
animation events from `$104e` through table `$106d`. The six initial targets
are `$149f`, `$15e2`, `$1bad`, `$12c7`, `$1d70`, and `$1c0d`. Inspected event
continuations return to `$104e`. Its only direct CIA1 keyboard read is
`$1c7b: LDA $dc01`, compared to `$ef`; this is the space-key page advance.
No direct `JSR $0400`, `JMP $6000`, or `JMP $ac00` byte sequence exists in the
original resource. This inspection has not established an original story-to-
game return service. A new quick exit is a conversion feature.

Story presentation also destroys parts of the early replacement loader:

- `$1e05..$1e20` copies source `$7658..$7757` to `$0658..$0757`, and source
  `$7700..$77ff` to `$0700..$07ff`.
- `$1eaa..$1eb8` clears `$0608..$0657` while clearing corresponding display
  ranges. Other story rendering writes `$0692..$07b9`.

The early Bitfire core ends at `$0601`, but its resource adapter and private
state extend into `$0602..$06ff`. Therefore calling the early resource ABI
after the story without restoring it is unsafe. Options staged at `$06d0`
would also be overwritten. A new story exit needs an intact resident/adapter
backup outside story writes and must restore that code, clear pending story
IRQs, and restore a known startup/loader state before another disk load.

The main game's ordinary death path explicitly uses stack addresses:

```text
15ff  LDA $011f
1602  ADC #$bc
1604  STA $011f
1607  LDA $0120
160a  ADC #$fe
160c  STA $0120
160f  JMP ($011f)
```

Those fixed locations make the original stack convention part of the game
ABI. Resetting **SP=$20** when re-entering the original startup/game path is
essential. A story-to-game-to-death crash in a later conversion can therefore
be caused by that conversion's changed stack or damaged loader. It must not
be labelled a proven original-game defect without an original baseline
reproduction.

Static inspection is not a complete proof of all story commands or dynamic
references. Native story-exit, death/restart, and game-over checks remain the
appropriate integration gates for the new trainer build.

## Qualified successor return path

The trained successor adds a small `$0200` story hook and return bridge.
Placing this at `$01c0` while the story loads would overwrite the still-active
original caller/return at `$01d3..$01ec`, so `$0200` is deliberate. Non-exit
replays `$104e: LDA $1079` and continues at `$1051` without changing X/Y/C/V.
Joystick2 DOWN or RUN/STOP exits through the bridge with IRQs masked and
SP=$20. It restores the overwritten `$0602..$06ff` adapter with Bitfire file17,
reloads the frontend with file15, then uses the original menu's complete setup
and selected branch. Story options reset to frontend defaults on return.

Story bank writes at `$109f/$11b7` use values2/3, preserving the original VIC
banks while satisfying Bitfire's IEC latch contract. The original selector's
`JSR $fda3` is redirected to `story_setup`, which establishes just CIA1's
keyboard row and DDRs. Actual local KERNAL901227-03 code at `$fda3` also resets
both CIA control registers, writes `$dd00=$07`/`$dd02=$3f`, configures timers,
and changes CPU-port values. A fresh bank-only diagnostic retaining that full
IOINIT still stalled during the return load; using the narrow setup plus legal
bank writes passed. This establishes the required replacement contract; it
does not isolate one individual IOINIT register as the sole cause.

For successor SHA-256
`25e95bb663294d56dbc0b7c1ad273e11211c73ec4890b9c7ba00b2cfaff9aeab`:

- `Native/ultimate-story-return-death-04` cold-loads on device8, exercises native
  F3 input, 134 story IRQs with zero core writes, DOWN exit, frontend/F1 return,
  three ordinary deaths, and game over. Each death uses a labelled original-
  code damage fixture and returns to live foreground with SP=$20.
- `Native/ultimate-story-return-death-11-runstop-01` repeats on active device11
  with passive8/9/10, uses RUN/STOP, completes the same death/game-over checks,
  and uses actual fire input to start a new game with three lives and SP=$20.
- Every observed ordinary death rewrites `$15e8` to return target `$14a4`, then
  reaches live foreground `$15c4`. Expecting `$14a1` was an earlier test error.

The source media copies remain unchanged, and all owned emulators close
normally. These are native emulator regression fixtures, not a manual
enemy-collision playthrough or physical-hardware certification.
