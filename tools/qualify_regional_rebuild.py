"""Rebuild the PAL/NTSC successors and preserved delivery disks in isolation.

No existing Build objects or Dist disks enter the build workspace. Dist copies
are comparison references outside it. The earlier expensive original-depacker
proof is reused only after its input/resource/log hashes are checked. A fresh
668-sector NIB/G64 audit and G64 DOS extraction run inside the new workspace.
Every complete D64 must be byte-identical, and source/tool inputs must remain
unchanged during the run. Native gameplay qualification remains separate.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import uuid


ROOT = Path(__file__).resolve().parents[1]
PAL = 'FlimbosQuest-Ultimate-PAL.d64'
NTSC = 'FlimbosQuest-Ultimate-NTSC.d64'
BASELINE = 'FlimbosQuest-Bitfire-Dali.d64'
EXTRACTED = 'FlimbosQuest-Extracted-Dali.d64'
DELIVERIES = (PAL, NTSC, BASELINE, EXTRACTED)
BASELINE_HASH = 'fd2bc736bb502a04de391b35659bd24f59d2d6b3aaed6f6943c422d464bb2f63'
EXTRACTED_HASH = '7c53deb5595a01a7b23b18e3757c2963c237d0ab359f46281736bf492325fbee'


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def original_log_path(value: str) -> Path:
    """Accept the retained original proof after moving/unpacking the workspace."""
    path = Path(value)
    if path.is_file() and ROOT.resolve() in path.resolve().parents:
        return path
    parts = path.parts
    for i, part in enumerate(parts):
        if part.casefold() == 'build':
            candidate = ROOT.joinpath(*parts[i:])
            if candidate.is_file():
                return candidate
    raise FileNotFoundError('Missing original-resource proof log: ' + value)


def main() -> None:
    global PAL, NTSC, DELIVERIES
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-pal-sha256', required=True,
                        help='Agreed final PAL hash; freeze Source and Dist before running')
    parser.add_argument('--expected-ntsc-sha256', required=True,
                        help='Agreed final NTSC hash; freeze Source and Dist before running')
    parser.add_argument('--folder', type=Path, help='New child directory of this workspace Build')
    parser.add_argument('--pal-disk', type=Path, default=ROOT / 'Dist' / PAL)
    parser.add_argument('--ntsc-disk', type=Path, default=ROOT / 'Dist' / NTSC)
    parser.add_argument('--report', type=Path, default=ROOT / 'Analysis/regional-reproducibility.json')
    args = parser.parse_args()
    for path in (args.pal_disk, args.ntsc_disk):
        assert path.resolve().parent == (ROOT / 'Dist').resolve() and path.suffix.lower() == '.d64'
    assert args.pal_disk.resolve() != args.ntsc_disk.resolve()
    PAL, NTSC = args.pal_disk.name, args.ntsc_disk.name
    DELIVERIES = (PAL, NTSC, BASELINE, EXTRACTED)
    report_path = args.report.resolve()
    assert (ROOT / 'Analysis').resolve() in report_path.parents and report_path.suffix == '.json'
    expected = {PAL: args.expected_pal_sha256.lower(), NTSC: args.expected_ntsc_sha256.lower(),
                BASELINE: BASELINE_HASH, EXTRACTED: EXTRACTED_HASH}
    assert all(len(value) == 64 and all(c in '0123456789abcdef' for c in value)
               for value in expected.values())
    for name, wanted in expected.items():
        assert digest(ROOT / 'Dist' / name) == wanted, 'Current delivery differs from agreed hash: ' + name

    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    folder = (args.folder or ROOT / 'Build' / ('Regional-Reproducibility-' + stamp + '-' + uuid.uuid4().hex[:8])).resolve()
    build_root = (ROOT / 'Build').resolve()
    if folder == build_root or build_root not in folder.parents:
        parser.error('Isolation folder must be a new child of this workspace Build')
    if folder.exists():
        parser.error('Isolation folder already exists; no files will be deleted or overwritten')
    folder.mkdir(parents=True)
    clone = folder / 'workspace'
    clone.mkdir()
    references = folder / 'reference'
    references.mkdir()
    proof_folder = folder / 'prior-resource-proof'
    proof_folder.mkdir()
    report = dict(status='running', started_utc=datetime.now(timezone.utc).isoformat(),
                  scope=__doc__, isolation_folder=folder.relative_to(ROOT).as_posix(),
                  isolated_workspace=clone.relative_to(ROOT).as_posix(),
                  copied_existing_build_objects=False, copied_dist_as_build_input=False,
                  native_emulators_started=False, expected_artifact_sha256=expected,
                  inputs=[], steps=[], comparisons=[], evidence_files=[])

    def save():
        text = json.dumps(report, indent=2) + '\n'
        (folder / 'report.json').write_text(text, encoding='utf-8')
        report_path.write_text(text, encoding='utf-8')

    def copy(relative: str | Path, *, original=False):
        relative = Path(relative)
        source, target = ROOT / relative, clone / relative
        assert source.is_file(), 'Missing frozen input: ' + str(relative)
        assert not target.exists(), 'Duplicate frozen input: ' + str(relative)
        before = digest(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        assert digest(target) == before and digest(source) == before, 'Input changed during copy: ' + str(relative)
        report['inputs'].append(dict(path=relative.as_posix(), bytes=source.stat().st_size,
                                     sha256=before, original_input=original))

    def tree(relative: str):
        for source in sorted((ROOT / relative).rglob('*')):
            if source.is_file() and not any(p in ('__pycache__', '.git') for p in source.parts) and source.suffix != '.pyc':
                copy(source.relative_to(ROOT))

    def run(name: str, arguments: list[str]):
        print('Isolated rebuild:', name, flush=True)
        started = time.monotonic()
        process = subprocess.run([sys.executable] + arguments, cwd=clone, capture_output=True)
        log = folder / ('%02d-%s.log' % (len(report['steps']), name))
        log.write_bytes(process.stdout + process.stderr)
        report['steps'].append(dict(name=name, command=[sys.executable] + arguments,
                                   cwd=clone.relative_to(ROOT).as_posix(), exit_code=process.returncode,
                                   wall_seconds=round(time.monotonic() - started, 3),
                                   log=log.relative_to(ROOT).as_posix(), log_sha256=digest(log)))
        save()
        assert process.returncode == 0, 'Build/audit failed: ' + name + '; see ' + str(log)

    try:
        prior_path = ROOT / 'Analysis/reproducibility.json'
        prior = load(prior_path)
        proof = prior.get('resource_reextraction', {})
        assert proof.get('all_15_prgs_byte_exact') and len(proof['cases']) == 15
        prior_inputs = {item['path']: item for item in prior['inputs']}
        resource_manifest = ROOT / 'Analysis/Resources/resources.json'
        assert digest(resource_manifest) == prior_inputs['Analysis/Resources/resources.json']['sha256']
        cases = []
        for row in proof['cases']:
            source = ROOT / 'Analysis/Resources' / row['file']
            assert row['byte_exact'] and digest(source) == row['sha256']
            assert source.stat().st_size == row['bytes']
            cases.append(dict(row))
        resource_step = next(step for step in prior['steps']
                             if step['name'] == 'original-resource-reextraction' and step['exit_code'] == 0)
        resource_log = original_log_path(resource_step['log'])
        assert digest(resource_log) == resource_step['log_sha256']
        shutil.copyfile(prior_path, proof_folder / 'prior-reproducibility.json')
        shutil.copyfile(resource_log, proof_folder / 'original-resource-reextraction.log')
        report['resource_reextraction_proof'] = dict(
            scope='Prior original6510-depacker execution reused after exact source/RAM/resource/log checks; not re-executed by this driver',
            prior_report_sha256=digest(prior_path), prior_report_status=prior['status'],
            prior_log_sha256=digest(resource_log), all_15_prgs_byte_exact=True,
            cases=cases, frozen_d64=prior['frozen_d64'], frozen_ram=prior['frozen_ram'])
        for relative in (prior['frozen_d64'], prior['frozen_ram']):
            assert digest(ROOT / relative) == prior_inputs[relative]['sha256'], 'Original proof input changed: ' + relative
        for item in prior['inputs']:
            if item['original_input'] and not item['path'].endswith(('.json', '.md')):
                assert digest(ROOT / item['path']) == item['sha256'], 'Frozen original binary changed: ' + item['path']

        for name in DELIVERIES:
            source, target = ROOT / 'Dist' / name, references / name
            shutil.copyfile(source, target)
            assert digest(target) == expected[name] == digest(source)
        for name in ('build_bitfire.py', 'build_game.py', 'build_extracted_disk.py',
                     'build_ultimate.py', 'verify_game_disk.py', 'resources.py',
                     'audit_nib.py', 'audit_original.py', 'ntsc_patches.py',
                     'qualify_regional_rebuild.py'):
            copy('tools/' + name)
        # Copy all current assembly inputs, including a possible new story-exit
        # helper, after the caller's source freeze. No generated Build file is
        # supplied: every include beneath Build is recreated by the builders.
        tree('Source')
        for vendor in ('bitfire', 'dali035', 'nibtools'):
            tree('tools/vendor/' + vendor)
        for source in sorted((ROOT / 'Original').iterdir()):
            if source.is_file():
                copy(source.relative_to(ROOT), original=True)
        for source in sorted((ROOT / 'Analysis/Resources').glob('*.prg')):
            copy(source.relative_to(ROOT), original=True)
        copy('Analysis/Resources/resources.json', original=True)
        copy(prior['frozen_ram'], original=True)
        # audit_nib.py cross-checks all forty actual track payloads against the
        # official converter's separately retained diagnostic representation.
        copy('Analysis/Preservation/nibconv-expanded-diagnostic.nib', original=True)
        assert not (clone / 'Build').exists() and not (clone / 'Dist').exists()
        report['fresh_workspace_has_no_build_or_dist'] = True
        report['python'] = dict(executable=sys.executable, version=sys.version,
                                sha256=digest(Path(sys.executable)),
                                py65_version=importlib.metadata.version('py65'))
        dependencies = [Path(r'C:\C64\Tools\Assembler\acme0.95.6win\acme\acme.exe'),
                        Path(r'C:\C64\Tools\acme\acme.exe'),
                        Path(r'C:\msys64\mingw64\bin\gcc.exe'),
                        Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\c1541.exe')]
        report['external_toolchain'] = [dict(path=str(p), sha256=digest(p)) for p in dependencies]
        save()

        run('canonical-nib-g64-sector-audit', ['tools/audit_nib.py'])
        nib = load(clone / 'research/nib-audit.json')
        assert nib['matching_checksum_valid_sectors'] == 668 and nib['source_nbz_and_g64_unchanged']
        assert not any(nib[k] for k in ('sector_differences', 'only_in_nib', 'only_in_g64'))
        report['canonical_nib_g64_gate'] = dict(matching_checksum_valid_sectors=668,
                                               sector_payload_differences=0,
                                               report_sha256=digest(clone / 'research/nib-audit.json'),
                                               physical_flux_integrity_certified=False)
        run('original-g64-dos-reextraction', ['tools/audit_original.py',
            'Original/flimbos_quest[system3_1990].g64', '--out',
            'Analysis/Extracted/flimbos_quest-trailer-audit'])
        assert digest(clone / prior['frozen_d64']) == prior_inputs[prior['frozen_d64']]['sha256']
        for name in ('00--FLIMBO_S_QUEST-.prg', '01-COPYRIGHT_1990.prg'):
            relative = 'Analysis/Extracted/flimbos_quest-trailer-audit/files/' + name
            assert digest(clone / relative) == prior_inputs[relative]['sha256']

        run('bitfire-startup-profile', ['tools/build_bitfire.py'])
        run('bitfire-game-profile', ['tools/build_bitfire.py', '--config',
            'Source/bitfireconfig-game.inc', '--out', 'Build/BitfireGame', '--skip-d64write'])
        run('untrained-baseline-disk', ['tools/build_game.py'])
        run('untrained-baseline-independent-audit', ['tools/verify_game_disk.py'])
        for region, filename in (('pal', PAL), ('ntsc', NTSC)):
            run(region + '-trainer-successor-disk', ['tools/build_ultimate.py', '--video', region,
                '--disk', 'Dist/' + filename])
            run(region + '-trainer-successor-independent-audit', ['tools/verify_game_disk.py', '--disk',
                'Dist/' + filename, '--manifest', 'Build/Regional-' + region.upper() + '/manifest.json',
                '--out', 'Analysis/regional-' + region + '-bitfire-disk-audit.json'])
            manifest = load(clone / ('Build/Regional-' + region.upper() + '/manifest.json'))
            assert manifest['video_standard'] == region
            assert manifest['disk_sha256'] == expected[filename]
        run('standard-dos-resource-archive', ['tools/build_extracted_disk.py'])
        extracted = load(clone / 'Build/Extracted/manifest.json')
        assert extracted['total_disk_files'] == 17
        assert extracted['disk_verification']['all_disk_files_byte_exact']
        report['standard_dos_files'] = 17
        report['standard_dos_free_blocks'] = extracted['disk_verification']['free_blocks']

        for name in DELIVERIES:
            before, after = (references / name).read_bytes(), (clone / 'Dist' / name).read_bytes()
            row = dict(file=name, bytes=len(after), byte_identical=after == before,
                       expected_sha256=hashlib.sha256(before).hexdigest(),
                       rebuilt_sha256=hashlib.sha256(after).hexdigest(),
                       first_difference=next((i for i, (a, b) in enumerate(zip(before, after)) if a != b), None))
            report['comparisons'].append(row)
            assert row['byte_identical'], 'Complete rebuilt disk differs: ' + name
            assert digest(ROOT / 'Dist' / name) == expected[name], 'Reference Dist generation changed: ' + name
        source_changes, isolated_changes = [], []
        for item in report['inputs']:
            if digest(ROOT / item['path']) != item['sha256']:
                source_changes.append(item['path'])
            if digest(clone / item['path']) != item['sha256']:
                isolated_changes.append(item['path'])
        report['source_inputs_changed_during_run'] = source_changes
        report['isolated_inputs_changed_during_run'] = isolated_changes
        assert not source_changes, 'Source/input generation changed during isolated rebuild'
        assert not isolated_changes, 'A frozen isolated build input was mutated'
        assert digest(prior_path) == report['resource_reextraction_proof']['prior_report_sha256']
        assert digest(resource_log) == report['resource_reextraction_proof']['prior_log_sha256']
        for dependency in report['external_toolchain']:
            assert digest(Path(dependency['path'])) == dependency['sha256'], 'External tool changed during run'
        report['all_frozen_inputs_unchanged'] = True
        report['status'] = 'pass'
        print('PASS: PAL and NTSC successors, untrained baseline, and DOS archive rebuild byte for byte.', flush=True)
    except BaseException as error:
        message = str(error)
        report['status'] = 'superseded' if ('generation changed' in message) else 'fail'
        report['error'] = repr(error)
        raise
    finally:
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        report['evidence_files'] = [p.relative_to(ROOT).as_posix() for p in sorted(folder.rglob('*'))
                                    if p.is_file() and clone not in p.parents]
        save()


if __name__ == '__main__':
    main()
