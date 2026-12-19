"""Native story-return and original death-stack regression.

Progression uses native keyboard-matrix and joystick input. Damage is a controlled original-code
fixture: execute original $42d5 LDA#1/STA$33, stop before its continuation,
restore the foreground CPU context, and let the real IRQ/death path run.
This does not claim a manual enemy-collision or complete game playthrough.
"""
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
from frontend_input import select_master_and_options, start_action
from regional import add_regional_arguments, video_cli, verify_video

ROOT = Path(__file__).resolve().parents[1]
VICE = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')


def read_labels(path):
    return {name: int(value, 16) for name, value in re.findall(
        r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)', path.read_text(), re.M | re.I)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--image', type=Path, default=ROOT / 'Dist/FlimbosQuest-Ultimate-PAL.d64')
    p.add_argument('--device', type=int, choices=(8, 9, 10, 11), default=8)
    p.add_argument('--exit-method', choices=('joy-down', 'run-stop'), default='joy-down')
    p.add_argument('--diagnostic-clear-story-banks', action='store_true',
                   help='Controlled diagnostic: change only two original story bank immediates in RAM after IOINIT')
    p.add_argument('--return-only', action='store_true')
    p.add_argument('--restart-after-gameover', action='store_true')
    p.add_argument('--passive-devices', type=int, nargs='*', choices=(8, 9, 10, 11), default=[])
    p.add_argument('--trainers', choices=('yes', 'no'), default='no')
    add_regional_arguments(p)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    media = args.out / 'working-copy.d64'
    shutil.copyfile(args.image, media)
    image_hash = hashlib.sha256(media.read_bytes()).hexdigest()
    frontend = read_labels(args.build_folder / 'frontend-labels.txt')
    bridge = read_labels(args.build_folder / 'story-exit-labels.txt')
    report = {'status': 'running', 'scope': __doc__, 'image_sha256': image_hash,
              'device': args.device, 'exit_method': args.exit_method, 'deaths': []}
    report['diagnostic_ram_changes'] = bool(args.diagnostic_clear_story_banks)
    report['return_only'] = args.return_only
    passive_devices = sorted(set(args.passive_devices))
    assert args.device not in passive_devices
    extra_cli = [
        '-drive8type', '0', '-drive' + str(args.device) + 'type', '1541',
        '-drive' + str(args.device) + 'truedrive', '+autostart-handle-tde',
        '-' + str(args.device), str(media.resolve())]
    passive_files = []
    for device in passive_devices:
        path = args.out / f'passive-{device}-data-archive.d64'
        shutil.copyfile(ROOT / 'Dist/FlimbosQuest-Extracted-Dali.d64', path)
        passive_files.append({'device': device, 'path': str(path.resolve()),
                              'before_sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
        extra_cli += ['-drive' + str(device) + 'type', '1541',
                      '-drive' + str(device) + 'truedrive', '-' + str(device), str(path.resolve())]
    report['passive_media'] = passive_files
    v = HiddenViceBinary(VICE, args.out / 'vice.log', machine=args.video, extra_cli=extra_cli + video_cli(args.video))

    def save():
        (args.out / 'qualification.json').write_text(json.dumps(report, indent=2) + '\n')

    def joy(bits):
        key = b'JoyPort2Device'
        v.request(0x52, bytes([1, len(key)]) + key + b'\4' + struct.pack('<I', 37))
        v.joystick(1, 255 ^ bits)

    def frontend_event(bits, target=None):
        joy(bits)
        v.resume_until(frontend['wait_release'], timeout=45)
        joy(0)
        v.resume_until(target or frontend['menu_wait'], timeout=90)

    def capture(tag):
        ram = v.memory(0, 65535)
        (args.out / (tag + '.bin')).write_bytes(ram)
        v.screenshot(args.out / (tag + '.png'))
        v.snapshot(args.out / (tag + '.vsf'))
        return ram

    def foreground():
        v.resume_until(0x15c4, timeout=60)
        return v.registers()

    def damage():
        before = foreground()
        assert before['SP'] == 0x20
        v.set_registers(PC=0x42d5)
        v.resume_until(0x42d9, timeout=15)
        v.set_registers(**{key: before[key] for key in ('PC', 'A', 'X', 'Y', 'SP', 'FL')})
        return before

    try:
        if v.__enter__():
            report['video_configuration'] = verify_video(v, args.video)
            for name, value in [('TrapDevice' + str(args.device), 0),
                                ('Drive' + str(args.device) + 'TrueEmulation', 1),
                                ('JoyPort2Device', 37), ('Speed', 0)] + [
                                    row for device in passive_devices for row in
                                    [('TrapDevice' + str(device), 0), ('Drive' + str(device) + 'TrueEmulation', 1)]]:
                key = name.encode()
                v.request(0x52, bytes([1, len(key)]) + key + b'\4' + struct.pack('<I', value))
            joy(0)
            v.resume_until(0xa474, timeout=90)
            command = f'LOAD"*",{args.device},1\rRUN\r'.encode('ascii')
            v.key_buffer(command)
            report['start_method'] = command.decode()
            report['initial_questions'] = select_master_and_options(v, args.out, args.build_folder,
                                               master=args.trainers == 'yes')
            expected_options = bytes(report['initial_questions']['expected_options'])
            assert v.memory(0x2003, 0x200a) == expected_options
            report['frontend_device_ba'] = v.memory(0xba, 0xba)[0]
            assert report['frontend_device_ba'] == args.device
            report['story_key'] = start_action(v, args.out, args.build_folder, 'story')
            v.resume_until(0x6000, timeout=90)
            assert v.registers()['SP'] == 0x20
            v.resume_until(0x1000, timeout=90)
            if args.diagnostic_clear_story_banks:
                for address, before, after in ((0x109f, 0x96, 2), (0x11b7, 0x97, 3)):
                    assert v.memory(address, address) == bytes([before])
                    v.write(address, bytes([after]))
            story = (args.build_folder / '12-0800-cfff.prg').read_bytes()
            story_origin = int.from_bytes(story[:2], 'little')
            expected_story = bytearray(story[2:])
            hook = 0x104e - story_origin
            assert expected_story[hook:hook + 3] == bytes.fromhex('ad7910')
            expected_story[hook:hook + 3] = bytes.fromhex('4c0002')
            for address, before, after in ((0x109f, 0x96, 2), (0x11b7, 0x97, 3)):
                assert expected_story[address - story_origin] == before
                expected_story[address - story_origin] = after
            actual_story = v.memory(story_origin, 0xcfff)
            differences = [i for i, (a, b) in enumerate(zip(actual_story, expected_story)) if a != b]
            report['story_comparison'] = {'bytes': len(expected_story), 'differences': differences[:20],
                                          'runtime_hook': '104e JMP0200; 109f/11b7 legal IEC bank values02/03'}
            assert not differences
            assert v.memory(0xba, 0xba) == bytes([args.device])
            report['story_device_ba'] = args.device
            core = v.memory(0x0403, 0x0601)
            stub = v.memory(0x0200, bridge['story_exit_end'] - 1)
            v.resume_until(bridge['story_poll'], timeout=45)
            watch = v.checkpoint(0x0403, 0x0601, stop=False, operation=2)
            irq = v.checkpoint(0x107e, stop=False)
            deadline = time.monotonic() + 90
            while True:
                v.request(0xaa)
                time.sleep(.05)
                v.registers()
                hits = v.checkpoint_info(irq)['hits']
                if hits >= 120:
                    break
                assert time.monotonic() < deadline, 'Story IRQ progress timed out'
            report['story_frames'] = hits
            v.delete_checkpoint(irq)
            assert v.memory(0x0403, 0x0601) == core
            assert v.memory(0x0200, bridge['story_exit_end'] - 1) == stub
            report['story_core_write_hits'] = v.checkpoint_info(watch)['hits']
            assert report['story_core_write_hits'] == 0
            v.delete_checkpoint(watch)
            capture('story-running')
            if args.exit_method == 'joy-down':
                joy(2)
            else:
                report['story_exit_key'] = set_keys(v, args.out, 'story-RUNSTOP', ['RUN_STOP'])
            v.resume_until(bridge['story_leave'], timeout=45)
            if args.exit_method == 'joy-down':
                joy(0)
            else:
                report['story_exit_key_release'] = set_keys(v, args.out, 'story-RUNSTOP-release')
            report['return_questions'] = select_master_and_options(v, args.out, args.build_folder,
                                              master=args.trainers == 'yes')
            assert v.memory(0x2003, 0x200a) == expected_options
            report['returned_frontend_device_ba'] = v.memory(0xba, 0xba)[0]
            assert report['returned_frontend_device_ba'] == args.device
            capture('returned-frontend')
            report['story_return'] = 'pass: native input restores adapter and reloads frontend'
            print('Story return passed; frames', report['story_frames'], flush=True)
            save()
            if args.return_only:
                report['status'] = 'diagnostic-pass' if args.diagnostic_clear_story_banks else 'pass'
                return

            report['game_key'] = start_action(v, args.out, args.build_folder, 'game')
            v.resume_until(0x6000, timeout=90)
            assert v.registers()['SP'] == 0x20
            v.resume_until(0xac00, timeout=90)
            music = v.checkpoint(0xb000, stop=False)
            v.resume_until(0xacef, timeout=90)
            report['loading_music_calls'] = v.checkpoint_info(music)['hits']
            v.delete_checkpoint(music)
            assert report['loading_music_calls'] > 0
            joy(16)
            v.resume_until(0x7900, timeout=45)
            joy(0)
            v.resume_until(0x7b2d, timeout=60)
            v.resume_until(0x818f, timeout=30)
            v.resume_until(0x8192, timeout=30)
            joy(16)
            v.resume_until(0x16ad, timeout=45)
            joy(0)
            foreground()
            capture('gameplay-after-story')
            assert v.memory(0x02af, 0x02af) == b'\3'

            for index in range(4):
                damage_context = damage()
                v.resume_until(0x15d5, timeout=60)
                before = v.memory(0x02af, 0x02af)[0]
                row = {'index': index, 'lives_before': before,
                       'damage_context_sp': damage_context['SP'], 'decrement_registers': v.registers()}
                report['deaths'].append(row)
                save()
                if before:
                    v.resume_until(0x15ff, timeout=45)
                    row['return_pointer_before'] = list(v.memory(0x011f, 0x0120))
                    row['return_stack_sp'] = v.registers()['SP']
                    v.resume_until(0x160f, timeout=45)
                    row['return_target'] = int.from_bytes(v.memory(0x011f, 0x0120), 'little')
                    foreground()
                    row['restart_registers'] = v.registers()
                    assert row['restart_registers']['SP'] == 0x20
                    assert v.memory(0x31, 0x31) == b'\0'
                    row['lives_after'] = v.memory(0x02af, 0x02af)[0]
                    assert row['lives_after'] == before - 1
                    foreground()
                else:
                    v.resume_until(0x7903, timeout=90)
                    row['gameover_restart_registers'] = v.registers()
                    row['lives_after'] = v.memory(0x02af, 0x02af)[0]
                    assert row['lives_after'] == 255
                print('Death', index, 'lives', before, '->', row['lives_after'], flush=True)
                save()
            if args.restart_after_gameover:
                v.resume_until(0x818f, timeout=60)
                v.resume_until(0x8192, timeout=45)
                joy(16)
                v.resume_until(0x793d, timeout=60)
                joy(0)
                v.resume_until(0x7b2d, timeout=60)
                v.resume_until(0x818f, timeout=45)
                v.resume_until(0x8192, timeout=45)
                joy(16)
                v.resume_until(0x16ad, timeout=45)
                joy(0)
                foreground()
                assert v.memory(0x02af, 0x02af) == b'\3'
                assert v.registers()['SP'] == 0x20
                report['new_game_after_gameover'] = {'status': 'pass', 'lives': 3,
                                                       'registers': v.registers()}
                capture('new-game-after-gameover')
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
        report['media_unchanged'] = hashlib.sha256(media.read_bytes()).hexdigest() == image_hash
        for row in passive_files:
            row['after_sha256'] = hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()
            row['unchanged'] = row['before_sha256'] == row['after_sha256']
        assert report['media_unchanged'] and all(row['unchanged'] for row in passive_files)
        save()
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
