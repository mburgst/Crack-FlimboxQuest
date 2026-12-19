# Krill r194 utility source

Fetched directly from the [official CSDb release](https://csdb.dk/release/?id=226124) on 2026-10-24. The unmodified archive is `upstream/loader-v194.zip`; its SHA-256 is `c273980bb81eb5b16e6163869cec147fc76e27bdba6d03e8a3438b8251aa00f1`.

`source/` contains that archive with the two author-published 2024 fixes applied. `author-fixes-2024.patch` records precisely those changes. Both were checked against the live [author's Goof Info](https://csdb.dk/release/?id=226124&show=goof): the 2024-08-05 block-cache temporary alias correction and the 2024-11-13 adjacent-track stepping branch correction. No game code or patches from game cracks are included.

The unchanged license is in `source/loader/README` and source headers. Distribute the author's attribution, for example **Loader by Krill**, and retain the copyright, conditions and disclaimers. Third-party components retain their own licenses.

The Flimbo integration uses the bundled historical Dali v0.3 compressor with this loader's matching ZX0-Dali streaming decoder. `tools/build_krill_dali.py` builds that unchanged upstream compressor. Later Dali 0.3.5 streams are incompatible with this historical decoder. The independent bootstrap uses a self-contained Dali 0.3.5 SFX; its format never enters the streaming decoder. The raw-only configuration below remains an alternative example, not this game's current configuration.

Suggested external configuration changes from `source/loader/include/config.inc`:

```asm
DECOMPRESSOR = DECOMPRESSORS::NONE
.define LOAD_COMPD_API 0
.define LOAD_RAW_API 1
.define NTSC_COMPATIBILITY 1
.define LOAD_VIA_KERNAL_FALLBACK 1
.define ONLY_1541_AND_COMPATIBLE 0
.define DIRTRACK 18
.define DIRTRACK81 40
```

Other optional flags depend on the final memory map: `LOAD_TO_API`, `END_ADDRESS_API`, `UNINSTALL_API`, `FILE_EXISTS_API` and `LOAD_UNDER_D000_DFFF`. Do not enable unnecessary APIs. The original prebuilt binaries have fallback and NTSC support disabled; they are reference artifacts, not the intended integration build.

With ca65/ld65, GNU make, perl and ordinary Unix utilities available, create an external `loaderconfig.inc` by copying the whole default configuration and applying the changes above, then run in `source/loader/`:

```sh
make prg PLATFORM=c64 ZP=e0 INSTALL=1000 RESIDENT=c000 EXTCONFIGPATH=/absolute/path/to/config
```

These addresses are examples requiring game memory-map validation. The build produces `build/install-c64.prg`, `build/loader-c64.prg`, and `build/loadersymbols-c64.inc`; use the generated symbols for entry points and exact footprints. The loader README's `$e0` byte raw-only resident claim excludes optional compatibility features; measure the actual configuration.

C64 active device is **$ba**, verified in `source/shared/kernal.inc`; the README's `$ae` value applies to Plus/4. Preserve the device used to load the bootstrap. Before installation enable KERNAL ROM, restore valid KERNAL workspace and disable conflicting interrupt sources, since KERNAL calls can execute CLI. `jsr install` reads the active device first and probes other attached devices for muting. With fallback enabled, `DEVICE_INCOMPATIBLE` ($fb) and `TOO_MANY_DEVICES` ($fc) are fallback results rather than fatal installation failures; other carry-set statuses require error handling.

After installation, load a zero-terminated PETSCII filename with `ldx #<name`, `ldy #>name`, `jsr loadraw`, then inspect carry and A for errors. The primary drive remains fixed after installation; other drives may remain attached. Do not assume this provides simultaneous loading from several drives. When enabled, raw address override uses `loadaddrlo/hi` with carry set. The resident routine may be overwritten while idle if restored before the next load.

KERNAL fallback can delay raster interrupts and enables ROM/cartridge ranges. A music-safe fallback path must use a compatible interrupt placement/vector and CIA timer policy, or deliberately suspend loading music. `$dd00` writes during native loading must be limited to values 0..3. Treat the exact RAM/ZP footprint and byte-exact native/fallback loading as integration gates.
