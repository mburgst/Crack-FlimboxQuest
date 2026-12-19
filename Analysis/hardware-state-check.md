# Delayed CIA2 hardware-state check and stack failure

2026-10-24. This analysis and the patch are derived only from the protected
original game. The source G64 SHA-256 remains
`dd2df9fb359d6d2a3aab1ef4de23a7c3f6b855389d76ba0329f572a4f8f38700`.

## Cause

The main program checks CIA2's serial data register through its mirror at
`$dd2c`. The original loader leaves this register at `$ff`; the replacement
loader leaves it at `$00`. The game then uses the result to control an
intentionally dangerous self-modifying stack sequence. With the replacement's
hardware state, the sequence increments SP twice and returns into level data.

The resource bytes and first level can all compare correctly while this delayed
failure remains. It occurs only after leaving the attract screen for gameplay.
The native original baseline works, so this is not explained by the input test.

The original-derived correction is two bytes:

```text
CPU $26b7: b1 7c    LDA ($7c),Y
       -> a9 ff    LDA #$ff
```

This substitutes the value measured in a successful original run. The XOR,
subsequent state handling and successful stack path remain original code.
Guard the source bytes before applying it.

## Exact successful and failed read

`$2a8a/$2a8f` read pointer `$742f/$7430 = $dcc3`. The helper sets Y=`$69`, so
its effective read at `$26b7` is `$dcc3+$69 = $dd2c`, CIA2 SDR mirrored from
`$dd0c`.

Native CPU histories show:

| Step | Original | Replacement before correction |
|---|---|---|
| `$26b7: LDA ($7c),Y` | Reads `$ff` | Reads `$00` |
| `$26b9: EOR #$c4` | A=`$3b` | A=`$c4` |
| `$26bb: STA $7a` | Stores `$3b` | Stores `$c4` |
| `$2a97: BIT $7a` | Clears overflow V | Sets overflow V |
| `$2a99: BVC $2aa4` | Takes normal initialization path | Falls through `$2a9b` |

Evidence:

- `Analysis/diagnosis/original-setup-history-01/history.txt`, lines 5463–5469.
- `Analysis/diagnosis/bitfire-setup-history-01/history.txt`, lines 5379–5385.
- Raw binary-monitor histories are retained as `history.bin` beside each file.

Reading `$dd0c` from the monitor's **RAM bank** gives the RAM hidden behind I/O
and does not measure the CIA register. The CPU history establishes the actual
value loaded by the game instruction.

## Delayed stack corruption

`$2add` becomes `TSX` through self modification. The following byte sequence
contains a variable-offset BVC and, on one iteration, `INX; TXS`:

```text
2add  ba       TSX
2ade  50 01    BVC $2ae1
2ae0  e8       INX
2ae1  9a       TXS
```

On the original's V=0 path BVC skips INX. On the replacement's V=1 path it falls
through, increments X, and copies the incremented value into SP. This occurs
twice. A second form uses BVC offset 2 to skip another instruction on the
successful path. Treating this as ordinary static code misses the runtime
mutation and the flag dependency.

The fenced native comparison rules out earlier IRQ return corruption:

| Checkpoint | Original SP | Replacement SP |
|---|---|---|
| First IRQ `$16ad` | `$1b` | `$1b` |
| IRQ tail `$1c57` | `$1b` | `$1b` |
| RTI `$792e` | `$1b` | `$1b` |
| Wait-function RTS `$7919` | `$1e` | `$1e` |
| Main continuation `$14a1` | `$20` | `$20` |
| Setup entry `$2a8a` | `$1e` | `$1e` |
| Setup RTS `$2b75` | `$1e` | **`$20`** |

The replacement's final RTS therefore consumes unrelated bytes `$aa,$b1` at
`$0121/$0122` and enters `$b1ab`. It reaches BRK at `$b1ad` and an illegal opcode
at `$b1af`. The observed black display follows this incorrect control flow.
The CPU DDR remains `$2f` during the causal failure; a STORE watch on `$0000`
did not trigger before the failure.

