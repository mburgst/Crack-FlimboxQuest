# Trainer successor source review

25 October 2026. Read-only review of `Source/trainer-engine.asm`,
`ultimate-boot.asm`, `ultimate-loader-wrapper.asm`, the frontend/docs sources,
and `tools/build_ultimate.py`. No game or build source was changed by this
review. This is source review, not native acceptance of the successor disk.

No blocking defect was identified in the reviewed current runtime. Positive
native tests remain required for the paths listed below.

## Original-code and memory contracts

- The gameplay hook replaces `$15c4: LDA $31; BNE $15cb`. The original alive
  continuation is `$165c`; the engine replays the load and routes to those exact
  two destinations. X/Y and the incoming P are restored before the replayed
  load, which then produces the original A/N/Z. The hook does not use the
  loader's high-zero-page workspace.
- The retired selector allocation ends before original variables at `$02a7`.
  Original scratch byte `$0250` is explicitly excluded from trainer state.
  Besides the existing first-transition native write-watch evidence, this
  review compared the protected original's initial-gameplay RAM against every
  saved RAM state in `Native/original-transitions-fresh-05`: all level loads,
  stable levels, ending entry, ending fire prompt, wrap load and stable wrapped
  level 0. The proposed resident bytes `$01c0..$024f` and `$0251..$02a6` were
  unchanged in all 18 files. This is sampled evidence, not proof that no
  transient write or untested path can touch them.
- The helper uses guarded zero padding after the pinned late Bitfire adapter,
  beginning `$7879`, and assembly rejects an end above `$7900`. Changing
  Bitfire configuration or helper layout needs a new reserved-area check.
- The builder binds all baseline resources to their prior manifest hashes,
  checks trainer-off opcodes against the pristine original, guards the hook
  bytes and zero helper area, and emits a separate successor disk. The two
  previous delivery disks are not build outputs of this script.
- The frontend flags and starting world are staged at `$06f0..$06f6`; the
  original menu resource at `$6000..$6bff` does not overlap those bytes. The low
  trainer is installed after main resource 13, when the selector is retired.

## Flags, patches and input

- Life protection changes DEC to absolute BIT; the immediate following branch
  tests N. A normal nonnegative life counter preserves the intended no-game-over
  branch. This does not itself prevent all environmental deaths.
- Countdown protection substitutes BIT for a JSR. The next call at `$1c68`
  enters `$2877`, whose first instruction loads A before its branches. It does
  not consume the BIT result as its initial condition.
- Credit protection makes the insufficient-credit branch fall through and
  replaces money stores with same-length BIT instructions. The existing
  already-owned-item checks and action dispatch remain present. Native purchase
  tests must establish the full behavior; source inspection alone does not
  prove every shop path.
- Invulnerability and range replace AND-immediate with LDA-immediate using the
  same instruction width. The relevant immediate branches therefore see the
  selected constant. Ordinary off bytes are restored when toggled off.
- Rapid fire preserves the original projectile/animation path. The current
  apply routine clears the original firing latch when rapid fire is enabled,
  allowing a held fire button to arm it immediately. Turning it off restores
  ordinary trigger/delay opcodes; native held-fire toggling should still be
  checked for unexpected extra shots.
- Start-world initialization explicitly tests the chosen world after the range
  comparison, so world 0 retains the original `$16` reuse displacement while
  nonzero worlds force the chosen resource load.
- Runtime keyboard scanning briefly masks IRQs while changing CIA1's selected
  row and restores the original row 7 before restoring P. It assumes the
  original gameplay DDRA/DDRB contract. The main engine does not change CIA2
  or Bitfire's IEC latch. F1/F3/F5/F7 and digit 1/2 matrix masks match the six
  labels; row-7 bit 1 is the physical C64 left-arrow key.
- Edges suppress held keys on the first runtime scan and require release before
  a repeat. Left-arrow invokes the original full-word and goal-success routines,
  with guards against dying/setup/completion state, then lets the original
  foreground and IRQ transition run. It does not install a separate loader path.
- Runtime code patch stores are byte-atomic, but their full batch is not under
  SEI. A timer IRQ can observe an option taking effect partway through a frame.
  The inspected immediate continuations do not create a multi-byte torn
  instruction; native music/raster checks are still appropriate.

## Required native acceptance and limits

The early frontend's reversed CIA scan produced false upper-PA key inputs with
the VICE joystick device and is being replaced by normal PA-output/PB-input
scanning. That initial implementation is not accepted by this review. Qualify
the corrected frontend using both keyboard and joystick, including docs paging,
debounce, option persistence and both game/story choices.

Required successor tests include all flags off against baseline behavior;
individual hotkeys on/off and held/released; every selected start world; life
loss, pit death, restart and game over; credits on/off on shop entry, every item
and exit; arrow-left across all worlds, ending and wrap; and the prior IRQ/music
and device-number contracts. Story/intro exit followed by death needs an
explicit check if the successor offers a route from story back into game.

The modeled CPU trainer proof verifies emitted instructions and reversible
patch bytes. It cannot replace native CIA input, raster, sound, shop, collision
or complete game-event testing. Original-code progression fixtures remain
distinct from a manual playthrough and physical hardware certification.
