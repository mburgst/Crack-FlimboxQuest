# Original-image auditing

`audit_original.py` reads a G64 or standard 35/40/42-track D64 without writing to
the source. Keep downloaded originals in the project's `Original` directory.
The tool rejects output beneath `Original`, hashes the input before and after,
and records whether those hashes match. It does not change original attributes.

Run from PowerShell, for example:

```powershell
python .\tools\audit_original.py '.\Original\disk.g64'
```

The default output is `Analysis/Extracted/<image stem>/`. Use `--out` for another
separate analysis directory. Reusing an output directory for another source hash
is rejected.

Outputs:

- `audit.json`: source hashes, raw G64 track hashes and sync/GCR record audit,
  checksum status, sector conflicts, missing sectors, directory/file chains and
  hashes. Whole tracks beyond 35 and half tracks remain in the track audit.
- `files/`: complete DOS-chain payloads supported by unambiguous checksum-valid
  G64 sectors, or D64 sectors whose supplied error map says OK. A PRG retains its
  original two-byte load address. Failed chains do not yield a partial file.
- `logical-diagnostic-with-errors.d64`: 35-track logical-sector view plus 683
  error bytes. Verified payloads use error byte 1. Unavailable/conflicting payloads
  are zero-filled and marked 2. That code is an availability marker here, not a
  claim about the original physical error type.

These outputs are **not a cracked or verified playable conversion**. G64
supports raw GCR and track layout that D64 cannot preserve. An image's extension,
filename, or successful DOS extraction cannot establish original provenance or
intact protection. Nonstandard GCR, weak-bit behavior, loader-defined resources,
and boot-time checks need separate native-emulator and code analysis. The
`logical_sectors_outside_traversed_dos_chains` inventory helps identify data that
a directory extraction does not explain. REL extraction exports only its data
chain, not the side-sector structure. DOS chains reaching above track 35 are
reported as nonstandard rather than silently accepted for a normal D64.

The data-block decoder requires exactly the marker, 256 payload bytes, and
checksum (258 decoded bytes). The following two filler bytes are audited
separately: invalid GCR in that filler does not reject a checksum-valid sector.
The report includes the auditing script's SHA-256 to identify the decoder used.

## Reused generic tooling provenance

The GCR nibble table, sync-record decoding and DOS-chain extraction approach were
adapted from the local generic helper:

`C:\C64\Source\Crack_Tie_Break\tools\extract_original.py`

Its SHA-256 at inspection was
`ee00c67ccba16356330c606b4076295d2ebc96718c9503d56847415132c5bf39`.

This reuses a disk-format analysis procedure. No game code, disk image, assets,
crack patch or trainer implementation from Tie Break or another release is
included. This version adds circular-sync handling, conflicted-sector exclusion,
an explicit diagnostic error map, input immutability checks, and D64 input
support. Standard-library Python only; no package installation is required.

## Installed tools found during inspection

- VICE 3.10: `C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe` and `c1541.exe`.
- Dali 0.35: `C:\C64\Tools\dali035-win_x64\dali035.exe`.
- 64tass 1.60.3243: `C:\C64\Tools\64tass-1.60.3243\64tass.exe`.
- ACME: `C:\C64\Tools\acme\acme.exe`.
- Python: `C:\Programme\Python\Python39\python.exe`.

These are available tools, not yet a selected or qualified Flimbo's Quest build
chain. Dali prints usage with no arguments; it does not accept `--help`.
