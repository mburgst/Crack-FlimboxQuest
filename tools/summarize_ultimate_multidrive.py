"""Bind the trained successor's completed cold-start drive cases to its disk hash."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
CASES = [
    (8, [9], 'ultimate-compat-active8-passive9-01'),
    (9, [8], 'ultimate-compat-active9-passive8-01'),
    (10, [8, 9, 11], 'ultimate-compat-active10-passive8-9-11-01'),
    (11, [8, 9, 10], 'ultimate-story-return-death-11-runstop-01'),
]


def main():
    disk = ROOT / 'Dist/FlimbosQuest-Ultimate-Bitfire-Dali.d64'
    digest = hashlib.sha256(disk.read_bytes()).hexdigest()
    summary = {'status': 'pass', 'disk_sha256': digest,
               'scope': 'PAL VICE3.10 true1541 cold BASIC load, native keyboard frontend/story input, '
                        'at least120 story raster IRQs, legal IEC bank writes, quick exit and frontend reload; '
                        'device11 additionally covers game entry, deaths, game over and new game',
               'all_cases_bound_to_current_disk': True, 'all_cases_pass': True, 'cases': []}
    for active, passive, name in CASES:
        path = ROOT / 'Analysis/Native' / name / 'qualification.json'
        r = json.loads(path.read_text())
        assert r['status'] == 'pass' and r['image_sha256'] == digest
        assert r['device'] == active
        assert r['frontend_device_ba'] == r['story_device_ba'] == r['returned_frontend_device_ba'] == active
        assert sorted(row['device'] for row in r['passive_media']) == passive
        assert all(row['unchanged'] for row in r['passive_media'])
        assert r['media_unchanged']
        assert r['story_comparison']['bytes'] == 51200 and not r['story_comparison']['differences']
        assert r['story_frames'] >= 120 and r['story_core_write_hits'] == 0
        assert r['story_key']['only_keyboard_module_changed'] and r['story_key_release']['only_keyboard_module_changed']
        assert not r['diagnostic_ram_changes']
        assert r['closure']['process_closed'] and r['closure']['quit_acknowledged'] and not r['closure']['kill_used']
        if active == 11:
            assert r['new_game_after_gameover']['status'] == 'pass'
            assert [row['lives_after'] for row in r['deaths']] == [2, 1, 0, 255]
        summary['cases'].append({'report': path.relative_to(ROOT).as_posix(),
                                 'report_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                                 'active_device': active, 'passive_devices': passive,
                                 'image_sha256': r['image_sha256'], 'story_frames': r['story_frames'],
                                 'story_bytes_exact': 51200, 'story_core_write_hits': 0,
                                 'all_media_unchanged': True, 'closed_gracefully': True,
                                 'exit_method': r['exit_method'], 'status': 'pass'})
    assert hashlib.sha256(disk.read_bytes()).hexdigest() == digest
    (ROOT / 'Analysis/Native/ultimate-compat-summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
