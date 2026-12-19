# Krill successor integration

The current qualification result is `Analysis/KRILL-QUALIFICATION.json`, when
present. Candidate names and a successful build are not release approval.
Earlier Bitfire disks and tester/source archives remain preserved separately.

## Source and packing

All fifteen game resources still derive from the preserved original capture.
The build reads the pinned original-derived intermediate in `Build/Game`,
checks its hashes, removes its complete retired Bitfire resident allocation,
and installs independently assembled adapters. Outside game cracks supply no
code, trainer patches, or assets.

Krill r194 includes its author's two published 2024 fixes. Game files use the
matching historical Dali v0.3 from that distribution. `build_krill_dali.py`
builds the unchanged compressor; `build_krill_game.py` byte-proves every packed
resource with Krill's emitted memory decoder. The self-contained bootstrap uses
Dali 0.3.5 SFX independently. Its stream never enters Krill's older decoder.

## Memory and IRQ contracts

- Krill owns zero page `$6d..$7f`; native compact loading uses sixteen bytes
  within that range. The title SID player uses `$80..$86`, and the main sound
  player uses much of `$80..$f2`. Earlier `$e0` and `$7d` prototypes overlapped
  active player state and are deliberately unqualified.
- Startup/title loading uses `$c800..$cb65`. This is temporary: original main
  initialization copies ten pages into `$c000..$c9ff`, so a permanent resident
  at `$c800` is invalid.
- Gameplay retains the original entry `$7660` and return `$7638`. Native Krill
  occupies `$7663..$785c`; its request adapter and regional SFX gate end before
  the trainer helper at `$7879`. The native wrapper is fetched into `$ca00`
  before each resource. Original graphics expansion later reuses that memory.
- Standard KERNAL fallback loads an 870-byte temporary Krill core at `$ca00`.
  The resident fallback wrapper preserves stack, trainer file-table bytes,
  selected device and the original IRQ-enable contract. `$ce00..$cfdd` holds
  temporary context only while a load is active.
- KERNAL workspace overlaps the main sound player. The fallback RAM IRQ bridge
  switches `$80..$ff` between separate ROM-I/O and game copies, retaining sound
  state advanced by each original IRQ. The ROM IRQ bridge routes VIC IRQs through
  the original dynamically selected RAM vector and restores ROM mapping.
  This cannot remove the stock KERNAL's own IRQ delays.
- Clear KERNAL work `$90..$bf` while the music copy is parked, including the
  deferred IEC output flag `$94`. Music values are not valid ROM I/O state.
- The 870-byte helper uses masked VIC IRQs and no sprite DMA during stock LOAD.
  During the game-file transfer, five IRQ stores to `D015` are redirected to
  transient `$cf15` and restored afterwards. This alias is safe because each
  IRQ first restores music to ZP, then replaces its backup on exit. Native
  loading does not mask these stores. KERNAL-mode bank masks preserve IEC bits
  with `$fc`; native-mode masks use `$00` because its serial pins are inputs.
- KERNAL tables `$0259..$0276` overlap trainer tables. Install the low trainer
  after all startup loader files, then preserve those thirty bytes per fallback
  load. KERNAL may execute CLI: mask VIC IRQs during loads whose original caller
  had SEI, preventing execution of an IRQ routine being replaced by level data.
- NTSC high timing support occupies `$5000..$503f`, replacing the unused original
  parallel-transfer receiver entry, with original bytes guarded during assembly.
  Low timing support remains `$0121..$013e`. All KERNAL vectors at `$0314..$0333`
  remain available. The abandoned `$0300` prototype blocked NTSC KERNAL I/O.
- Three ending bank masks at `$90ab`, `$96d7`, and `$970e` clear non-bank output
  latch bits. Keeping the original `$fc` masks writes pulled-up input values into
  the IEC output latches, preventing the subsequent world-0 load with Krill.

The story keyboard setup lives in the surviving poll bridge below `$0259`.
Calling the early `$0400` adapter after loading the story is invalid, because
the temporary story core has replaced that adapter. Story exit also clears
`D01C`, including after the original later all-multicolor sprite scene.

## Disks and compatibility

Both regional D64s contain ordinary DOS files. Their BAM, directory chains,
file payloads and readable unshifted PETSCII header are audited independently.
The compact tester package includes the complete game, eight-page guide and
trainer controls; it excludes preservation masters, SDKs and large captures.

The normal path attempts native Krill installation and automatically accepts
documented incompatible-device results as KERNAL fallback. Holding SPACE when
RUN starts is an optional override. Device selection follows the device used
to load the bootstrap; only one primary drive supplies files.

On 29 October, the unchanged released PAL and NTSC disks passed an automatic
selection test with no SPACE input, then reached gameplay with byte-exact
resources and active music IRQs. Full serial drive emulation ran throughout;
only the drive's probe RAM byte was restored before its original RTS to model
the unchanged response of a device ignoring the execution command. The C64
program, RAM and CPU context were untouched by that response fixture. See
`Analysis/krill-automatic-fallback-verification.json`. This checks automatic
selection, not physical SD2IEC firmware. Firmware implementing native Krill
may correctly select native loading instead. The tester ZIP is unchanged.

Qualification records actual VICE drive/video configurations. Emulator tests
are not physical SD2IEC, Ultimate, CMD or real-drive certification. KERNAL
fallback can delay display and music. Normal NTSC means the tested 65-cycle,
263-line model; old 64-cycle NTSC and exact physical SID timing are unqualified.
