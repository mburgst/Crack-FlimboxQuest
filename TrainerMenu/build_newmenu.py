"""Exchange only the Flimbo frontend file (FP) of the qualified Krill releases.

Every other DOS file is taken byte for byte from the qualified Krill build
folders (Build/Krill-PAL, Build/Krill-NTSC). The disk layout step repeats the
one in tools/build_krill_game.py; it is checked by first rebuilding the
released image unchanged and comparing its SHA-256.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from py65.devices.mpu6502 import MPU

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
KIT = ROOT.parent / 'TrainerMenuKit/tools/build_menu.py'
ACME = Path(r'C:\C64\Tools\Assembler\acme0.95.6win\acme\acme.exe')
C1541 = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\c1541.exe')
DALI = ROOT / 'Build/KrillTools/dali-krill-r194.exe'
OUT = ROOT / 'Build/TrainerMenu'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def labels(path):
    return {name: int(value, 16) for name, value in re.findall(
        r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)', path.read_text(), re.M | re.I)}


def run(command, log):
    process = subprocess.run([str(a) for a in command], capture_output=True)
    log.append(subprocess.list2cmdline([str(a) for a in command]) + '\n' +
               process.stdout.decode(errors='replace') + process.stderr.decode(errors='replace'))
    (OUT / 'build.log').write_text('\n'.join(log), encoding='utf-8')
    assert process.returncode == 0, 'failed: %s (see %s)' % (command[0], OUT / 'build.log')
    return process


def dali_proof(packed, raw):
    proof = (ROOT / 'Build/KrillProofLow/loader-c64.prg').read_bytes()
    symbols = labels(ROOT / 'Build/KrillProofLow/loadersymbols-c64.inc')
    cpu = MPU()
    cpu.memory[0x400:0x400 + len(proof) - 2] = proof[2:]
    compressed = packed.read_bytes()
    start = int.from_bytes(compressed[:2], 'little')
    cpu.memory[start:start + len(compressed) - 2] = compressed[2:]
    entry = symbols['memdecomp']
    cpu.memory[0x0300:0x0304] = [0x20, entry & 255, entry >> 8, 0]
    cpu.pc, cpu.x, cpu.y = 0x0300, start & 255, start >> 8
    for _ in range(3000000):
        cpu.step()
        if cpu.pc == 0x0303:
            break
    else:
        raise AssertionError('Dali proof did not return')
    original = raw.read_bytes()
    destination = int.from_bytes(original[:2], 'little')
    assert bytes(cpu.memory[destination:destination + len(original) - 2]) == original[2:], 'Dali proof mismatch'


def make_d64(build, manifest, replace, disk, log):
    """Same steps as tools/build_krill_game.py (format, write, header, names)."""
    if disk.exists():
        disk.unlink()
    run([C1541, '-format', 'flimbo ultimate,fu', 'd64', disk], log)
    command = [C1541, '-attach', disk, '-write', build / 'boot-packed.prg', 'START']
    for row in manifest['files']:
        path = replace.get(row['index'], build / row['packed_file'])
        command += ['-write', path, row['dos_name']]
    run(command, log)
    image = bytearray(disk.read_bytes())
    bam = 17 * 21 * 256
    image[bam + 0x90:bam + 0xa0] = b'FLIMBO ULTIMATE'.ljust(16, b'\xa0')
    image[bam + 0xa2:bam + 0xa4] = b'FU'
    track, sector, names = 18, 1, ['START'] + [row['dos_name'] for row in manifest['files']]
    found = 0
    while track:
        sectors = lambda t: 21 if t <= 17 else 19 if t <= 24 else 18 if t <= 30 else 17
        at = (sum(sectors(t) for t in range(1, track)) + sector) * 256
        block = image[at:at + 256]
        for offset in range(2, 256, 32):
            if block[offset] & 7:
                image[at + offset + 3:at + offset + 19] = names[found].encode().ljust(16, b'\xa0')
                found += 1
        track, sector = block[:2]
    assert found == len(names)
    disk.write_bytes(image)
    return bytes(image)


def make_d81(build, manifest, replace, disk, log):
    """Same steps as tools/make_krill_test_d81.py, with a chain check."""
    if disk.exists():
        disk.unlink()
    run([C1541, '-format', 'flimbo ultimate,fu', 'd81', disk], log)
    files = {'START': (build / 'boot-packed.prg').read_bytes()}
    command = [C1541, '-attach', disk, '-write', build / 'boot-packed.prg', 'start']
    for row in manifest['files']:
        path = replace.get(row['index'], build / row['packed_file'])
        files[row['dos_name']] = path.read_bytes()
        command += ['-write', path, row['dos_name'].lower()]
    run(command, log)
    image = disk.read_bytes()
    assert len(image) == 819200

    def sector(t, s):
        at = ((t - 1) * 40 + s) * 256
        return image[at:at + 256]
    t, s = sector(40, 0)[:2]
    loaded = {}
    while t:
        d = sector(t, s)
        t, s = d[:2]
        for at in range(2, 256, 32):
            if not d[at] & 7:
                continue
            name = d[at + 3:at + 19].rstrip(b'\xa0').decode('ascii')
            nt, ns = d[at + 1:at + 3]
            raw = bytearray()
            while nt:
                b = sector(nt, ns)
                raw += b[2:] if b[0] else b[2:b[1] + 1]
                nt, ns = b[:2]
            assert raw == files[name], name
            loaded[name] = True
    assert set(loaded) == set(files)
    return image


def word_key_trainer(build, manifest, out, log):
    """Low trainer with the W key; every address the other files use must stay."""
    def assemble(name, *defines):
        run([ACME, '-f', 'cbm', '-DTRAINER_BASE=448', *defines, '-o', out / (name + '.prg'),
             '--labeldump', out / (name + '-labels.txt'), ROOT / 'Source/trainer-engine.asm'], log)
        return (out / (name + '.prg')).read_bytes(), labels(out / (name + '-labels.txt'))
    size = 0x2a7 - 0x1c0
    old, old_labels = assemble('trainer-released')
    assert old[2:2 + size] == (build / 'trainer-low.prg').read_bytes()[2:], 'source no longer matches the release'
    new, new_labels = assemble('trainer-word', '-DWORD_KEY=1')
    assert new[2 + size:] == old[2 + size:], 'the helper in the main program must not change'
    assert all(new_labels[k] == v for k, v in old_labels.items()), 'a trainer address moved'
    changed = [0x1c0 + i for i in range(size) if new[2 + i] != old[2 + i]]
    assert changed[-1] < 0x2a1 and not new[2 + 0x2a1 - 0x1c0], '$02a1 is the KERNAL RS-232 flag and must stay 0'
    # A build folder for the qualification scripts: the release files plus this one.
    folder = out.parent / ('Krill-' + out.name)
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(build, folder)
    (folder / 'trainer-low.prg').write_bytes(new[:2 + size])
    (folder / 'trainer-staged.prg').write_bytes(b'\x08\x06' + new[2:2 + size])
    return folder / 'trainer-staged.prg'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--videos', nargs='+', default=['pal', 'ntsc'])
    parser.add_argument('--word-key', action='store_true',
                        help='r2: also exchange the low trainer file (FQ) for the one with the W key; output Build/WordKey')
    args = parser.parse_args()
    global OUT
    suffix, menu, docs = 'NewMenu', HERE / 'flimbo_menu.json', ROOT / 'Source/game-docs.asm'
    if args.word_key:
        OUT, suffix, menu = ROOT / 'Build/WordKey', 'NewMenu-r2', HERE / 'flimbo_menu_wordkey.json'
    OUT.mkdir(parents=True, exist_ok=True)
    log = []
    kit_out = OUT / 'kit'
    if args.word_key:
        text = docs.read_text()
        line = '!text "S   RAPID/AUTOMATIC FIRE  TOGGLE",0\n'
        assert text.count(line + '!text "",0\n') == 1
        docs = OUT / 'game-docs.asm'
        docs.write_text(text.replace(line + '!text "",0\n', line + '!text "W   FINISH THE SPELL WORD",0\n'))
    run([sys.executable, KIT, menu, kit_out], log)
    kit = labels(kit_out / 'trainer-menu.inc')
    result = dict(change='TrainerMenuKit frontend replaces the question-wizard frontend (file FP)' +
                  ('; low trainer (FQ) with W = complete the word' if args.word_key else ''),
                  kit_bytes=(kit_out / 'trainer-menu.bin').stat().st_size, videos={})
    for video in args.videos:
        tag = video.upper()
        build = ROOT / ('Build/Krill-' + tag)
        manifest = json.loads((build / 'manifest.json').read_text())
        release = ROOT / ('Dist/FlimbosQuest-Ultimate-Krill-%s.d64' % tag)
        assert sha(release.read_bytes()) == manifest['disk_sha256'], 'release D64 is not the build of ' + str(build)
        assert sha((build / 'boot-packed.prg').read_bytes())
        for row in manifest['files']:
            assert sha((build / row['packed_file']).read_bytes()) == row['packed_sha256'], row['packed_file']
        out = OUT / tag
        out.mkdir(exist_ok=True)
        # Unchanged rebuild must reproduce the released image exactly.
        check = make_d64(build, manifest, {}, out / 'rebuild-check.d64', log)
        assert sha(check) == manifest['disk_sha256'], 'disk layout step does not reproduce the release'
        (out / 'rebuild-check.d64').unlink()
        # New frontend.
        text = (HERE / 'frontend.asm').read_text()
        text = (text.replace('"KIT_INC"', '"%s"' % (kit_out / 'trainer-menu.inc').as_posix())
                    .replace('"KIT_BIN"', '"%s"' % (kit_out / 'trainer-menu.bin').as_posix())
                    .replace('"DOCS_SRC"', '"%s"' % docs.as_posix()))
        source = out / 'frontend.asm'
        source.write_text(text)
        raw = out / 'frontend.prg'
        run([ACME, '-f', 'cbm', '-DREGION_NTSC=' + str(int(video == 'ntsc')), '-DFRONT_SCREEN=52224',
             '-o', raw, '--labeldump', out / 'frontend-labels.txt', source], log)
        front = labels(out / 'frontend-labels.txt')
        data = raw.read_bytes()
        assert data[:2] == b'\x00\x20' and data[2] == 0x4c
        assert front['trainer_options'] == 0x2003 and front['trainer_master'] == 0x200a
        packed = out / 'frontend.lz'
        run([DALI, '-o', packed, raw], log)
        dali_proof(packed, raw)
        replace = {15: packed}
        if args.word_key:
            replace[16] = word_key_trainer(build, manifest, out, log)
        d64 = out / ('FlimbosQuest-Ultimate-Krill-%s-%s.d64' % (tag, suffix))
        d81 = out / ('FlimbosQuest-Ultimate-Krill-%s-%s.d81' % (tag, suffix))
        image = make_d64(build, manifest, replace, d64, log)
        image81 = make_d81(build, manifest, replace, d81, log)
        result['videos'][video] = dict(
            base_release=release.relative_to(ROOT).as_posix(), base_sha256=manifest['disk_sha256'],
            unchanged_rebuild_reproduces_release=True,
            frontend_raw_sha256=sha(data), frontend_end='$%04x' % front['menu_end'],
            frontend_packed_bytes=packed.stat().st_size, frontend_packed_sha256=sha(packed.read_bytes()),
            dali_byte_proof=True,
            d64=d64.relative_to(ROOT).as_posix(), d64_sha256=sha(image),
            d81=d81.relative_to(ROOT).as_posix(), d81_sha256=sha(image81),
            replaced_files=sorted(replace), other_files='byte-identical to ' + build.relative_to(ROOT).as_posix())
        print(video, 'frontend end $%04x' % front['menu_end'], 'packed', packed.stat().st_size, sha(image)[:16])
    (OUT / 'manifest.json').write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
