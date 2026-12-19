"""Native stock RUN/STOP pause test for the original-derived NTSC program.

Changes only emulator input and installs monitor checkpoints; never edits game
RAM. Proves that regional bit7 does not replace original user-pause bit0.
"""
from pathlib import Path
import argparse
import hashlib
import json
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from qualify_transitions import BufferedVice
from keyboard_snapshot import set_keys
from regional import verify_video, video_cli


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--snapshot', type=Path, required=True)
    p.add_argument('--image', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    parent = json.loads((args.snapshot.parent / 'qualification.json').read_text())
    image_hash = hashlib.sha256(args.image.read_bytes()).hexdigest()
    assert parent['status'] == 'pass' and parent['image_sha256'] == image_hash
    v = BufferedVice(Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe'),
                     args.out / 'vice.log', machine='ntsc',
                     extra_cli=['-drive8type', '1541', '-drive8truedrive'] + video_cli('ntsc'))
    report = dict(status='running', scope=__doc__, image_sha256=image_hash,
                  snapshot_sha256=hashlib.sha256(args.snapshot.read_bytes()).hexdigest(),
                  input_events=[])

    def save():
        (args.out / 'qualification.json').write_text(json.dumps(report, indent=2) + '\n')

    def fields(n):
        for i in range(n):
            v.resume_until(0x1c8a, timeout=30)

    def toggle(tag, expected):
        report['input_events'].append(set_keys(v, args.out, tag + '-down', ['RUN_STOP']))
        fields(12)
        assert v.memory(0x32, 0x32)[0] & 1 == expected
        report['input_events'].append(set_keys(v, args.out, tag + '-release'))
        fields(6)
        assert v.memory(0x32, 0x32)[0] & 1 == expected
        assert v.memory(0x1b65, 0x1b65)[0] == expected

    def sample(tag, paused):
        timer = v.memory(0x24, 0x25)
        counters = {name: v.checkpoint(pc, stop=False) for name, pc in [
            ('raster16ad', 0x16ad), ('raster1a89', 0x1a89),
            ('logic17e4', 0x17e4), ('timer2835', 0x2835),
            ('music5506', 0x5506), ('sfx5104', 0x5104)]}
        samples = []
        images = set()
        for i in range(120):
            opcode = v.memory(0x1c8a, 0x1c8a)[0]
            pause = v.memory(0x32, 0x32)[0]
            hud = v.memory(0x1b65, 0x1b65)[0]
            assert bool(pause & 1) == paused and hud == int(paused)
            assert bool(pause & 0x80) == (opcode == 0x24)
            if opcode not in images:
                v.screenshot(args.out / (tag + '-' + hex(opcode)[2:] + '.png'))
                images.add(opcode)
            samples.append(dict(pause=pause, hud=hud, opcode=opcode))
            fields(1)
        hits = {name: v.checkpoint_info(ident)['hits'] for name, ident in counters.items()}
        for ident in counters.values():
            v.delete_checkpoint(ident)
        assert hits['raster16ad'] == hits['raster1a89'] == 120
        assert hits['music5506'] == hits['sfx5104'] == 100
        assert hits['logic17e4'] == hits['timer2835'] == (0 if paused else 100)
        assert sum(row['opcode'] == 0xe6 for row in samples) == 100
        if paused:
            assert v.memory(0x24, 0x25) == timer
        report[tag] = dict(fields=120, counters=hits, timer_before=timer.hex(),
                           timer_after=v.memory(0x24, 0x25).hex(), samples=samples)
        v.snapshot(args.out / (tag + '.vsf'))
        save()

    try:
        with v:
            v.restore(args.snapshot.resolve())
            report['video'] = verify_video(v, 'ntsc')
            for name, value in [('JoyPort2Device', 0), ('Speed', 0)]:
                encoded = name.encode()
                v.request(0x52, bytes([1, len(encoded)]) + encoded + b'\4' + struct.pack('<I', value))
            report['input_events'].append(set_keys(v, args.out, 'initial-release'))
            fields(6)
            assert v.memory(0x32, 0x32)[0] & 1 == 0
            toggle('pause', 1)
            sample('paused', True)
            toggle('resume', 0)
            sample('resumed', False)
            report['status'] = 'pass'
    except BaseException as e:
        report['status'] = 'fail'
        report['error'] = repr(e)
        try:
            report['failure_registers'] = v.registers()
            v.snapshot(args.out / 'failure.vsf')
        except BaseException:
            pass
        raise
    finally:
        report['closure'] = v.close()
        save()
        print(json.dumps({key: report.get(key) for key in ('status', 'error', 'image_sha256')}, indent=2))


if __name__ == '__main__':
    main()
