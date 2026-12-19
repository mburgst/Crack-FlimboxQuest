"""Verify the official Dali035 Windows packer against the pinned 6510 depacker.

Synthetic fixtures only: no game or cracked-release bytes are inputs.
Requires py65 and ACME. Py65's missing LAX zero-page instruction is executed
explicitly using ordinary 6510 semantics; other unimplemented opcodes fail.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import random
import subprocess

from py65.devices.mpu6502 import MPU


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--acme', default=r'C:\C64\Tools\acme\acme.exe')
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    vendor = here.parent
    binary = here / 'depacker-c000.bin'
    subprocess.run([args.acme, '--setpc', '49152', '-f', 'plain', '-o',
                    str(binary), str(vendor / 'dzx0_dali.asm')], check=True,
                   capture_output=True)
    rng = random.Random(0x6510)
    fixtures = {
        'small-repeat': b'Q' * 64,
        'all-byte-values': bytes(range(256)) * 2,
        'one-byte-repeat': b'\xa5' * 8192,
        'repeat-pages': bytes(range(256)) * 32,
        'seeded-random-repeat': bytes(rng.randrange(256) for _ in range(4096)) * 2,
        'mixed': bytes(range(256)) * 8 + b'DALI-UTILITY-PROBE\0' * 150
                 + bytes(rng.randrange(256) for _ in range(2048)),
    }
    results = []
    for name, original in fixtures.items():
        source = here / f'{name}.prg'
        packed = here / f'{name}.lz'
        source.write_bytes(b'\x00\x20' + original)
        subprocess.run([str(vendor / 'bin' / 'dali035.exe'), '--no-inplace',
                        '--relocate-packed', '$8000', '-o', str(packed),
                        str(source)], check=True, capture_output=True)
        file = packed.read_bytes()
        assert file[:4] == b'\x00\x80\x00\x20', file[:4].hex()
        cpu = MPU()
        cpu.memory[0xc000:0xc000 + binary.stat().st_size] = binary.read_bytes()
        cpu.memory[0x8000:0x8000 + len(file) - 2] = file[2:]
        cpu.memory[0xf1:0xf3] = [0x00, 0x20]
        cpu.a, cpu.x, cpu.pc = 0x80, 0x02, 0xc000
        cpu.stPushWord(0xefff)
        lax_count = 0
        for steps in range(2_000_000):
            if cpu.pc == 0xf000:
                break
            opcode = cpu.memory[cpu.pc]
            if opcode == 0xa7:  # undocumented 6510 LAX zero-page
                value = cpu.memory[cpu.memory[cpu.pc + 1]]
                cpu.a = cpu.x = value
                cpu.FlagsNZ(value)
                cpu.pc += 2
                cpu.processorCycles += 3
                lax_count += 1
            else:
                assert cpu.cycletime[opcode], (name, hex(cpu.pc), hex(opcode))
                cpu.step()
        else:
            raise AssertionError(f'{name}: step limit exceeded')
        actual = bytes(cpu.memory[0x2000:0x2000 + len(original)])
        assert actual == original, f'{name}: output mismatch'
        results.append({'name': name, 'original_bytes': len(original),
                        'packed_file_bytes': len(file), 'steps': steps,
                        'lax_instructions': lax_count,
                        'original_sha256': hashlib.sha256(original).hexdigest(),
                        'packed_sha256': digest(packed), 'byte_exact': True})
    rejects = []
    for name, original in {'one-byte': b'Q',
                           'incompressible': bytes(rng.randrange(256) for _ in range(1024))}.items():
        source = here / f'{name}.prg'
        packed = here / f'{name}.lz'
        source.write_bytes(b'\x00\x20' + original)
        process = subprocess.run([str(vendor / 'bin' / 'dali035.exe'),
                                  '--no-inplace', '--relocate-packed', '$8000',
                                  '-o', str(packed), str(source)],
                                 capture_output=True)
        output = (process.stdout + process.stderr).decode('utf-8', errors='replace')
        assert process.returncode != 0 and 'Packed file larger than original' in output
        rejects.append({'name': name, 'original_bytes': len(original),
                        'expected_rejection': 'Packed file larger than original',
                        'integration_action': 'store/load raw or pad payload before packing'})
    report = {'status': 'pass', 'scope': 'synthetic utility compatibility only',
              'source_sha256': digest(vendor / 'dzx0_dali.asm'),
              'packer_sha256': digest(vendor / 'bin' / 'dali035.exe'),
              'depacker_origin': 'c000', 'depacker_bytes': binary.stat().st_size,
              'zp': 'f0-f5', 'source_load': '8000', 'destination': '2000',
              'configuration': 'pinned upstream defaults INPLACE=1; explicitly terminated buffered files',
              'cases': results, 'expected_packer_rejections': rejects}
    (here / 'verification.json').write_text(json.dumps(report, indent=2) + '\n',
                                           encoding='utf-8')
    print(json.dumps({'status': 'pass', 'cases': len(results), 'expected_rejections': len(rejects),
                      'depacker_bytes': report['depacker_bytes']}, indent=2))


if __name__ == '__main__':
    main()
