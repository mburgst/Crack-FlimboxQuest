"""Measure native raster, logical-update and music cadence without host timing.

This is a steady-gameplay probe of the shipped regional program. It changes
only emulator keyboard/joystick input and installs non-stopping checkpoints.
"""
from pathlib import Path
import argparse
import hashlib
import json
import struct
from qualify_transitions import BufferedVice
from keyboard_snapshot import set_keys
from regional import add_regional_arguments, video_cli, verify_video, emulated_clock, resource_integer

ROOT = Path(__file__).resolve().parents[1]
VICE = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--snapshot', type=Path, required=True)
    p.add_argument('--image', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--fields', type=int, default=120)
    p.add_argument('--music-muted', action='store_true',
                   help='Source snapshot must already have the original music-mute flag set')
    p.add_argument('--sfx-muted', action='store_true',
                   help='Source snapshot must already have the original sound-effect mute flag set')
    add_regional_arguments(p)
    args = p.parse_args()
    assert args.fields > 0 and args.fields % 6 == 0
    args.out.mkdir(parents=True, exist_ok=False)
    manifest = json.loads((args.build_folder / 'manifest.json').read_text())
    support = manifest.get('regional_support', {})
    metadata = support.get('metadata', {})
    owned_pause_mask = metadata.get('owned_pause_mask', support.get('owned_pause_mask', 0x80))
    assert isinstance(owned_pause_mask, int) and owned_pause_mask in (2, 0x80)
    image_hash = sha(args.image)
    assert manifest['disk_sha256'] == image_hash
    parent_path = args.snapshot.parent / 'qualification.json'
    parent = json.loads(parent_path.read_text())
    assert parent['status'] == 'pass'
    assert (parent.get('disk_sha256') or parent.get('image_sha256')) == image_hash
    report = dict(status='running', scope=__doc__, video=args.video, image_sha256=image_hash,
                  snapshot=str(args.snapshot.resolve()), snapshot_sha256=sha(args.snapshot),
                  parent_qualification_sha256=sha(parent_path), fields=args.fields, samples=[],
                  music_muted=args.music_muted, sfx_muted=args.sfx_muted,
                  owned_pause_mask=owned_pause_mask, screenshot_warmup_fields=12,
                  uninterrupted_warmup_instructions=60000, phase_screenshot_fields={})
    vice = BufferedVice(VICE, args.out / 'vice.log', machine=args.video, warp=False,
                        extra_cli=['-drive8type', '1541', '-drive8truedrive'] + video_cli(args.video))
    vice.timeout_scale = 3

    def save():
        (args.out / 'qualification.json').write_text(json.dumps(report, indent=2) + '\n')

    try:
        with vice:
            vice.restore(args.snapshot.resolve())
            report['emulator_video'] = verify_video(vice, args.video)
            # Make DisplayGet's draw buffer reliable after restoring a snapshot
            # from a warp-mode qualification. These are emulator display/speed
            # controls; no C64 game code or state is modified.
            report['display_resources'] = {}
            for name, value in [('Speed', 100), ('InitialWarpMode', 0), ('VICIIVideoCache', 0)]:
                encoded = name.encode('ascii')
                vice.request(0x52, bytes([1, len(encoded)]) + encoded + b'\4' + struct.pack('<I', value))
                report['display_resources'][name] = resource_integer(vice, name)
            name = b'JoyPort2Device'
            vice.request(0x52, bytes([1, len(name)]) + name + b'\4' + struct.pack('<I', 0))
            report['release_input'] = set_keys(vice, args.out, 'release')
            assert bool(vice.memory(0x6b, 0x6b)[0] & 0x80) == args.music_muted, \
                'Snapshot original music-mute flag does not match the requested mode'
            assert bool(vice.memory(0x6b, 0x6b)[0] & 1) == args.sfx_muted, \
                'Snapshot original sound-effect mute flag does not match the requested mode'
            vice.run_instructions(report['uninterrupted_warmup_instructions'])
            vice.resume_until(0x1c8a, timeout=30)
            counters = {name: vice.checkpoint(address, stop=False) for name, address in
                        [('raster16ad', 0x16ad), ('raster1a89', 0x1a89),
                         ('music5506', 0x5506), ('sfx5104', 0x5104)]}
            first = None
            initial_logical = vice.memory(0x1e, 0x1e)[0]
            screenshot_phases = set()
            for index in range(args.fields):
                opcode = vice.memory(0x1c8a, 0x1c8a)[0]
                logical = vice.memory(0x1e, 0x1e)[0]
                pause = vice.memory(0x32, 0x32)[0]
                hud = vice.memory(0x1b65, 0x1b65)[0]
                assert opcode in (0xe6, 0x24), ('Unexpected logical counter opcode', hex(opcode))
                row = dict(field=index, opcode=opcode, logical_before=logical,
                           pause_32=pause, hud_pause_operand=hud)
                if index >= 12 and opcode not in screenshot_phases:
                    filename='phase-' + hex(opcode)[2:] + '.png'
                    vice.screenshot(args.out / filename)
                    screenshot_phases.add(opcode)
                    report['phase_screenshot_fields'][hex(opcode)]=index
                # Anchor time at the raster entry, rather than after variable
                # work inside the lower handler at the logical counter.
                vice.resume_until(0x16ad, timeout=30)
                last = emulated_clock(vice)
                if first is None:
                    first = last
                vice.resume_until(0x1c8a, timeout=30)
                row['logical_after'] = vice.memory(0x1e, 0x1e)[0]
                expected = (logical + (opcode == 0xe6)) & 3
                assert row['logical_after'] == expected, row
                report['samples'].append(row)
            report['counter_hits'] = {name: vice.checkpoint_info(ident)['hits']
                                      for name, ident in counters.items()}
            for ident in counters.values():
                vice.delete_checkpoint(ident)
            report['logical_increment_fields'] = sum(row['opcode'] == 0xe6 for row in report['samples'])
            report['logical_held_fields'] = sum(row['opcode'] == 0x24 for row in report['samples'])
            report['initial_logical_counter'] = initial_logical
            report['elapsed_cpu_cycles'] = last - first
            report['physical_clock_checkpoint'] = '0x16ad'
            report['physical_intervals'] = args.fields - 1
            report['mean_cpu_cycles_per_physical_field'] = (last - first) / (args.fields - 1)
            expected_cycles = {'pal': 19656, 'ntsc': 17095, 'ntscold': 16768}[args.video]
            assert abs(report['mean_cpu_cycles_per_physical_field'] - expected_cycles) <= 1
            for name in ('raster16ad', 'raster1a89'):
                assert report['counter_hits'][name] == args.fields, report['counter_hits']
            expected_updates = args.fields if args.video == 'pal' else args.fields * 5 // 6
            assert report['logical_increment_fields'] == expected_updates
            assert report['logical_held_fields'] == args.fields - expected_updates
            expected_music = 0 if args.music_muted else expected_updates
            assert abs(report['counter_hits']['music5506'] - expected_music) <= 1
            expected_sfx = 0 if args.sfx_muted else expected_updates
            assert abs(report['counter_hits']['sfx5104'] - expected_sfx) <= 1
            if args.video != 'pal':
                assert all(bool(row['pause_32'] & owned_pause_mask) == (row['opcode'] == 0x24)
                           for row in report['samples'])
                assert all(row['hud_pause_operand'] == (row['pause_32'] & 1)
                           for row in report['samples'])
            report['status'] = 'pass'
    except BaseException as error:
        report['status'] = 'fail'
        report['error'] = repr(error)
        try:
            report['failure_registers'] = vice.registers()
            vice.snapshot(args.out / 'failure.vsf')
        except BaseException as extra:
            report['capture_error'] = repr(extra)
        raise
    finally:
        report['closure'] = vice.close()
        save()
        print(json.dumps({key: report.get(key) for key in
                          ('status', 'image_sha256', 'mean_cpu_cycles_per_physical_field',
                           'logical_increment_fields', 'logical_held_fields', 'counter_hits')}, indent=2))


if __name__ == '__main__':
    main()
