"""Freeze automatic-selection evidence for the unchanged Krill tester disks."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    qualification = json.loads((ROOT / 'Analysis/KRILL-QUALIFICATION.json').read_text())
    rows = []
    for region in ('pal', 'ntsc'):
        path = ROOT / ('Analysis/Native/krill-auto-fallback-' + region + '-probe-02/qualification.json')
        raw, q = path.read_bytes(), json.loads(path.read_text())
        disk = 'Dist/FlimbosQuest-Ultimate-Krill-' + region.upper() + '.d64'
        expected = qualification['artifact_sha256'][disk]
        assert q['status'] == 'pass' and q['closure']['process_closed']
        assert q['disk_sha256'] == expected == sha((ROOT / disk).read_bytes())
        assert q['installer_entry_hits'] == 1 and 'fallback_space_press' not in q
        assert q['boot_keyboard_matrix'][1] & 16
        assert q['fallback_boot_registers']['A'] == 0xfb
        assert not q['fallback_boot_registers']['FL'] & 1
        assert q['fallback_boot_cia2_ddra'] == 0x3f
        assert q['krill_install_status'] == 0xfb and q['krill_installed_device'] == 8
        assert q['kernal_fallback'] and q['loading_music_calls'] > 0
        assert all(c['differences'] == 0 for c in q['checks'])
        assert q['device_execution_fixture']['c64_registers_and_ram_unchanged_by_fixture']
        assert q['device_execution_fixture']['response'].startswith('Restore drive $0300')
        manifest = json.loads((ROOT / ('Build/Krill-' + region.upper() + '/manifest.json')).read_text())
        for relative, expected_source in manifest['source_inputs'].items():
            assert sha((ROOT / relative).read_bytes()) == expected_source
        rows.append(dict(video=region, disk=disk, sha256=expected,
                         report=path.relative_to(ROOT).as_posix(), report_sha256=sha(raw),
                         automatic_status='DEVICE_INCOMPATIBLE ($fb), carry clear',
                         space_held=False, installer_executed=True, kernal_driver_installed=True,
                         first_level_and_original_resources_byte_exact=True,
                         loading_music_calls=q['loading_music_calls']))
    archive = ROOT / 'Dist/FlimbosQuest-Tester-Krill-PAL-NTSC-2026-10-28.zip'
    assert sha(archive.read_bytes()) == '8fe9ae510581fe33b00450eb60974e198d961caba5e470a846430e2c67ae9fab'
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for row in rows:
            name = next(n for n in z.namelist() if n.endswith('/' + Path(row['disk']).name))
            assert sha(z.read(name)) == row['sha256']
    inputs = ['Source/krill-boot.asm', 'Source/krill-early.asm', 'Source/krillconfig-stream.inc',
              'Build/KrillPrimary/install-c64.prg', 'Build/KrillPrimary/loader-c64.prg',
              'tests/qualify_ultimate_game.py', 'tests/drive_probe_fixture.py']
    result = dict(status='pass', date='2026-10-29',
                  scope='Automatic incompatible-device selection in unchanged PAL/NTSC release bytes; emulated device-response fixture, not physical SD2IEC certification.',
                  tests=rows, tested_artifacts_unchanged=True, tester_zip_unchanged=True,
                  tester_zip_sha256=sha(archive.read_bytes()),
                  inputs_sha256={p: sha((ROOT / p).read_bytes()) for p in inputs},
                  implementation='Installer probes execution via drive $0300; unchanged response returns $fb. The boot stores this in fallback_mode and the game installs the KERNAL driver.',
                  fixture='Full serial 1541 emulation throughout. Restore only drive RAM $0300 before probe RTS, modelling ignored M-E. No C64 code, RAM, registers or PC changed by this response fixture; SPACE never held.',
                  limits=['No physical SD2IEC or its exact firmware was tested.',
                          'Firmware implementing native Krill may select the native fast path instead.',
                          'Virtual-drive and mid-session transport-switch diagnostic failures are retained separately; neither is a physical SD2IEC result.'],
                  primary_references=['tools/vendor/krill-r194/source/loader/src/install.s:286-293,573-621,1304-1331',
                                      'tools/vendor/krill-r194/source/loader/include/loader.inc:15-17',
                                      'https://github.com/rkrajnc/sd2iec/blob/master/src/doscmd.c',
                                      'https://github.com/thierer/sd2iec/blob/069555f1c5644baeff56cbcc6c85dd0255c3567d/doc/krills-loader.txt'],
                  completed_utc=datetime.now(timezone.utc).isoformat())
    (ROOT / 'Analysis/krill-automatic-fallback-verification.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(status='pass', tests=rows, tester_zip_unchanged=True), indent=2))


if __name__ == '__main__':
    main()
