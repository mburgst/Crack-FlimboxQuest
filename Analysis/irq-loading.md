# Original IRQ loading and replacement contracts

2026-10-24. Analysis uses the protected original's decoded resources and native
`Analysis/Native/original-game-pal-05` snapshots. No external crack implementation
is used. Resource numbers below are hexadecimal (`$13` is decimal 19).

## Native interrupt states

The title picture deliberately loads the main program while its raster/music
IRQ continues. Resource `$10` installs IRQ `$ad0f`, initializes the player at
`$b006`, executes CLI at `$aca7`, displays the picture, then calls `$0400` at
`$ace9` with X=`$13`. IRQ `$ad0f` calls music play `$b000` at `$ad88`.

An independent native original run observed:

| Point | PC | X | Processor status | Interrupt state |
|---|---|---|---|---|
| Main-program load call | `$ace9` | `$13` | `$20` | I=0, IRQ enabled |
| Main-program load return | `$acec` | `$00` | `$61` | I=0, IRQ enabled |
| First level load entry | `$7660` | `$00` | `$25` | I=1, IRQ disabled |

The title IRQ `$ad0f` executed **1,950 times during the original resource `$13`
load** in this run, measured with a non-stopping VICE execution checkpoint.
Menu selection was a documented PC=`$01ef` monitor override; no game RAM was
patched. The first-level observation restored the original title snapshot and
selected its fire continuation with PC=`$acf6`, again without RAM patches.
At first-level entry `$01=$35`, SP=`$1c`, and `$02a7=1` after selecting level 0.
All owned emulator instances closed normally.

First-level loading is intentionally different from loading under the picture:
the fire path executes SEI at `$acfb`, mutes title music through `$b003` at
`$ad06`, calls the original relocation/setup at `$5490`, then enters `$7900`.
`$793d` executes SEI and `$7956` disables VIC IRQs. The initial level calls
`$7500` at `$798b` and `$7509` at `$7992` before CLI at `$79dd`.
The replacement should preserve these original interrupt states. Adding CLI to
every load is incorrect, and disabling interrupts for the title's `$13` load
would remove original music and display activity.

## Call and scratch-memory contracts

Main-program resource loading is through `$7660`. The only direct caller found
is `$7635`, reached through `$7500 -> $7623`:

```text
762c  JSR $7638       ; swap the C000/E000 music/data regions
762f  LDX $02a7       ; next resource number
7632  INC $02a7
7635  JSR $7660       ; original streaming load/depack
7638  ...            ; swap C000/E000 regions back, using F0..F3
```

The original main loader/depacker itself uses `$f0..$fe`. Bitfire configured at
`$f0..$fa` therefore occupies the original streaming scratch area. This is
appropriate only in the loading phases whose IRQ handlers cooperate with it.
Normal gameplay and attract IRQs do use high zero page; it is not globally free.

The title IRQ plus its player has 914 statically reachable decoded instructions
in the captured state. Its zero-page operands are `$04..$11`, `$68`, and
`$7f..$86`; none use `$f0..$fa`. It also does not write `$00`. A Bitfire constant
at `$00` can remain stable during this title load, provided the wrapper saves
the incoming value, sets the required value, and restores it afterwards.

By contrast, attract IRQ `$7cb7` can reach `$81fd: STY $f0`, `$8213: DEC $f0`,
and `$821e: STA $f0`. Normal gameplay IRQ `$16ad` can reach routines around
`$513f..$5279` using most of `$f1..$ff`. Their existence must not be ignored,
but they are not the dedicated IRQ chain used for next-level prefetch.

## Next-level prefetch keeps IRQs active

The real next-level prefetch call is `$214a: JSR $7500`. After it returns, the
mainline waits on IRQ-owned `$22c7` and `$233a` and calls `$7503` at `$2155`.
Thus a global SEI around this transition would freeze the original animation
and can deadlock its synchronization.

The dedicated transition IRQ chain is:

```text
$21a3 -> $22db -> $2323 -> $23e5 -> ... -> $21a3
```

`$2338` explicitly executes CLI to allow its later raster interrupt to nest.
`$22ca` calls `$7506` while its state byte `$22c7` is active. That service copies
the current level's buffered data progressively and cooperates with the
mainline's next-level load. It uses self-modifying source/destination operands,
not the loader's high-zero-page scratch.

