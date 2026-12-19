# Flimbo's Quest: CSDb research and loader choice

Checked live on 2026-10-24. Other releases were consulted only as public metadata and a screenshot, for feature ideas and regression tests. No cracked game binaries, assets, trainer implementation, or game patch bytes were downloaded or reused.

**Current decision: Bitfire with Dali streaming**, following the user's explicit preference and requirement to preserve interrupt-driven presentation. The earlier Krill study below is retained as an alternative evaluation, not the selected production loader. Bitfire uses a standard 35-track D64 container with its own internal file layout; a separately extracted normal DOS-file D64 is needed to satisfy ordinary-file delivery as well.

## Releases and useful regression cases

The [live Flimbo release search](https://csdb.dk/search/?seinsel=releases&search=Flimbo&all=1) returned 57 entries, including imports, music, previews, tools and full game releases. The most relevant metadata:

| Release | Source-backed finding | Implication for our original-derived version |
|---|---|---|
| [Illusion + A Touch of Class +6F](https://csdb.dk/release/?id=6331&show=all), 1990-07-05 | Sauron credited for crack/trainers, Pudwerx for NTSC fix; marked NTSC fixed. | NTSC is a distinct requirement to investigate. The loader's NTSC support alone does not fix PAL game timing. The exact six trainer choices are not documented in the page. |
| [Genesis Project +4](https://csdb.dk/release/?id=50813&show=all), 1990 | CSDb marks proper release 100%; crack and trainers credited to FGTH/The Goblin. | Historical completeness claim, not proof of our extraction or a list of game bug fixes. |
| [Lurid & Tricycle +2H [+SCPU]](https://csdb.dk/release/?id=26497&show=all), 2001-11-26 | Production note explicitly states that three trainers and the NTSC fix were removed from the Illusion/ATC release, and a high-score saver added. | High-score persistence is a useful independently implemented feature. Do not treat this release as a superset or assume NTSC fixing. SCPU behavior still needs testing. |
| [Holocaust +3](https://csdb.dk/release/?id=44268&show=all), 1990-07 | Marked Broken; a 2020 report says entering the shop with the credits trainer enabled immediately crashes. | Add a regression case: enter/leave every shop, buy each item, and cross levels while money/credits trainer is enabled. This is a cracked-release defect, not an established original game bug. |
| [EDK/SAM EasyFlash](https://csdb.dk/release/?id=140789&show=all), 2015-08-22 | Author comment: JOY2 down skips the intro; C= in the shop skips levels. Another user reports PAL only. | Independent intro-skip/level-skip controls are useful ideas. The PAL-only report is not independently verified. |
| [Master 1581 adaptation](https://csdb.dk/release/?id=165008&show=all) | Listed as a C64 crack, with D81 downloadable; no detailed compatibility notes. | Test our named-file disk layout on 1581/D81 rather than infer correctness from this entry. |
| [STA +4](https://csdb.dk/release/?id=57693&show=all), 1992-06-18; [F4CG +3D](https://csdb.dk/release/?id=201419&show=all), 1990 | Crack/trainer metadata; F4CG includes documentation by its suffix. | No specific original-game bug fix documented in these pages. |

No confirmed original-game bug fix was identified in the inspected public CSDb metadata. Do not invent fixes from release suffixes. Useful proposed trainer choices, to derive from the original game and qualify independently, are lives, time, invulnerability, money/credits, starting level, and level skip; this is a proposed feature set, not a claim about the historical +6 menu.

## Earlier generic-loader alternative: Krill

[Krill r194](https://csdb.dk/release/?id=226124&show=notes) fits ordinary DOS named files and broad devices better than a 1541-only custom trackloader. Its author lists 1541 variants, 1570/71, 1581, CMD FD and 1541U, PAL/NTSC, multiple attached drives (one fixed active loading drive), arbitrary filename order, interruptible transfers and optional KERNAL fallback. Native raw loading is quoted at about 7 kB/s typical, with a minimal raw-only resident of $e0 bytes before optional features. Actual configured sizes must come from the build symbols. [The r194 summary](https://csdb.dk/release/?id=226124&show=summary) describes fixes for active/passive 1571 and 1581 drives.

The [live Krill release search](https://csdb.dk/search/?seinsel=releases&search=Krill%27s+Loader&all=1) still lists r194 as the most recent packaged release. A later beta is mentioned in [the author's release thread](https://csdb.dk/forums/?roomid=12&topicid=167963); it is not a new stable utility package to assume here. The [author's 2024 corrections](https://csdb.dk/release/?id=226124&show=goof) fix block-cache corruption and adjacent-track stepping. Both are included as a separate patch in the vendored copy.

[Dali 0.3.5](https://csdb.dk/release/?id=247483&show=summary) supports both sfx and level-packed output. Use current Dali level packing with **Krill raw loading followed by the version-matched Dali memory depacker**. The [r194 comments](https://csdb.dk/release/?id=226124&show=all) explicitly warn that the old streaming decoder does not support Dali 0.3.2; the author acknowledges bit-order/destination-word changes. Passing Dali 0.3.5 to that old decoder would therefore be a known integration risk.

SD2IEC support has two paths: ordinary KERNAL fallback for a broad baseline, and native emulation in suitable firmware. The [SD2IEC implementation repository](https://github.com/thierer/sd2iec) documents current Krill support and caveats: implementation depends on loader variants/options; passive devices can enter sleep mode; not all features/productions are automatically qualified. Its support must not be generalized to every old SD2IEC firmware. Ultimate/1541U is a documented native target, but current hardware/firmware still needs a real execution test.

## Required integration evidence

- Preserve the bootstrap's active C64 device number at $ba; test device 8, 9 and an additional attached drive. Do not hardcode device 8. The loader README's $ae value is platform-specific; official `shared/kernal.inc` confirms C64 uses $ba.
- Keep a normal BAM/directory and named files, with correct chain links, sizes and final directory block `00 ff`; no hidden custom format is necessary. Verify all extracted files byte-for-byte.
- Build with `LOAD_VIA_KERNAL_FALLBACK=1`, broad drive code, raw API and a compatible NTSC flag. The package prebuilt binaries have fallback and NTSC disabled. Preserve the licenses/attribution.
- Validate native and KERNAL-fallback bytes, failure behavior, and memory/IRQ side effects. Fallback may delay IRQs and enable ROM/cartridge space; a music-safe loading path needs deliberate handling.
- Test title/intro, all seven levels, shops and purchases, restart after death/game over, end sequence and restart, with all trainers off and each trainer independently enabled. High-score saving must handle write-protected media without damaging game files.
- Do not label untested hardware as certified, or claim that a PAL game becomes NTSC-correct merely by selecting an NTSC-aware fastloader.

Vendor details, primary URLs, exact hashes, APIs and build flags are recorded in `tools/vendor/krill-r194/README.md`, `tools/vendor/dali035/README.md` and their provenance manifests.

## Measured generic utility build

`tools/build_loader.py` runs the official r194 ca65/ld65 and Perl generator recipe directly. It accepts `--resident`, `--install`, `--zp`, `--config` and `--out`; it never reads game bytes. `Source/loaderconfig.inc` selects raw loading, no integrated decompressor, PAL/NTSC compatibility, KERNAL fallback, all native drive families and normal directory tracks. The patched upstream source is copied into each output's work folder, leaving the source snapshot and original archive untouched.

The `$c000` example resident is 530 bytes (`$c000..$c211`), with 8 ZP bytes (`$e0..$e7`); the disposable installer is 7056 bytes (`$1000..$2b8f`). Exact addresses and hashes are in `Build/Loader/footprint.json` and generated `loadersymbols-c64.inc`. These are generic builds awaiting game memory-map integration. In particular, a resident at `$0700` needs more than one page and cannot be assumed to fit below BASIC's `$0801` area.

The separate current Dali memory depacker assembles to 273 bytes plus six ZP bytes. Six synthetic packer-to-depacker cases passed byte-exact, with two tiny/incompressible inputs correctly rejected by the packer. The builder must handle such rejected payloads as raw files or explicit padding. See `tools/vendor/dali035/qualification/verification.json`; this check does not qualify the game, loading drives, raster music or hardware.

## Selected Bitfire loader: current primary source

The [CSDb Bitfire V1.1 entry](https://csdb.dk/release/?id=214232&show=all) is dated 2022-02-11. In its 2023-06-07 comment, the author explicitly recommends the GitHub version because the old package has compatibility and disk-change defects. The repository has a v1.2 tag at `6ef6a540f4932df8589f098c7030af73a6d4714b`; the selected [current source](https://github.com/bboxy/bitfire/tree/5a3964b533656332c12cc0904f2ce92f44499c6f) is commit `5a3964b533656332c12cc0904f2ce92f44499c6f`, dated 2026-09-10, 42 commits ahead of v1.2. It is a pinned current repository snapshot, not an invented new stable release number. The older local tools checkout was inspected for context but was not used as the vendor input.

Bitfire's [primary README](https://github.com/bboxy/bitfire/blob/5a3964b533656332c12cc0904f2ce92f44499c6f/README.md) describes a fixed-interleave custom directory and full 256-byte sector payloads. The disk writer maintains the normal BAM and supports ordinary boot/note files alongside hidden Bitfire files. The game payloads are addressed by numeric index, not DOS filenames; ordinary file-copy tools cannot independently recover them as normal PRGs. The native disk remains a normal-sized D64 using standard sector encoding. Delivering an extraction disk separately preserves ordinary named-file access without discarding the preferred streaming loader.

The selected build uses Dali's current on-the-fly decompressor directly; it does not use the historical Krill ZX0 stream. Runtime `A = file index; jsr bitfire_loadcomp_` loads and depacks while respecting interrupts; `bitfire_loadraw_` loads an unpacked payload. `BITFIRE_LOAD_NEXT=$ef` requests the next file, `$f0..$fe` request disk sides, and `$ff` resets the active drive. Code placed in an IRQ must preserve registers, flags, active memory configuration, the loader ZP workspace and legal IEC/VIC-bank writes. Interruptible loader code alone does not prove original gameplay/IRQ presentation equivalence; the native game path still needs testing.

The [current installer](https://github.com/bboxy/bitfire/blob/5a3964b533656332c12cc0904f2ce92f44499c6f/loader/installer.asm) honors C64 device `$ba`, defaulting to 8 only if unset. Its ATN responder scan covers **8 through 11**, keeping other supported drives within that range connected. The responder assumes 154x-like register behavior; there is no native 1581 implementation or general KERNAL file-loading fallback in this source. The label `.fallback` is a fallback ATN-responder routine, not a KERNAL fallback. Do not promise all drive models or passive devices numbered 12..15 without a further implementation/test.

The upstream changelog reports tests on 1541U-II, UK1541 and several real 1541 mechanisms. Suitable [SD2IEC firmware](https://github.com/thierer/sd2iec) emulates the protocol from the Bitfire D64 image, not arbitrary files extracted to FAT. Firmware versions/options remain a compatibility dependency, and physical Ultimate/drive setups require actual tests.

`Source/bitfireconfig.inc` and `tools/build_bitfire.py` select the full streaming loader at `$0403`, ZP `$f0..$fa`, installer `$1000`, and `CONFIG_GAPS=1`. The current configuration no longer offers the old `CONFIG_FRAMEWORK`, `CONFIG_AUTODETECT` or base-IRQ switches. `CONFIG_GAPS=1` replaces the built-in interrupt handler with five NOPs; no built-in handler is installed for gameplay. The remaining frame-counter/music-hook code is inert unless called. The **installer** still runs SID/CIA/NTSC detection: it changes RAM IRQ/NMI vectors, IRQ enables, CIA timers and SID voice 3 temporarily, returning with `$01=$37`. Install before restoring/starting the original game IRQ/music state.

Measured output in `Build/Bitfire`: resident **511 bytes** at `$0403..$0601`, installer **2621 payload bytes** at `$1000..$1a3c`, drive payload **1412 bytes**. Full-profile loader ZP is 11 bytes `$f0..$fa`; the installer additionally uses `$fb..$ff`. `$00` is the persistent LAX constant location and is set to `$37` during installation. Main entry points are `bitfire_loadcomp_=$04d9`, `bitfire_loadraw_=$042b`, `bitfire_decomp_=$04d1`. The generated symbols and footprint manifest are authoritative for each relocation.

The generic builder also compiles the matching `d64write.exe` directly from the pinned source with static GCC runtime. No game bytes are used to build utilities. All source licenses are retained. Unmodified source and archive hashes, source-file manifests, binary hashes, build log and tool hashes accompany the output. Actual gameplay loading, multi-drive behavior and seamless IRQ operation are integration gates, not properties established merely by compiling these files.
