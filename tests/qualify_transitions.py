"""Qualify original level-transition code using synthetic progression calls.

Starting from real native gameplay, call the original shop full-word action and
goal-success routine, restore the interrupted foreground CPU context, then let
the original IRQ/mainline transition run. No RAM goal flags or loader code are
patched by this test. This is not a manually played completion.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path
import shutil
import socket
import struct
import time
from hidden_vice import HiddenViceBinary
from keyboard_snapshot import set_keys
from regional import add_regional_arguments, video_cli, verify_video
from frontend_input import select_master_and_options, start_action, mute_attract_music

ROOT = Path(__file__).resolve().parents[1]
VICE = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')


class BufferedVice(HiddenViceBinary):
    """Retain partial binary frames if an asynchronous wait times out."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.receive_buffer = bytearray()
        self.timeout_scale = 1

    def resume_until_any(self, addresses, timeout=30):
        return super().resume_until_any(addresses, timeout=timeout * self.timeout_scale)

    def receive(self, deadline):
        while True:
            if len(self.receive_buffer) >= 12:
                header = self.receive_buffer[:12]
                if header[:2] != b'\x02\x02':
                    raise RuntimeError('Invalid buffered binary-monitor header ' + header.hex())
                length = struct.unpack_from('<I', header, 2)[0]
                if len(self.receive_buffer) >= 12 + length:
                    body = bytes(self.receive_buffer[12:12 + length])
                    del self.receive_buffer[:12 + length]
                    return header[6], header[7], struct.unpack_from('<I', header, 8)[0], body
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError('VICE buffered response timeout')
            self.sock.settimeout(remaining)
            try:
                chunk = self.sock.recv(65536)
            except socket.timeout as error:
                raise TimeoutError('VICE buffered response timeout') from error
            if not chunk:
                raise RuntimeError('VICE binary-monitor connection closed')
            self.receive_buffer.extend(chunk)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot', type=Path, default=ROOT / 'Analysis' / 'Native' /
                        'regional-pal-master-no-01' / 'gameplay-2.vsf')
    parser.add_argument('--out', type=Path, default=ROOT / 'Analysis' / 'Native' /
                        'bitfire-transitions-01')
    parser.add_argument('--fresh', action='store_true', help='Cold-boot the disk instead of restoring a drive snapshot')
    parser.add_argument('--frontend', action='store_true', help='Use the trainer frontend; required for a fresh Ultimate boot')
    parser.add_argument('--all-trainers', action='store_true', help='Enable all six frontend options through joystick input')
    parser.add_argument('--trainers-available', choices=('yes', 'no'), default='no',
                        help='Master trainer availability; --all-trainers implies yes')
    parser.add_argument('--music-muted', action='store_true',
                        help='Use original attract-screen F1 before starting play')
    parser.add_argument('--image', type=Path, default=ROOT / 'Dist' / 'FlimbosQuest-Ultimate-PAL.d64')
    parser.add_argument('--stable-frames', type=int, default=120,
                        help='Advance this many gameplay raster-IRQ entries before each gameplay capture')
    parser.add_argument('--timeout-scale', type=float, default=1,
                        help='Multiply native execution checkpoint timeouts for slower original loaders')
    add_regional_arguments(parser)
    args = parser.parse_args()
    args.build_folder = args.build_folder.resolve()
    args.out.mkdir(parents=True, exist_ok=False)
    snapshot = args.snapshot.resolve()
    report = dict(scope=__doc__, snapshot=None if args.fresh else str(snapshot),
                  snapshot_sha256=None if args.fresh else hashlib.sha256(snapshot.read_bytes()).hexdigest(),
                  status='running', transitions=[], fixture_calls=[], video=args.video,
                  build_folder=str(args.build_folder), music_muted=args.music_muted)
    extra = ['-drive8type', '1541', '-drive8truedrive', '+autostart-handle-tde'] + video_cli(args.video)
    if args.fresh:
        media = (args.out / ('working-copy' + args.image.suffix)).resolve()
        shutil.copyfile(args.image, media)
        extra += ['-8', str(media)]
        report['fresh_boot'] = dict(source=str(args.image.resolve()),
                                    sha256=hashlib.sha256(media.read_bytes()).hexdigest())
        report['snapshot'] = None
        report['snapshot_sha256'] = None
    vice = BufferedVice(VICE, args.out / 'vice.log', machine=args.video, extra_cli=extra)
    vice.timeout_scale = args.timeout_scale
    report['stable_frames'] = args.stable_frames
    report['timeout_scale'] = args.timeout_scale

    def save():
        (args.out / 'qualification.json').write_text(json.dumps(report, indent=2) + '\n')

    def capture(tag):
        registers = vice.registers()
        ram = vice.memory(0, 65535)
        (args.out / (tag + '.bin')).write_bytes(ram)
        vice.snapshot(args.out / (tag + '.vsf'))
        vice.screenshot(args.out / (tag + '.png'))
        return dict(registers=registers, ram_sha256=hashlib.sha256(ram).hexdigest(),
                    current_level=ram[0x998c], next_resource=ram[0x02a7])

    def fixture_call(entry):
        before = vice.registers()
        if before['FL'] & 4:
            raise AssertionError('Progression fixture must start with IRQ enabled')
        vice.call(entry, timeout=15)
        after = vice.registers()
        if after['SP'] != before['SP']:
            raise AssertionError('Original fixture routine unbalanced the stack')
        vice.set_registers(**{key: before[key] for key in ('PC', 'A', 'X', 'Y', 'SP', 'FL')})
        report['fixture_calls'].append(dict(entry=hex(entry), before=before,
                                             after=after, foreground_context_restored=True))
        save()

    def stable_gameplay():
        # $16ad is the original gameplay raster-chain entry once per PAL field.
        # Count emulated game IRQ entries, independent of host speed/warp.
        for _ in range(args.stable_frames):
            vice.resume_until(0x16ad, timeout=10)
        vice.resume_until(0x15c4, timeout=20)

    def loaded_resource(case, expected_id, irq_enabled=True):
        entry = vice.registers()
        case['load_entry'] = entry
        if entry['X'] != expected_id:
            raise AssertionError('Expected resource %02x, got %02x' % (expected_id, entry['X']))
        case['expected_irq_enabled'] = irq_enabled
        if bool(entry['FL'] & 4) == irq_enabled:
            raise AssertionError('Load entry IRQ state differs from the original phase contract')
        irq_before = vice.checkpoint_info(irq_counter)['hits']
        music_before = vice.checkpoint_info(music_counter)['hits']
        vice.resume_until(0x7638, timeout=45)
        case['load_return'] = vice.registers()
        case['transition_irq_calls_during_load'] = vice.checkpoint_info(irq_counter)['hits'] - irq_before
        case['music_calls_during_load'] = vice.checkpoint_info(music_counter)['hits'] - music_before
        original_path = next((ROOT / 'Analysis' / 'Resources').glob('%02x-*.prg' % expected_id))
        regional_path = args.build_folder / original_path.name
        resource_path = regional_path if args.frontend and regional_path.exists() else original_path
        resource = resource_path.read_bytes()
        address = int.from_bytes(resource[:2], 'little')
        expected = resource[2:]
        actual = vice.memory(address, address + len(expected) - 1)
        differences = [index for index, (a, b) in enumerate(zip(actual, expected)) if a != b]
        case.update(resource=expected_id, resource_source=str(resource_path),
                    resource_sha256=hashlib.sha256(resource).hexdigest(),
                    original_resource_sha256=hashlib.sha256(original_path.read_bytes()).hexdigest(),
                    start=address, bytes=len(expected), differences=len(differences),
                    first_difference=None if not differences else address + differences[0])
        save()
        if differences:
            raise AssertionError('Resource %02x differs after native prefetch' % expected_id)
        if bool(case['load_return']['FL'] & 4) == irq_enabled:
            raise AssertionError('Load return IRQ state differs from the original phase contract')
        if irq_enabled:
            assert case['transition_irq_calls_during_load']>0,'Transition raster IRQ did not run'
            if args.music_muted:
                assert case['music_calls_during_load']==0,'Original music-mute setting was lost'
            else:
                assert case['music_calls_during_load']>0,'Loading music did not run'
        capture('resource-%02x-loaded' % expected_id)
        print('resource', expected_id, 'exact; IRQ', case['transition_irq_calls_during_load'],
              'music', case['music_calls_during_load'], flush=True)

    irq_counter = music_counter = None
    try:
        with vice:
            try:
                if not args.fresh:
                    vice.restore(snapshot)
                report['emulator_video'] = verify_video(vice, args.video)
                name = b'JoyPort2Device'
                vice.request(0x52, bytes([1, len(name)]) + name + b'\4' + struct.pack('<I', 37))
                vice.joystick(1, 255)
                if args.fresh:
                    for resource, value in [('TrapDevice8', 0), ('Drive8TrueEmulation', 1),
                                            ('AutostartHandleTrueDriveEmulation', 0), ('Speed', 0)]:
                        resource = resource.encode()
                        vice.request(0x52, bytes([1, len(resource)]) + resource + b'\4' + struct.pack('<I', value))
                    vice.autostart(media)
                    if args.frontend:
                        master = bool(args.all_trainers or args.trainers_available == 'yes')
                        selected = select_master_and_options(
                            vice, args.out, args.build_folder, master=master,
                            flags=[args.all_trainers] * 6)
                        report['frontend_selection'] = selected
                        report['frontend_options'] = selected['expected_options']
                        report['frontend_start_key'] = start_action(vice, args.out, args.build_folder, 'game')
                        vice.resume_until(0x6000, timeout=60)
                    else:
                        vice.resume_until(0x01c0, timeout=60)
                        vice.set_registers(PC=0x01ef)
                    vice.resume_until(0xacef, timeout=60)
                    if args.frontend:
                        resource = b'JoyPort2Device'
                        vice.request(0x52, bytes([1, len(resource)]) + resource + b'\4' + struct.pack('<I', 37))
                    vice.joystick(1, 239)
                    vice.resume_until(0x7900, timeout=20)
                    vice.joystick(1, 255)
                    vice.resume_until(0x7b2d, timeout=45)
                    if args.music_muted:
                        report['original_music_mute_input'] = mute_attract_music(vice,args.out,True)
                    vice.resume_until(0x818f, timeout=20)
                    vice.resume_until(0x8192, timeout=20)
                    vice.joystick(1, 239)
                    vice.resume_until(0x1400, timeout=20)
                    vice.joystick(1, 255)
                vice.resume_until(0x15c4, timeout=30)
                assert bool(vice.memory(0x6b,0x6b)[0]&0x80)==args.music_muted,'Music-mute mode differs'
                stable_gameplay()
                report['initial'] = capture('initial-gameplay')
                if report['initial']['current_level'] != 0 or report['initial']['next_resource'] != 1:
                    raise AssertionError('Fixture does not start in native level 0 with next resource 1')
                irq_counter = vice.checkpoint(0x21a3, stop=False)
                music_counter = vice.checkpoint(0x5506, stop=False)
                for resource_id in range(1, 8):
                    vice.resume_until(0x15c4, timeout=30)
                    fixture_call(0x2a2b)
                    fixture_call(0x25de)
                    vice.resume_until(0x21a3, timeout=30)
                    vice.resume_until(0x214a, timeout=45)
                    case = dict(expected_resource=resource_id,
                                prefetch_call_registers=vice.registers())
                    report['transitions'].append(case)
                    vice.resume_until(0x7660, timeout=20)
                    loaded_resource(case, resource_id)
                    if resource_id < 7:
                        vice.resume_until(0x14a1, timeout=45)
                        case['gameplay_continuation'] = vice.registers()
                        vice.resume_until(0x15c4, timeout=30)
                        stable_gameplay()
                        case['gameplay'] = capture('level-%02x-gameplay' % resource_id)
                        if case['gameplay']['current_level'] != resource_id:
                            raise AssertionError('Level index did not advance after transition')
                        save()
                    else:
                        vice.resume_until(0x9080, timeout=45)
                        case['ending_entry'] = capture('ending-entry')
                        # Execute the original animation until its actual fire
                        # prompt. The ending deliberately returns with SEI.
                        vice.resume_until(0x9699, timeout=60)
                        case['ending_prompt'] = capture('ending-fire-prompt')
                        vice.joystick(1, 239)
                        vice.resume_until(0x2173, timeout=20)
                        vice.joystick(1, 255)
                        vice.resume_until(0x7660, timeout=60)
                        wrap = dict(expected_resource=0, scope='Original ending return and resource-0 wrap')
                        report['transitions'].append(wrap)
                        loaded_resource(wrap, 0, irq_enabled=False)
                        vice.resume_until(0x14a1, timeout=45)
                        vice.resume_until(0x15c4, timeout=30)
                        stable_gameplay()
                        wrap['gameplay'] = capture('wrapped-level-00-gameplay')
                        if wrap['gameplay']['current_level'] != 0:
                            raise AssertionError('Final-level wrap did not return to level 0')
                report['status'] = 'pass'
                vice.delete_checkpoint(irq_counter)
                vice.delete_checkpoint(music_counter)
            except BaseException as error:
                report['status'] = 'fail'
                report['error'] = repr(error)
                try:
                    report['failure'] = capture('failure')
                except BaseException as secondary:
                    report['capture_error'] = repr(secondary)
                save()
                raise
    finally:
        report['closure'] = vice.close()
        save()


if __name__ == '__main__':
    main()
