"""Build the original-derived game with Krill, matching bundled Dali and DOS files."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess
from py65.devices.mpu6502 import MPU
from ntsc_patches import build_support

ROOT = Path(__file__).resolve().parents[1]
ACME = Path(r'C:\C64\Tools\Assembler\acme0.95.6win\acme\acme.exe')
C1541 = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\c1541.exe')
DALI = ROOT / 'Build/KrillTools/dali-krill-r194.exe'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def labels(path):
    return {name: int(value, 16) for name, value in re.findall(
        r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)', path.read_text(), re.M | re.I)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--video', choices=('pal', 'ntsc'), default='pal')
    parser.add_argument('--disk', type=Path)
    parser.add_argument('--reuse-proof', action='store_true', help='Reuse a frozen byte proof only for identical packed/raw bytes and decoder')
    args = parser.parse_args()
    out = ROOT / ('Build/Krill-' + args.video.upper())
    disk = (args.disk or ROOT / ('Dist/FlimbosQuest-Krill-' + args.video.upper() + '.d64')).resolve()
    assert disk.parent == (ROOT / 'Dist').resolve() and disk.suffix.lower() == '.d64'
    out.mkdir(exist_ok=True)
    previous = {}
    proof_cache = None
    if args.reuse_proof and (out / 'manifest.json').exists():
        previous_raw = (out / 'manifest.json').read_bytes()
        previous = json.loads(previous_raw)
        cache_folder = ROOT / 'Analysis/KrillProofCache'
        cache_folder.mkdir(exist_ok=True)
        proof_cache = cache_folder / (sha(previous_raw) + '.json')
        if proof_cache.exists():
            assert proof_cache.read_bytes() == previous_raw
        else:
            proof_cache.write_bytes(previous_raw)
    asm_inputs = out / 'asm-input'
    asm_inputs.mkdir(exist_ok=True)
    source_inputs = {p.relative_to(ROOT).as_posix(): sha(p.read_bytes())
                     for p in (ROOT / 'Source').iterdir() if p.is_file()}
    for relative in ('tools/build_krill_game.py', 'tools/ntsc_patches.py',
                     'tools/build_loader.py', 'tools/build_krill_dali.py',
                     'Build/KrillPrimary/loader-c64.prg', 'Build/KrillPrimary/install-c64.prg',
                     'Build/KrillStory/loader-c64.prg', 'Build/KrillProofLow/loader-c64.prg',
                     'Build/KrillNativeGame/loader-c64.prg', 'Build/KrillFallbackSwap/loader-c64.prg',
                     'Build/KrillTools/dali-krill-r194.exe', 'tools/vendor/dali035/bin/dali035.exe'):
        source_inputs[relative] = sha((ROOT / relative).read_bytes())
    if proof_cache:
        source_inputs[proof_cache.relative_to(ROOT).as_posix()] = sha(proof_cache.read_bytes())
    log = []

    def run(command):
        process = subprocess.run([str(a) for a in command], cwd=ROOT, capture_output=True)
        log.append(subprocess.list2cmdline([str(a) for a in command]) + '\n' +
                   process.stdout.decode(errors='replace') + process.stderr.decode(errors='replace'))
        (out / 'build.log').write_text('\n'.join(log), encoding='utf-8')
        assert process.returncode == 0, 'Build failed: ' + str(command[0]) + '; see ' + str(out / 'build.log')

    def assemble(source, name, defines=()):
        text = (ROOT / source).read_text().replace('Build/KrillGame/', out.relative_to(ROOT).as_posix() + '/')
        generated = asm_inputs / Path(source).name
        generated.write_text(text)
        run([ACME, '-f', 'cbm', '-DREGION_NTSC=' + str(int(args.video == 'ntsc')),
             '-DFRONT_SCREEN=52224', '-DTRAINER_BASE=448', '-DNTSC_HIGH_ADDR=20480',
             *['-D' + item for item in defines],
             '-o', out / (name + '.prg'), '--labeldump', out / (name + '-labels.txt'), generated])

    assemble('Source/trainer-menu.asm', 'frontend')
    assemble('Source/trainer-engine.asm', 'trainer-engine')
    trainer = labels(out / 'trainer-engine-labels.txt')
    assert trainer['trainer_hook'] == 0x01c0 and trainer['trainer_low_end'] == 0x02a7
    low_size = trainer['trainer_low_end'] - 0x01c0
    engine = (out / 'trainer-engine.prg').read_bytes()
    (out / 'trainer-low.prg').write_bytes(engine[:2 + low_size])
    (out / 'trainer-staged.prg').write_bytes(b'\x08\x06' + engine[2:2 + low_size])
    helper = engine[2 + low_size:]
    assert len(helper) == trainer['trainer_helper_end'] - 0x7879
    (out / 'trainer-labels.inc').write_text(''.join('%s = $%04x\n' % row for row in trainer.items()))
    assemble('Source/krill-early.asm', 'early')
    early = labels(out / 'early-labels.txt')
    (out / 'early-labels.inc').write_text(''.join('%s = $%04x\n' % row for row in early.items()))
    for source, name in [('Source/krill-irq.asm', 'irq-bridge'),
                         ('Source/krill-story-load.asm', 'story-loader'),
                         ('Source/krill-story-poll.asm', 'story-exit'),
                         ('Source/krill-story-exit.asm', 'story-return')]:
        assemble(source, name)
    assemble('Source/krill-irq.asm', 'fallback-irq', ('KRILL_IRQ_BASE=30592',))
    assemble('Source/krill-fallback-ram-irq.asm', 'fallback-ram-irq')
    assemble('Source/krill-fallback-sprite-mask.asm', 'fallback-sprite-mask')
    (out / 'fallback-ram-irq-labels.inc').write_text(''.join('%s = $%04x\n' % row for row in labels(out / 'fallback-ram-irq-labels.txt').items()))
    assemble('Source/krill-native-driver.asm', 'native-driver')
    assemble('Source/krill-native-wrapper.asm', 'native-wrapper')
    assemble('Source/krill-fallback-driver.asm', 'fallback-driver')
    story_symbols = labels(out / 'story-exit-labels.txt')
    (out / 'fallback-core.prg').write_bytes((ROOT / 'Build/KrillFallbackSwap/loader-c64.prg').read_bytes())
    primary = bytearray(0x400)
    raw = (ROOT / 'Build/KrillPrimary/loader-c64.prg').read_bytes()
    assert int.from_bytes(raw[:2], 'little') == 0xc800 and len(raw) - 2 <= 0x380
    primary[:len(raw) - 2] = raw[2:]
    irq = (out / 'irq-bridge.prg').read_bytes()
    primary[0x380:0x380 + len(irq) - 2] = irq[2:]
    temporary = (ROOT / 'Build/KrillStory/loader-c64.prg').read_bytes()
    assert int.from_bytes(temporary[:2], 'little') == 0x0400 and len(temporary) - 2 <= 0x400
    shadow = (bytes(primary) + (out / 'early.prg').read_bytes()[2:] +
              temporary[2:].ljust(0x400, b'\0') + bytes(0x100) +
              (out / 'story-return.prg').read_bytes()[2:].ljust(0x100, b'\0') +
              (out / 'story-loader.prg').read_bytes()[2:].ljust(0x100, b'\0'))
    assert len(shadow) == 0xd00
    (out / 'shadow-image.bin').write_bytes(shadow)
    assemble('Source/krill-boot.asm', 'boot')
    # The bootstrap is self-contained. Its SFX is not a runtime file format.
    run([ROOT / 'tools/vendor/dali035/bin/dali035.exe', '--sfx', '$080d',
         '--01', '$37', '-o', out / 'boot-packed.prg', out / 'boot.prg'])
    assert (out / 'boot-packed.prg').read_bytes()[6] == 0x9e, 'Bootstrap SFX must retain its BASIC SYS stub'
    support = build_support(out, assemble, args.video, high_address=0x5000)
    files, patches = [], []
    base = json.loads((ROOT / 'Build/Game/manifest.json').read_text())
    for row in base['files']:
        data = bytearray((ROOT / 'Build/Game' / row['source']).read_bytes())
        assert sha(data) == row['patched_sha256']
        origin = int.from_bytes(data[:2], 'little')

        def patch(address, before, after, reason):
            at = address - origin + 2
            assert data[at:at + len(before)] == before, (row['source'], hex(address), reason)
            assert len(before) == len(after)
            data[at:at + len(after)] = after
            patches.append(dict(source=row['source'], address=address, before=before.hex(), after=after.hex(), reason=reason))

        for change in support['patches']:
            address = change['address']
            if change['resource_id'] == row['resource_id'] and origin <= address < origin + len(data) - 2:
                patch(address, bytes.fromhex(change['before']), bytes.fromhex(change['after']), change['reason'])
        if row['resource_id'] == 7:
            for address in (0x90ab, 0x96d7, 0x970e):
                patch(address, b'\xfc', b'\x00', 'Keep IEC output latches released during ending VIC-bank changes, so Krill can reload world0')
        if row['resource_id'] == 0x13:
            for address in (0x16f6,0x1ada,0x1b71,0x1dc0,0x21d8):
                assert data[address-origin+2]==0xd0, ('Sprite DMA patch guard',hex(address))
            if args.video == 'ntsc':
                original = (ROOT / 'Analysis/Resources' / row['source']).read_bytes()
                before = original[0x5000 - origin + 2:0x5040 - origin + 2]
                patch(0x5000, before, (out / 'ntsc-high.prg').read_bytes()[2:],
                      'Reclaim unused original parallel receiver entry for NTSC timing, preserving all KERNAL vectors')
            patch(0x15c4, bytes.fromhex('a531d0'), b'\x4c' + trainer['trainer_hook'].to_bytes(2, 'little'), 'Relocated independent trainer runtime')
            at = 0x7660 - origin + 2
            retired = bytearray(0x2a0)
            driver = (out / 'native-driver.prg').read_bytes()[2:]
            retired[:len(driver)] = driver
            if args.video == 'ntsc':
                patch(0x2a6f, bytes.fromhex('4c7e76'), bytes.fromhex('4c6f78'), 'Move regional SFX gate beside the native Krill decoder')
            retired[0x219:0x219 + len(helper)] = helper
            data[at:at + len(retired)] = retired
            patches.append(dict(source=row['source'], address=0x7660, reason='Retire Bitfire resident; install Krill entry, regional gates and trainer helper', bytes=len(retired)))
        elif row['resource_id'] == 0x11:
            patch(0x60b4, bytes.fromhex('20a3fd'), b'\x20' + story_symbols['story_keyboard_setup'].to_bytes(2, 'little'), 'Set up story keyboard from the surviving low poll bridge, preserving installed IEC state')
        raw = out / row['source']
        raw.write_bytes(data)
        files.append(dict(index=row['index'], resource_id=row['resource_id'], source=raw.name,
                          source_sha256=row['source_sha256'], patched_sha256=sha(data), packing='dali'))
    for index, filename, role, packing in [
        (15, 'frontend.prg', 'trainer and complete guide', 'dali'),
        (16, 'trainer-staged.prg', 'low trainer staging', 'raw'),
        (18, 'story-exit.prg', 'story poll', 'raw'),
        (21, 'native-driver.prg', 'native gameplay driver', 'raw'),
        (22, 'fallback-driver.prg', 'fallback gameplay driver', 'raw'),
        (23, 'native-wrapper.prg', 'temporary native context wrapper', 'dali'),
        (24, 'fallback-core.prg', 'temporary fallback decoder', 'raw')]:
        files.append(dict(index=index, resource_id=None, source=filename, role=role,
                          patched_sha256=sha((out / filename).read_bytes()), packing=packing))
    for index, filename in ([(19, 'ntsc-high.prg'), (20, 'ntsc-low.prg')] if args.video == 'ntsc' else []):
        files.append(dict(index=index, resource_id=None, source=filename, packing='raw',
                          patched_sha256=sha((out / filename).read_bytes())))
    files.sort(key=lambda row: row['index'])
    proof = (ROOT / 'Build/KrillProofLow/loader-c64.prg').read_bytes()
    proof_symbols = labels(ROOT / 'Build/KrillProofLow/loadersymbols-c64.inc')
    for row in files:
        raw = out / row['source']
        packed = raw if row['packing'] == 'raw' else raw.with_suffix('.lz')
        if row['packing'] == 'dali':
            run([DALI, '-o', packed, raw])
            cached = next((old for old in previous.get('files', []) if old['index'] == row['index']), {})
            can_reuse = bool(args.reuse_proof and proof_cache and
                             cached.get('emitted_krill_memdecomp_byte_exact') and
                             cached.get('patched_sha256') == sha(raw.read_bytes()) and
                             cached.get('packed_sha256') == sha(packed.read_bytes()) and
                             previous.get('source_inputs', {}).get('Build/KrillProofLow/loader-c64.prg') == sha(proof) and
                             previous.get('source_inputs', {}).get('Build/KrillTools/dali-krill-r194.exe') == sha(DALI.read_bytes()))
            if can_reuse:
                row['byte_proof_reused_from'] = proof_cache.relative_to(ROOT).as_posix()
            else:
                cpu = MPU()
                cpu.memory[0x400:0x400 + len(proof) - 2] = proof[2:]
                compressed = packed.read_bytes()
                start = int.from_bytes(compressed[:2], 'little')
                cpu.memory[start:start + len(compressed) - 2] = compressed[2:]
                entry = proof_symbols['memdecomp']
                cpu.memory[0x0300:0x0304] = [0x20, entry & 255, entry >> 8, 0]
                cpu.pc, cpu.x, cpu.y = 0x0300, start & 255, start >> 8
                for steps in range(3000000):
                    cpu.step()
                    if cpu.pc == 0x0303:
                        break
                else:
                    raise AssertionError(('Dali proof did not return', raw.name, hex(cpu.pc)))
                original = raw.read_bytes()
                destination = int.from_bytes(original[:2], 'little')
                assert bytes(cpu.memory[destination:destination + len(original) - 2]) == original[2:], raw.name
            row['emitted_krill_memdecomp_byte_exact'] = True
        row.update(dos_name='F' + chr(65 + row['index']), packed_file=packed.name,
                   packed_sha256=sha(packed.read_bytes()), packed_bytes=packed.stat().st_size)
    assert not disk.exists(), 'Use a fresh candidate name or preserve/remove its previous candidate explicitly'
    run([C1541, '-format', 'flimbo ultimate,fu', 'd64', disk])
    command = [C1541, '-attach', disk, '-write', out / 'boot-packed.prg', 'START']
    for row in files:
        command += ['-write', out / row['packed_file'], row['dos_name']]
    run(command)
    image = bytearray(disk.read_bytes())
    bam = 17 * 21 * 256
    image[bam + 0x90:bam + 0xa0] = b'FLIMBO ULTIMATE'.ljust(16, b'\xa0')
    image[bam + 0xa2:bam + 0xa4] = b'FU'
    # c1541's command-line PETSCII conversion is explicit here, independent of
    # the host console character set. Names are normal unshifted PETSCII.
    track, sector, names = 18, 1, ['START'] + [row['dos_name'] for row in files]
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
    assert all(sha((ROOT / path).read_bytes()) == expected for path, expected in source_inputs.items())
    result = dict(status='built; native and fallback qualification pending', original_only=True,
                  loader='Krill r194 with author fixes; native and KERNAL fallback',
                  video_standard=args.video, disk=disk.relative_to(ROOT).as_posix(),
                  disk_sha256=sha(image), files=files, patches=patches, source_inputs=source_inputs,
                  trainer_symbols=trainer, regional_support=support,
                  frontend_screen=0xcc00, primary_resident=[0xc800, 0xcb66],
                  kernal_irq_bridge=0xcb80, game_adapter=0x7660, load_return=0x7638,
                  late_wrapper=0xca00, temporary_context=[0xce00, 0xcfde],
                  loader_zero_page=[0x6d, 0x80],
                  native_driver=[0x7660, 0x7879], fallback_irq_bridge=0x7780,
                  fallback_swap=[0xca00, 0xcd66], original_stack_preserved=True,
                  runtime_patch_sites=json.loads((ROOT / 'Build/Regional-PAL/manifest.json').read_text())['runtime_patch_sites'])
    result['toolchain'] = {name: dict(path=str(path), sha256=sha(path.read_bytes())) for name, path in
                           [('acme', ACME), ('c1541', C1541), ('runtime_dali', DALI),
                            ('bootstrap_dali', ROOT / 'tools/vendor/dali035/bin/dali035.exe')]}
    (out / 'manifest.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('status', 'disk', 'disk_sha256', 'loader')}, indent=2))


if __name__ == '__main__':
    main()
