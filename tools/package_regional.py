"""Seal the qualified PAL/NTSC successor without replacing earlier archives.

The ZIP contains the two runnable regional editions, the previous PAL D64,
original captures, reproducible sources and the selected qualification evidence.
Historical source ZIPs remain separate immutable local backups. SHA256SUMS covers
every payload member and MANIFEST.json; its own hash is in the external audit.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parents[1]
NAME = 'FlimbosQuest-Ultimate-PAL-NTSC-2026-10-26'
QUALIFICATION = 'Analysis/REGIONAL-QUALIFICATION.json'
REPRODUCIBILITY = 'Analysis/regional-reproducibility.json'
BACKUP = 'Dist/Backup-PAL-2026-10-25'
REQUIRED_DISKS = {
    'Dist/FlimbosQuest-Ultimate-PAL.d64':
        'ee43607699c057e3314f0e8a530106772668153aa84942bb51a3b2f7047cb493',
    'Dist/FlimbosQuest-Ultimate-NTSC.d64':
        'dc7a8031205f59fae42e369e8c7d37a11d10afbbcba668864a461eda6af7c9bf',
    'Dist/FlimbosQuest-Bitfire-Dali.d64':
        'fd2bc736bb502a04de391b35659bd24f59d2d6b3aaed6f6943c422d464bb2f63',
    'Dist/FlimbosQuest-Extracted-Dali.d64':
        '7c53deb5595a01a7b23b18e3757c2963c237d0ab359f46281736bf492325fbee',
    BACKUP + '/FlimbosQuest-Ultimate-PAL-25e95bb6.d64':
        '25e95bb663294d56dbc0b7c1ad273e11211c73ec4890b9c7ba00b2cfaff9aeab',
}
OLD_SOURCE_ARCHIVE = 'Dist/FlimbosQuest-Ultimate-Bitfire-Dali-2026-10-25.zip'
OLD_SOURCE_ARCHIVE_SHA256 = 'b0e187171444fe8ea2184e66992ea5c96eb97a86367d39f389517508e783d7ea'
EXCLUDED_PARTS = {'__pycache__', '.git', 'work', 'previous-evidence-15-files',
                  'krill-r194', 'cc65'}
EXCLUDED_FILES = {'tools/build_loader.py', 'Analysis/regional-package-audit.json',
                  'Analysis/ultimate-package-audit.json', 'Analysis/package-audit.json'}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest(path: Path) -> str:
    return sha(path.read_bytes())


def read(relative: str):
    return json.loads(inside(relative).read_text(encoding='utf-8-sig'))


def inside(value: str | Path) -> Path:
    path = Path(value)
    if not path.is_absolute():
        path = ROOT / path
    path = path.resolve()
    assert ROOT.resolve() in path.parents, ('Path outside package workspace', str(value))
    return path


def relative_path(value: str | Path) -> str:
    return inside(value).relative_to(ROOT).as_posix()


def original_log_path(value: str) -> Path:
    """Locate the retained resource proof after moving the extracted project."""
    path = Path(value)
    if path.is_file() and ROOT.resolve() in path.resolve().parents:
        return path.resolve()
    parts = path.parts
    for i, part in enumerate(parts):
        if part.casefold() == 'build':
            candidate = ROOT.joinpath(*parts[i:])
            if candidate.is_file():
                return candidate.resolve()
    raise FileNotFoundError('Missing original resource execution log: ' + value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', default=NAME,
                        help='Fresh archive stem; existing archives are never overwritten')
    parser.add_argument('--check-only', action='store_true',
                        help='Validate and inventory inputs without creating an archive or receipt')
    args = parser.parse_args()
    assert args.name and Path(args.name).name == args.name and ':' not in args.name
    assert not args.name.casefold().endswith('.zip'), 'Pass an archive stem without .zip'
    output = ROOT / 'Dist' / (args.name + '.zip')
    assert not output.exists(), 'Existing archives are immutable; choose a fresh --name'

    qualification = read(QUALIFICATION)
    assert qualification['status'] == 'qualified_with_limits'
    for group in ('artifact_sha256', 'evidence_reports'):
        for relative, expected in qualification[group].items():
            assert digest(inside(relative)) == expected, ('Changed qualified file', relative)
    for relative, expected in REQUIRED_DISKS.items():
        assert digest(inside(relative)) == expected, ('Changed required disk', relative)
    repro = read(REPRODUCIBILITY)
    assert repro['status'] == 'pass' and repro['all_frozen_inputs_unchanged']
    assert len(repro['comparisons']) == 4 and all(row['byte_identical'] for row in repro['comparisons'])

    old_archive = ROOT / OLD_SOURCE_ARCHIVE
    old_archive_present = old_archive.is_file()
    if old_archive_present:
        assert digest(old_archive) == OLD_SOURCE_ARCHIVE_SHA256, 'Previous source archive changed'
    backup_record = read(BACKUP + '/BACKUP.json')
    assert backup_record['archive_sha256'] == OLD_SOURCE_ARCHIVE_SHA256
    assert backup_record['pal_disk_sha256'] == REQUIRED_DISKS[BACKUP + '/FlimbosQuest-Ultimate-PAL-25e95bb6.d64']

    chosen: dict[str, Path] = {}

    def add(value: str | Path, *, required=True):
        path = inside(value)
        if not path.is_file():
            assert not required, ('Missing package file', str(value))
            return
        relative = path.relative_to(ROOT).as_posix()
        if (any(part in EXCLUDED_PARTS for part in path.relative_to(ROOT).parts)
                or relative in EXCLUDED_FILES or path.suffix.lower() == '.pyc'):
            assert not required, ('Excluded required package file', relative)
            return
        chosen[relative] = path

    def tree(value: str | Path, *, required=True):
        folder = inside(value)
        assert folder != ROOT / 'Analysis/Native', 'List selected native evidence directories explicitly'
        if not folder.is_dir():
            assert not required, ('Missing package directory', str(value))
            return
        for path in sorted(folder.rglob('*')):
            if path.is_file():
                add(path, required=False)

    for relative in ('README.txt', 'Build.cmd', QUALIFICATION, REPRODUCIBILITY):
        add(relative)
    for relative in ('Original', 'Source', 'Docs', 'research', 'tests',
                     'Build/Game', 'Build/Regional-PAL', 'Build/Regional-NTSC',
                     'Build/Extracted', 'Build/Bitfire', 'Build/BitfireGame',
                     'tools/vendor/bitfire', 'tools/vendor/dali035', 'tools/vendor/nibtools',
                     'Analysis/Resources', 'Analysis/Preservation',
                     'Analysis/Extracted/flimbos_quest-trailer-audit',
                     'Analysis/Protection/offline-chain-01',
                     'Analysis/Protection/native-before-menu-01', 'Analysis/diagnosis', BACKUP):
        tree(relative)
    for folder in ('tools', 'Analysis'):
        for path in sorted((ROOT / folder).iterdir()):
            if path.is_file():
                add(path, required=False)
    for relative in qualification['evidence_directories']:
        tree(relative)
    for relative in qualification['evidence_files']:
        add(relative)
    for relative in qualification['evidence_reports']:
        add(relative)
    for relative in qualification['artifact_sha256']:
        assert not relative.lower().endswith('.zip'), 'Historical ZIPs are referenced separately, not nested'
        add(relative)
    for relative in REQUIRED_DISKS:
        add(relative)

    # Every input required to reproduce the current four disks is included.
    # Rebuild outputs and the disposable isolated workspace are not build inputs.
    for row in repro['inputs']:
        add(row['path'])
        assert digest(inside(row['path'])) == row['sha256'], ('Changed clean-build dependency', row['path'])
    for relative in repro['evidence_files']:
        add(relative)
    # The clean rebuild intentionally reuses the original 6510-depacker proof.
    # Retain the exact original execution log at its relocatable historical path.
    prior = read('Analysis/reproducibility.json')
    resource_step = next(step for step in prior['steps']
                         if step['name'] == 'original-resource-reextraction' and step['exit_code'] == 0)
    resource_log = original_log_path(resource_step['log'])
    assert digest(resource_log) == resource_step['log_sha256']
    add(resource_log)
    for key in ('frozen_d64', 'frozen_ram'):
        add(prior[key])

    assert len(chosen) == len({p.casefold() for p in chosen}), 'Case-insensitive duplicate path'
    assert not any('/krill-r194/' in p or '/cc65/' in p for p in chosen)
    assert OLD_SOURCE_ARCHIVE not in chosen
    for row in repro['inputs']:
        assert relative_path(row['path']) in chosen, ('Missing clean-build dependency', row['path'])

    entries = [dict(path=relative, bytes=path.stat().st_size, sha256=digest(path))
               for relative, path in sorted(chosen.items())]
    manifest = dict(title=args.name, date='2026-10-26', qualification=qualification['status'],
                    qualification_report=QUALIFICATION,
                    qualification_sha256=digest(ROOT / QUALIFICATION),
                    limits=qualification['limits'],
                    previous_pal_source_archive=dict(path=OLD_SOURCE_ARCHIVE,
                        sha256=OLD_SOURCE_ARCHIVE_SHA256, included_in_this_zip=False),
                    files=entries)
    manifest_bytes = (json.dumps(manifest, indent=2) + '\n').encode('utf-8')
    sums = ''.join(row['sha256'] + '  ' + row['path'] + '\n' for row in entries)
    sums += sha(manifest_bytes) + '  MANIFEST.json\n'
    sums_bytes = sums.encode('utf-8')
    if args.check_only:
        print(json.dumps(dict(status='inputs_validated', payload_files=len(entries),
                              payload_bytes=sum(row['bytes'] for row in entries),
                              output=str(output.relative_to(ROOT))), indent=2))
        return

    with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        def write(relative: str, data: bytes):
            info = zipfile.ZipInfo(args.name + '/' + relative, date_time=(2026, 10, 26, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)

        for row in entries:
            data = chosen[row['path']].read_bytes()
            assert len(data) == row['bytes'] and sha(data) == row['sha256'], ('File changed while sealing', row['path'])
            write(row['path'], data)
        write('MANIFEST.json', manifest_bytes)
        write('SHA256SUMS.txt', sums_bytes)

    with zipfile.ZipFile(output) as archive:
        assert archive.testzip() is None, 'ZIP CRC failure'
        names = archive.namelist()
        assert len(set(names)) == len(entries) + 2 == len(names), 'Duplicate or missing ZIP entry'
        assert len({p.casefold() for p in names}) == len(names), 'Case-insensitive ZIP path collision'
        for row in entries:
            data = archive.read(args.name + '/' + row['path'])
            assert len(data) == row['bytes'] and sha(data) == row['sha256'], row['path']
        assert archive.read(args.name + '/MANIFEST.json') == manifest_bytes
        assert archive.read(args.name + '/SHA256SUMS.txt') == sums_bytes
    for row in entries:
        assert digest(chosen[row['path']]) == row['sha256'], ('Source changed during package audit', row['path'])
    if old_archive_present:
        assert digest(old_archive) == OLD_SOURCE_ARCHIVE_SHA256, 'Previous source archive changed during packaging'
    result = dict(status='pass', archive=output.relative_to(ROOT).as_posix(),
                  bytes=output.stat().st_size, sha256=digest(output), members=len(entries) + 2,
                  payload_files=len(entries), every_member_readback_verified=True,
                  every_payload_and_manifest_in_sha256sums=True,
                  sha256sums_self_hash_in_external_audit=True,
                  sha256sums_sha256=sha(sums_bytes), manifest_sha256=sha(manifest_bytes),
                  crc_verified=True, no_duplicate_member_paths=True,
                  every_recorded_build_input_included=True,
                  frozen_packaging_inputs_unchanged=True,
                  previous_pal_disk_preserved=True,
                  previous_source_archive_present_and_unchanged=old_archive_present,
                  previous_source_archive_sha256=OLD_SOURCE_ARCHIVE_SHA256,
                  qualification_sha256=digest(ROOT / QUALIFICATION))
    (ROOT / 'Analysis/regional-package-audit.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    receipt = result['sha256'] + '  ' + output.name + '\n'
    receipt += ''.join(expected + '  ' + relative.removeprefix('Dist/') + '\n'
                       for relative, expected in REQUIRED_DISKS.items())
    receipt += OLD_SOURCE_ARCHIVE_SHA256 + '  ' + Path(OLD_SOURCE_ARCHIVE).name + '\n'
    (ROOT / 'Dist/REGIONAL-SHA256SUMS.txt').write_text(receipt, encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
