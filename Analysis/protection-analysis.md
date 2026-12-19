# Original bootstrap and protection analysis

Analysed on 2026-10-24. All game bytes used here come from the unchanged original
G64, SHA-256
`dd2df9fb359d6d2a3aab1ef4de23a7c3f6b855389d76ba0329f572a4f8f38700`.
No third-party crack, trainer, or patch was used.

## Inputs and reproducible evidence

- DOS bootstrap: `Analysis/Extracted/flimbos_quest-trailer-audit/files/00--FLIMBO_S_QUEST-.prg`,
  247 bytes, load address `$0302`, SHA-256
  `faf06ecb17e0ccc9b621b3806431408a22cdb393c53d85e4ba988b6a33738eac`.
- Second DOS file: `01-COPYRIGHT_1990.prg`, 3423 bytes including its `$d100`
  header, SHA-256
  `e007626638d8ebf43aabcd3eb57725510e8440b5fc6b6a6351a38f5067117bbc`.
- Existing native menu RAM: `Analysis/Native/original-pal-01/ram-05.bin`, SHA-256
  `9efef559309437e20d3c218e750dc5fd4bc90df1a5c2ef10bf811d41d02b3cff`.
- New original-only native capture at the first `$0400` loader entry:
  `Analysis/Protection/native-before-menu-01/ram.bin`, SHA-256
  `4cf73c91ef1f202f10fae83ea4b7709d48beabb514565170f43294923318c82f`.
  `capture.json` records PC `$0400`, X `$11`, `$01=$37`, and owned-emulator
  closure. The source hash is unchanged. This boot used a disposable image copy
  and no game RAM/register patches.
- `tools/protection_inspect.py` reproduces the CPU-only stages and emits
  disassemblies/hashes. Run with a fresh output folder:

```powershell
python .\tools\protection_inspect.py --out .\Analysis\Protection\offline-chain-02
```

`Analysis/Protection/offline-chain-01/derivation.json` and corresponding
`stage-*.bin`/`.txt` files contain the completed run. This is a flat-memory py65
derivation, not a VIC/CIA/drive timing simulation. It deliberately stops before
TIMEX executes. Its `$02ab..$02fe` setup bytes match the native capture exactly.

## Bootstrap/depack chain

The bootstrap overwrites the BASIC vector at `$0302` with `$0334`. The executable
entry is `$0334`, not the PRG load address. It turns the screen off, selects
device 8 through SETLFS at `$0342`, sets the second filename through SETNAM,
and calls KERNAL LOAD at `$0359`.

LOAD has A=0, X=1, Y=8 and secondary address zero. Therefore the second file is
loaded at **`$0801`**, overriding its `$d100` file header. Disassembling its disk
header address as executable code gives misleading results.

The post-LOAD bootstrap at `$035c` uses a key at `$03b3`, self-modifying indexed
pointers, XOR loops, and a stack-return rewrite. Executing those original bytes
reaches `$0819` after 18,011 instructions. Initial stack values `$f6`, `$f8`,
`$fa`, `$fc`, `$fe` produce the same decoded secondary payload and entry.

At `$0819`:

```text
0819  78        SEI
081a  a930      LDA #$30
081c  8501      STA $01
081e  a277      LDX #$77
0820  bd5308    LDA $0853,X
0823  5d0308    EOR $0803,X
0826  9d0001    STA $0100,X
```

This derives the 120-byte unpacker at `$0100`. The next loop XORs the packed
stream with `$aa` while moving it. `$0850` then jumps to `$0100`; the packed
file visibly identifies itself as `MDG PACKER` after the bootstrap XOR.

The `$0100` unpacker uses marker `$cb`. Its commands include literal bytes,
repeated-byte runs, a destination/banking/marker change, and termination. The
original code is emulated directly; no substitute game unpacker is assumed.
After 63,946 total instructions the unpacker reaches `$1ed5`.

`$1ed5` disables interrupts and configures CIA, VIC and SID registers, sets SP
to `$ff`, then copies `$12a7..$27ff` to `$02a7..$17ff`. It reaches TIMEX entry
`$02ab` after 85,952 total instructions.

## TIMEX is timing-dependent code protection

The native RAM contains the identification
`TIMEX-SYSTEM 3.0(C)BY IVO HERZEG'90` at `$00d7`.
The setup at `$02ab` copies `$0dd5..$0ed4` to zero page. It installs IRQ `$02ca`,
enables raster IRQs, and initializes CIA timers. The IRQ code accesses `$dc04`,
`$dd04`, `$d011`, `$d012`, the interrupted PC on the stack, and self-modifying
zero-page instructions. `$0059` writes a transformed byte to the interrupted
code address through `STA ($27),Y`. Ordinary static disassembly of the still
encoded initializer includes many invalid opcodes and cannot prove a safe
branch patch.

The original native boot passes this timing stage and reaches the resource
loader. The first observed call enters `$0400` with X=`$11` (resource 17), then
the initializer returns to `$0ba1` (`CLI`) and jumps to `$6000`. That is the
original game/story selection program. Later menu idle samples at `$01c5`
therefore show an already-passed TIMEX stage.

## Concrete replacement and compatibility locations

These locations are verified original bytes; no patches below have been applied
by this analysis helper.

| Address | Original bytes | Meaning and useful change boundary |
|---|---|---|
| `$033e` | `a2 08` | Hard-coded device 8 before SETLFS. `a6 ba` (`LDX $ba`) is a same-size candidate for using the KERNAL's last selected device if retaining the original DOS bootstrap. It is a compatibility change, not a protection bypass. |
| `$0b9c` | `a2 11` | Select original menu resource 17. |
| `$0b9e` | `20 00 04` | First call of the resident resource loader. The following original continuation is `$0ba1: CLI; $0ba2: JMP $6000`. A replacement startup can load the same decoded resource through the new loader and continue at `$6000`, bypassing the entire TIMEX/drive-install stage. |
| `$01d8` | `a2 12` | Menu's story selection uses resource 18. |
| `$01da` | `20 00 04` | Story loader call; continuation restores KERNAL configuration and jumps to `$1000` at `$01ec`. |
| `$01f4` | `a2 10` | Menu's game selection uses resource 16. |
| `$01f6` | `20 00 04` | Game loader call; continuation jumps to `$ac00` at `$01f9`. |
| `$0400` | `a9 00 85 3d 20 b8 05` | Existing resource-loader ABI entry. Maintaining this address and X resource selection can preserve original callers while replacing transport/depacking. Confirm the complete ABI and register/banking contract with the resource-analysis results. |

For the requested new DOS/Dali release, the useful protection-removal boundary
is the **replacement startup plus the `$0400` resource service**, working from
the already-decoded original resources. Starting from those resources avoids
requiring the protected initializer to execute. The initializer also performs
hardware setup: reproduce the required state explicitly and verify native
startup before declaring an equivalent replacement.

## Physical protection: established limits

The original image has 668 checksum-valid standard sectors. The 15 unavailable
logical sectors are all on track 18: sectors 2, 3, 5, 6 and 8 through 18. Their
GCR data records are invalid. Both normal DOS file chains are complete.
This establishes unusual track-18 data; it does **not** establish which of
those records are read by a physical protection check or distinguish weak-bit,
signature, or other physical behavior by itself.

No isolated physical-check branch is yet proven. Inverting an arbitrary branch
in the TIMEX-encrypted initializer would be unsupported. A safe minimal branch
patch would require capturing the original drive initializer before it is
overwritten and proving its success/failure contract. The complete transport
replacement requested for this project makes that branch unnecessary, but the
remaining uncertainty must not be reported as a located one-byte crack.