Detailed captures are in
`Analysis/diagnosis/{original,bitfire}-irq-return-01/`, including native RAM,
snapshots, registers, screenshots, and raw 80-instruction histories. The longer
`*-setup-history-01` histories retain 16,384 instructions and the exact
self-modifying sequence.

## Independent causal correction test

`Analysis/diagnosis/bitfire-sdr-patch-01/diagnosis.json` records a separate native
run with only the two-byte `$26b7` correction applied to the loaded program.
It restores SP=`$1e` at `$2b75`, returns to `$14a4`, reaches main loop `$15c4`,
and continues to visible level 0 gameplay. `live-gameplay.png` was visually
inspected: forest scenery, player, HUD and GET READY are visible. The associated
`live-gameplay.vsf` retains the native state.

Reproduce the diagnostic from an existing matching snapshot:

```powershell
python .\tests\diagnose_gameplay.py --from-tail --patch-sdr `
  --snapshot .\Analysis\diagnosis\bitfire-irq-chain-01\1c57-tail.vsf `
  --out .\Analysis\diagnosis\bitfire-sdr-patch-02
```

The helper uses an execution breakpoint after the input-edge latch store,
avoiding the possible stale STOP event in an instruction-step command. It
records any deliberate diagnostic RAM patch. It modifies no source image or
build source. All emulator processes it launched closed normally.

## Scope

This proves a delayed loader-dependent hardware-state check and its original
successful value. The stack-booby-trap behavior supports identifying it as
protection rather than a normal gameplay dependency. It does not identify the
physical GCR/weak-bit check which establishes that state, and it does not prove
that every original protection has been found. Later level transitions and the
final-level wrap subsequently passed native qualification in both the original
G64 and final Bitfire build; see [native-transition-qualification.md](native-transition-qualification.md).

Three apparent low-memory calls found by unrestricted byte searching were
instruction-boundary false positives: `$1d79` overlaps `JMP $20be` and
`STA $03`; `$822b` overlaps `CMP #$20` and `BNE +2`. Such matches do not justify
copying the old protected bootstrap into the new game.

## Separate Bitfire integration issue: CIA2 bank-write contract

After the SDR correction, a fresh cold boot reached normal gameplay but the
first IRQ-active next-level prefetch stalled. This was a different issue from
the protection check and from restoring a drive snapshot.

Original IRQ code reads `$dd00`, changes the VIC bank bits, and writes the value
back while preserving live serial input bits. Bitfire's documented contract
requires writing only bank values 0–3 to that register during loading. Reflecting
serial input levels into its output latch can hold the bus in the wrong state.

A native STORE watch on `$dd00`, installed after resource 1's `$7660` entry,
caught the first offending write at **`$1a9f`**, A=`$8b`. The monitor stopped at
the following PC `$1aa2`, raster 194. This wrote `$88` in the upper bus bits
along with the intended VIC bank 3. The C64 subsequently waited at Bitfire's
`$7698` block-ready poll; the drive CPU waited at `$0351` in the middle of its
byte-transfer handshake.

Evidence is retained in
`Analysis/diagnosis/prefetch-bank-watch-01/{report.json,history.bin,history.txt,ram.bin}`.
The complete fresh failure state is
`Analysis/Native/bitfire-transitions-fresh-01/failure.vsf`, with registers and
context in its `qualification.json`. Its source disk hash is
`5611528654cfbd68d0c97374cd88507f982ddf280282141a8069773953414c57`.

The integration changes preserve each routine's intended VIC bank while clearing
the unrelated serial latch bits:

- Immediate operands `$16c6`, `$1a9c`, `$1db3`, `$7df3`, `$7f0b`:
  change the original `AND #$fc` to `AND #$00`. Where the original subsequently
  ORs bank 3, that OR remains in place.
- `$79bc` changes its initial `LDA $dd00` to `LDA #$03; NOP`; its following
  bank-3 OR and store remain compatible.
- The in-game loader adapter sanitizes the current `$dd00` output latch to its
  two bank bits before starting a transfer.

These are loader-integration changes, not further protection bypasses. The
original buffer swaps restore common main-program code during level loading;
the main-program source is the patch target. Raw level resources remain exact
original-derived data. Native qualification of the corrected build is recorded
separately by `tests/qualify_transitions.py`.
