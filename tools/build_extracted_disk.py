"""Build and verify a standard-DOS D64 archive of original-derived Dali resources.

This produces a DATA ARCHIVE, not a playable conversion. No game patches or
replacement fastloader are installed by this builder.
"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import subprocess
from py65.devices.mpu6502 import MPU

ROOT = Path(__file__).resolve().parents[1]
PACKER = ROOT/'tools/vendor/dali035/bin/dali035.exe'
ACME = Path(r'C:\C64\Tools\acme\acme.exe')
C1541 = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\c1541.exe')
VENDOR = ROOT/'tools/vendor/dali035'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify_dali(source, packed, depacker):
    expected = source.read_bytes()
    data = packed.read_bytes()
    target = int.from_bytes(expected[:2], 'little')
    load = int.from_bytes(data[:2], 'little')
    assert data[2:4] == expected[:2], ('destination header', packed.name)
    assert load >= 0x0800 and load+len(data)-2 <= 65536
    cpu = MPU()
    cpu.memory[0x0300:0x0300+len(depacker)] = depacker
    cpu.memory[load:load+len(data)-2] = data[2:]
    cpu.memory[0xf1:0xf3] = list(expected[:2])
    pointer = load+2
    cpu.x, cpu.a, cpu.pc = pointer & 255, pointer >> 8, 0x0300
    cpu.stPushWord(0x01ff)  # RTS to $0200, outside all resource targets.
    for steps in range(6000000):
        if cpu.pc == 0x0200:
            break
        op = cpu.memory[cpu.pc]
        if op == 0xa7:
            value = cpu.memory[cpu.memory[cpu.pc+1]]
            cpu.a = cpu.x = value
            cpu.FlagsNZ(value)
            cpu.pc += 2
        else:
            assert cpu.cycletime[op], (packed.name, hex(cpu.pc), hex(op))
            cpu.step()
    else:
        raise AssertionError('Dali instruction limit: '+packed.name)
    actual = bytes(cpu.memory[target:target+len(expected)-2])
    assert actual == expected[2:], 'Dali output differs: '+packed.name
    return dict(byte_exact=True, instructions=steps, packed_load_address=load,
                destination=target, payload_size=len(actual), payload_sha256=sha(actual))


def verify_disk(disk, wanted):
    from resources import sector
    image = disk.read_bytes()
    assert len(image) == 174848, 'Expected a standard 35-track D64 without errors'
    track, number = 18, 1
    found = {}
    while track:
        block = sector(image, track, number)
        for at in range(2, 256, 32):
            if block[at] & 7:
                name = block[at+3:at+19].rstrip(b'\xa0').decode('ascii')
                nt, ns = block[at+1:at+3]
                payload = bytearray()
                seen = set()
                while nt:
                    assert (nt, ns) not in seen
                    seen.add((nt, ns))
                    chunk = sector(image, nt, ns)
                    payload += chunk[2:] if chunk[0] else chunk[2:chunk[1]+1]
                    nt, ns = chunk[:2]
                found[name] = bytes(payload)
        track, number = block[:2]
    assert set(found) == set(wanted), (sorted(found), sorted(wanted))
    for name, data in found.items():
        assert data == wanted[name], 'D64 extraction mismatch: '+name
    bam = sector(image, 18, 0)
    free = sum(bam[4+4*(track-1)] for track in range(1, 36) if track != 18)
    return dict(files=len(found), all_disk_files_byte_exact=True,
                standard_35_track_bytes=len(image), free_blocks=free,
                disk_sha256=sha(image))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reuse-packed', action='store_true', help='Reuse existing packed files only after byte-exact decompression verification')
    args = parser.parse_args()
    resources = ROOT/'Analysis/Resources'
    build = ROOT/'Build/Extracted'
    dist = ROOT/'Dist'
    build.mkdir(parents=True, exist_ok=True)
    dist.mkdir(parents=True, exist_ok=True)
    disk = dist/'FlimbosQuest-Extracted-Dali.d64'
    if disk.exists() and (build/'manifest.json').exists():
        previous = json.loads((build/'manifest.json').read_text())
        if previous['disk_verification']['files'] == 15:
            backup = build/'previous-evidence-15-files'
            backup.mkdir(exist_ok=True)
            for source in (disk, build/'manifest.json', dist/'FlimbosQuest-Extracted-Dali-README.txt'):
                target = backup/source.name
                if target.exists():
                    assert target.read_bytes() == source.read_bytes(), 'Earlier evidence copy differs; refusing overwrite'
                else:
                    shutil.copyfile(source, target)
    report = json.loads((resources/'resources.json').read_text())
    assert len(report['resources']) == 12
    assert all('depack_ranges' in item and 'depack_error' not in item for item in report['resources'])
    binary = build/'dali-depacker-0300.bin'
    subprocess.run([str(ACME), '--setpc', '768', '-f', 'plain', '-o', str(binary),
                    str(VENDOR/'dzx0_dali.asm')], check=True, capture_output=True)
    depacker = binary.read_bytes()
    cases, wanted = [], {}
    for item in report['resources']:
        item['outputs'] = []
        for start, end in item['depack_ranges']:
            name = '%02x-%04x-%04x' % (item['id'], start, end-1)
            original = resources/(name+'.prg')
            before = sha(original.read_bytes())
            source = build/(name+'.prg')
            packed = build/(name+'.lz')
            shutil.copyfile(original, source)
            if not args.reuse_packed or not packed.exists():
                result = subprocess.run([str(PACKER), '-o', str(packed), str(source)],
                                        capture_output=True)
                (build/(name+'.packer.log')).write_bytes(result.stdout+result.stderr)
                if result.returncode:
                    raise RuntimeError('Dali failed: '+name)
            checked = verify_dali(source, packed, depacker)
            assert before == sha(original.read_bytes()), 'Source changed'
            dosname = 'R%02X-%04X' % (item['id'], start)
            wanted[dosname] = packed.read_bytes()
            case = dict(resource_id=item['id'], file=packed.name, dos_name=dosname,
                        original_prg_sha256=before, packed_file_sha256=sha(packed.read_bytes()),
                        packed_file_bytes=packed.stat().st_size, dali_verification=checked)
            cases.append(case)
            item['outputs'].append(dict(file=original.name, load_address=start,
                                        end_exclusive=end, payload_size=end-start,
                                        prg_sha256=before, payload_sha256=sha(original.read_bytes()[2:])))
            print(dosname, len(wanted[dosname]), 'bytes verified', flush=True)
    original_dos = []
    dos_source = ROOT/'Analysis/Extracted/flimbos_quest-trailer-audit/files'
    for source_name, destination in [('00--FLIMBO_S_QUEST-.prg', 'ORIG-BOOT'),
                                     ('01-COPYRIGHT_1990.prg', 'ORIG-CORE')]:
        source = dos_source/source_name
        data = source.read_bytes()
        assert len(data) >= 2
        host = build/(destination.lower()+'.prg')
        shutil.copyfile(source, host)
        wanted[destination] = data
        original_dos.append(dict(file=host.name, dos_name=destination,
                                 source=str(source.relative_to(ROOT)), bytes=len(data),
                                 load_address=int.from_bytes(data[:2], 'little'),
                                 sha256=sha(data), unmodified_original_dos_prg=True))
    command = [str(C1541), '-format', 'FLIMBO DATA ONLY,90', 'd64', str(disk)]
    for case in cases:
        # c1541 maps host lowercase letters to normal uppercase PETSCII.
        command += ['-write', str(build/case['file']), case['dos_name'].lower()]
    for original in original_dos:
        command += ['-write', str(build/original['file']), original['dos_name'].lower()]
    command += ['-list']
    result = subprocess.run(command, capture_output=True)
    (build/'c1541.log').write_bytes(result.stdout+result.stderr)
    if result.returncode:
        raise RuntimeError('c1541 failed')
    disk_check = verify_disk(disk, wanted)
    (resources/'resources.json').write_text(json.dumps(report, indent=2)+'\n')
    manifest = dict(status='pass', artifact_type='standard DOS Dali resource data archive; not playable',
                    disk=str(disk.relative_to(ROOT)), disk_verification=disk_check,
                    packer_sha256=sha(PACKER.read_bytes()), depacker_sha256=sha(depacker),
                    resources_manifest_sha256=sha((resources/'resources.json').read_bytes()),
                    unpacked_resource_files=len(cases), packed_resource_files=len(cases),
                    original_dos_files=original_dos, total_disk_files=len(cases)+len(original_dos), cases=cases)
    (build/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    readme = '''Flimbo's Quest original-derived resource archive\n\nThis is a DATA ARCHIVE, not a playable game conversion.\nThe D64 is a normal 35-track CBM DOS disk containing 17 named PRG files:\n15 original resources Dali0.3.5 level-packed with load and target words;\nORIG-BOOT and ORIG-CORE are the two unmodified original DOS PRGs, including\ntheir original load addresses. They retain the original protected bootstrap\nand do not make this D64 playable; the original disk layout is not retained.\nHost-side .prg files in Build/Extracted are fully unpacked original resources\nand the two original DOS files. No trainer, bug fix or replacement fastloader\nis installed here. The separate playable conversion replaces both loaders.\n\nAll15 Dali files were decompressed by the pinned original Dali6510 code\nand compared byte-for-byte against the original extracted payloads.\nAll17 files were independently re-read from the final D64 and matched.\nPrevious15-file archive evidence is retained under\nBuild/Extracted/previous-evidence-15-files.\nSee Build/Extracted/manifest.json, Original/provenance.json and\nAnalysis/loader-static.md for provenance, hashes, ranges and limitations.\n\nDali packer/depacker by Tobias Bindhammer; underlying Salvador by Emmanuel\nMarty. The upstream license is in tools/vendor/dali035/dzx0_dali.asm.\n'''
    (dist/'FlimbosQuest-Extracted-Dali-README.txt').write_text(readme, encoding='utf-8')
    print(json.dumps(disk_check, indent=2))


if __name__ == '__main__':
    main()