Static traversal of these four transition IRQ entries found no direct
`$f0..$fa` operand. The music player's indexed high-zero-page accesses in this
graph are based at `$e8` with its voice index, below the streaming scratch.
The original loader already uses `$f0..$fe` during this transition; preserving
the dedicated IRQ chain is essential to retaining that cooperation.

The initially unresolved instruction `$22ad: JSR $ffff` is the shop-action
dispatch. `$2262/$2268` replace its operand from tables `$73cb/$73d1`:

| Shop index | Target | Original operation |
|---|---|---|
| 0 | `$2a2b` | Set collected letters to the required count for the current level |
| 1 | `$0000` | Skipped by `CPX #1` / `BEQ` at `$225b/$225d` |
| 2 | `$2a42` | Set bit 1 in `$3f` |
| 3 | `$2a1d` | Add a letter and update the display |
| 4 | `$2a49` | Add 2 to the BCD value at `$25` |
| 5 | `$2a37` | Set `$3d=$ff` and bit 0 in `$3f` |

The five executable action graphs contain 70 decoded instructions and no
high-zero-page operands. During normal prefetch `$2253=0`, so the action branch
is disabled. The `$ffff` operand is not an unknown loader callback.

## Native transition fixture through original code

The complete shop/completion mainline entry is **`$1efc`**. It does not directly
install the dedicated IRQ; the normal gameplay IRQ does that after the game
sets its completion flag:

```text
1c57  LDA $15
1c59  BNE $1cad
1cad  LDA #$00
1caf  LDX #$a3
1cb1  LDY #$21
1cb3  JMP $791a      ; set next raster IRQ to $21a3, acknowledge, RTI
```

The original goal-success routine at `$25de` sets `$15=1` and `$7398/$7399=1`,
then returns through `$269b: RTS`. The gameplay mainline at `$166c/$1670`
observes `$15` and jumps to `$1efc`. Calling the original success routine through
a proper JSR/return fixture, then resuming a real gameplay state, allows the
original mainline and IRQ code to configure the transition naturally.

Prerequisites:

- The real gameplay state has reached IRQ `$16ad` / main gameplay after first
  level setup; original screen, banking, player state, buffers, stack and raster
  IRQs remain valid. Do not start from the attract/menu state.
- `$998c` is the current level index; after level 0 has loaded, `$02a7` is 1 and
  refers to the next buffered resource. Retain these values.
- Collected letters `$2709` must equal table `$73f9[$998c]` for completion.
  The original `$1fde -> $1fe6` comparison otherwise leaves the shop active.
  For a controlled progression fixture, original shop action `$2a2b` sets that
  exact full-word count and updates its display. Invoking it is synthetic
  progression through original code and must be labelled as such.
- Do not merely JMP `$20fe` from gameplay: that bypasses the IRQ and shop setup.
  Do not call `$1efc` while I=1; its wait routines require raster IRQs.

Once the word condition is satisfied, `$1fe3` jumps to `$20fe`, which prepares
the level-end display and reaches prefetch `$214a`. Useful checkpoints are
`$21a3` (transition IRQ installed), `$214a` (call about to run), `$7660`
(resource entry), `$7638` (stream return), and `$14a1` (normal gameplay
continuation via `$2195`). `$2150` and `$2158` are expected IRQ synchronization
waits, not automatic failures.

The final-level wrap is a distinct path: `$2178` calls `$7500` after resetting
`$02a7` to zero; `$217f` calls `$7509`. Cover it separately.

## Resident location is phase-dependent

The original moves its loader out of `$0400` because main-game screens reuse
`$0400..$07ff` as visible screen RAM. Attract IRQ `$7b83` writes `$0592..$0594`
and `$0598..$059a`. The text renderer at `$8236` writes `$05e6,X`. Other screen
clear/drawing routines write this region as well. A persistent Bitfire resident
at `$0403..$0601`, or an adapter immediately after it, is overwritten during
normal presentation.

The retired original loader region `$7660..$78ff` is 672 bytes and is reserved
for loader code in the original main program. It can hold the relocated
resident and adapter after the main program is loaded. Initial menu/picture/
main-program loading needs the earlier resident, because loading resource `$13`
itself writes `$7660..$78ff`. Runtime chip/drive state must be transferred to the
later resident before use. This two-phase placement preserves screen memory and
avoids executing a resident while its own file replaces it.

Native replacement qualification must cover both the picture's active music
load and a dedicated-IRQ next-level prefetch, checking music calls, raster
activity, scratch preservation, resource bytes, and return-state I flag. Build
success or a first-level load alone cannot establish seamless later loading.
