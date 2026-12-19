"""Independent read-only DOS/BAM/Bitfire payload audit of the finished game D64.

Bitfire table/physical stream interpretation is based on the pinned d64write
source, not its build log. Every reconstructed PRG is compared with host bytes.
"""
from pathlib import Path
import argparse
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def sector_count(track):
    assert 1 <= track <= 35, ('track', track)
    return 21 if track <= 17 else 19 if track <= 24 else 18 if track <= 30 else 17


def sector(image, track, number):
    assert 0 <= number < sector_count(track), ('sector', track, number)
    start = (sum(sector_count(t) for t in range(1, track))+number)*256
    return image[start:start+256]


def bam_used(bam, track, number):
    offset = 4*track+1+(number >> 3)
    return not bool(bam[offset] & (1 << (number & 7)))


def bitfire_order():
    # Within each track the physical stream visits interleave residues in order.
    # Each next track starts at sector0; track18 is reserved for DOS/metadata.
    result = []
    for track in range(1, 36):
        if track == 18:
            continue
        interleave = 4 if track <= 17 else 3
        for residue in range(interleave):
            result += [(track, number) for number in range(residue, sector_count(track), interleave)]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--disk', type=Path, default=ROOT/'Dist/FlimbosQuest-Bitfire-Dali.d64')
    parser.add_argument('--out', type=Path, default=ROOT/'Analysis/bitfire-disk-audit.json')
    parser.add_argument('--manifest', type=Path, default=ROOT/'Build/Game/manifest.json')
    args = parser.parse_args()
    args.disk = args.disk.resolve()
    args.out = args.out.resolve()
    image = args.disk.read_bytes()
    assert len(image) == 174848, 'Not a standard35-track D64'
    manifest_path = args.manifest.resolve()
    build_folder = manifest_path.parent
    manifest = json.loads(manifest_path.read_text())
    assert sha(image) == manifest['disk_sha256'], 'Build manifest disk hash differs'
    bam = sector(image, 18, 0)
    header_check = None
    if 'disk_header' in manifest:
        header = manifest['disk_header']
        assert bam[0x90:0xa0].hex() == header['petscii_name_hex']
        assert bam[0xa2:0xa4].hex() == header['petscii_id_hex']
        assert bam[0x90:0xa0].rstrip(b'\xa0') == header['name'].encode('ascii')
        assert bam[0xa2:0xa4] == header['id'].encode('ascii')
        assert not any(0xc1 <= value <= 0xda for value in bam[0x90:0xa4])
        header_check = dict(name=header['name'], id=header['id'],
                            petscii_name_hex=bam[0x90:0xa0].hex(),
                            normal_basic_charset_readable=True)
    bam_checks = []
    all_used = set()
    for track in range(1, 36):
        used = [(track, number) for number in range(sector_count(track)) if bam_used(bam, track, number)]
        free = sector_count(track)-len(used)
        assert bam[4*track] == free, ('BAM free count differs', track)
        bam_checks.append(dict(track=track, sectors=sector_count(track), allocated=len(used), free=free))
        all_used.update(used)

    # Traverse public DOS directory and every file chain with cycle/ownership checks.
    directory_sectors = []
    chain_owners = {(18, 0): 'BAM'}
    directory = []
    track, number = bam[:2]
    while track:
        address = (track, number)
        assert address not in chain_owners, ('Directory cycle/overlap', address)
        assert address in all_used, ('Directory marked free', address)
        directory_sectors.append(list(address))
        chain_owners[address] = 'DOS directory'
        block = sector(image, track, number)
        for at in range(2, 256, 32):
            if not block[at] & 7:
                continue
            name_raw = block[at+3:at+19].rstrip(b'\xa0')
            name = ''.join(chr(b & 127) if 193 <= b <= 218 else chr(b) for b in name_raw)
            nt, ns = block[at+1:at+3]
            data = bytearray()
            blocks = []
            while nt:
                address = (nt, ns)
                assert address not in chain_owners, ('DOS cycle/overlap', name, address)
                assert address in all_used, ('DOS file sector marked free', name, address)
                chain_owners[address] = name
                blocks.append(list(address))
                chunk = sector(image, nt, ns)
                if chunk[0] == 0:
                    assert 1 <= chunk[1] <= 255, 'Invalid last-sector byte count'
                    data += chunk[2:chunk[1]+1]
                else:
                    data += chunk[2:]
                nt, ns = chunk[:2]
            assert int.from_bytes(block[at+28:at+30], 'little') == len(blocks), 'DOS directory block count differs'
            expected = (build_folder/'boot-packed.prg').read_bytes()
            assert bytes(data) == expected, 'DOS boot chain differs from boot-packed.prg'
            directory.append(dict(name=name, petscii_name_hex=name_raw.hex(), type=block[at],
                                  bytes=len(data), sha256=sha(data), byte_exact_host_boot=True,
                                  sectors=blocks))
        track, number = block[:2]
    assert len(directory) == 1, 'Expected exactly one public DOS boot file'

    # Decode Bitfire metadata table. Columns are load-low, load-high-minus-one,
    # length-low-minus-one and length-high-minus-one. Entries0..62 are in18/18.
    metadata_address = (18, 18)
    assert metadata_address not in chain_owners, 'Bitfire table overlaps DOS data'
    assert metadata_address in all_used, 'Bitfire table marked free'
    chain_owners[metadata_address] = 'Bitfire table'
    table = sector(image, *metadata_address)
    file_count = len(manifest['files'])
    assert 1 <= file_count <= 63
    for index in range(file_count, 63):
        assert not any(table[4+index+column*63] for column in range(4)), 'Unexpected extra Bitfire entry'
    order = bitfire_order()
    first_track, initial_ordinal, initial_offset, side = table[:4]
    assert side & 0xf0 == 0xf0, 'Invalid encoded Bitfire side marker'
    assert initial_ordinal < sector_count(first_track)
    track_order = [address for address in order if address[0] == first_track]
    first = order.index(track_order[initial_ordinal])
    cursor = first*256+initial_offset
    stream = b''.join(sector(image, *address) for address in order)
    stream_used = set()
    files = []
    for item in manifest['files']:
        index = item['index']
        load = table[4+index] | (((table[4+index+63]+1) & 255) << 8)
        length = (table[4+index+126] | (table[4+index+189] << 8))+1
        payload = stream[cursor:cursor+length]
        addresses = order[cursor//256:(cursor+length-1)//256+1]
        for address in addresses:
            assert address in all_used, ('Bitfire data marked free', index, address)
            assert address not in chain_owners, ('Bitfire data overlaps DOS/metadata', index, address)
            stream_used.add(address)
        reconstructed = load.to_bytes(2, 'little')+payload
        host = (build_folder/item['packed_file']).read_bytes()
        assert reconstructed == host, ('Bitfire file bytes differ', index, item['packed_file'])
        assert sha(host) == item['packed_sha256'], ('Host packed hash differs from manifest', index)
        files.append(dict(index=index, file=item['packed_file'], load_address=load,
                          length=length, stream_offset=cursor,
                          first_sector=list(addresses[0]), first_byte_offset=cursor % 256,
                          last_sector=list(addresses[-1]), touched_sector_count=len(addresses),
                          sha256=sha(reconstructed), byte_exact_host_file=True))
        cursor += length
    # Partial sectors may be shared by adjacent resources; their byte ranges are
    # disjoint by construction and the full combined stream was independently read.
    owned = set(chain_owners) | stream_used
    unexpected = sorted(all_used-owned)
    assert not unexpected, ('Allocated sectors unaccounted for', unexpected)
    assert len(owned) == len(all_used)

    originals = []
    provenance = json.loads((ROOT/'Original/provenance.json').read_text(encoding='utf-8-sig'))
    for item in provenance['files']:
        path = ROOT/'Original'/item['file']
        actual = path.read_bytes()
        assert sha(actual) == item['sha256'], ('Original changed', item['file'])
        assert len(actual) == item['size_bytes']
        originals.append(dict(file=item['file'], size=len(actual), sha256=sha(actual), unchanged=True))
    assert args.disk.read_bytes() == image, 'Disk changed during audit'
    report = dict(status='pass', scope='Read-only disk structure and exact packed-byte verification; native execution is separate',
                  disk=str(args.disk.relative_to(ROOT)), disk_bytes=len(image), disk_sha256=sha(image),
                  writer_source='tools/vendor/bitfire/source/d64write/d64write.c',
                  writer_source_sha256=sha((ROOT/'tools/vendor/bitfire/source/d64write/d64write.c').read_bytes()),
                  build_manifest_sha256=sha(manifest_path.read_bytes()),
                  standard_35_track=True, bam_track_checks=bam_checks,
                  disk_header=header_check,
                  allocated_sectors=len(all_used), free_sectors_total=683-len(all_used),
                  dos_directory_sectors=directory_sectors, dos_files=directory,
                  bitfire_metadata=dict(track=18, sector=18, first_track=first_track,
                                        initial_ordinal=initial_ordinal, initial_byte_offset=initial_offset,
                                        side_encoded_byte=side, side_number=(side & 15)+1),
                  bitfire_files=files, bitfire_data_sectors=len(stream_used),
                  all_bitfire_files_byte_exact=True, no_dos_bitfire_sector_overlap=True,
                  no_bam_count_errors=True, no_unaccounted_allocations=True,
                  original_inputs=originals, original_inputs_unchanged=True,
                  disk_unchanged_by_audit=True)
    args.out.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({key: report[key] for key in ('status', 'disk_sha256', 'allocated_sectors', 'free_sectors_total',
                                                  'bitfire_data_sectors', 'all_bitfire_files_byte_exact', 'original_inputs_unchanged')}, indent=2))


if __name__ == '__main__':
    main()
