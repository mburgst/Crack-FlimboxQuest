"""Compare first title sprite mode after direct boot versus story return.

This cold-boots the qualified disk, optionally runs the original story until
its first all-multicolor sprite scene, and exits with real joystick input.
An existing hash-bound snapshot can instead supply a direct-title control.
It changes emulator keyboard/joystick state only. The title and loading code
execute unmodified; VIC mode is read in bank io, never from underlying RAM.
"""
from pathlib import Path
import argparse
import hashlib
import json
import struct

from hidden_vice import HiddenViceBinary
from frontend_input import start_action, select_master_and_options
from regional import add_regional_arguments, video_cli, verify_video

VICE = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot', type=Path)
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--snapshot-stage', choices=['frontend', 'picture-loaded'], default='frontend')
    parser.add_argument('--expect-d01c', type=lambda s: int(s, 0), required=True)
    parser.add_argument('--story-first', action='store_true', help='Cold boot then reach original multicolor scene before story exit')
    add_regional_arguments(parser)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    image_hash = sha(args.image)
    report = dict(status='running', scope=__doc__, image_sha256=image_hash,
                  expected_d01c=args.expect_d01c, cold_boot=not bool(args.snapshot),
                  story_first=args.story_first, video=args.video, game_memory_changed_by_fixture=False, samples=[])
    if args.snapshot:
        parent_path = args.snapshot.parent / 'qualification.json'
        parent = json.loads(parent_path.read_text())
        assert parent['status'] == 'pass'
        assert parent.get('image_sha256', parent.get('disk_sha256')) == image_hash
        report.update(snapshot=str(args.snapshot.resolve()), snapshot_sha256=sha(args.snapshot),
                      parent_qualification_sha256=sha(parent_path))
    media = args.out / 'working-copy.d64'
    import shutil
    shutil.copyfile(args.image, media)
    v = HiddenViceBinary(VICE, args.out / 'vice.log', machine=args.video,
                         extra_cli=['-drive8type', '1541', '-drive8truedrive',
                                    '+autostart-handle-tde', '-8', str(media.resolve())] + video_cli(args.video))

    def sample(tag):
        values = v.memory(0xd000, 0xd02e, bank='io')
        row = dict(tag=tag, registers=v.registers(), d01c=values[0x1c],
                    d015=values[0x15], d01d=values[0x1d], d017=values[0x17],
                    d01b=values[0x1b])
        print(tag, 'D01C=' + hex(row['d01c']), 'PC=' + hex(row['registers']['PC']), flush=True)
        return row

    def joy(bits):
        name = b'JoyPort2Device'
        v.request(0x52, bytes([1, len(name)]) + name + b'\4' + struct.pack('<I', 37))
        v.joystick(1, 255 ^ bits)

    def save():
        (args.out / 'qualification.json').write_text(json.dumps(report, indent=2) + '\n')

    try:
        with v:
            if args.snapshot:
                v.restore(args.snapshot.resolve())
            report['emulator_video'] = verify_video(v, args.video)
            if not args.snapshot:
                for name, value in [('TrapDevice8', 0), ('Drive8TrueEmulation', 1), ('Speed', 0)]:
                    key = name.encode('ascii')
                    v.request(0x52, bytes([1, len(key)]) + key + b'\4' + struct.pack('<I', value))
                joy(0)
                v.resume_until(0xa474, timeout=90)
                v.key_buffer(b'LOAD"*",8,1\rRUN\r')
                report['initial_questions'] = select_master_and_options(v, args.out, args.build_folder, master=False)
                report['samples'].append(sample('cold native frontend'))
                save()
                if args.story_first:
                    report['story_input'] = start_action(v, args.out, args.build_folder, 'story')
                    v.resume_until(0x1000, timeout=90)
                    report['samples'].append(sample('story entry'))
                    # Original story scene uses STA D01C at1539 with A=FF.
                    # Unlike the earlier120-field regression, this exercises
                    # all seven sprites later used by the title border.
                    v.resume_until(0x1539, timeout=120)
                    assert v.registers()['A'] == 255
                    v.run_instructions(1)
                    report['samples'].append(sample('original story FF multicolor scene'))
                    assert report['samples'][-1]['d01c'] == 255
                    save()
                    labels = (args.build_folder / 'story-exit-labels.txt').read_text()
                    import re
                    match = re.search(r'story_leave\s*=\s*\$([0-9a-f]+)', labels)
                    leave = int(match[1], 16)
                    joy(2)
                    v.resume_until(leave, timeout=60)
                    report['samples'].append(sample('story leave entry'))
                    joy(0)
                    report['return_questions'] = select_master_and_options(v, args.out, args.build_folder, master=False)
                    report['samples'].append(sample('returned native frontend'))
                    save()
            else:
                report['samples'].append(sample('restored native state'))
            if args.snapshot_stage == 'frontend':
                report['game_input'] = start_action(v, args.out, args.build_folder, 'game')
                v.resume_until(0xac00, timeout=90)
                report['samples'].append(sample('title entry AC00'))
            else:
                assert v.registers()['PC'] == 0xac00
            watcher = v.checkpoint(0xd01c, stop=False, operation=2)
            v.resume_until(0xacb2, timeout=60)  # After original STA D015 enables bottom sprites.
            row = sample('first title sprite enable')
            report['samples'].append(row)
            assert row['d015'] == 0x7f
            assert row['d01c'] == args.expect_d01c, row
            v.resume_until(0xacdd, timeout=45)
            report['samples'].append(sample('bottom sprite positions installed'))
            for _ in range(12):
                v.resume_until(0xad0f, timeout=45)
            report['samples'].append(sample('title raster IRQ after twelve fields'))
            report['d01c_writes_during_title'] = v.checkpoint_info(watcher)['hits']
            assert report['d01c_writes_during_title'] == 0
            v.delete_checkpoint(watcher)
            v.screenshot(args.out / 'first-title-sprites.png')
            v.snapshot(args.out / 'first-title-sprites.vsf')
            assert all(row['d01c'] == args.expect_d01c for row in report['samples'][-3:])
            report['status'] = 'pass'
    except BaseException as error:
        report['status'] = 'fail'
        report['error'] = repr(error)
        raise
    finally:
        report['closure'] = v.close()
        report['media_unchanged'] = sha(args.image) == image_hash
        assert report['media_unchanged']
        assert sha(media) == image_hash
        save()
        print(json.dumps({k: report.get(k) for k in ['status', 'image_sha256', 'samples', 'error']}, indent=2))


if __name__ == '__main__':
    main()
