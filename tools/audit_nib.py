"""Losslessly unpack the original NBZ and compare its capture with source G64.

The small LZ decoder below is an altered Python translation of Marcus Geelnard's
LZ_Uncompress algorithm in NIBTools' lz.c (2003-2006). The complete original
source and license are retained in tools/vendor/nibtools/lz.c. NIB track bytes
are not repaired, normalized, remastered, or converted to a new disk format.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
from audit_original import track_records, sector_count

ROOT = Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unpack_nbz(data):
    marker, position = data[0], 1
    output = bytearray()

    def variable():
        nonlocal position
        result = 0
        while True:
            byte = data[position]
            position += 1
            result = (result << 7) | (byte & 127)
            if not byte & 128:
                return result

    while position < len(data):
        byte = data[position]
        position += 1
        if byte != marker:
            output.append(byte)
        elif data[position] == 0:
            output.append(marker)
            position += 1
        else:
            length, offset = variable(), variable()
            if not 0 < offset <= len(output) or len(output)+length > 2000000:
                raise ValueError('Invalid NBZ reference')
            for _ in range(length):
                output.append(output[-offset])
    return bytes(output)


def nib_tracks(raw):
    assert raw[:13] == b'MNIB-1541-RAW'
    assert raw[13] == 3
    result = {}
    for index, at in enumerate(range(16, 256, 2)):
        halftrack, density = raw[at:at+2]
        if not halftrack:
            assert len(raw) == 256+index*8192
            break
        result[halftrack/2] = (density, raw[256+index*8192:256+(index+1)*8192])
        assert len(result[halftrack/2][1]) == 8192
    return result


def g64_tracks(raw):
    assert raw[:8] == b'GCR-1541'
    count = raw[9]
    result = {}
    for index in range(count):
        offset = struct.unpack_from('<I', raw, 12+4*index)[0]
        density = struct.unpack_from('<I', raw, 12+count*4+4*index)[0]
        if offset:
            length = struct.unpack_from('<H', raw, offset)[0]
            result[1+index/2] = (density, raw[offset+2:offset+2+length])
    return result


def analyze_track(track, raw, finite_capture=False):
    records = track_records(raw)
    kinds = dict(Counter(record['kind'] for record in records))
    significant = [record for record in records if record['kind'] != 'other_sync_record']
    sectors = {}
    for index, record in enumerate(significant):
        if (record['kind'] == 'header' and record['checksum_ok'] and record['track'] == track
                and record['sector'] < sector_count(int(track))):
            # NIB is a finite 8192-byte read, usually longer than one physical
            # revolution. Its artificial end must never join to its beginning:
            # doing so can pair a repeated final header with another sector's
            # initial data and invent a checksum-valid conflicting payload.
            if finite_capture and index+1 == len(significant):
                continue
            following = significant[(index+1) % len(significant)]
            if finite_capture and following['bit']+2580 > len(raw)*8:
                continue
            if following['kind'] == 'data' and following['checksum_ok']:
                sectors.setdefault(record['sector'], set()).add(following['_bytes'])
    usable = {key: next(iter(values)) for key, values in sectors.items() if len(values) == 1}
    bits = ''.join(format(byte, '08b') for byte in raw)
    zero_runs = sorted((len(run) for run in bits.split('1') if len(run) >= 3), reverse=True)
    info = dict(bytes=len(raw), sha256=sha(raw), sync_record_kinds=kinds,
                checksum_valid_unambiguous_sectors=sorted(usable),
                runs_of_three_or_more_zero_bits=len(zero_runs),
                largest_zero_bit_runs=zero_runs[:12])
    return info, usable


def negative_control_summary():
    menu = (ROOT/'Analysis/Resources/11-6000-6bff.prg').read_bytes()[2:]
    folders = [ROOT/'Analysis/Preservation/negative-d64-with-errors-01',
               ROOT/'Analysis/Preservation/negative-d64-clean-01',
               ROOT/'Analysis/Native/original-pal-01']
    folders += sorted((ROOT/'Analysis/Preservation').glob('positive-g64-*'))
    cases = []
    for folder in folders:
        path = folder/'boot.json'
        if not path.exists():
            continue
        boot = json.loads(path.read_text())
        samples = []
        for index, sample in enumerate(boot['samples']):
            ram_path = folder/('ram-%02d.bin' % index)
            ram = ram_path.read_bytes()
            samples.append(dict(sample=index, pc=sample['registers']['PC'],
                                ram_sha256=sha(ram), original_menu_exact=ram[0x6000:0x6c00] == menu,
                                screenshot=str((folder/('screen-%02d.png' % index)).relative_to(ROOT))))
        cases.append(dict(folder=str(folder.relative_to(ROOT)), image=boot['image'],
                          image_sha256=boot['sha256'], samples=samples,
                          any_original_menu_exact=any(x['original_menu_exact'] for x in samples),
                          scope='fresh true1541 boot, original CPU code unpatched',
                          infrastructure_only=len(samples) == 0,
                          input_unchanged=boot.get('original_unchanged'), closure=boot.get('closure')))
    diagnostic = ROOT/'Analysis/Extracted/flimbos_quest-trailer-audit/logical-diagnostic-with-errors.d64'
    clean = ROOT/'Analysis/Preservation/logical-clean-no-error-map.d64'
    data = diagnostic.read_bytes()
    assert len(data) == 175531 and clean.read_bytes() == data[:174848]
    report = dict(status='inconclusive: host CPU contention makes fixed wall-clock sampling unsuitable for causal comparison',
                  scope='Negative representation control only, not certification of all protection',
                  controlled_difference='Clean D64 retains all668 valid source sectors and both original DOS PRGs but replaces unavailable physical regions with ordinary zero-filled sectors and omits GCR/weak-bit layout.',
                  diagnostic_sha256=sha(data), clean_d64_sha256=sha(clean.read_bytes()),
                  clean_d64_matches_all_683_diagnostic_sector_bytes=True,
                  checksum_valid_source_sectors_retained=668, source_code_patches=0,
                  observations=['Error-map D64 remained in KERNAL disk search during the bounded samples; this is not an isolated protection failure.',
                                'Both clean D64 and a new G64 positive control sampled original TIMEX initialization at PCs0026/0029 with striped raster output under CPU contention; this does not establish a crash.',
                                'Earlier fresh G64 baselines reached an exact original menu/game, but the fixed24second run is not a matched differential proof.',
                                'Empty-sample G64 retries are monitor startup failures before image execution and excluded from image conclusions.'],
                  required_followup='Once CPU contention clears, use matched fresh G64/cleanD64 checkpoints at01c0 with larger180second wall bounds, record emulated cycles, then checkAC00 if menu passes.',
                  limitations=['Wall-clock bounded observation is not proof that every possible source check was executed.',
                               'A failed D64 boot does not identify a specific weak-bit/key/timing check or prove all physical protection intact.'], cases=cases)
    path = ROOT/'Analysis/Preservation/negative-control.json'
    path.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--nbz', type=Path, default=ROOT/'Original/flimbos_quest[system3_1990].nbz')
    parser.add_argument('--g64', type=Path, default=ROOT/'Original/flimbos_quest[system3_1990].g64')
    parser.add_argument('--nib-out', type=Path, default=ROOT/'Original/flimbos_quest[system3_1990].nib')
    parser.add_argument('--report', type=Path, default=ROOT/'research/nib-audit.json')
    parser.add_argument('--negative-summary-only', action='store_true')
    args = parser.parse_args()
    if args.negative_summary_only:
        print(json.dumps(negative_control_summary(), indent=2))
        return
    nbz, g64 = args.nbz.read_bytes(), args.g64.read_bytes()
    nib = unpack_nbz(nbz)
    if args.nib_out.exists():
        assert args.nib_out.read_bytes() == nib, 'Existing NIB differs; refusing overwrite'
    else:
        args.nib_out.write_bytes(nib)
    nt, gt = nib_tracks(nib), g64_tracks(g64)
    report = dict(status='capture comparison complete; full protection integrity not certified',
                  same_capture_not_independent=True,
                  nbz=dict(file=str(args.nbz.relative_to(ROOT)), bytes=len(nbz), sha256=sha(nbz)),
                  lossless_nib=dict(file=str(args.nib_out.relative_to(ROOT)), bytes=len(nib), sha256=sha(nib),
                                    header_hex=nib[:256].hex(), captured_track_positions=sorted(nt),
                                    nib_version=nib[13], halftrack_flag=nib[15]),
                  g64=dict(file=str(args.g64.relative_to(ROOT)), bytes=len(g64), sha256=sha(g64), track_positions=sorted(gt)),
                  tracks=[], sector_differences=[], only_in_nib=[], only_in_g64=[])
    matched = 0
    for track in sorted(set(nt) | set(gt)):
        item = dict(track=track)
        if track in nt:
            flags, raw = nt[track]
            item['nib_density_and_status_byte'] = flags
            item['nib_density_zone'] = flags & 3
            item['nib_no_sync_flag'] = bool(flags & 0x40)
            item['nib_no_cycle_flag'] = bool(flags & 0x20)
            item['nib'], ns = analyze_track(track, raw, finite_capture=True)
        else:
            ns = {}
        if track in gt:
            item['g64_density'], raw = gt[track]
            item['g64'], gs = analyze_track(track, raw)
        else:
            gs = {}
        for number in sorted(set(ns) | set(gs)):
            if number not in ns:
                report['only_in_g64'].append([track, number])
            elif number not in gs:
                report['only_in_nib'].append([track, number])
            elif ns[number] == gs[number]:
                matched += 1
            else:
                report['sector_differences'].append([track, number])
        report['tracks'].append(item)
    report['matching_checksum_valid_sectors'] = matched
    assert matched == 668, 'Canonical NIB/G64 verified-sector coverage changed'
    assert not report['sector_differences'] and not report['only_in_nib'] and not report['only_in_g64'], 'Canonical NIB/G64 sector bytes differ'
    expanded = ROOT/'Analysis/Preservation/nibconv-expanded-diagnostic.nib'
    if expanded.exists():
        expanded_tracks = nib_tracks(expanded.read_bytes())
        checks = [track for track in nt if nt[track][1] == expanded_tracks[track][1]]
        assert len(checks) == len(nt)
        report['official_nibconv_crosscheck'] = dict(file=str(expanded.relative_to(ROOT)),
                                                   original_capture_track_payloads_equal=True,
                                                   compared_original_track_positions=len(checks),
                                                   note='Official writer adds empty absent positions/header entries; it is not the lossless source NIB.')
    assert args.nbz.read_bytes() == nbz and args.g64.read_bytes() == g64
    report['source_nbz_and_g64_unchanged'] = True
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({key: report[key] for key in ('matching_checksum_valid_sectors', 'sector_differences',
                                                  'only_in_nib', 'only_in_g64', 'official_nibconv_crosscheck')}, indent=2))


if __name__ == '__main__':
    main()
