# Original-derived trainer map

2026-10-25. All game instructions and data below come from the unchanged original
main resource `Resources/13-0803-9a7f.prg`, SHA-256
`5b32f0d44394d172162577f7fd13c30beaa629957073e22df5d59f80675b0c31`.
No external crack, trainer implementation or patch bytes were used.

## Six independent effects

| Option / runtime key | Original operation | Enabled operation and boundary |
|---|---|---|
| Unlimited lives / F1 | `$15d5: DEC $02af`, followed by `BMI` game over. `$02af` is the binary life count, initialized to 3. | Change opcode `$ce` to `$2c`, `BIT $02af`. The existing count does not decrement; its nonnegative bit7 retains the live continuation. Death animation still happens. |
| Unlimited time / F3 | `$1c65: JSR $2835`. That routine decrements the BCD timer `$25:$24` (minutes:seconds), then sets `$13/$33` on expiry. | Change opcode `$20` to `$2c`, `BIT $2835`, retaining instruction length and skipping the decrement. It does not reset time already expired. |
| Unlimited credits / F5 | Shop subtracts the BCD balance `$02ab..$02ad` at `$226b..$2282`, rejects unaffordable purchases at `$2283`, and writes the new balance at `$229f/$22a4/$22a7`. | Change the rejection branch displacement `$2284` from `$2b` to zero, so either carry path reaches the existing purchase checks. Change the three balance-store opcodes to `BIT absolute`. Purchases are free even with zero balance; collection and displayed balance stay authentic. This avoids BCD overflow from repeatedly forcing 999999. |
| Invulnerability / F7 | `$42cc: LDA $3f; AND #1; BEQ $42d5`. Unprotected enemy contact sets `$33=1` at `$42d7`; the protected path goes to `$43bf`. | `$42ce: AND #1` becomes `LDA #1`, taking the original protection/contact-reward path. This independently supplies the collision protection without altering item ownership. It does not resurrect a death already in progress or suppress timeout. |
| Long shots / 1 | `$18e0: LDA $3f; AND #2` selects `$28` range units versus `$09` for the normal bullet. | `$18e2: AND #2` becomes `LDA #2`, supplying long range to subsequent shots. The independent `$43af` enemy-damage upgrade test is left unchanged. |
| Rapid automatic fire / 2 | `$2519: STA $24f4` latches a shot until release; `$2522` loads `$0f` into cooldown `$73a8`. | Change `$2519` opcode `$8d` to `$2c` and cooldown `$2522` to 1. Applying enabled rapid fire also clears `$24f4`, so fire already held is rearmed. The original shorter animation gate `$73a7` still applies. |

The original shop action `$2a49` adds two **minutes** to `$25`; it does not add
money. Score is BCD `$02a8..$02aa`, money is BCD `$02ab..$02ad`. Invulnerability
and long shooting can be selected independently even where a historical release
combined them in one trainer.

`trainer_patch_lo`, `_hi`, `_off`, `_on`, and `_flag` are emitted tables in
`Source/trainer-engine.asm`. The build must guard every off byte against the
pristine resource. All ten off-byte comparisons passed in the emitted-code proof.

## Hook, input and skip

The foreground hook replaces the first three bytes at `$15c4`, originally
`a5 31 d0` from `LDA $31; BNE $15cb`. It saves X, Y and processor flags, then
restores them and replays the exact original branch into `$15cb` or `$165c`.
A is legitimately replaced by the original `LDA $31`. The hook does not execute
inside an IRQ and does not call the loader directly.

CIA1 normal keyboard scans select row0 using PRA `$fe`, then restore the
original game's row7 PRA `$7f`. Row0 PB4/5/6/3 are F1/F3/F5/F7. Row7 PB0/PB3
are 1/2; PB1 is the C64 **left-arrow** key. CIA DDRs are the original normal-game
contract DDRA `$ff`, DDRB `$00`; native validation must check them. The hook is
gated by original `$1e`, advanced after the last gameplay IRQ phase at `$1c8a`,
so it scans once per field rather than every busy-loop iteration. The short
row change/read sequence preserves I and briefly masks IRQs. Multi-site patch
publication also preserves I and masks IRQs for approximately 440 cycles, only
on initialization or a toggle. Neither runs during Bitfire loading. Keys are edge
detected, including left-arrow; holding a key never repeats a toggle or skip.
Held keys on the first runtime poll are suppressed.

