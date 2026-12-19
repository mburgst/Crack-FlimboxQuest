"""Require hash-bound trainer, regression and reproducibility evidence before sealing."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8-sig'))


def main():
    reports = {}
    directories = set(read('Analysis/FINAL-QUALIFICATION.json')['evidence_directories'])
    directories.update(['Analysis/Native/trainer-lowram-proof-01',
                        'Analysis/Native/trainer-matrix-diag-02',
                        'Analysis/Native/ultimate-story-bank-causal-01',
                        'Analysis/Native/ultimate-story-return-death-02'])
    extra_files = set(read('Analysis/FINAL-QUALIFICATION.json')['evidence_files'])

    def passed(path):
        data = read(path)
        assert data['status'] == 'pass', path
        reports[path] = sha(path)
        if path.startswith('Analysis/Native/'):
            directories.add(Path(path).parent.as_posix())
        return data

    paths = ['Dist/FlimbosQuest-Ultimate-Bitfire-Dali.d64',
             'Dist/FlimbosQuest-Bitfire-Dali.d64', 'Dist/FlimbosQuest-Extracted-Dali.d64']
    artifacts = {path: sha(path) for path in paths}
    current = artifacts[paths[0]]
    manifest = read('Build/Ultimate/manifest.json')
    assert manifest['disk_sha256'] == current and manifest['original_only']
    assert len(manifest['files']) == 19 and len(manifest['runtime_patch_sites']) == 10
    assert manifest['default_trainers'] == [False] * 6
    for path, expected in manifest['source_inputs'].items():
        assert sha(path) == expected, ('Build source changed', path)
    audit = passed('Analysis/ultimate-disk-audit.json')
    assert audit['disk_sha256'] == current and audit['all_bitfire_files_byte_exact']
    assert audit['original_inputs_unchanged']
    cpu = passed('Analysis/trainer-engine-cpu-proof.json')
    emitted = (ROOT / 'Build/Ultimate/trainer-engine.prg').read_bytes()[2:]
    assert cpu['assembled_program_sha256'] == hashlib.sha256(emitted).hexdigest()
    assert cpu['option_world_combinations'] == 448
    assert cpu['foreground_X_Y_SP_C_D_I_V_preserved'] and cpu['scratch0250_preserved']
    front = passed('Analysis/Native/ultimate-frontend-07/qualification.json')
    assert front['frontend_sha256'] == sha('Build/Ultimate/frontend.prg')
    assert front['guide_word_count'] < 180

    game = passed('Analysis/Native/ultimate-game-04/qualification.json')
    assert game['disk_sha256'] == current and game['loading_music_calls'] > 0
    assert all(row['differences'] == 0 for row in game['checks'])
    off = passed('Analysis/Native/ultimate-transitions-all-off-02/qualification.json')
    assert off['fresh_boot']['sha256'] == current and off['frontend_options'] == [0] * 7
    assert [row['resource'] for row in off['transitions']] == list(range(1, 8)) + [0]
    for row in off['transitions']:
        assert row['differences'] == 0 and row['bytes'] == 19840
        if row['resource']:
            assert row['transition_irq_calls_during_load'] > 0 and row['music_calls_during_load'] > 0
    trained = passed('Analysis/Native/ultimate-trainers-03/qualification.json')
    assert trained['image_sha256'] == current and trained['media_unchanged']
    assert len(trained['hotkeys']) == 6 and trained['effects_complete']
    assert [row['resource'] for row in trained['transitions']] == list(range(1, 8)) + [0]
    assert all(row['byte_exact'] and row['bytes'] == 19840 for row in trained['transitions'])
    assert trained['wrapped_gameplay']['flags'] == [1] * 6 + [0]
    assert trained['effects']['held_fire_1']['native_shots'] > trained['effects']['held_fire_0']['native_shots']
    assert trained['input_fixture']['keyboard_joyport2_device'] == 0
    for path in ['Analysis/Native/ultimate-story-return-death-04/qualification.json',
                 'Analysis/Native/ultimate-story-return-death-11-runstop-01/qualification.json']:
        story = passed(path)
        assert story['image_sha256'] == current and story['media_unchanged']
        assert story['story_frames'] >= 120 and story['story_core_write_hits'] == 0
        assert len(story['deaths']) == 4
        assert [row['lives_after'] for row in story['deaths']] == [2, 1, 0, 255]
        assert all(row['restart_registers']['SP'] == 0x20 for row in story['deaths'][:3])
    assert story['new_game_after_gameover']

    worlds = passed('Analysis/ultimate-world-starts.json')
    assert worlds['disk_sha256'] == current and worlds['all_seven_pass']
    assert worlds['tested_worlds'] == list(range(1, 8))
    compat = passed('Analysis/Native/ultimate-compat-summary.json')
    assert compat['disk_sha256'] == current and compat['all_cases_pass']
    assert [case['active_device'] for case in compat['cases']] == [8, 9, 10, 11]
    for summary in (worlds, compat):
        for case in summary['cases']:
            path = case['report'].replace('\\', '/')
            assert sha(path) == case['report_sha256']
            passed(path)

    rebuild = passed('Analysis/ultimate-reproducibility.json')
    assert rebuild['all_frozen_inputs_unchanged'] and len(rebuild['comparisons']) == 3
    for row in rebuild['comparisons']:
        assert row['byte_identical']
    assert rebuild['expected_artifact_sha256'][Path(paths[0]).name] == current
    for row in rebuild['inputs']:
        assert sha(row['path']) == row['sha256'], ('Frozen build input changed', row['path'])
        extra_files.add(row['path'])
    extra_files.update(rebuild['evidence_files'])
    reports['Build/Ultimate/manifest.json'] = sha('Build/Ultimate/manifest.json')
    original = read('Original/provenance.json')
    for row in original['files']:
        assert sha('Original/' + row['file']) == row['sha256']
    nib = read('research/nib-audit.json')
    assert nib['matching_checksum_valid_sectors'] == 668 and nib['source_nbz_and_g64_unchanged']
    assert not any(nib[key] for key in ('sector_differences', 'only_in_nib', 'only_in_g64'))
    reports['research/nib-audit.json'] = sha('research/nib-audit.json')

    result = dict(
        status='qualified_with_limits', completed_utc=datetime.now(timezone.utc).isoformat(),
        scope='Original-derived Bitfire/Dali trainer successor; previous untrained release preserved',
        artifact_sha256=artifacts, original_only_game_inputs=True, original_inputs_unchanged=True,
        trainers={'F1': 'infinite lives', 'F3': 'infinite time', 'F5': 'free shop purchases',
                  'F7': 'invulnerability', '1': 'longer shooting range', '2': 'rapid/automatic fire'},
        default_trainers_off=True, level_skip='Dedicated C64 left-arrow key, debounced original transition',
        starting_worlds=list(range(1, 8)), game_guide_pages=3,
        story_exit=['joystick2 DOWN', 'RUN/STOP'], active_drive_cases=[8, 9, 10, 11],
        confirmed_original_game_bugfixes=[],
        conversion_fixes=['Preserve legal IEC latch values during story bank changes',
                          'Replace story KERNAL IOINIT with required keyboard setup',
                          'Restore story-overwritten loader adapter before loading again',
                          'Restore original SP=$20 before selector/game entry'],
        evidence_reports=reports, evidence_directories=sorted(directories), evidence_files=sorted(extra_files),
        limits=[
            'PAL VICE3.10 true1541 tests; physical drives, Ultimate firmware, SD2IEC, 1581 and NTSC gameplay are not certified.',
            'Native keyboard-matrix snapshot fixtures and controlled original-code damage/purchase/progression paths are documented; not a manual full playthrough.',
            'Nostalgia/Remember search found no substantiated Flimbo release or original-game fix note; absence of documented fixes is not proof of a bug-free original.',
            'Independent original C64 flux capture and complete physical protection preservation remain unverified; NBZ and NIB are one unchanged capture.',
            'Playable D64 uses Bitfire numeric resources; the separate17-file standard DOS disk is a data archive.',
            'No outside crack/trainer code, high-score saving or NTSC game adaptation is imported.'
        ])
    (ROOT / 'Analysis/ULTIMATE-QUALIFICATION.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({key: result[key] for key in ('status', 'artifact_sha256', 'active_drive_cases')}, indent=2))


if __name__ == '__main__':
    main()
