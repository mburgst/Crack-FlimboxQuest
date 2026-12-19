"""Independent standard-DOS chain/BAM and byte audit for the Krill game disks."""
from pathlib import Path
import argparse
import hashlib
import json
from verify_game_disk import sector, sector_count, bam_used

ROOT = Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    build = args.manifest.resolve().parent
    disk = ROOT / manifest['disk']
    image = disk.read_bytes()
    assert len(image) == 174848 and sha(image) == manifest['disk_sha256']
    bam = sector(image, 18, 0)
    assert bam[0x90:0xa0] == b'FLIMBO ULTIMATE'.ljust(16, b'\xa0')
    assert bam[0xa2:0xa4] == b'FU'
    allocated = {(t, s) for t in range(1, 36) for s in range(sector_count(t)) if bam_used(bam, t, s)}
    for track in range(1, 36):
        assert bam[4 * track] == sector_count(track) - sum(t == track for t, _ in allocated)
    expected = {'START': (build / 'boot-packed.prg').read_bytes()}
    boot = expected['START']
    assert boot[:2] == b'\x01\x08' and boot[6] == 0x9e, 'Boot must include an executable BASIC SYS stub'
    for row in manifest['files']:
        raw = (build / row['packed_file']).read_bytes()
        assert sha(raw) == row['packed_sha256']
        expected[row['dos_name']] = raw
    owned, files, track, number = {(18, 0)}, [], bam[0], bam[1]
    while track:
        address = (track, number)
        assert address in allocated and address not in owned
        owned.add(address)
        directory = sector(image, *address)
        for at in range(2, 256, 32):
            if not directory[at] & 7:
                continue
            assert directory[at] == 0x82
            name_bytes = directory[at + 3:at + 19].rstrip(b'\xa0')
            assert all(32 <= value <= 90 for value in name_bytes)
            name = name_bytes.decode('ascii')
            assert name in expected and name not in [row['name'] for row in files]
            payload, chain, nt, ns = bytearray(), [], directory[at + 1], directory[at + 2]
            while nt:
                address = (nt, ns)
                assert address in allocated and address not in owned, (name, address)
                owned.add(address)
                chain.append(list(address))
                block = sector(image, *address)
                if block[0]:
                    payload += block[2:]
                else:
                    assert 1 <= block[1] <= 255
                    payload += block[2:block[1] + 1]
                nt, ns = block[:2]
            assert int.from_bytes(directory[at + 28:at + 30], 'little') == len(chain)
            assert bytes(payload) == expected[name], name
            files.append(dict(name=name, bytes=len(payload), sha256=sha(payload),
                              standard_dos_chain_byte_exact=True, sectors=chain))
        track, number = directory[:2]
    assert set(row['name'] for row in files) == set(expected)
    assert files[0]['name'] == 'START' and owned == allocated
    assert all(sha((ROOT / path).read_bytes()) == expected_sha for path, expected_sha in manifest['source_inputs'].items())
    provenance = json.loads((ROOT / 'Original/provenance.json').read_text(encoding='utf-8-sig'))
    for row in provenance['files']:
        assert sha((ROOT / 'Original' / row['file']).read_bytes()) == row['sha256']
    result = dict(status='pass', disk=manifest['disk'], disk_sha256=sha(image),
                  build_manifest_sha256=sha(args.manifest.read_bytes()),
                  standard_dos_only=True, all_files_byte_exact=True,
                  all_allocations_accounted_for=True, bam_counts_correct=True,
                  directory_header_readable=True, disk_header='FLIMBO ULTIMATE',
                  disk_id='FU', file_count=len(files), free_sectors_total=683 - len(allocated),
                  files=files, original_inputs_unchanged=True, build_inputs_unchanged=True)
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({key: result[key] for key in ('status', 'disk_sha256', 'file_count', 'standard_dos_only', 'all_files_byte_exact')}, indent=2))


if __name__ == '__main__':
    main()
