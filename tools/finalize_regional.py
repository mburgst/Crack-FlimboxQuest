"""Seal hash-bound PAL/NTSC qualification, retaining explicit coverage limits."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
PAL = 'ee43607699c057e3314f0e8a530106772668153aa84942bb51a3b2f7047cb493'
NTSC = 'dc7a8031205f59fae42e369e8c7d37a11d10afbbcba668864a461eda6af7c9bf'
BACKUP = '25e95bb663294d56dbc0b7c1ad273e11211c73ec4890b9c7ba00b2cfaff9aeab'
OLD_ZIP = 'Dist/FlimbosQuest-Ultimate-Bitfire-Dali-2026-10-25.zip'
OLD_ZIP_HASH = 'b0e187171444fe8ea2184e66992ea5c96eb97a86367d39f389517508e783d7ea'


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8-sig'))


def local(value):
    """Keep retained evidence paths portable after unpacking the release."""
    value = str(value).replace('\\', '/')
    root = ROOT.as_posix()
    if value.casefold().startswith(root.casefold() + '/'):
        value = value[len(root) + 1:]
    elif ':/' in value:
        for marker in ('Analysis/', 'Build/', 'Dist/', 'Original/'):
            if marker in value:
                value = value[value.index(marker):]
                break
    resolved = (ROOT / value).resolve()
    assert ROOT.resolve() in resolved.parents, value
    return resolved.relative_to(ROOT.resolve()).as_posix()


def main():
    reports, directories, files = {}, set(), set()

    def passed(path):
        data = read(path)
        assert data['status'] == 'pass', path
        reports[path] = sha(path)
        if path.startswith('Analysis/Native/'):
            directories.add(Path(path).parent.as_posix())
        return data

    def native(name, wanted, region):
        path = 'Analysis/Native/' + name + '/qualification.json'
        data = passed(path)
        actual = data.get('image_sha256', data.get('disk_sha256',
                    data.get('fresh_boot', {}).get('sha256')))
        assert actual == wanted, (path, actual)
        video = data.get('emulator_video', data.get('video_configuration', data.get('video')))
        if isinstance(video, dict):
            assert video['MachineVideoStandard'] == (1 if region == 'pal' else 2), path
            assert video['MachinePowerFrequency'] == (50 if region == 'pal' else 60), path
        else:
            assert video == region, path
        if 'media_unchanged' in data:
            assert data['media_unchanged'], path
        closure = data['closure']
        assert closure['process_closed'] and not closure['kill_used'], path
        if data.get('snapshot'):
            snapshot = local(data['snapshot'])
            assert sha(snapshot) == data['snapshot_sha256'], path
            parent_path = str(Path(snapshot).parent / 'qualification.json').replace('\\', '/')
            parent = passed(parent_path)
            assert parent.get('disk_sha256', parent.get('image_sha256')) == wanted, parent_path
            expected_parent = data.get('parent_qualification_sha256',
                                      data.get('snapshot_parent_qualification', {}).get('sha256'))
            assert not expected_parent or sha(parent_path) == expected_parent, path
        return data

    def transitions(data, trained=False, muted=False):
        assert [row['resource'] for row in data['transitions']] == list(range(1, 8)) + [0]
        for row in data['transitions']:
            assert row['bytes'] == 19840
            assert row['byte_exact'] if trained else row['differences'] == 0
            irq = row['transition_irq_calls'] if trained else row['transition_irq_calls_during_load']
            music = row['music_calls'] if trained else row['music_calls_during_load']
            if row['resource']:
                assert irq > 0 and row['expected_irq_enabled']
                assert music == 0 if muted else music > 0
            else:
                assert irq == music == 0 and not row['expected_irq_enabled']
        if not trained:
            assert data['transitions'][-2]['ending_entry'] and data['transitions'][-2]['ending_prompt']
            wrapped = data['transitions'][-1]['gameplay']
            assert wrapped['current_level'] == 0 and wrapped['next_resource'] == 1

    artifacts = {
        'Dist/FlimbosQuest-Ultimate-PAL.d64': PAL,
        'Dist/FlimbosQuest-Ultimate-NTSC.d64': NTSC,
        'Dist/Backup-PAL-2026-10-25/FlimbosQuest-Ultimate-PAL-25e95bb6.d64': BACKUP,
        'Dist/FlimbosQuest-Bitfire-Dali.d64': 'fd2bc736bb502a04de391b35659bd24f59d2d6b3aaed6f6943c422d464bb2f63',
        'Dist/FlimbosQuest-Extracted-Dali.d64': '7c53deb5595a01a7b23b18e3757c2963c237d0ab359f46281736bf492325fbee',
    }
    for path, wanted in artifacts.items():
        assert sha(path) == wanted, path
    backup_record = read('Dist/Backup-PAL-2026-10-25/BACKUP.json')
    assert backup_record['archive_sha256'] == OLD_ZIP_HASH
    assert backup_record['pal_disk_sha256'] == BACKUP
    old_archive_present = (ROOT / OLD_ZIP).is_file()
    if old_archive_present:
        assert sha(OLD_ZIP) == OLD_ZIP_HASH

    cpu = passed('Analysis/trainer-engine-cpu-proof.json')
    assert cpu['option_world_combinations'] == 896 and cpu['joystick_ghost_cases'] == 30
    for key in ('master_no_ignores_all_keys_and_skip', 'master_no_clears_all_startup_options',
                'foreground_X_Y_SP_C_D_I_V_preserved', 'scratch0250_preserved',
                'arrow_left_runs_original_fullword_goal', 'arrow_left_hold_debounced',
                'arrow_left_blocked_when_dying', 'patch_off_values_pristine_exact'):
        assert cpu[key], key
    assert cpu['hotkeys_press_hold_release_toggle_back'] == ['F1', 'F3', 'F5', 'F7', 'C=', 'S']
    flat = passed('Analysis/ntsc-v2-flat-check.json')
    assert len(flat['helper_cases']) == 4
    assert all(row['logical_ticks'] == 10 and row['physical_fields'] == 12 for row in flat['helper_cases'])
    assert {(row['pause'], row['music_muted']) for row in flat['helper_cases']} == {(0, False), (0, True), (1, False), (1, True)}
    for row in flat['helper_cases']:
        assert row['sfx_calls'] == 10 and row['music_calls'] == (0 if row['music_muted'] else 10)
    assert {(row['player'], row['tune']) for row in flat['retuned_original_players']} == {('main', i) for i in range(7)} | {('title', 0), ('story', 0)}
    assert all(row['calls'] == 600 for row in flat['retuned_original_players'])
    for name, expected in flat['helper_sha256'].items():
        assert sha('Build/Regional-NTSC/' + name + '.prg') == expected

    regional_results = {}
    for region, wanted in [('pal', PAL), ('ntsc', NTSC)]:
        build = 'Build/Regional-' + region.upper()
        manifest_path = build + '/manifest.json'
        manifest = read(manifest_path)
        assert manifest['disk_sha256'] == wanted and manifest['original_only']
        assert manifest['video_standard'] == region
        assert len(manifest['files']) == (19 if region == 'pal' else 21)
        assert len(manifest['runtime_patch_sites']) == 10
        assert manifest['frontend_option_bytes'] == 8 and not manifest['default_master_available']
        assert manifest['default_trainers'] == [False] * 6
        assert manifest['trainers_derived_from_original'] and not manifest['other_crack_code_or_patch_bytes_used']
        if region == 'ntsc':
            assert len(manifest['regional_support']['patches']) == 25
            assert manifest['regional_support']['owned_pause_mask'] == 128
        for path, expected in manifest['source_inputs'].items():
            assert sha(path) == expected, ('Build source changed', path)
        emitted = (ROOT / build / 'trainer-engine.prg').read_bytes()[2:]
        assert hashlib.sha256(emitted).hexdigest() == cpu['assembled_program_sha256']
        reports[manifest_path] = sha(manifest_path)
        audit = passed('Analysis/regional-' + region + '-disk-audit.json')
        assert audit['disk_sha256'] == wanted and audit['all_bitfire_files_byte_exact']
        assert audit['original_inputs_unchanged']
        assert audit['build_manifest_sha256'] == sha(manifest_path)

        for mode in ('no', 'yes'):
            game = native('regional-' + region + '-master-' + mode + '-01', wanted, region)
            assert game['trainer_questions']['master'] == mode.upper()
            assert game['trainer_questions']['expected_options'] == [0] * 7 + [mode == 'yes']
            assert len(game['trainer_questions']['input_events']) == (1 if mode == 'no' else 7)
            assert game['loading_music_calls'] > 0 and all(row['differences'] == 0 for row in game['checks'])

        front_path = 'Analysis/Native/regional-' + region + '-frontend-01/qualification.json'
        front = passed(front_path)
        assert front['frontend_sha256'] == sha(build + '/frontend.prg')
        assert front['video_configuration']['MachineVideoStandard'] == (1 if region == 'pal' else 2)
        assert front['video_configuration']['MachinePowerFrequency'] == (50 if region == 'pal' else 60)
        assert front['guide_word_count'] < 180 and len(front['checks']) == 4
        assert front['master_no']['expected_options'] == [0] * 8
        assert front['master_yes']['individual_answers'] == [True, False, True, False, True, False]
        assert len(front['master_yes']['prompt_screenshots']) == 7

        no = native('regional-' + region + '-master-no-hotkeys-01', wanted, region)
        assert all(no['master_no'].values()) and no['initial']['flags'] == [0] * 8
        yes = native('regional-' + region + '-master-yes-trainers-01', wanted, region)
        assert len(yes['hotkeys']) == 6 and all(row['on_off'] and row['held_debounced'] for row in yes['hotkeys'])
        assert {row['key'] for row in yes['hotkeys']} == {'F1', 'F3', 'F5', 'F7', 'COMMODORE', 'S'}
        assert yes['legacy_numeric_keys_ignored'] == ['1', '2']
        assert all(yes['shared_column_chord'][key] for key in ('exact_three_options', 'others_unchanged', 'held_debounced', 'toggled_back'))
        assert yes['effects_complete'] and len(yes['effects']) == 14
        assert yes['effects']['held_fire_1']['native_shots'] > yes['effects']['held_fire_0']['native_shots']
        assert yes['wrapped_gameplay']['flags'] == [1] * 6 + [0, 1]
        transitions(yes, trained=True)
        off = native('regional-' + region + '-master-no-transitions-01', wanted, region)
        assert off['frontend_options'] == [0] * 8
        transitions(off)

        cadence_name = 'regional-pal-cadence-sfx-04' if region == 'pal' else 'regional-ntsc-cadence-03'
        cadence = native(cadence_name, wanted, region)
        expected = 120 if region == 'pal' else 100
        assert cadence['fields'] == 120 and cadence['logical_increment_fields'] == expected
        assert cadence['logical_held_fields'] == 120 - expected
        assert cadence['counter_hits'] == dict(raster16ad=120, raster1a89=120, music5506=expected, sfx5104=expected)
        assert abs(cadence['mean_cpu_cycles_per_physical_field'] - (19656 if region == 'pal' else 17095)) <= 1
        if region == 'ntsc':
            assert all(row['hud_pause_operand'] == (row['pause_32'] & 1) for row in cadence['samples'])

        story = native('regional-' + region + '-story-restart-01', wanted, region)
        assert story['story_frames'] >= 120 and story['story_core_write_hits'] == 0
        assert not story['story_comparison']['differences'] and story['story_comparison']['bytes'] == 51200
        assert [row['lives_after'] for row in story['deaths']] == [2, 1, 0, 255]
        assert all(row['restart_registers']['SP'] == 0x20 for row in story['deaths'][:3])
        assert story['new_game_after_gameover']['lives'] == 3
        regional_results[region] = dict(disk_sha256=wanted, trainer_questions='master plus six separate YES/NO questions',
            master_no_blocks_all_seven_keys=True, all_six_effects_and_keys=True,
            all_seven_transitions_and_ending_wrap=True, story_death_gameover_restart=True,
            physical_fields=120, logical_updates=expected, mean_cycles_per_field=cadence['mean_cpu_cycles_per_physical_field'])

    muted_game = native('regional-ntsc-master-no-muted-01', NTSC, 'ntsc')
    assert muted_game['original_music_muted']
    muted_cadence = native('regional-ntsc-muted-cadence-01', NTSC, 'ntsc')
    assert muted_cadence['music_muted'] and muted_cadence['logical_increment_fields'] == 100
    assert muted_cadence['counter_hits'] == dict(raster16ad=120, raster1a89=120, music5506=0, sfx5104=100)
    muted_transitions = native('regional-ntsc-muted-transitions-01', NTSC, 'ntsc')
    transitions(muted_transitions, muted=True)
    pal_muted = native('regional-pal-muted-transitions-01', PAL, 'pal')
    transitions(pal_muted, muted=True)
    pause = native('regional-ntsc-stock-pause-02', NTSC, 'ntsc')
    assert pause['paused']['counters'] == dict(raster16ad=120, raster1a89=120, logic17e4=0, timer2835=0, music5506=100, sfx5104=100)
    assert pause['resumed']['counters'] == dict(raster16ad=120, raster1a89=120, logic17e4=100, timer2835=100, music5506=100, sfx5104=100)
    device = native('regional-ntsc-story-device11-01', NTSC, 'ntsc')
    assert device['device'] == device['returned_frontend_device_ba'] == 11
    assert len(device['passive_media']) == 3 and all(row['unchanged'] for row in device['passive_media'])

    visual = passed('Analysis/regional-visual-check.json')
    assert visual['pal_sha256'] == PAL and visual['ntsc_sha256'] == NTSC
    for path, expected in visual['screenshot_sha256'].items():
        assert sha(path) == expected, path
    for row in visual['regions'].values():
        assert sha(row['scanout_report']) == row['scanout_report_sha256']
        assert sha(row['snapshot']) == row['snapshot_sha256']
    for region, name, wanted in [('pal', 'regional-pal-scanout-02', PAL), ('ntsc', 'regional-ntsc-scanout-05', NTSC)]:
        scanout = native(name, wanted, region)
        assert len(scanout['fields']) == 6
        if region == 'ntsc':
            assert [row['entry']['opcode'] for row in scanout['fields']].count(0x24) == 1
        assert all(row['late']['d011'] & 0x10 for row in scanout['fields'])
        assert scanout['display_resources'] == dict(Speed=100, InitialWarpMode=0, VICIIVideoCache=0)

    rebuild = passed('Analysis/regional-reproducibility.json')
    assert rebuild['all_frozen_inputs_unchanged'] and len(rebuild['comparisons']) == 4
    assert rebuild['fresh_workspace_has_no_build_or_dist']
    assert not rebuild['copied_existing_build_objects'] and not rebuild['copied_dist_as_build_input']
    for row in rebuild['comparisons']:
        assert row['byte_identical'] and row['rebuilt_sha256'] == artifacts['Dist/' + row['file']]
    for row in rebuild['inputs']:
        assert sha(row['path']) == row['sha256'], ('Frozen input changed', row['path'])
        files.add(row['path'])
    files.update(rebuild['evidence_files'])

    # Retain the earlier original-source baseline proof and precise loader cases.
    baseline = read('Analysis/FINAL-QUALIFICATION.json')
    assert baseline['status'] == 'qualified_with_limits'
    assert baseline['original_only_game_inputs'] and baseline['original_inputs_unchanged']
    for path, expected in baseline['evidence_reports'].items():
        assert sha(path) == expected, ('Prior original/loader proof changed', path)
        reports[path] = expected
    directories.update(baseline['evidence_directories'])
    files.update(baseline['evidence_files'])
    reports['Analysis/FINAL-QUALIFICATION.json'] = sha('Analysis/FINAL-QUALIFICATION.json')
    assert 'Analysis/Native' not in directories
    original = read('Original/provenance.json')
    for row in original['files']:
        assert sha('Original/' + row['file']) == row['sha256']
    nib = read('research/nib-audit.json')
    assert nib['matching_checksum_valid_sectors'] == 668 and nib['source_nbz_and_g64_unchanged']
    assert not any(nib[key] for key in ('sector_differences', 'only_in_nib', 'only_in_g64'))
    reports['research/nib-audit.json'] = sha('research/nib-audit.json')
    for path in ['README.txt', 'Build.cmd', 'Docs/GAME-GUIDE.txt', 'tools/finalize_regional.py',
                 'tools/qualify_regional_rebuild.py', 'tools/ntsc_support_check.py',
                 'Analysis/trainer-engine-cpu-proof.py', 'Analysis/ntsc-sid-pitch.json']:
        reports[path] = sha(path)
    for path in (ROOT / 'tests').glob('*.py'):
        relative = path.relative_to(ROOT).as_posix()
        reports[relative] = sha(relative)

    result = dict(status='qualified_with_limits', completed_utc=datetime.now(timezone.utc).isoformat(),
        scope='Original-derived PAL and NTSC Bitfire/Dali editions; previous trained PAL preserved separately',
        artifact_sha256=artifacts, archived_backup_sha256={OLD_ZIP: OLD_ZIP_HASH},
        prior_source_archive_present_and_verified=old_archive_present,
        original_only_game_inputs=True, original_inputs_unchanged=True,
        trainers={'F1': 'infinite lives', 'F3': 'infinite time', 'F5': 'free shop purchases',
                  'F7': 'invulnerability', 'C=': 'longer shooting range', 'S': 'rapid/automatic fire'},
        menu='Master YES/NO, then six separate initial-state YES/NO questions when YES',
        individual_no='Initially off; its hotkey remains available if master availability is YES',
        master_no='Clears all options and starting world; disables all six hotkeys and left-arrow skip',
        level_skip='Dedicated C64 left-arrow, debounced original transition, only with master YES',
        game_guide_pages=3, regions=regional_results,
        current_active_drive_cases={'pal': [8], 'ntsc': [8, 11]},
        prior_pal_loader_active_drive_cases=[8, 9, 10, 11],
        confirmed_original_game_bugfixes=[],
        evidence_reports=reports, evidence_directories=sorted(directories), evidence_files=sorted(files),
        limits=[
            'VICE3.10 true1541 emulation; no physical-hardware, Ultimate-firmware, SD2IEC or1581 certification.',
            'Actual PAL50Hz and NTSC60Hz power/video settings checked. NTSC qualification covers65-cycle/263-line model, not old64-cycle NTSC.',
            'Synthetic original-code damage, purchase and progression fixtures and emulator keyboard-matrix fixtures are documented; not a manual full playthrough.',
            'NTSC game/music/SFX cadence is five-of-six fields (about49.85Hz), not exact PAL50.12Hz; some cosmetic animation remains at native NTSC rate.',
            'Nominal music-note pitch is corrected; exact SID modulation/timbre/filter/envelope and SFX tone-pitch equivalence are unverified.',
            'Independent original flux and complete physical/mastering protection preservation remain unverified; NBZ/NIB represent one unchanged capture.',
            'Runnable D64s use numeric Bitfire resources; separate17-file standard-DOS disk is a data archive.',
            'No substantiated Nostalgia/Remember original-game bugfix found; absence of notes does not prove a bug-free original.',
        ])
    (ROOT / 'Analysis/REGIONAL-QUALIFICATION.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: result[key] for key in ('status', 'artifact_sha256', 'current_active_drive_cases')}, indent=2))


if __name__ == '__main__':
    main()
