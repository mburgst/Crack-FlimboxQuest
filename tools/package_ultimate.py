"""Seal the trained successor, sources, unchanged captures and qualification evidence."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NAME = 'FlimbosQuest-Ultimate-Bitfire-Dali-2026-10-25'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    qualification = json.loads((ROOT / 'Analysis/ULTIMATE-QUALIFICATION.json').read_text())
    assert qualification['status'] == 'qualified_with_limits'
    for group in ('artifact_sha256', 'evidence_reports'):
        for relative, expected in qualification[group].items():
            assert sha((ROOT / relative).read_bytes()) == expected, ('Changed qualified file', relative)
    output = ROOT / 'Dist' / (NAME + '.zip')
    assert not output.exists(), 'Existing archives are immutable; use a successor archive name'
    chosen = {}

    def add(path):
        if path.is_file():
            relative = path.relative_to(ROOT).as_posix()
            if relative == 'tools/build_loader.py':
                return
            chosen[relative] = path

    def tree(relative):
        folder = ROOT / relative
        if folder.is_dir():
            for path in folder.rglob('*'):
                parts = path.relative_to(folder).parts
                if any(part in ('__pycache__', '.git', 'work', 'previous-evidence-15-files') for part in parts):
                    continue
                add(path)

    for relative in ('README.txt', 'Build.cmd'):
        add(ROOT / relative)
    for relative in ('Original', 'Source', 'Docs', 'research', 'tests',
                     'Build/Game', 'Build/Ultimate', 'Build/Extracted', 'Build/Bitfire', 'Build/BitfireGame',
                     'tools/vendor/bitfire', 'tools/vendor/dali035', 'tools/vendor/nibtools',
                     'Analysis/Resources', 'Analysis/Preservation',
                     'Analysis/Extracted/flimbos_quest-trailer-audit',
                     'Analysis/Protection/offline-chain-01', 'Analysis/Protection/native-before-menu-01',
                     'Analysis/diagnosis'):
        tree(relative)
    for folder in ('tools', 'Analysis'):
        for path in (ROOT / folder).iterdir():
            if path.is_file() and path.name != 'ultimate-package-audit.json':
                add(path)
    for folder in qualification['evidence_directories']:
        assert (ROOT / folder).is_dir(), folder
        tree(folder)
    for relative in qualification['evidence_files']:
        assert (ROOT / relative).is_file(), relative
        add(ROOT / relative)
    for path in (ROOT / 'Dist').iterdir():
        if path.suffix.lower() in ('.d64', '.txt') and 'SHA256' not in path.name:
            add(path)
    for row in json.loads((ROOT / 'Analysis/ultimate-reproducibility.json').read_text())['inputs']:
        assert row['path'] in chosen, ('Missing clean-build dependency', row['path'])
    assert len(chosen) == len({p.casefold() for p in chosen}), 'Case-insensitive duplicate path'
    assert all('/krill-r194/' not in p and '/cc65/' not in p for p in chosen)

    entries = [dict(path=relative, bytes=path.stat().st_size, sha256=sha(path.read_bytes()))
               for relative, path in sorted(chosen.items())]
    manifest = dict(title=NAME, date='2026-10-25', qualification=qualification['status'],
                    limits=qualification['limits'], files=entries)
    manifest_bytes = (json.dumps(manifest, indent=2) + '\n').encode()
    sums = ''.join(row['sha256'] + '  ' + row['path'] + '\n' for row in entries).encode()
    with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        def write(relative, data):
            info = zipfile.ZipInfo(NAME + '/' + relative, date_time=(2026, 10, 25, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        for row in entries:
            data = chosen[row['path']].read_bytes()
            assert sha(data) == row['sha256'], ('File changed while sealing', row['path'])
            write(row['path'], data)
        write('MANIFEST.json', manifest_bytes)
        write('SHA256SUMS.txt', sums)
    with zipfile.ZipFile(output) as archive:
        assert archive.testzip() is None, 'ZIP CRC failure'
        assert len(set(archive.namelist())) == len(entries) + 2 == len(archive.namelist())
        for row in entries:
            data = archive.read(NAME + '/' + row['path'])
            assert len(data) == row['bytes'] and sha(data) == row['sha256'], row['path']
        assert archive.read(NAME + '/MANIFEST.json') == manifest_bytes
        assert archive.read(NAME + '/SHA256SUMS.txt') == sums
    result = dict(status='pass', archive=output.relative_to(ROOT).as_posix(),
                  bytes=output.stat().st_size, sha256=sha(output.read_bytes()), members=len(entries) + 2,
                  every_member_hash_verified=True, crc_verified=True,
                  every_recorded_build_input_included=True, manifest_sha256=sha(manifest_bytes))
    (ROOT / 'Analysis/ultimate-package-audit.json').write_text(json.dumps(result, indent=2) + '\n')
    receipt = result['sha256'] + '  ' + output.name + '\n'
    receipt += ''.join(digest + '  ' + Path(path).name + '\n'
                       for path, digest in qualification['artifact_sha256'].items())
    (ROOT / 'Dist/ULTIMATE-SHA256SUMS.txt').write_text(receipt)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
