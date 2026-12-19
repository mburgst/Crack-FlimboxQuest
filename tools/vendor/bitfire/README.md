# Bitfire current source, pinned 2026-10-24

Primary repository: https://github.com/bboxy/bitfire

Pinned commit: `5a3964b533656332c12cc0904f2ce92f44499c6f` (2026-09-10). The source archive `upstream-5a3964b5.zip` was downloaded directly from GitHub's codeload endpoint. SHA-256: `39b9aa9a92d901d73bc4f377e70f289b9891693b6108df7e58ed751732c19c9e`.

The unmodified archive is preserved, and `source/` contains the extracted source bytes. The Salvador git submodule is absent from codeload; the separately vendored official Dali035 executable is used for compression. The loader, streamer and disk writer all build from this source snapshot. No game files or cracked-release code are inputs.

This snapshot is 42 commits ahead of the official v1.2 tag. The [CSDb V1.1 page](https://csdb.dk/release/?id=214232&show=all) links the primary repository; the author's 2023 comment specifically recommends its updated source over that old package. This pin is described as current repository source, not a newly numbered stable release.

Build: `python tools/build_bitfire.py`, optionally `--resident 0403 --install 1000 --zp f0 --out Build/Bitfire`. The script reads `Source/bitfireconfig.inc`, copies the utility source into its own output work folder, mirrors parent include files for ACME 0.95.6, assembles raw resident/drive payloads plus a CBM-format installer, exports symbols, then compiles the native disk writer. It leaves this vendor snapshot unchanged.

Output files include `resident.bin`, `resident.prg`, `installer.prg`, `drivecode.bin`, `loader_acme.inc`, `symbols.json`, `d64write.exe`, `footprint.json` and `build.log`. At the selected addresses the full streaming resident uses 511 bytes `$0403..$0601`, with 11 ZP bytes `$f0..$fa`. The installer uses `$fb..$ff` transiently and requires a constant `$37` at `$00` for LAX. The installer detects hardware and rewrites IRQ/NMI vectors/timers; call it before restoring and starting original game interrupts.

`lda #index; jsr bitfire_loadcomp_` performs load plus Dali streaming depack; `bitfire_loadraw_` performs raw loading. Use generated symbols rather than hardcoded addresses after relocation. Standard disk command example:

```text
Build/Bitfire/d64write.exe -c game.d64 -h "FLIMBOS QUEST" -i FQ --side 0 --boot boot.prg -b level0.lz -b level1.lz -s note.prg
```

Bitfire levels use custom numeric directory entries/full 256-byte sectors, while the BAM and visible boot files remain standard. A normal PRG extraction D64 is a separate artifact. The native installer honors `$ba` and mutes passive supported devices 8..11; native 1581, arbitrary additional bus devices, KERNAL fallback and all SD2IEC firmware versions are not supported guarantees. See the full research report for compatibility limits and required tests.

Retain `source/LICENSE` and all source notices. Binary distributions must reproduce the copyright and license in accompanying materials; credit **Bitfire by Bitbreaker / Tobias Bindhammer**. The matching Dali tool and Salvador attribution must also be retained.
