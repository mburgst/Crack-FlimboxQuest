"""Cold native successor boot, frontend input, original loads and IRQ checks."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import shutil
import struct
import time
from hidden_vice import HiddenViceBinary
from keyboard_snapshot import set_keys
from frontend_input import select_master_and_options, start_action, frontend_labels
from regional import add_regional_arguments, video_cli, verify_video
from drive_probe_fixture import ignore_krill_probe

ROOT = Path(__file__).resolve().parents[1]
VICE = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--folder', type=Path, required=True)
    p.add_argument('--image', type=Path, default=ROOT / 'Dist/FlimbosQuest-Ultimate-PAL.d64')
    p.add_argument('--start-world', type=int, choices=range(1, 8), default=1)
    p.add_argument('--trainers', choices=('yes', 'no'), default='no')
    p.add_argument('--options', default='000000', help='Six independent startup answers, in menu order')
    p.add_argument('--mute-music', action='store_true', help='Use the original attract-screen F1 music toggle')
    p.add_argument('--fallback', action='store_true', help='Select shipped hold-Space fallback, using VICE virtual-device traps')
    p.add_argument('--auto-fallback', action='store_true', help='No SPACE; device fixture ignores only execution probe, with full IEC drive emulation throughout')
    p.add_argument('--fallback-true-drive', action='store_true', help='Use real serial KERNAL I/O with a fully emulated drive')
    p.add_argument('--drive-type', type=int, choices=(1541, 1571, 1581), default=1541)
    p.add_argument('--device', type=int, choices=range(8, 12), default=8)
    p.add_argument('--other-drive', action='append', default=[], help='Additional emulated device:type, for example 9:1581')
    p.add_argument('--joystick-frontend', action='store_true', help='Master-NO joystick route without restoring multi-drive snapshots')
    add_regional_arguments(p)
    args = p.parse_args()
    force_fallback = args.fallback
    assert not (force_fallback and args.auto_fallback)
    assert not (args.auto_fallback and args.fallback_true_drive)
    args.fallback = force_fallback or args.auto_fallback
    args.folder.mkdir(parents=True, exist_ok=False)
    media = (args.folder / ('working-copy' + args.image.suffix)).resolve()
    shutil.copyfile(args.image, media)
    report = dict(status='running', disk_sha256=hashlib.sha256(media.read_bytes()).hexdigest(),
                  checks=[], input_fixture='Native KEYBOARD snapshot matrix; no C64 RAM input edits')
    args.build_folder = args.build_folder.resolve()
    assert len(args.options) == 6 and set(args.options) <= {'0', '1'}
    manifest = json.loads((args.build_folder / 'manifest.json').read_text())
    krill = str(manifest.get('loader', '')).startswith('Krill')
    assert not args.fallback or krill
    symbols = manifest['trainer_symbols']
    extra = ['-drive%dtype' % args.device, str(args.drive_type), '-drive%dtruedrive' % args.device,
             '+autostart-handle-tde', '-%d' % args.device, str(media)] + video_cli(args.video)
    report['drive_configuration'] = dict(device=args.device, type=args.drive_type, other_drives=args.other_drive)
    for other in args.other_drive:
        device, drive_type = map(int, other.split(':'))
        assert 8 <= device <= 11 and device != args.device and drive_type in (1541, 1571, 1581)
        extra += ['-drive%dtype' % device, str(drive_type), '-drive%dtruedrive' % device]
    v = HiddenViceBinary(VICE, args.folder / 'vice.log', machine=args.video, extra_cli=extra)
    if args.fallback:
        native_resume = v.resume_until
        def fallback_resume(address, timeout=30):
            return native_resume(address, timeout=timeout * 2)
        v.resume_until = fallback_resume

    def save():
        (args.folder / 'qualification.json').write_text(json.dumps(report, indent=2) + '\n')

    def capture(tag):
        ram = v.memory(0, 65535)
        (args.folder / (tag + '.bin')).write_bytes(ram)
        v.screenshot(args.folder / (tag + '.png'))
        v.snapshot(args.folder / (tag + '.vsf'))
        return ram

    def compare(tag, address, expected):
        actual = v.memory(address, address + len(expected) - 1)
        changes = [i for i, (a, b) in enumerate(zip(expected, actual)) if a != b]
        report['checks'].append(dict(tag=tag, address=hex(address), bytes=len(expected),
                                     differences=len(changes), first=changes[:12]))
        save()
        assert not changes, (tag, changes[:12])

    def joy(bits):
        key = b'JoyPort2Device'
        v.request(0x52, bytes([1, len(key)]) + key + b'\4' + struct.pack('<I', 37))
        v.joystick(1, 255 ^ bits)

    def frontend_joy(bits, target):
        joy(bits)
        v.resume_until(frontend_labels(args.build_folder)['wait_release'], timeout=30)
        joy(0)
        v.resume_until(frontend_labels(args.build_folder)[target], timeout=30)

    try:
        v.__enter__()
        report['video_configuration'] = verify_video(v, args.video)
        virtual = force_fallback and not args.fallback_true_drive
        for name, value in [('TrapDevice%d' % args.device, int(virtual)), ('Drive%dTrueEmulation' % args.device, int(not virtual)),
                            ('JoyPort2Device', 37), ('AutostartHandleTrueDriveEmulation', 0), ('Speed', 0)]:
            key = name.encode()
            v.request(0x52, bytes([1, len(key)]) + key + b'\4' + struct.pack('<I', value))
        joy(0)
        if args.device == 8:
            v.autostart(media)
        else:
            v.resume_until(0xa474, timeout=60)
            v.key_buffer(('LOAD"*",%d,1\rRUN\r' % args.device).encode('ascii'))
        if force_fallback or args.auto_fallback:
            boot_labels = {k: int(vv, 16) for k, vv in re.findall(r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)',
                           (args.build_folder / 'boot-labels.txt').read_text(), re.M | re.I)}
            v.resume_until(boot_labels['select_io'], timeout=60)
            key=b'JoyPort2Device'
            v.request(0x52, bytes([1, len(key)]) + key + b'\4' + struct.pack('<I', 0))
            report['fallback_selection'] = 'automatic installer detection; no SPACE' if args.auto_fallback else 'forced with SPACE'
            if force_fallback:
                report['fallback_space_press'] = set_keys(v, args.folder, 'boot-space', ['SPACE'])
            else:
                report['boot_keyboard_matrix'] = list(v.memory(0xdc00, 0xdc03, bank='io'))
                installer = v.checkpoint(0x1000, stop=False)
                report['device_execution_fixture'] = ignore_krill_probe(v, args.device)
            v.resume_until(boot_labels['installed'], timeout=60)
            report['fallback_boot_registers'] = v.registers()
            report['fallback_boot_cia2_ddra'] = v.memory(0xdd02, 0xdd02, bank='io')[0]
            assert report['fallback_boot_cia2_ddra'] == 0x3f
            if args.auto_fallback:
                report['installer_entry_hits'] = v.checkpoint_info(installer)['hits']
                v.delete_checkpoint(installer)
                assert report['installer_entry_hits'] == 1
                assert report['fallback_boot_registers']['A'] in (0xfb, 0xfc)
                assert report['fallback_boot_registers']['FL'] & 1 == 0
                (args.folder / 'automatic-installed.bin').write_bytes(v.memory(0, 65535))
                report['automatic_installed_cia2'] = list(v.memory(0xdd00, 0xdd03, bank='io'))
                v.snapshot(args.folder / 'automatic-installed.vsf')
                report['physical_sd2iec_verified'] = False
            save()
            if force_fallback:
                report['fallback_space_release'] = set_keys(v, args.folder, 'boot-space-release')
            save()
        world = args.start_world - 1
        if args.joystick_frontend:
            assert args.trainers=='no' and args.options=='000000' and world==0 and not args.fallback
            v.resume_until(frontend_labels(args.build_folder)['wizard_master_wait'],timeout=90)
            frontend_joy(16,'menu_wait')
            chosen=dict(master='NO',individual_answers=[False]*6,start_world=0,expected_options=[0]*8,
                        only_emulator_input_changed=True,input='Joystick FIRE confirms default NO')
            report['input_fixture']='Native joystick CIA reads; no snapshot restore or game RAM edits'
        else:
            if args.auto_fallback:
                early_labels = {k: int(vv, 16) for k, vv in re.findall(r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)',
                                (args.build_folder / 'early-labels.txt').read_text(), re.M | re.I)}
                reached = v.resume_until_any([frontend_labels(args.build_folder)['wizard_master_wait'], early_labels['io_error']], timeout=90)
                assert reached != early_labels['io_error'], ('Automatic fallback first file failed', v.registers())
            chosen = select_master_and_options(v, args.folder, args.build_folder,
                        master=args.trainers == 'yes', flags=[c == '1' for c in args.options], start_world=world,
                        at_prompt=args.auto_fallback)
        report['trainer_questions'] = chosen
        if krill:
            boot_labels = {k: int(vv, 16) for k, vv in re.findall(r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)',
                           (args.build_folder / 'boot-labels.txt').read_text(), re.M | re.I)}
            report['krill_install_status'] = v.memory(boot_labels['install_status'], boot_labels['install_status'])[0]
            report['krill_install_drive_type'] = v.memory(boot_labels['install_drive_type'], boot_labels['install_drive_type'])[0]
            report['krill_installed_device'] = v.memory(0xba,0xba)[0]
            assert report['krill_installed_device']==args.device
            report['kernal_fallback'] = args.fallback
            assert report['krill_install_status'] in ([0xfb, 0xfc] if args.fallback else [0])
        expected_options = bytes(chosen['expected_options'])
        compare('selected menu options', 0x2003, expected_options)
        report['start_world'] = args.start_world
        capture('trainer-menu')
        if args.joystick_frontend:
            for _ in range(3):frontend_joy(1,'menu_wait')
            assert v.memory(frontend_labels(args.build_folder)['selected_option'],frontend_labels(args.build_folder)['selected_option'])[0]==8
            joy(16);v.resume_until(frontend_labels(args.build_folder)['wait_release'],timeout=30);joy(0)
            report['start_key']=dict(action='game',input='Three UP presses to GAME, then joystick FIRE')
        else:
            report['start_key'] = start_action(v, args.folder, args.build_folder, 'game')
        v.resume_until(0x6000, timeout=60)
        compare('staged options', 0x06f0, expected_options)
        assert v.registers()['SP'] == 0x20
        v.resume_until(0xac00, timeout=60)
        for path in sorted(args.build_folder.glob('10-*.prg')):
            data = path.read_bytes()
            compare(path.stem, int.from_bytes(data[:2], 'little'), data[2:])
        capture('picture-loaded')
        music = v.checkpoint(0xb000, stop=False)
        v.resume_until(0xacef, timeout=90)
        data = (args.build_folder / '13-0803-9a7f.prg').read_bytes()
        origin = int.from_bytes(data[:2], 'little')
        expected = bytearray(data[2:])
        if krill:
            low = (args.build_folder / 'trainer-low.prg').read_bytes()
            low_start = int.from_bytes(low[:2], 'little') - origin
            if low_start >= 0:
                expected[low_start:low_start + len(low) - 2] = low[2:]
            options_start = symbols['trainer_options_runtime'] - origin
            if options_start >= 0:
                expected[options_start:options_start + 8] = expected_options
            driver = (args.build_folder / ('fallback-driver.prg' if args.fallback else 'native-driver.prg')).read_bytes()
            driver_start = int.from_bytes(driver[:2], 'little') - origin
            expected[driver_start:driver_start + len(driver) - 2] = driver[2:]
            if args.fallback:
                expected[0x777f - origin] = args.device
                for address in (0x16c6,0x1a9c,0x1db3,0x7df3,0x7f0b):
                    expected[address-origin]=0xfc
        else:
            for src, dst in re.findall(r'lda \$([0-9a-f]+)\s+sta \$([0-9a-f]+)',
                                      (ROOT / 'Source/bitfire-state-copy.asm').read_text(), re.I):
                expected[int(dst, 16) - origin] = v.memory(int(src, 16), int(src, 16))[0]
        # Initialization leaves the self-modifying trainer store on site0.
        store = symbols['trainer_patch_store']
        expected[store + 1 - origin:store + 3 - origin] = bytes.fromhex('d515')
        expected[0x7984 - origin] = world
        expected[0x7982 - origin] = 0 if world else 0x16
        for site in manifest['runtime_patch_sites']:
            address = int(site['address'], 16)
            expected[address - origin] = site['on'] if expected_options[site['option']] else site['off']
        compare('main and installed runtime state', origin, expected)
        if krill:
            expected_low = bytearray(low[2:])
            expected_low[symbols['trainer_options_runtime'] - 0x01c0:symbols['trainer_options_runtime'] - 0x01c0 + 8] = expected_options
            compare('installed low trainer', 0x01c0, expected_low)
        compare('installed options', symbols['trainer_options_runtime'], expected_options)
        report['loading_music_calls'] = v.checkpoint_info(music)['hits']
        v.delete_checkpoint(music)
        assert report['loading_music_calls'] > 0
        capture('main-loaded')
        joy(16)
        v.resume_until(0x7900, timeout=30)
        joy(0)
        v.resume_until(0x7660, timeout=60)
        report['first_level_entry'] = v.registers()
        assert report['first_level_entry']['X'] == world
        v.resume_until(0x7638, timeout=60)
        if krill:
            compare('low trainer retained through loading', 0x01c0, expected_low)
        data = (args.build_folder / ('%02x-7a80-c7ff.prg' % world)).read_bytes()
        compare('first level exact', int.from_bytes(data[:2], 'little'), data[2:])
        v.resume_until(0x7b2d, timeout=45)
        if args.mute_music:
            key = b'JoyPort2Device'
            v.request(0x52, bytes([1, len(key)]) + key + b'\4' + struct.pack('<I', 0))
            report['original_music_toggle_press'] = set_keys(v, args.folder, 'attract-music-F1', ['F1'])
            v.resume_until(0x7b1b, timeout=30)
            assert v.memory(0x6b, 0x6b)[0] & 0x80
            report['original_music_toggle_release'] = set_keys(v, args.folder, 'attract-music-release')
            report['original_music_muted'] = True
        joy(0)
        v.resume_until(0x818f, timeout=20)
        v.resume_until(0x8192, timeout=20)
        joy(16)
        v.resume_until(0x16ad, timeout=45)
        joy(0)
        v.resume_until(0x15c4, timeout=30)
        for i in range(3):
            v.request(0xaa)
            time.sleep(.3)
            report.setdefault('gameplay_registers', []).append(v.registers())
            capture('gameplay-' + str(i))
        report['cia1_ddr'] = list(v.memory(0xdc02, 0xdc03, bank='io'))
        assert report['cia1_ddr'] == [255, 0]
        report['current_world'] = v.memory(0x998c, 0x998c)[0]
        report['next_resource'] = v.memory(0x02a7, 0x02a7)[0]
        assert report['current_world'] == world and report['next_resource'] == world + 1
        report['status'] = 'pass'
    except BaseException as error:
        report['status'] = 'fail'
        report['error'] = repr(error)
        try:
            report['failure_registers'] = v.registers()
            capture('failure')
        except BaseException as extra:
            report['capture_error'] = repr(extra)
        raise
    finally:
        report['closure'] = v.close()
        save()
    print(json.dumps({k: report[k] for k in ('status', 'disk_sha256', 'loading_music_calls')}, indent=2))


if __name__ == '__main__':
    main()