Left-arrow calls original full-word action `$2a2b`, then original goal-success
routine `$25de`. The original foreground and dedicated transition IRQs perform
shop/completion, buffered prefetch, ending, and wrap. It is blocked while `$31`,
`$13`, `$3b`, `$15` or `$30` indicates death, expiry or an active transition/setup.
It never jumps directly into a loader or completion screen. The foreground hook
is available in active outside gameplay, not during story, title, shop or ending.

Starting world is a seventh frontend value, zero based 0..6. Initialization
sets the original `LDX #0` operand `$7984` to that resource number. For a nonzero
choice it sets the BEQ displacement `$7982` to zero, forcing the requested
resource reload on new-game setup. The pristine main-program `$998c` sentinel
is `$0a`; resources00..06 carry the matching world byte0..6 there, and no direct
`STA $998c` exists in the original main resource. Choice zero retains the
original displacement `$16`. The
original loader increments the next-resource number normally. Game-over/new-game
startup reuses the selected starting world; the original ending wrap goes to
world0. Starting-world selection has no runtime hotkey.

## Memory and native evidence

The trainer low resident occupies `$01c0..$02a6` and retains `$0250` as original
scratch, not trainer state. The old menu at `$01c0` is retired after selecting
the game. Original enemy/game state at `$02a7` and above is untouched. The helper
occupies `$7879..$78f4`, 124 bytes in the zero-filled tail after the existing
late Bitfire adapter; `$78f5..$78ff` remains spare. `trainer_initialize=$7879`,
`trainer_hook=$01c0`, `trainer_options_runtime=$0224` (seven contiguous bytes).

`Native/trainer-lowram-proof-01/proof.json` records non-stopping CPU write
watchpoints on `$01c0..$024f` and `$0251..$02a6` in the previously qualified FD2
disk. From the end of main-resource loading through title fire, first-level
initialization, 150 gameplay IRQs, one complete original-code transition and
another 150 gameplay IRQs, both counters remain **zero**. The owned PAL VICE
instance closed normally and the source media copy stayed unchanged. This is
positive evidence for those paths; the final trained build still needs all-world
and game-over qualification.

Upper RAM is not an alternative free area: `$7500/$7503` and `$75fe` buffer
22 pages into `$e800..$fdff`; charset replication at `$753b` also writes through
`$fff7`. `$0140..$01bf` are initialized tables, while `$02b1..$02d1` contain enemy,
delay, shop and game state. Those areas must not be reclaimed by assumption.

`trainer-engine-cpu-proof.json` executes the emitted assembled 6510 bytes in
py65, with a small modeled CIA matrix. All 448 combinations of 64 trainer states
and seven starting worlds pass, including pristine off-byte guards, each key's
press/hold/release/toggle-back sequence, original skip routines, held-skip
debounce, dying guard, `$0250` preservation and X/Y/SP/C/D/I/V preservation.
This is a code contract check, not native CIA or gameplay certification.

## Final native trained-build result

`Native/ultimate-trainers-03/qualification.json` is **pass**, bound to complete
delivery SHA-256 `25e95bb663294d56dbc0b7c1ad273e11211c73ec4890b9c7ba00b2cfaff9aeab`.
All six actual emulated CIA hotkeys toggle independently, hold without repeat,
and toggle back. Native original-instruction fixtures establish the life-count,
timer, zero-balance free-purchase, collision-protection and range contrasts.
Actual held joystick fire for75 fields produces one shot normally and nine with
rapid automatic fire. These fixtures do not claim a manually played collision
or shop purchase; separate story/death/shop checks are owned by the overall
release qualification.

Actual emulated left-arrow input enters original `$2a2b`, then `$25de`, and
advances through resource1..7 and the original ending/fire/wrap to0. Every19840-byte
resource is exact. With all six trainers enabled, all flags survive every world,
ending and restart. Holding the skip key across a transition does not skip again.
IRQ/music call counts for resources1..7 are respectively113,138,112,119,110,122,121;
the deliberate IRQ-off ending wrap has zero calls. The media copy stayed exact
and the owned emulator quit normally.

Native input-fixture correction: installed VICE3.10's diagnostic JoyPort2Device37
forces its upper CIA1 PA lines low, which selects extra keyboard rows. The
current [primary I/O-simulation source](https://github.com/VICE-Team/svn-mirror/blob/main/vice/src/joyport/joyport_io_sim.c)
ORs those upper bits high on reads. Thus this VICE test disables the diagnostic
device during KEYBOARD1.1 matrix actions, and uses it only for actual lower-five-pin
joystick-fire phases. This avoids a fixture-induced 2/F7 false pairing without
changing the trainer engine or emulated game RAM. Earlier trainer01/02 attempts
are retained as diagnostics, not the final acceptance result.
