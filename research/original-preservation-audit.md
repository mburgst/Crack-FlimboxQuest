# Original NIB and flux audit

Audit date: 24 October 2026. **The original program and game-data provenance
is strong; complete physical-protection preservation is not certified.** No
independently captured C64 NIB or genuinely captured C64 flux dump could be
obtained from the public sources checked. That requirement remains open.

## Preserved source media

The working G64 and NBZ are from the C64 Preservation Project's public
[anniversary collection](https://archive.org/details/C64_Preservation_Project_10th_Anniversary_Collection).
Their SHA-1 and byte sizes match the originals listed by
[preservation64](https://preservation64.de/index.php?title=Flimbo%27s_Quest&oldid=51667),
verified there by enigma. Its public MediaWiki image-info API provides the
hashes even though its direct image downloads require HTTP authentication.
The original files have not been changed.

| File | Bytes | SHA-256 |
|---|---:|---|
| Original G64 | 278234 | `dd2df9fb359d6d2a3aab1ef4de23a7c3f6b855389d76ba0329f572a4f8f38700` |
| Original compressed NIB / NBZ | 176484 | `d1c0d48978d86f10d5af774663ca43348b1c6972f0297d49b008f181eb6f9a41` |
| Losslessly unpacked original NIB | 327936 | `54d6ddf06e0525699a5afa3be62adfded1a4e248744d95b8f5283c16122db41e` |

`Original/flimbos_quest[system3_1990].nib` is the exact uncompressed NBZ content:
its original 256-byte NIB header and forty 8192-byte raw captures for tracks
1-40. It is **the same capture**, not a second independent disk read. No track
repair, GCR normalization, weak-bit replacement or remastering was applied.
The input has no half-track captures. Source metadata says PAL/UK retail on
preservation64; the older C64PP database note says compilation pack and raises
a possible missing side. Those metadata discrepancies remain recorded rather
than silently resolved.

The **canonical captured source is the NBZ and its exact lossless NIB**, which
retain the richer forty-track read and its original capture flags. The working
G64 is the published derived emulator representation: it drops the extra
no-sync NIB tracks and represents bad-GCR regions differently. The build's
game bytes were decoded through that G64, but the complete 668-sector byte
comparison binds every sourced game/bootstrap payload to the canonical NIB.
That equivalence does not certify the G64's physical-protection geometry.

## Independent NIB/G64 byte checks

`tools/audit_nib.py` unpacks the NBZ using a small Python translation of
Marcus Geelnard's LZ decoder used by the official NIBTools. Complete original
source/license and pinned utility hashes are retained in
`tools/vendor/nibtools`. The official NIBTools release
[20241120](https://github.com/rittwage/nibtools/releases/tag/20241120) was also
downloaded directly from its author's repository.

Official `nibconv` NBZ-to-NIB output was inspected separately. Its default NIB
writer expands the capture to 83 track positions by adding absent positions
and changing header entries. That generated diagnostic is kept under
`Analysis/Preservation/nibconv-expanded-diagnostic.nib`; it is not presented as
the original NIB. All forty actual captured track payloads match the lossless
NIB **byte for byte**.

An independent GCR decoder compared checksum-valid, unambiguous sectors:
**all 668 sectors match exactly between the NIB and published G64**, with no
payload differences and no checksum-valid sectors present on only one side.
The NIB must be treated as a finite capture longer than one revolution;
artificially joining its end to its beginning can invent false sector pairs.
The final decoder excludes that artificial join. Full track hashes and results
are in `research/nib-audit.json`.

Build audit gate: run `python tools/audit_nib.py` with no arguments from the
project root. It uses only Python's standard library and `tools/audit_original.py`.
It checks the existing lossless NIB, all forty official-converter track
payloads when that diagnostic is present, the full 668-sector equivalence and
source immutability. A coverage/payload mismatch stops with a nonzero exit.
Include `tools/vendor/nibtools/lz.c` and its retained full license alongside the
translated decoder; utility source/ZIP/executable hashes are in the neighboring
`provenance.json`. It does not synthesize missing flux or certify that missing
physical-preservation gate.

Official `nibscan` independently reports 35/35 normal tracks with at least 98%
raw GCR agreement, matching disk IDs and BAM/directory CRC, and 668/683 standard
DOS-sector matches. Its fifteen mismatches are the invalid-GCR sectors on track
18. The utility log is `Analysis/Preservation/nib-g64-nibscan.log`.

## What track 18 establishes

Both captures provide the same four valid sectors on track 18: 0, 1, 4 and 7.
The other fifteen ordinary sector positions have invalid GCR data records.
The NIB retains the bytes observed by the drive while reading those regions;
the G64 contains long zero-bit runs that represent weak/unformatted regions to
an emulator. Those are different representations, not flux-equivalent data.
For example, the largest track-18 G64 zero run is 2562 bits, while the NIB's
observed sample mostly has three-zero runs. It would be incorrect to require
the unstable sample bytes to match those G64 zero runs literally.

The NIB also retains tracks 36-40. They have no decoded DOS sectors or sync
records and carry the NIB `BM_NO_SYNC` status flag. The G64 has only tracks
1-35. That is useful retained evidence; it does not prove extra tracks are
unused by every protection routine.

[Rittwage's primary RADWAR description](https://rittwage.com/floppy/dpfb00.html?pg=rainbow)
distinguishes the older track-36 sync check from the later track-18 key/bad-GCR
variant. The game database specifically labels Flimbo PAL as weak bits on
track 18. Generic protection names do not establish this image's exact check
addresses, expected key bytes or every failure path.

## Flux and independent-capture search

The following primary metadata and candidate sources were checked:

- The preservation64 Flimbo page and complete public filename inventory
  beginning `Flim` contain the matching NBZ/G64, two German original G64
  alternatives and screenshots. No Flimbo raw-flux archive is listed. The
  German-version note explicitly says no KryoFlux stream is available yet;
  it does not assert that about every possible UK capture. The saved API
  inventory is `research/preservation64-flimbo-allimages.json`.
- The C64PP anniversary item has only its nibble and G64 collection ZIPs and
  indexes. It supplies the current capture, not an independent read or flux.
- The [official KryoFlux manual](https://kryoflux.com/download/kryoflux_manual.pdf),
  printed page 35, shows an actual Flimbo's Quest **C64** flux plot with tiny
  data areas between unformatted regions. Thus a C64 flux capture has existed.
  The [official download page](https://www.kryoflux.com/?page=download) does not
  offer that target's raw capture. The manual's decryption-key example on page
  37 concerns **Amiga**, not C64.
- Archive.org's
  [Flimbo Kixx disk flux item](https://archive.org/details/Flimbos_Quest_Kixx_AtariST_DiskImage)
  is a genuine Greaseweazle/SCP capture for **Atari ST**, so it was rejected.
  The [Masters Collection C64 SCP item](https://archive.org/details/the_masters_collection_c64_202412)
  describes scene-game/demo compilation disks, not this retail original, and
  was also rejected.
- [Dump Club 64 session37](https://www.dumpclub64.it/dumping/37-dumping/)
  explicitly labels its Flimbo NIB/G64 as Hellsoft/ICS cracked and trained.
  Those images were rejected without download or use.
- Targeted searches of KryoFlux/SPS, C64 preservation archives and indexed
  NIB/P64/SCP/Greaseweazle references did not identify another publicly
  downloadable original C64 capture. No authentication or CAPTCHA was bypassed
  and no third party was contacted.

The search result is **not proof that no such dump exists**. It establishes
that none could be obtained and verified in this run. Renaming/converting the
current NIB/G64 to P64 or SCP would not create an independently captured flux
source and has not been used as evidence.

## Outstanding integrity gate

[VICE's primary discussion from March2026](https://sourceforge.net/p/vice-emu/feature-requests/512/)
specifically names Flimbo NIB-to-G64 difficulties. A VICE maintainer explains
that NIB capture loses physical length, absolute bit-cell timing and track
alignment; flux is preferable for those properties. Successful G64 booting and
byte-exact extraction cannot retrospectively recover them.

To certify **all** source protection intact still requires a provenance-backed
original C64 raw-flux capture, preferably multiple revolutions and its capture
logs; mapping of the actual drive-side reads/key/timing tests; and agreement of
the expected weak-bit, extra-track and any alignment behavior. Program-level
TIMEX and delayed hardware-state checks are separately analyzed in the project;
they must not be conflated with that missing physical-preservation proof.
