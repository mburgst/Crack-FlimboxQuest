"""Verify the final regional rebuilds against the qualified candidate bytes."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    'pal': ('candidate11', '8702d01bf2dd9eeb7ef6d8106f17984a2d523db9657e77dd8ff209f347e93677'),
    'ntsc': ('candidate09', '34233bef884ec8989f0e9ec5a8fcb5a5371e05f39e15c96b191c021ca42bf875'),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    rows, hashes = [], {}
    for region, (candidate, expected) in CASES.items():
        prefix = 'Dist/FlimbosQuest-Krill-' + region.upper() + '-'
        original = ROOT / (prefix + candidate + '.d64')
        rebuilt = ROOT / (prefix + 'rebuild-check.d64')
        assert sha(original) == sha(rebuilt) == expected
        m = json.loads((ROOT / ('Build/Krill-' + region.upper() + '/manifest.json')).read_text())
        assert m['disk'] == rebuilt.relative_to(ROOT).as_posix()
        assert m['disk_sha256'] == expected
        for relative, digest in m['source_inputs'].items():
            assert sha(ROOT / relative) == digest, relative
        for tool in m['toolchain'].values():
            assert sha(Path(tool['path'])) == tool['sha256']
        proof_files = {f['byte_proof_reused_from'] for f in m['files'] if f['packing'] == 'dali'}
        assert len(proof_files) == 1
        proof_file = ROOT / next(iter(proof_files))
        assert sha(proof_file) == proof_file.stem
        before = json.loads(proof_file.read_text())
        assert before['disk_sha256'] == expected
        stable = lambda inputs: {k: v for k, v in inputs.items() if not k.startswith('Analysis/KrillProofCache/')}
        assert stable(before['source_inputs']) == stable(m['source_inputs'])
        assert before['toolchain'] == m['toolchain']
        assert [(f['dos_name'], f['packed_sha256']) for f in before['files']] == [(f['dos_name'], f['packed_sha256']) for f in m['files']]
        rows.append(dict(video=region, candidate=original.relative_to(ROOT).as_posix(),
                         rebuild=rebuilt.relative_to(ROOT).as_posix(), sha256=expected,
                         source_and_tool_inputs_unchanged=True, recompressed_payloads_byte_identical=True,
                         proof_note='Existing CPU byte proofs reused only for identical raw/packed bytes, decoder and compressor.'))
        hashes[region] = expected
    backups = {
        'Dist/FlimbosQuest-Ultimate-PAL.d64': 'ee43607699c057e3314f0e8a530106772668153aa84942bb51a3b2f7047cb493',
        'Dist/FlimbosQuest-Ultimate-NTSC.d64': 'dc7a8031205f59fae42e369e8c7d37a11d10afbbcba668864a461eda6af7c9bf',
        'Dist/Backup-PAL-2026-10-25/FlimbosQuest-Ultimate-PAL-25e95bb6.d64': '25e95bb663294d56dbc0b7c1ad273e11211c73ec4890b9c7ba00b2cfaff9aeab',
    }
    for relative, expected in backups.items():
        assert sha(ROOT / relative) == expected
    provenance = json.loads((ROOT / 'Original/provenance.json').read_text(encoding='utf-8-sig'))
    for f in provenance['files']:
        assert sha(ROOT / 'Original' / f['file']) == f['sha256']
    result = dict(status='pass', image_sha256=hashes, rebuilds=rows,
                  previous_release_sha256=backups, preserved_original_inputs_unchanged=True,
                  completed_utc=datetime.now(timezone.utc).isoformat())
    (ROOT / 'Analysis/krill-rc2-reproducibility.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(status='pass', image_sha256=hashes), indent=2))


if __name__ == '__main__':
    main()
