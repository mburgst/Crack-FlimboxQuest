# Krill versus the current Bitfire conversion

Checked on 27 October 2026. This is a source/documentation comparison, not a
new hardware qualification or a loader replacement. No game or build source
was changed during this audit.

**Yes: a deliberately integrated Krill edition could support more drive types
and more mixed-device IEC configurations. Krill also supports interruptible
native transfers.** IRQ loading alone is therefore not a reason to rule it
out. The current Bitfire edition remains the selected and tested conversion;
the story/title sprite-state defect, documentation and header encoding do not
require changing its loader.

## What would change

| Area | Current selected Bitfire build | Krill r194, with broad-drive options |
|---|---|---|
| Classic drives | 1541-family protocol; current game tested with true-1541 emulation | Author lists native 1541 variants, 1570/71, 1581 and CMD FD |
| 1581 / CMD FD2000/4000 | No native backend in the selected source | Native backends; needs a runnable named-file/D81 layout and game tests |
| CMD HD | No native backend | Not a native r194 loading target; its passive-device silencer exists. The author announced native loading as a future feature, not an r194 guarantee |
| Active drive selection | Retains loading device; installer scans 8 through 11 | Retains primary loading device; installer search/responder range is 8 through 30 |
| Other IEC devices | Selected responder assumes 154x-style registers | Distinct passive silencing routines cover 154x, 1581, CMD FD and CMD HD; unknown devices can still prevent native mode |
| Several drives attached | Supported tested arrangements, one active loading drive | Several attached drives, one fixed primary loading drive; not simultaneous multi-drive loading |
| Standard file access | Game resources use Bitfire numeric entries and custom sector chains | Named files and normal Commodore DOS chains; easier ordinary file copying and alternative media layouts |
| KERNAL fallback | None | Optional; can load through compatible KERNAL APIs when native installation fails |
| PAL / NTSC | Current game and utility adaptation qualified separately | Loader NTSC support is a build option. It would not replace our game-level NTSC adaptation |

The native drive list, standard-file design, interruptibility and fixed-primary
contract are documented by the author in the [r194 release notes](https://csdb.dk/release/?id=226124&show=notes).
Exact local primary files are `tools/vendor/krill-r194/source/loader/README`,
`loader/src/install.s`, and `loader/src/drives/drivecode-common.inc`.
The selected Bitfire [installer source](https://github.com/bboxy/bitfire/blob/5a3964b533656332c12cc0904f2ce92f44499c6f/loader/installer.asm)
shows its device scan and responder; its `.fallback` label is a responder
fallback, not KERNAL file loading.

## SD2IEC and Ultimate

Krill's author specifically points to the [Martin Thierer SD2IEC firmware
implementation](https://github.com/thierer/sd2iec), an explicitly identified
fork rather than every stock SD2IEC release. Its
[protocol notes](https://github.com/thierer/sd2iec/blob/069555f1c5644baeff56cbcc6c85dd0255c3567d/doc/krills-loader.txt)
recognize r194 and describe image and extracted-file handling. Its
[README](https://github.com/thierer/sd2iec/blob/069555f1c5644baeff56cbcc6c85dd0255c3567d/README#L671-L716)
also documents Bitfire support, limited to disk images, and passive-device sleep
behavior for both loaders. Firmware/configuration still matters; neither
implementation's presence certifies this game. Krill additionally offers a
KERNAL route. Ultimate/1541U is not, by itself, a decisive reason to replace
Bitfire: both target compatible 1541 emulation, and exact firmware still needs
testing.

## Why the switch is substantial here

Krill's **native** path permits raster IRQs, sprites and badlines. Its optional
KERNAL path has a different contract: the original configuration comments warn
that ROM routines may delay IRQs by raster lines or frames, enable ROM/cartridge
areas, use CIA1 timer A and enter via different interrupt vectors. The current
title IRQ at `$ad0f` is under BASIC ROM when that ROM is enabled; ending code also
occupies the upper memory range. A simple fallback flag would not preserve the
current picture/music behavior. See the primary
`tools/vendor/krill-r194/source/loader/include/config.inc`,
`LOAD_VIA_KERNAL_FALLBACK` comments, and this project's
`Analysis/irq-loading.md` for the original game contracts.

The selected Bitfire streamer already combines transfer and current Dali
decompression in 511 bytes. The existing generic Krill raw/fallback build is
530 bytes, plus a separate 273-byte current Dali memory depacker. Together they
exceed the game's 672-byte retired loader area before adapters and trainer
helpers are included. These are measured configurations, not a claim that every
possible Krill configuration is too large. A compatible integrated streamer or
new placements/buffering would need engineering. Current high-zero-page use is
also phase-dependent; changing `$f0` workspace to `$e0` cannot simply be assumed
safe under the music IRQs.

The r194 package's historical Dali/ZX0 streaming decoder is **not** a current
Dali 0.3.5 decoder. In the [author's release discussion](https://csdb.dk/release/?id=226124&show=all),
the format incompatibility with Dali 0.3.2 was acknowledged in September 2024.
One conservative path is raw-load the packed file then use the matching Dali
memory depacker, but that introduces storage and overlap requirements. An
updated streaming integration would preserve Dali without that buffer; neither
path has yet been integrated or qualified for Flimbo's Quest here.

## Current versions and defects

Live [CSDb release search](https://csdb.dk/search/?seinsel=releases&search=Krill%27s+Loader&all=1)
still returned r194 as the latest packaged Krill loader. The
[author thread](https://csdb.dk/forums/?roomid=12&topicid=167963)
mentions a runnable later beta in April 2025. A demo using a beta is not a new
stable source package to assume. The vendored r194 includes the author's two
2024 corrections for drive-side block caching and adjacent-track stepping.

There is a newer **user report dated 6 October 2026 on the r194 page**: a 1581
file starting on track 80 fails. This audit has not reproduced the report or
identified a published author-approved fix for it. It must be a targeted test
for a proposed D81 edition, not silently covered by a broad 1581 support claim.

The Bitfire repository head currently remains the selected
`5a3964b533656332c12cc0904f2ce92f44499c6f` (10 September 2026). The checked SD2IEC
fork head is `069555f1c5644baeff56cbcc6c85dd0255c3567d` (12 June 2026). The latter
includes changes for recent Bitfire variants; its presence still does not
replace a test on the buddy's actual firmware.

## Recommendation

Retain Bitfire as the seamless-loading edition while fixing the reported
presentation and documentation defects. If the desired extra targets include
1581/CMD FD, mixed passive-drive families, device numbers above 11, or a
standard DOS/KERNAL route, a **separate Krill compatibility edition** has a clear
technical benefit. Qualify its native and fallback paths separately, including
title/story/game/ending IRQs, all resource hashes, multi-device buses, D64/D81
layouts and PAL/NTSC. Do not present a loader change as automatically preserving
the existing visual, timing and compatibility evidence.

## Audit method and local measurements

CSDb blocked the web-reader tool, so the same primary release/search/forum URLs
were fetched directly with Python's standard HTTP client and their page text
inspected. No outside cracked game was acquired. GitHub source and repository
head metadata were checked live. Local measured footprints are in
`Build/Loader/footprint.json`, `Build/Bitfire/footprint.json`, and the pinned Dali
qualification data. This report introduces no new supported-hardware claim.
