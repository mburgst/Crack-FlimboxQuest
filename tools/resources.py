"""Extract original hidden-directory resources and emulate its streaming depacker.

Inputs are the original-derived diagnostic sector view and native original RAM.
No external game implementation is used. Cipher and depacker behavior are derived
from the resident original drive/C64 code, with the actual C64 code emulated.
"""
import argparse
import hashlib
import json
from pathlib import Path
from py65.devices.mpu6502 import MPU

ROOT = Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def sectors(track):
    return 21 if track <= 17 else 19 if track <= 24 else 18 if track <= 30 else 17


def sector(image, track, number):
    if not 1 <= track <= 35 or not 0 <= number < sectors(track):
        raise ValueError((track, number))
    at = (sum(sectors(t) for t in range(1, track)) + number) * 256
    if len(image) == 175531 and image[174848 + at // 256] != 1:
        raise ValueError('Unavailable sector %s/%s' % (track, number))
    return image[at:at + 256]


def entries(image):
    track, number = 18, 4
    seen = set()
    result = []
    while track:
        if (track, number) in seen:
            raise ValueError('Directory cycle')
        seen.add((track, number))
        data = sector(image, track, number)
        for at in range(2, 256, 32):
            if data[at] & 0x83 == 0x82:
                result.append(dict(id=data[at+3], start=[data[at+1], data[at+2]],
                                   directory=[track, number, at], blocks=int.from_bytes(data[at+28:at+30], 'little')))
        track, number = data[:2]
    return result


def chain(image, start):
    track, number = start
    seen = set()
    payload = bytearray()
    blocks = []
    while track:
        if (track, number) in seen:
            raise ValueError('File cycle')
        seen.add((track, number))
        data = sector(image, track, number)
        blocks.append([track, number])
        payload += data[2:] if data[0] else data[2:data[1]+1]
        track, number = data[:2]
    return bytes(payload), blocks


def decrypt(raw, key):
    result = bytearray()
    previous = 0
    for index, byte in enumerate(raw):
        result.append(byte ^ key[7 - index % 8] ^ previous)
        previous = byte
    return bytes(result)


class Memory(list):
    def __init__(self, raw):
        super().__init__(raw)
        self.writes = set()

    def __setitem__(self, key, value):
        if isinstance(key, int):
            self.writes.add(key)
        super().__setitem__(key, value)


def depack(stream, ram):
    memory = list(ram)
    cpu = MPU(memory=memory, pc=0x0400)
    cpu.sp = 0xff
    cpu.stPush(0xfe)
    cpu.stPush(0xff)
    memory[0x05b8] = 0x60  # Hardware handshake only.
    memory[0x05dd] = 0x60  # Replace serial byte input, retain original depacker.
    consumed = 0
    output_addresses = set()
    segments = []
    for steps in range(2000000):
        if cpu.pc == 0xff00:
            break
        if cpu.pc == 0x05dd:
            if consumed > len(stream) + 5:
                raise ValueError('Depacker consumed past end at step %d, pc=%04x sp=%02x remaining=%04x' % (steps, cpu.pc, cpu.sp, memory[0x3b]+256*memory[0x3c]))
            # The drive emits escaped AC FF after the final file byte. The
            # receiver returns FF, sets bit6 in $3d and lets the depacker's
            # compressed-length counter underflow on this terminal fetch.
            cpu.a = stream[consumed] if consumed < len(stream) else 0xff
            if consumed >= len(stream):
                memory[0x3d] |= 0x40
            # CMP #$ac is the ordinary receiver's final flag-setting operation.
            compare = (cpu.a - 0xac) & 255
            cpu.p = (cpu.p & ~0x83) | (0x02 if compare == 0 else 0) | (compare & 0x80) | (1 if cpu.a >= 0xac else 0)
            consumed += 1
        if cpu.pc == 0x0416 and cpu.x == 0 and not memory[0x3d] & 0x40:
            segments.append(dict(compressed_payload_size=memory[0x3b]+256*memory[0x3c],
                                 destination_end=memory[0x39]+256*memory[0x3a],
                                 header_end_stream_offset=consumed))
        if cpu.pc == 0x058e:
            output_addresses.add((memory[0x39]+256*memory[0x3a]+cpu.y) & 65535)
        cpu.step()
    else:
        raise ValueError('Depacker instruction limit pc=%04x consumed=%d sp=%02x remaining=%04x' % (cpu.pc, consumed, cpu.sp, memory[0x3b]+256*memory[0x3c]))
    # Only the original depacker's STA ($39),Y instruction emits resource bytes.
    # Recording its target also includes any legitimate low-memory output.
    output = sorted(output_addresses)
    ranges = []
    for at in output:
        if ranges and at == ranges[-1][1]:
            ranges[-1][1] += 1
        else:
            ranges.append([at, at+1])
    return bytes(memory), ranges, consumed, steps, segments


def native_comparisons(out):
    references = {
        '11': ROOT/'Analysis/Native/original-pal-01/ram-05.bin',
        '10': ROOT/'Analysis/Native/original-game-pal-03/ram-entry.bin',
        '13': ROOT/'Analysis/Native/original-game-pal-04/ram-entry.bin',
    }
    cases = []
    for resource_id, reference in references.items():
        if not reference.exists():
            continue
        native = reference.read_bytes()
        for output in sorted(out.glob(resource_id+'-*.prg')):
            prg = output.read_bytes()
            start = int.from_bytes(prg[:2], 'little')
            payload = prg[2:]
            actual = native[start:start+len(payload)]
            differences = sum(a != b for a, b in zip(payload, actual))
            cases.append(dict(file=output.name, native_ram=str(reference.relative_to(ROOT)),
                              start=start, end_exclusive=start+len(payload),
                              bytes=len(payload), differences=differences,
                              byte_exact=payload == actual, native_ram_sha256=sha(native)))
    result = dict(status='pass' if cases and all(x['byte_exact'] for x in cases) else 'fail', cases=cases)
    (out/'native-comparisons.json').write_text(json.dumps(result, indent=2)+'\n')
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--d64', type=Path, default=ROOT/'Analysis/Extracted/flimbos_quest-trailer-audit/logical-diagnostic-with-errors.d64')
    p.add_argument('--ram', type=Path, default=ROOT/'Analysis/Native/original-pal-01/ram-05.bin')
    p.add_argument('--out', type=Path, default=ROOT/'Analysis/Resources')
    p.add_argument('--depack', action='store_true')
    p.add_argument('--only', type=lambda s: int(s, 16))
    a = p.parse_args()
    original_dir = (ROOT/'Original').resolve()
    if a.out.resolve() == original_dir or original_dir in a.out.resolve().parents:
        raise ValueError('Resource output must stay outside Original')
    a.out.mkdir(parents=True, exist_ok=True)
    image, ram = a.d64.read_bytes(), a.ram.read_bytes()
    constant_key = bytes.fromhex('dfcb66ecfdb5bce7')
    key = constant_key
    report = dict(d64=str(a.d64), d64_sha256=sha(image), ram=str(a.ram), ram_sha256=sha(ram), resources=[])
    for item in sorted(entries(image), key=lambda item: item['id']):
        raw, blocks = chain(image, item['start'])
        current_key = constant_key if item['id'] == 0 or item['id'] >= 16 else key
        plain = decrypt(raw, current_key)
        key = plain[-8:]
        name = '%02x' % item['id']
        (a.out/(name+'.encrypted.bin')).write_bytes(raw)
        (a.out/(name+'.stream.bin')).write_bytes(plain)
        item.update(raw_size=len(raw), raw_sha256=sha(raw), stream_sha256=sha(plain), key_hex=current_key.hex(), chain=blocks,
                    initial_header_hex=plain[:5].hex())
        if a.depack and (a.only is None or a.only == item['id']):
            try:
                result, ranges, consumed, steps, segments = depack(plain, ram)
                item.update(depack_ranges=ranges, depack_consumed=consumed, depack_steps=steps, segments=segments)
                item['outputs'] = []
                for start, end in ranges:
                    output = bytes([start & 255, start >> 8]) + result[start:end]
                    filename = '%s-%04x-%04x.prg' % (name, start, end-1)
                    (a.out/filename).write_bytes(output)
                    item['outputs'].append(dict(file=filename, load_address=start,
                                                end_exclusive=end, payload_size=end-start,
                                                prg_sha256=sha(output), payload_sha256=sha(result[start:end])))
            except Exception as exc:
                item['depack_error'] = str(exc)
            print(name, item.get('depack_ranges', item.get('depack_error')), flush=True)
        report['resources'].append(item)
    report['input_files_unchanged'] = sha(a.d64.read_bytes()) == sha(image) and sha(a.ram.read_bytes()) == sha(ram)
    (a.out/'resources.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    if a.depack:
        native_comparisons(a.out)
    print(json.dumps([{k:v for k,v in r.items() if k not in ('chain', 'directory')} for r in report['resources']], indent=2))


if __name__ == '__main__':
    main()
