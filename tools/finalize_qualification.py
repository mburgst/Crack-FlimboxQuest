"""Bind positive qualification evidence to the delivery disks without changing them."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
GAME = 'Dist/FlimbosQuest-Bitfire-Dali.d64'
DATA = 'Dist/FlimbosQuest-Extracted-Dali.d64'


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8-sig'))


def main():
    artifacts = {path: digest(path) for path in (GAME, DATA)}
    evidence = []

    def passed(path):
        report = read(path)
        assert report['status'] == 'pass', path
        evidence.append(path)
        return report

    original = read('Original/provenance.json')
    for item in original['files']:
        assert digest('Original/' + item['file']) == item['sha256']
    nib = read('research/nib-audit.json')
    assert nib['source_nbz_and_g64_unchanged']
    assert nib['matching_checksum_valid_sectors'] == 668
    assert not any(nib[k] for k in ('sector_differences', 'only_in_nib', 'only_in_g64'))
    assert nib['same_capture_not_independent']
    evidence.append('research/nib-audit.json')

    structure = passed('Analysis/bitfire-disk-audit.json')
    assert structure['disk_sha256'] == artifacts[GAME]
    assert structure['all_bitfire_files_byte_exact'] and structure['original_inputs_unchanged']
    extracted = passed('Build/Extracted/manifest.json')
    assert extracted['disk_verification']['disk_sha256'] == artifacts[DATA]
    assert extracted['disk_verification']['all_disk_files_byte_exact']
    assert extracted['total_disk_files'] == 17
    startup = passed('Analysis/Native/bitfire-game-qualified-05/qualification.json')
    assert startup['disk_sha256'] == artifacts[GAME]
    assert startup['loading_music_calls'] > 0
    assert all(item['differences'] == 0 for item in startup['checks'])

    transition_path = 'Analysis/Native/bitfire-transitions-stable-01/qualification.json'
    transitions = passed(transition_path)
    assert transitions['fresh_boot']['sha256'] == artifacts[GAME]
    assert [t['resource'] for t in transitions['transitions']] == list(range(1, 8)) + [0]
    for row in transitions['transitions']:
        assert row['bytes'] == 19840 and row['differences'] == 0
        expected_irq = row['resource'] != 0
        assert row['expected_irq_enabled'] == expected_irq
        assert bool(row['load_entry']['FL'] & 4) != expected_irq
        assert bool(row['load_return']['FL'] & 4) != expected_irq
        if expected_irq:
            assert row['transition_irq_calls_during_load'] > 0 and row['music_calls_during_load'] > 0
    assert transitions['stable_frames'] >= 120
    assert transitions['closure']['process_closed']
    baseline_path = 'Analysis/Native/original-transitions-fresh-05/qualification.json'
    baseline = passed(baseline_path)
    original_hash = digest('Original/flimbos_quest[system3_1990].g64')
    assert baseline['fresh_boot']['sha256'] == original_hash
    assert [t['resource'] for t in baseline['transitions']] == list(range(1, 8)) + [0]
    assert all(t['differences'] == 0 for t in baseline['transitions'])

    compatibility_path = 'Analysis/Native/compat-summary.json'
    compatibility = read(compatibility_path)
    assert compatibility['current_dist_sha256'] == artifacts[GAME]
    assert compatibility['all_cases_pass'] and compatibility['all_cases_bound_to_current_disk']
    assert [c['active_device'] for c in compatibility['cases']] == [8, 9, 10, 11]
    evidence.append(compatibility_path)
    compatibility_dirs = []
    for case in compatibility['cases']:
        assert case['image_sha256'] == artifacts[GAME]
        assert case['menu_exact'] and case['story_exact']
        assert case['active_disk_unchanged'] and case['passive_disks_unchanged']
        case_path = Path(case['report']).as_posix()
        passed(case_path)
        compatibility_dirs.append(Path(case_path).parent.as_posix())

    rebuild = passed('Analysis/reproducibility.json')
    assert rebuild['resource_reextraction']['all_15_prgs_byte_exact']
    assert len(rebuild['comparisons']) == 2
    for row in rebuild['comparisons']:
        assert row['byte_identical']
        assert row['expected_sha256'] == artifacts['Dist/' + row['file']]
        assert row['rebuilt_sha256'] == row['expected_sha256']
    rebuild_dir = Path(rebuild['isolation_folder'])
    assert (ROOT / 'Build').resolve() in rebuild_dir.resolve().parents
    build_evidence = [p.relative_to(ROOT).as_posix() for p in rebuild_dir.iterdir()
                      if p.is_file() and p.suffix in ('.json', '.log')]

    limits = [
        'Independent original C64 raw-flux capture not obtained; all physical protection integrity remains uncertified.',
        'NBZ and lossless NIB are the same capture; published G64 is an emulator derivative.',
        'PAL VICE 3.10 true-1541 execution; no physical-drive, Ultimate firmware, SD2IEC, 1581 or NTSC gameplay certification.',
        'Original-code progression fixtures cover resource transitions, ending and restart; not a manual playthrough of every game interaction.',
        'Playable D64 has a custom numeric Bitfire resource directory; separate 17-file DOS archive is data, not a runnable game.',
        'CSDb feature research is documented; optional trainers, high-score saving and NTSC game fixes are not implemented.'
    ]
    folders = [
        'Analysis/Native/original-pal-01',
        'Analysis/Native/original-game-pal-05',
        'Analysis/Native/original-game-qualified-01',
        'Analysis/Native/bitfire-game-qualified-05',
        'Analysis/Native/bitfire-transitions-stable-01',
        'Analysis/Native/original-transitions-fresh-05',
    ] + compatibility_dirs
    files = [
        'Analysis/Native/compat-summary.json',
        'Analysis/Native/original-game-pal-03/ram-entry.bin',
        'Analysis/Native/original-game-pal-04/ram-entry.bin',
    ] + build_evidence
    report = {
        'status': 'qualified_with_limits',
        'completed_utc': datetime.now(timezone.utc).isoformat(),
        'scope': 'Original-derived playable Bitfire/Dali conversion and standard DOS extraction archive',
        'artifact_sha256': artifacts,
        'original_only_game_inputs': True,
        'original_inputs_unchanged': True,
        'canonical_nib_g64_valid_sector_payload_matches': 668,
        'physical_preservation_gate': 'open: independent original raw-flux and physical-check mapping unavailable',
        'native_transition_resources_exact': list(range(1, 8)) + [0],
        'native_title_music_calls': startup['loading_music_calls'],
        'active_drive_cases': [8, 9, 10, 11],
        'standard_dos_named_files': 17,
        'both_disks_byte_reproducible': True,
        'evidence_reports': {path: digest(path) for path in evidence},
        'evidence_directories': folders,
        'evidence_files': files,
        'limits': limits,
    }
    (ROOT / 'Analysis/FINAL-QUALIFICATION.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({key: report[key] for key in ('status', 'artifact_sha256', 'physical_preservation_gate')}, indent=2))


if __name__ == '__main__':
    main()
