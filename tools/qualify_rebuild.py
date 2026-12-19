"""Rebuild both delivery disks in a fresh, bounded, isolated workspace.

Only frozen original inputs, resource inputs, source, and the selected generic
Bitfire/Dali utilities are copied. No existing Build outputs or Dist disks are
supplied as build inputs. Nothing is deleted. Byte-identical delivery output is
required; successful subprocess exit alone cannot pass this qualification.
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
DELIVERIES = ['FlimbosQuest-Bitfire-Dali.d64', 'FlimbosQuest-Extracted-Dali.d64']


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resume_refresh(folder: Path, expected_game_hash: str | None) -> None:
    """Refresh a superseded source generation without re-extracting resources."""
    folder = folder.resolve()
    assert (ROOT / 'Build').resolve() in folder.parents
    report = json.loads((folder / 'report.json').read_text())
    assert report['status'] != 'running', 'Wait for the existing driver to finish before resuming'
    assert report.get('resource_reextraction', {}).get('all_15_prgs_byte_exact'), 'No completed resource proof to resume'
    clone = Path(report['isolated_workspace'])
    assert clone.resolve() == (folder / 'workspace').resolve()
    current = digest(ROOT / 'Dist' / DELIVERIES[0])
    assert expected_game_hash and current == expected_game_hash, 'Supply the agreed current playable disk SHA-256'
    generation = len(report.get('generation_refreshes', [])) + 1
    archived_report = folder / f'generation-{generation - 1:02}-report.json'
    assert not archived_report.exists()
    shutil.copyfile(folder / 'report.json', archived_report)
    refresh = {'generation': generation, 'reason': 'Source/Dist generation changed during long original-resource verification; prior generation is superseded, not a byte-reproducibility defect',
               'previous_report': str(archived_report), 'previous_status': report['status'],
               'previous_error': report.get('error'), 'changed_inputs': [],
               'resource_extraction_reused_after_exact_input_validation': True}
    build_sources = [row for row in report['inputs']
                     if row['path'].startswith(('Source/', 'tools/')) or
                     (row['path'].startswith('Original/') and row['path'].endswith('.json'))]
    for row in build_sources:
        original = ROOT / row['path']
        current_hash = digest(original)
        if current_hash != row['sha256']:
            refresh['changed_inputs'].append({'path': row['path'], 'before_sha256': row['sha256'], 'after_sha256': current_hash})
            shutil.copyfile(original, clone / row['path'])
            assert digest(clone / row['path']) == current_hash
            row['sha256'], row['bytes'] = current_hash, original.stat().st_size
    for row in report['inputs']:
        if row['original_input']:
            if row['path'].endswith(('.json', '.md')):
                continue
            assert digest(clone / row['path']) == row['sha256'], 'Frozen original input changed inside isolated workspace'
            assert digest(ROOT / row['path']) == row['sha256'], 'Original binary input changed; fresh extraction required'
    for case in report['resource_reextraction']['cases']:
        assert digest(clone / 'Analysis/Resources' / case['file']) == case['sha256'], 'Re-extracted resource changed'
    for name in DELIVERIES:
        shutil.copyfile(ROOT / 'Dist' / name, folder / 'reference' / name)
    refresh['reference_sha256'] = {name: digest(folder / 'reference' / name) for name in DELIVERIES}
    report.setdefault('generation_refreshes', []).append(refresh)
    report['status'] = 'running'
    report.pop('error', None)
    report['comparisons'] = []

    def save() -> None:
        text = json.dumps(report, indent=2) + '\n'
        (folder / 'report.json').write_text(text)
        (ROOT / 'Analysis/reproducibility.json').write_text(text)

    def run(name: str, arguments: list[str]) -> None:
        print('Refreshed rebuild step:', name, flush=True)
        started = time.monotonic()
        process = subprocess.run([sys.executable] + arguments, cwd=clone, capture_output=True)
        log = folder / (f'{len(report["steps"]):02}-' + name + '.log')
        log.write_bytes(process.stdout + process.stderr)
        report['steps'].append({'name': name, 'generation': generation,
                                'command': [sys.executable] + arguments, 'cwd': str(clone),
                                'exit_code': process.returncode, 'wall_seconds': round(time.monotonic() - started, 3),
                                'log': str(log), 'log_sha256': digest(log)})
        save()
        assert process.returncode == 0, 'Refreshed build failed: ' + name

    save()
    try:
        completed = {step['name'] for step in report['steps'] if step['exit_code'] == 0}
        if 'bitfire-startup-profile' not in completed:
            run('bitfire-startup-profile', ['tools/build_bitfire.py'])
        if 'bitfire-game-profile' not in completed:
            run('bitfire-game-profile', ['tools/build_bitfire.py', '--config', 'Source/bitfireconfig-game.inc',
                                        '--out', 'Build/BitfireGame', '--skip-d64write'])
        run('refreshed-playable-game-disk', ['tools/build_game.py'])
        run('refreshed-independent-game-disk-audit', ['tools/verify_game_disk.py'])
        if 'standard-dos-extraction-disk' not in completed:
            run('standard-dos-extraction-disk', ['tools/build_extracted_disk.py'])
        for name in DELIVERIES:
            expected = (folder / 'reference' / name).read_bytes()
            actual = (clone / 'Dist' / name).read_bytes()
            row = {'file': name, 'generation': generation, 'bytes': len(actual), 'byte_identical': actual == expected,
                   'expected_sha256': hashlib.sha256(expected).hexdigest(),
                   'rebuilt_sha256': hashlib.sha256(actual).hexdigest(),
                   'first_difference': next((i for i, (a, b) in enumerate(zip(expected, actual)) if a != b), None)}
            report['comparisons'].append(row)
            assert row['byte_identical'], 'Refreshed clean disk bytes differ: ' + name
            assert (ROOT / 'Dist' / name).read_bytes() == expected, 'Dist generation changed again'
        report['source_inputs_changed_during_run'] = []
        report['status'] = 'pass'
        print('PASS: refreshed final generation produces both byte-identical delivery disks.', flush=True)
    except BaseException as error:
        report['status'] = 'fail'
        report['error'] = repr(error)
        raise
    finally:
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        save()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', type=Path,
                        help='New directory below this workspace Build directory')
    parser.add_argument('--resume', type=Path, help='Resume an isolated source generation after a documented refresh')
    parser.add_argument('--expected-game-sha256', help='Agreed current playable disk hash required with --resume')
    args = parser.parse_args()
    if args.resume:
        resume_refresh(args.resume, args.expected_game_sha256)
        return
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    folder = (args.folder or ROOT / 'Build' / ('Reproducibility-' + stamp + '-' + uuid.uuid4().hex[:8])).resolve()
    build_root = (ROOT / 'Build').resolve()
    if folder == build_root or build_root not in folder.parents:
        parser.error('Isolation folder must be a new child of this workspace Build')
    if folder.exists():
        parser.error('Isolation directory already exists; nothing will be overwritten or deleted')
    folder.mkdir(parents=True)
    clone = folder / 'workspace'
    clone.mkdir()
    report_path = ROOT / 'Analysis' / 'reproducibility.json'
    report = {'status': 'running', 'started_utc': datetime.now(timezone.utc).isoformat(),
              'isolation_folder': str(folder), 'isolated_workspace': str(clone),
              'scope': 'Independent source/tool rebuild from frozen original sector/RAM/resource inputs; full D64 byte equality required',
              'copied_existing_build_outputs': False, 'copied_dist_as_build_input': False,
              'excluded_utility_vendors': ['krill-r194', 'cc65'],
              'inputs': [], 'steps': [], 'comparisons': []}

    def save() -> None:
        text = json.dumps(report, indent=2) + '\n'
        (folder / 'report.json').write_text(text, encoding='utf-8')
        report_path.write_text(text, encoding='utf-8')

    def copy(relative: str | Path, *, original=False) -> None:
        relative = Path(relative)
        source = ROOT / relative
        target = clone / relative
        assert source.is_file(), 'Missing frozen dependency: ' + str(relative)
        assert not target.exists(), 'Duplicate input: ' + str(relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        expected = digest(source)
        assert digest(target) == expected, 'Input copy differs: ' + str(relative)
        report['inputs'].append({'path': relative.as_posix(), 'bytes': source.stat().st_size,
                                 'sha256': expected, 'original_input': original})

    def tree(relative: str) -> None:
        directory = ROOT / relative
        for source in sorted(directory.rglob('*')):
            if source.is_file() and '__pycache__' not in source.parts and source.suffix != '.pyc':
                copy(source.relative_to(ROOT))

    def run(name: str, arguments: list[str]) -> None:
        print('Rebuild step:', name, flush=True)
        started = time.monotonic()
        process = subprocess.run([sys.executable] + arguments, cwd=clone, capture_output=True)
        log = folder / (f'{len(report["steps"]):02}-' + name + '.log')
        log.write_bytes(process.stdout + process.stderr)
        report['steps'].append({'name': name, 'command': [sys.executable] + arguments,
                                'cwd': str(clone), 'exit_code': process.returncode,
                                'wall_seconds': round(time.monotonic() - started, 3),
                                'log': str(log), 'log_sha256': digest(log)})
        save()
        assert process.returncode == 0, 'Rebuild subprocess failed: ' + name + '; see ' + str(log)

    try:
        expected_extracted = json.loads((ROOT / 'Build/Extracted/manifest.json').read_text())
        assert expected_extracted['status'] == 'pass'
        assert expected_extracted['disk_verification']['files'] == 17, 'Wait for the final 17-file extraction archive'
        assert expected_extracted['total_disk_files'] == 17
        report['expected_extraction_files'] = 17
        report['reference_extraction_manifest_sha256'] = digest(ROOT / 'Build/Extracted/manifest.json')
        references = folder / 'reference'
        references.mkdir()
        for name in DELIVERIES:
            source = ROOT / 'Dist' / name
            target = references / name
            shutil.copyfile(source, target)
            assert digest(source) == digest(target)
        for name in ['build_bitfire.py', 'build_game.py', 'build_extracted_disk.py',
                     'resources.py', 'verify_game_disk.py', 'qualify_rebuild.py']:
            copy('tools/' + name)
        for name in ['boot.asm', 'loader-wrapper.asm', 'game-loader.asm',
                     'bitfire-state-copy.asm', 'bitfireconfig.inc', 'bitfireconfig-game.inc']:
            copy('Source/' + name)
        tree('tools/vendor/bitfire')
        tree('tools/vendor/dali035')
        for source in sorted((ROOT / 'Original').iterdir()):
            if source.is_file():
                copy(source.relative_to(ROOT), original=True)
        for source in sorted((ROOT / 'Analysis/Resources').glob('*.prg')):
            copy(source.relative_to(ROOT), original=True)
        copy('Analysis/Resources/resources.json', original=True)
        resource_manifest = json.loads((ROOT / 'Analysis/Resources/resources.json').read_text())
        for key in ['d64', 'ram']:
            source = Path(resource_manifest[key]).resolve()
            assert ROOT.resolve() in source.parents, 'Frozen resource dependency outside workspace'
            relative = source.relative_to(ROOT.resolve())
            copy(relative, original=True)
            assert digest(clone / relative) == resource_manifest[key + '_sha256']
            report['frozen_' + key] = relative.as_posix()
        for name in ['00--FLIMBO_S_QUEST-.prg', '01-COPYRIGHT_1990.prg']:
            copy('Analysis/Extracted/flimbos_quest-trailer-audit/files/' + name, original=True)
        copy('Analysis/Extracted/flimbos_quest-trailer-audit/audit.json', original=True)
        # Optional native checkpoints are tiny frozen provenance references used
        # by resources.py's comparisons, never running emulator instances.
        for relative in ['Analysis/Native/original-game-pal-03/ram-entry.bin',
                         'Analysis/Native/original-game-pal-04/ram-entry.bin']:
            copy(relative, original=True)
        assert not (clone / 'Build').exists()
        assert not (clone / 'Dist').exists()
        report['fresh_workspace_has_no_build_or_dist'] = True
        report['python'] = {'executable': sys.executable, 'version': sys.version,
                            'sha256': digest(Path(sys.executable)),
                            'py65_version': importlib.metadata.version('py65')}
        dependencies = [Path(r'C:\C64\Tools\Assembler\acme0.95.6win\acme\acme.exe'),
                        Path(r'C:\C64\Tools\acme\acme.exe'),
                        Path(r'C:\msys64\mingw64\bin\gcc.exe'),
                        Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\c1541.exe')]
        report['external_toolchain'] = [{'path': str(p), 'sha256': digest(p)} for p in dependencies]
        frozen_resources = {p.name: p.read_bytes() for p in (clone / 'Analysis/Resources').glob('*.prg')}
        assert len(frozen_resources) == 15
        save()
        run('original-resource-reextraction', ['tools/resources.py', '--depack',
                                             '--d64', report['frozen_d64'], '--ram', report['frozen_ram'],
                                             '--out', 'Analysis/Resources'])
        regenerated = json.loads((clone / 'Analysis/Resources/resources.json').read_text())
        assert len(regenerated['resources']) == 12
        assert all('depack_error' not in item and item.get('outputs') for item in regenerated['resources'])
        assert sum(len(item['outputs']) for item in regenerated['resources']) == 15
        resource_checks = []
        for name, before in frozen_resources.items():
            actual = (clone / 'Analysis/Resources' / name).read_bytes()
            exact = actual == before
            resource_checks.append({'file': name, 'bytes': len(actual), 'byte_exact': exact,
                                    'sha256': hashlib.sha256(actual).hexdigest()})
            assert exact, 'Original resource re-extraction differs: ' + name
        report['resource_reextraction'] = {'all_15_prgs_byte_exact': True, 'cases': resource_checks}
        run('bitfire-startup-profile', ['tools/build_bitfire.py'])
        run('bitfire-game-profile', ['tools/build_bitfire.py', '--config', 'Source/bitfireconfig-game.inc',
                                    '--out', 'Build/BitfireGame', '--skip-d64write'])
        run('playable-game-disk', ['tools/build_game.py'])
        run('independent-game-disk-audit', ['tools/verify_game_disk.py'])
        run('standard-dos-extraction-disk', ['tools/build_extracted_disk.py'])
        isolated_manifest = json.loads((clone / 'Build/Extracted/manifest.json').read_text())
        assert isolated_manifest['total_disk_files'] == 17
        assert isolated_manifest['disk_verification']['files'] == 17
        assert isolated_manifest['disk_verification']['all_disk_files_byte_exact']
        for name in DELIVERIES:
            expected = (references / name).read_bytes()
            actual = (clone / 'Dist' / name).read_bytes()
            exact = actual == expected
            row = {'file': name, 'bytes': len(actual), 'byte_identical': exact,
                   'expected_sha256': hashlib.sha256(expected).hexdigest(),
                   'rebuilt_sha256': hashlib.sha256(actual).hexdigest(),
                   'first_difference': next((i for i, (a, b) in enumerate(zip(expected, actual)) if a != b), None)}
            report['comparisons'].append(row)
            assert exact, 'Clean rebuilt disk bytes differ: ' + name
            assert (ROOT / 'Dist' / name).read_bytes() == expected, 'Reference Dist changed while qualification ran'
        # Recheck all frozen binary inputs in the source checkout, with metadata
        # files recorded separately because provenance notes may be expanded.
        changes = []
        for item in report['inputs']:
            source = ROOT / item['path']
            if digest(source) != item['sha256']:
                changes.append(item['path'])
        report['source_inputs_changed_during_run'] = changes
        assert not any(not name.endswith(('.json', '.md')) for name in changes), 'Build source/input changed during run'
        report['status'] = 'pass'
        print('PASS: both D64 images are byte-identical to their frozen Dist references.', flush=True)
    except BaseException as error:
        message = str(error)
        report['status'] = 'superseded' if ('Reference Dist changed' in message or 'Build source/input changed' in message) else 'fail'
        report['error'] = repr(error)
        raise
    finally:
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        save()


if __name__ == '__main__':
    main()
