"""Capture six consecutive native fields at IRQ entry and after raster250.

Read-only gameplay diagnostic: no game memory or register changes. The late
capture follows the completed visible region, so a mid-field VICE buffer can
be distinguished from a field that actually failed to draw.
"""
from pathlib import Path
import argparse
import hashlib
import json
import struct
from qualify_transitions import BufferedVice
from keyboard_snapshot import set_keys
from regional import add_regional_arguments, video_cli, verify_video, emulated_clock

VICE = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--snapshot', type=Path, required=True)
    p.add_argument('--image', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--no-warp', action='store_true')
    p.add_argument('--uninterrupted-instructions', type=int, default=0)
    add_regional_arguments(p)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    report = dict(status='running', video=args.video, fields=[], no_warp=args.no_warp,
                  image_sha256=hashlib.sha256(args.image.read_bytes()).hexdigest())
    v = BufferedVice(VICE, args.out / 'vice.log', machine=args.video, warp=not args.no_warp,
                     extra_cli=['-drive8type', '1541', '-drive8truedrive'] + video_cli(args.video))
    v.timeout_scale = 3

    def state():
        io_bank = 'io' if 'io' in v.banks else 'cpu'
        return dict(registers=v.registers(), clock=emulated_clock(v),
                    opcode=v.memory(0x1c8a, 0x1c8a)[0],
                    phase=v.memory(0x13e, 0x13e)[0],
                    pause=v.memory(0x32, 0x32)[0],
                    display_5a=v.memory(0x5a, 0x5a)[0],
                    display_16ba=v.memory(0x16ba, 0x16ba)[0],
                    d011=v.memory(0xd011, 0xd011, bank=io_bank)[0],
                    d016=v.memory(0xd016, 0xd016, bank=io_bank)[0],
                    d018=v.memory(0xd018, 0xd018, bank=io_bank)[0],
                    dd00=v.memory(0xdd00, 0xdd00, bank=io_bank)[0])

    try:
        with v:
            v.restore(args.snapshot.resolve())
            report['emulator_video'] = verify_video(v, args.video)
            report['banks'] = v.banks
            from regional import resource_integer
            report['display_resources'] = {}
            for name, value in [('Speed', 100), ('InitialWarpMode', 0), ('VICIIVideoCache', 0)]:
                encoded = name.encode('ascii')
                v.request(0x52, bytes([1, len(encoded)]) + encoded + b'\4' + struct.pack('<I', value))
                report['display_resources'][name] = resource_integer(v, name)
            name = b'JoyPort2Device'
            v.request(0x52, bytes([1, len(name)]) + name + b'\4' + struct.pack('<I', 0))
            report['release_input'] = set_keys(v, args.out, 'release')
            report['uninterrupted_instructions'] = args.uninterrupted_instructions
            if args.uninterrupted_instructions:
                assert args.uninterrupted_instructions <= 65535
                v.run_instructions(args.uninterrupted_instructions)
            for _ in range(18):
                v.resume_until(0x1c8a, timeout=30)
            for field in range(6):
                row = dict(field=field, entry=state())
                v.screenshot(args.out / ('field-%d-entry.png' % field))
                start = row['entry']['clock']
                # The checkpoint can be near the bottom already. Always cross
                # raster249->250 at least once before the late capture.
                previous = row['entry']['registers']['LIN']
                for _ in range(5000):
                    v.run_instructions(12)
                    regs = v.registers()
                    if previous < 250 <= regs['LIN'] < 260:
                        break
                    previous = regs['LIN']
                    assert emulated_clock(v) - start < 22000, 'Missed raster250'
                else:
                    raise AssertionError('Unable to reach raster250')
                row['late'] = state()
                v.screenshot(args.out / ('field-%d-late.png' % field))
                v.resume_until_any([0x16ad, 0x1d7a], timeout=30)
                row['next_top_entry'] = state()
                store = 0x16bb if row['next_top_entry']['registers']['PC'] == 0x16ad else 0x1d8a
                v.resume_until(store, timeout=30)
                row['next_top_write'] = state()
                v.run_instructions(1)
                row['next_top_after_write'] = state()
                report['fields'].append(row)
                v.resume_until(0x1c8a, timeout=30)
            report['status'] = 'pass'
    except BaseException as error:
        report['status'] = 'fail'
        report['error'] = repr(error)
        raise
    finally:
        report['closure'] = v.close()
        (args.out / 'qualification.json').write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
