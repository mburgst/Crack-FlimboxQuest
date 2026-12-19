Flimbo's Quest original-derived resource archive

This is a DATA ARCHIVE, not a playable game conversion.
The D64 is a normal 35-track CBM DOS disk containing 17 named PRG files:
15 original resources Dali0.3.5 level-packed with load and target words;
ORIG-BOOT and ORIG-CORE are the two unmodified original DOS PRGs, including
their original load addresses. They retain the original protected bootstrap
and do not make this D64 playable; the original disk layout is not retained.
Host-side .prg files in Build/Extracted are fully unpacked original resources
and the two original DOS files. No trainer, bug fix or replacement fastloader
is installed here. The separate playable conversion replaces both loaders.

All15 Dali files were decompressed by the pinned original Dali6510 code
and compared byte-for-byte against the original extracted payloads.
All17 files were independently re-read from the final D64 and matched.
Previous15-file archive evidence is retained under
Build/Extracted/previous-evidence-15-files.
See Build/Extracted/manifest.json, Original/provenance.json and
Analysis/loader-static.md for provenance, hashes, ranges and limitations.

Dali packer/depacker by Tobias Bindhammer; underlying Salvador by Emmanuel
Marty. The upstream license is in tools/vendor/dali035/dzx0_dali.asm.
