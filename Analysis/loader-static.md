# Original loader and hidden resources

The inputs for this analysis are the unmodified, provenance-verified original
G64, its checksum-valid logical sector view, and native RAM from that original.
No cracked release or outside game code was used. `tools/resources.py` implements
the directory/cipher analysis and emulates the actual original C64 depacker.

## Two loader entry points must be replaced

- `$0400`: initial menu, game title and story loader, resource ID in X. Its
  depacker uses zero page `$30-$3e`; serial initializer is `$05b8`, byte receiver
  `$05dd`.
- `$7660`: the game's own copy of the same loader, present in resource `$13`.
  It uses zero page `$f0-$fe`; serial initializer is `$7818`, receiver `$783d`.
  Replacing only `$0400` leaves level loading on the original drive protocol.

At `$762f` the game loads X from `$02a7`, increments `$02a7`, and calls `$7660`
at `$7635`. The surrounding `$7623` routine also swaps resource memory before
loading; preserve that game logic. A new implementation should service both
entry points and preserve its own zero-page use so it does not substitute the
bootstrap loader's scratch addresses for the game's live state.

Resource `$11` loads the original selection menu at `$6000`. The menu's game
choice calls `$0400` with X=`$10` and jumps to `$ac00`; its story choice uses
X=`$12` and jumps to `$1000`. The title code at `$ace7` requests resource `$13`
through `$0400`, then waits for fire at `$acef`. After fire it calls `$5490`
(resource graphics relocation) and jumps to game initialization at `$7900`.

## Hidden directory and sector chains

The resident drive loader starts its directory search at track 18, sector 4,
follows its link to sector 7, and scans 32-byte entries. It accepts file type
`(type & $83) == $82` and compares the **first filename byte** with the requested
numeric ID. These entries are not reached through the public DOS directory.

Data uses conventional linked sectors. The two link bytes are excluded from
the stream; in the final sector, byte 1 gives the last used offset. All sectors
in these twelve chains are available with checksum-valid payloads. There are
488 linked data sectors across the resources. The inventory records every
track/sector and SHA-256 in `Analysis/Resources/resources.json`.

| Hex ID | First track/sector | Encrypted stream bytes | Decoded output |
|---|---|---:|---|
| 00 | 17/5 | 8500 | `$7a80-$c7ff` |
| 01 | 19/0 | 8152 | `$7a80-$c7ff` |
| 02 | 20/7 | 9591 | `$7a80-$c7ff` |
| 03 | 15/0 | 8178 | `$7a80-$c7ff` |
| 04 | 14/9 | 8220 | `$7a80-$c7ff` |
| 05 | 22/7 | 7567 | `$7a80-$c7ff` |
| 06 | 12/2 | 8688 | `$7a80-$c7ff` |
| 07 | 24/3 | 9404 | `$7a80-$c7ff` |
| 10 | 10/1 | 10838 | `$ac00-$aff8`, `$b000-$c7ff`, `$ce00-$cfef`, `$e000-$ff3f` |
| 11 | 10/9 | 816 | `$6000-$6bff` |
| 12 | 26/4 | 15707 | `$0800-$cfff` |
| 13 | 9/0 | 26581 | `$0803-$9a7f` |

IDs 00-07 form the sequential level/ending resource series; the exact gameplay
role of each is to be confirmed by native progression, not inferred from ID
alone. ID13 contains both graphics and game code, including the second loader.

## Drive-side cipher and IEC framing

The drive's `$05ed` routine decodes each raw file byte as:

```
plain[i] = raw[i] XOR key[7 - (i mod 8)] XOR previous_raw
previous_raw = raw[i]              # previous_raw starts at zero per request
```

IDs 0 and 16 or above select constant key `df cb 66 ec fd b5 bc e7`. IDs 1-15
use the final eight plaintext bytes of the previous resource as their next key.
Therefore level streams must be decoded sequentially, starting with ID0.
The new Dali/DOS version can make each extracted resource independent.

The drive escapes each payload `$ac` by sending `$ac,$ac`. Between linked
sectors it sends `$ac,$c3` and waits for the C64; the receiver consumes that
marker and continues. After the final sector it sends `$ac,$ff`. The receiver
sets bit 6 of its status byte when it sees that terminal marker. These framing
bytes are not part of the decrypted stream files.

## C64-side compression

Each compressed segment has five header bytes: compressed byte count (big
endian), output end address (big endian), and the initial bit buffer. Output
is produced backwards. Several segments can occur in one file; ID10 and ID12
use this. Resource extraction runs the original `$0400` code in py65, replacing
only the physical serial initializer/receiver. The receiver's final comparison
flags and terminal behavior are reproduced. Five terminal `$ff` values allow
the depacker to complete the next header and inspect its terminal flag.

Only the original `STA ($39),Y` at `$058e` counts as output in the final helper.
This separates emitted resource bytes from stack, scratch and code self
modifications. PRG files carry the output's two-byte load address. The original
encrypted bytes and decrypted compressed streams are retained beside them.

## Qualification evidence and limits

The entire extracted resource `$13` output, all 37,501 bytes at
`$0803-$9a7f`, was compared against the fresh native original RAM capture
`Analysis/Native/original-game-pal-04/ram-entry.bin`: **zero differing bytes**.
All four resource `$10` ranges also match `original-game-pal-03/ram-entry.bin`
before startup execution, with zero differences. Resource `$11` matches all
3,072 bytes of `$6000-$6bff` in `original-pal-01/ram-05.bin`. These six independent
range comparisons and native RAM hashes are recorded in
`Analysis/Resources/native-comparisons.json`.
That confirms the cipher and compressed-stream interpretation for the menu,
game startup and substantial original game data. All twelve resources terminate in the offline original
depacker and have valid complete sector chains. Each still needs native loading
and gameplay-transition coverage in the replacement build.

The preserved source image's track-18 anomalies remain separate from the
transport cipher. This document establishes a way to extract every resource
listed by the original loader. It does not claim to have isolated or inverted
a physical-protection branch. See `protection-analysis.md` for the initializer
and TIMEX findings and their limits.

## Standard DOS extraction archive

`tools/build_extracted_disk.py` copies all fifteen unmodified decoded PRG
ranges to `Build/Extracted`, level-packs each using the official Dali 0.3.5
default in-place format, and builds
`Dist/FlimbosQuest-Extracted-Dali.d64`. This is explicitly a **data archive,
not a playable game conversion**. The D64 has 35 tracks, 174,848 bytes,
seventeen ordinary named DOS PRGs, and 205 free blocks. Its fifteen packed
resource file sizes total 110,532 bytes. `ORIG-BOOT` (247 bytes) and `ORIG-CORE`
(3,423 bytes) retain the two unmodified original DOS PRGs, including load
headers. Those original files still contain the protected bootstrap; they do
not make the archive playable. No game patches, trainer or fastloader are
installed in this archive. The earlier fifteen-file disk, manifest and README
are retained under `Build/Extracted/previous-evidence-15-files`.

Every packed file was decompressed using the pinned official Dali 6510 code,
then compared with its entire original resource payload: all fifteen match.
An independent directory and sector-chain traversal of the finished D64 reads
back every packed resource and both original DOS files, then compares their
entire payloads byte for byte: all seventeen match.
`Build/Extracted/manifest.json` records the packer and depacker hashes, resource
payloads, compressed bytes, verification results and final disk hash. The
manifest's resource-inventory hash was checked against the saved JSON.
