# NIBTools preservation utilities

The official author's Windows amd64 release was downloaded from
[NIBTools20241120](https://github.com/rittwage/nibtools/releases/tag/20241120).
Exact URLs, executable/archive hashes and source commit are in `provenance.json`.
Only read-only `nibconv` and `nibscan` operations were performed; no repair or
disk-write utility was invoked.

`lz.c`, `nibconv.c` and `fileio.c` are unmodified source references from commit
`7bd20898c325a0e0036167f5a8b2fa66319154d3`. Their existing copyright notices and
licenses remain intact. The project's `tools/audit_nib.py` includes a small,
explicitly altered Python translation of Marcus Geelnard's LZ77 decompressor,
whose original source/license is retained in `lz.c`. That translation unpacks
the exact original NIB bytes from NBZ without rewriting its track directory.

Official `nibconv` defaults to writing extra absent track positions in an NIB
output. Its expanded diagnostic was retained under `Analysis/Preservation`,
while `Original/*.nib` contains the exact losslessly decompressed source data.
