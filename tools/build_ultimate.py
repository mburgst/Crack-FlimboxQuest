"""Build a rollback-safe trained successor from the original-derived baseline."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'Build/Ultimate'
ACME = Path(r'C:\C64\Tools\Assembler\acme0.95.6win\acme\acme.exe')
DALI = ROOT / 'tools/vendor/dali035/bin/dali035.exe'
BASE = ROOT / 'Build/Game'
DISK = ROOT / 'Dist/FlimbosQuest-Ultimate-Bitfire-Dali.d64'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def labels(path):
    return {name: int(value, 16) for name, value in
            re.findall(r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)', path.read_text(), re.M | re.I)}


def main():
    global OUT, DISK
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--video', choices=('pal', 'ntsc', 'ntscold'), default='pal')
    parser.add_argument('--out', type=Path)
    parser.add_argument('--disk', type=Path)
    args = parser.parse_args()
    suffix = {'pal': 'PAL', 'ntsc': 'NTSC', 'ntscold': 'NTSC-OLD'}[args.video]
    OUT = (args.out or ROOT / ('Build/Regional-' + suffix)).resolve()
    DISK = (args.disk or ROOT / ('Dist/FlimbosQuest-Ultimate-' + suffix + '.d64')).resolve()
    assert (ROOT / 'Build').resolve() in OUT.parents, 'Build output must stay inside this workspace Build'
    assert (ROOT / 'Dist').resolve() in DISK.parents and DISK.suffix.lower() == '.d64'
    assert not any(part.startswith('Backup-PAL') for part in DISK.parts), 'Preserved PAL backup is immutable'
    OUT.mkdir(parents=True, exist_ok=True)
    log = []
    frozen_paths = sorted(p for p in (ROOT / 'Source').iterdir() if p.is_file()) + [
        Path(__file__), ROOT / 'tools/build_game.py',
        ROOT / 'tools/vendor/dali035/bin/dali035.exe']
    if args.video != 'pal':
        frozen_paths.append(ROOT / 'tools/ntsc_patches.py')
    frozen_inputs = {p.relative_to(ROOT).as_posix(): sha(p.read_bytes()) for p in frozen_paths}

    def run(arguments):
        process = subprocess.run([str(a) for a in arguments], cwd=ROOT, capture_output=True)
        log.append('$ ' + subprocess.list2cmdline([str(a) for a in arguments]) + '\n' +
                   process.stdout.decode(errors='replace') + process.stderr.decode(errors='replace'))
        (OUT / 'build.log').write_text('\n'.join(log))
        assert process.returncode == 0, 'Build failed; see Build/Ultimate/build.log'

    def assemble(source, name):
        # Sources retain a stable default include namespace. Generated assembler
        # inputs point it to the selected regional build without changing code.
        text = (ROOT / source).read_text().replace('Build/Ultimate/', OUT.relative_to(ROOT).as_posix() + '/')
        assembly_inputs = OUT / 'asm-input'
        assembly_inputs.mkdir(exist_ok=True)
        generated = assembly_inputs / Path(source).name
        generated.write_text(text)
        run([ACME, '-f', 'cbm', '-DREGION_NTSC=' + str(int(args.video != 'pal')),
             '-DREGION_NTSC_OLD=' + str(int(args.video == 'ntscold')),
             '-o', OUT / (name + '.prg'), '--labeldump', OUT / (name + '-labels.txt'), generated])

    def pack(path):
        target = path.with_suffix('.lz')
        run([DALI, '-o', target, path])
        return target

    baseline = json.loads((BASE / 'manifest.json').read_text())
    assert baseline['original_only']
    assert sha((ROOT / baseline['disk']).read_bytes()) == baseline['disk_sha256']
    assert len(baseline['files']) == 15
    for row in baseline['files']:
        assert sha((BASE / row['source']).read_bytes()) == row['patched_sha256']
        assert sha((ROOT / 'Analysis/Resources' / row['source']).read_bytes()) == row['source_sha256']

    assemble('Source/trainer-menu.asm', 'frontend')
    assemble('Source/trainer-engine.asm', 'trainer-engine')
    symbols = labels(OUT / 'trainer-engine-labels.txt')
    for name in ('trainer_hook', 'trainer_initialize', 'trainer_options_runtime',
                 'trainer_low_end', 'trainer_helper_start', 'trainer_helper_end'):
        assert name in symbols, 'Missing trainer ABI symbol: ' + name
    assert symbols['trainer_hook'] == 0x01c0
    assert symbols['trainer_low_end'] == 0x02a7
    assert symbols['trainer_helper_start'] == 0x7879
    assert symbols['trainer_helper_end'] <= 0x7900
    combined = (OUT / 'trainer-engine.prg').read_bytes()
    assert int.from_bytes(combined[:2], 'little') == 0x01c0
    low_size = 0x02a7 - 0x01c0
    helper_size = symbols['trainer_helper_end'] - symbols['trainer_helper_start']
    assert len(combined) == 2 + low_size + helper_size
    low = combined[:2 + low_size]
    helper = combined[2 + low_size:]
    original_main = (ROOT / 'Analysis/Resources/13-0803-9a7f.prg').read_bytes()
    original_origin = int.from_bytes(original_main[:2], 'little')

    def trainer_table(name):
        start = symbols[name] - 0x01c0 + 2
        return low[start:start + 10]

    patch_tables = {name: trainer_table('trainer_patch_' + name)
                    for name in ('lo', 'hi', 'off', 'on', 'flag')}
    runtime_sites = []
    for i in range(10):
        address = patch_tables['lo'][i] | patch_tables['hi'][i] << 8
        expected = patch_tables['off'][i]
        assert original_main[address - original_origin + 2] == expected, ('Original trainer guard', hex(address))
        assert patch_tables['flag'][i] < 6
        runtime_sites.append(dict(address=f'{address:04x}', option=patch_tables['flag'][i],
                                  off=expected, on=patch_tables['on'][i]))
    assert original_main[0x7982 - original_origin + 2] == 0x16
    assert original_main[0x7984 - original_origin + 2] == 0
    original_story = (ROOT / 'Analysis/Resources/12-0800-cfff.prg').read_bytes()
    assert original_story[2 + 0x104e - 0x0800:2 + 0x1051 - 0x0800] == bytes.fromhex('ad7910')
    assert original_story[2 + 0x109f - 0x0800] == 0x96
    assert original_story[2 + 0x11b7 - 0x0800] == 0x97
    (OUT / 'trainer-low.prg').write_bytes(low)
    (OUT / 'trainer-helper.bin').write_bytes(helper)
    (OUT / 'trainer-labels.inc').write_text(''.join(
        f'{name} = ${value:04x}\n' for name, value in sorted(symbols.items()) if name.startswith('trainer_')))
    support = dict(files=[], patches=[], symbols={})
    if args.video != 'pal':
        from ntsc_patches import build_support
        support = build_support(OUT, assemble, args.video)
        (OUT / 'ntsc-labels.inc').write_text(''.join(
            f'{name} = ${value:04x}\n' for name, value in sorted(support['symbols'].items())))
    assemble('Source/ultimate-loader-wrapper.asm', 'resident')
    assemble('Source/ultimate-boot.asm', 'boot')
    assemble('Source/story-exit.asm', 'story-exit')
    story_symbols = labels(OUT / 'story-exit-labels.txt')
    assert 0x0200 <= story_symbols['story_setup'] < 0x02a7
    resident = (OUT / 'resident.prg').read_bytes()
    assert int.from_bytes(resident[:2], 'little') == 0x0400
    (OUT / 'adapter-restore.prg').write_bytes(b'\x02\x06' + resident[2 + 0x202:])
    story_exit = (OUT / 'story-exit.prg').read_bytes()
    assert int.from_bytes(story_exit[:2], 'little') == 0x0200
    assert len(story_exit) <= 2 + 0x02a7 - 0x0200
    (OUT / 'story-exit.prg').write_bytes(story_exit.ljust(2 + 0x02a7 - 0x0200, b'\0'))
    run([DALI, '--sfx', '$080d', '--01', '$37', '-o', OUT / 'boot-packed.prg', OUT / 'boot.prg'])
    assert (OUT / 'boot-packed.prg').stat().st_size <= 16 * 254, 'DOS-track boot allocation exceeded'

    files = []
    patches = []
    regional_applied = set()
    for base_row in baseline['files']:
        source = BASE / base_row['source']
        data = bytearray(source.read_bytes())
        origin = int.from_bytes(data[:2], 'little')

        def patch(address, expected, replacement, reason):
            at = address - origin + 2
            assert data[at:at + len(expected)] == expected, ('Patch guard failed', hex(address))
            assert len(expected) == len(replacement)
            data[at:at + len(expected)] = replacement
            patches.append(dict(source=source.name, address=f'{address:04x}', before=expected.hex(),
                                after=replacement.hex(), reason=reason))

        if base_row['resource_id'] == 0x13:
            patch(0x15c4, bytes.fromhex('a531d0'), b'\x4c' + symbols['trainer_hook'].to_bytes(2, 'little'),
                  'Poll independently written trainer hotkeys in the original gameplay foreground')
            patch(0x7879, bytes(helper_size), helper,
                  'Use padding after the late Bitfire adapter; preserve its full reserved bound')
        elif base_row['resource_id'] == 0x11:
            patch(0x60b4, bytes.fromhex('20a3fd'), b'\x20' + story_symbols['story_setup'].to_bytes(2, 'little'),
                  'Set up story keyboard without KERNAL IOINIT resetting the installed Bitfire IEC state')
        for index, change in enumerate(support['patches']):
            address = int(change['address'], 16) if isinstance(change['address'], str) else change['address']
            if change['resource_id'] == base_row['resource_id'] and origin <= address < origin + len(data) - 2:
                patch(address, bytes.fromhex(change['before']), bytes.fromhex(change['after']), change['reason'])
                assert index not in regional_applied, 'Regional patch applied more than once'
                regional_applied.add(index)
        raw = OUT / source.name
        raw.write_bytes(data)
        packed = pack(raw)
        files.append(dict(index=len(files), resource_id=base_row['resource_id'], source=source.name,
                          source_sha256=base_row['source_sha256'], baseline_sha256=base_row['patched_sha256'],
                          patched_sha256=sha(data), packed_file=packed.name,
                          packed_bytes=packed.stat().st_size, packed_sha256=sha(packed.read_bytes())))
    for name, tag in [('frontend', 'frontend'), ('trainer-low', 'trainer runtime'),
                      ('adapter-restore', 'story return adapter'), ('story-exit', 'story return probe')]:
        source = OUT / (name + '.prg')
        packed = pack(source)
        files.append(dict(index=len(files), resource_id=None, source=source.name, role=tag,
                          source_sha256=sha(source.read_bytes()), patched_sha256=sha(source.read_bytes()),
                          packed_file=packed.name, packed_bytes=packed.stat().st_size,
                          packed_sha256=sha(packed.read_bytes())))
    assert len(regional_applied) == len(support['patches']), 'Unapplied regional patch'
    for extra in support['files']:
        source = OUT / (extra['name'] + '.prg')
        assert source.is_file() and len(source.read_bytes()) >= 3
        packed = source if extra.get('packing') == 'raw' else pack(source)
        files.append(dict(index=len(files), resource_id=None, source=source.name, role=extra['role'],
                          packing=extra.get('packing', 'dali'), source_sha256=sha(source.read_bytes()),
                          patched_sha256=sha(source.read_bytes()), packed_file=packed.name,
                          packed_bytes=packed.stat().st_size, packed_sha256=sha(packed.read_bytes())))
    assert 19 <= len(files) <= 63
    # d64write converts ASCII lowercase to unshifted PETSCII letters. ASCII
    # uppercase becomes shifted PETSCII ($c1..$da), displayed as graphics in
    # BASIC's normal uppercase/graphics character set.
    arguments = [ROOT / 'Build/Bitfire/d64write.exe', '-c', DISK, '-h', 'flimbo ultimate',
                 '-i', 'fu', '--side', '1', '--boot', OUT / 'boot-packed.prg']
    for row in files:
        arguments += ['-b', OUT / row['packed_file']]
    run(arguments)
    disk_bytes = DISK.read_bytes()
    bam = disk_bytes[17 * 21 * 256:17 * 21 * 256 + 256]
    assert bam[0x90:0xa0] == b'FLIMBO ULTIMATE'.ljust(16, b'\xa0')
    assert bam[0xa2:0xa4] == b'FU'
    assert all(sha((ROOT / path).read_bytes()) == expected for path, expected in frozen_inputs.items()), \
        'Source/input generation changed during build; rebuild before qualifying'
    report = dict(status='built; native qualification pending', original_only=True, video_standard=args.video,
                  baseline_disk=baseline['disk'], baseline_disk_sha256=baseline['disk_sha256'],
                  disk=str(DISK.relative_to(ROOT)), disk_bytes=DISK.stat().st_size,
                  disk_sha256=sha(DISK.read_bytes()), files=files, patches=patches,
                  disk_header=dict(name='FLIMBO ULTIMATE', id='FU',
                                   petscii_name_hex=bam[0x90:0xa0].hex(),
                                   petscii_id_hex=bam[0xa2:0xa4].hex(),
                                   basic_uppercase_graphics_readable=True),
                  trainer_symbols={k: v for k, v in symbols.items() if k.startswith('trainer_')},
                  runtime_patch_sites=runtime_sites,
                  runtime_start_world_sites=['7982', '7984'],
                  runtime_story_hook=dict(address='104e', before='ad7910', after='4c0002'),
                  runtime_story_bank_sites=[dict(address='109f', before=0x96, after=2),
                                            dict(address='11b7', before=0x97, after=3)],
                  source_inputs=frozen_inputs,
                  regional_support=support,
                  default_trainers=[False] * 6, default_start_world=0,
                  default_master_available=False, frontend_option_bytes=8,
                  trainer_hotkeys=['F1', 'F3', 'F5', 'F7', 'C=', 'S'],
                  boot_packed_bytes=(OUT / 'boot-packed.prg').stat().st_size,
                  reserved_scratch_address='0250', trainers_derived_from_original=True,
                  other_crack_code_or_patch_bytes_used=False)
    (OUT / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('status', 'disk', 'disk_sha256', 'boot_packed_bytes')}, indent=2))


if __name__ == '__main__':
    main()
