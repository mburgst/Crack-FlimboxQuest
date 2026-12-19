# Dali 0.3.5 utility provenance

The [official CSDb Dali V0.3.5 release](https://csdb.dk/release/?id=247483) is dated 2024-11-05. `dali035-win_x64.7z` was downloaded directly from its [author-linked archive](https://csdb.dk/getinternalfile.php/262704/dali035-win_x64.7z) on 2026-10-24. SHA-256: `e097f542263432a69b51325dd1bd3c98727861594926011045a961c6ce32b3b3`. `bin/` is its extracted content.

The plain memory depacker and example are from the [official bboxy/bitfire repository](https://github.com/bboxy/bitfire/tree/5a3964b533656332c12cc0904f2ce92f44499c6f/packer/dali), pinned to commit `5a3964b533656332c12cc0904f2ce92f44499c6f` (2026-09-10). `dali.c` at that commit still reports 0.3.5. Source files are verbatim snapshots; `dali.c`, its Makefile and sfx source are contextual source references, not a complete standalone packer build (the Salvador submodule is not vendored here).

`dzx0_dali.asm` SHA-256: `35f1951faea2f5a1c86daeb89930273a69514199d02e84f411647a3aa865562c`. Its BSD-style copyright/license is retained in the file and must accompany derivatives and binary distribution. The packer uses Salvador by Emmanuel Marty; retain appropriate packer/tool attribution.

API from the upstream `example.asm`: set `lz_dst` to the two-byte little-endian target address immediately preceding the compressed bitstream; set X/A to the low/high byte of the stream pointer and call `depack`. A level-packed PRG contains a two-byte disk load address followed by that two-byte depack destination, then the bitstream. Default settings are `LZ_BITS_LEFT=1`, `INPLACE=1`, `CONFIG_ZP_ADDR=$f0`; six ZP bytes `$f0..$f5` are used. The code self-modifies and uses 6510 instructions. It must remain writable and must not overlap the destination/source buffer or live game state.

For buffered level loading use `--no-inplace` (adds an explicit end marker) and/or `--relocate-packed` to choose a safe load buffer; the latter automatically enables the end marker. For the simplest explicitly terminated buffered integration, derive a local copy with `INPLACE=0` and retain its source diff. The untouched upstream file is kept here as provenance. Check decompressed bytes against each original extracted payload before use.

Examples (PowerShell, addresses intentionally single-quoted):

```powershell
& .\bin\dali035.exe --no-inplace --relocate-packed '$8000' -o level01.lz level01.prg
& .\bin\dali035.exe --sfx '$2000' --relocate-sfx '$0801' -o bootpacked.prg boot.prg
```

Use addresses from the final memory map. The sfx depacker normally restores `$01..$df` and clobbers `$e0..$ff`; the small sfx mode clobbers more zero page. Neither sfx nor memory depacking automatically preserves game IRQ state. Do not connect this format to Krill r194's historical streaming ZX0 decoder.

`qualification/verify_memory_depacker.py` assembled the untouched pinned depacker at `$c000` (273 bytes, plus six ZP bytes) and verified six synthetic compressed fixtures byte-exact using 6510 instruction execution, including explicit LAX support absent from py65. The official archived packer and current pinned source depacker matched. This is utility-level verification, not game or drive qualification. `qualification/verification.json` records hashes and cases.

The official packer rejects tiny/incompressible inputs when the packed file would be larger than the original. Two such expected rejections are covered. A production builder must store those payloads raw or deliberately pad before packing; do not silently ignore a failed Dali invocation.
