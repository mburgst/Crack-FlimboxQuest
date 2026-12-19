"""Reproduce the original CPU-only bootstrap through its TIMEX entry.

No patches are applied. This is a flat-memory 6502 derivation, not a VIC/CIA/
drive timing emulator. Stop before the timing-dependent protection executes.
"""
import argparse
import hashlib
import json
from pathlib import Path
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler

ROOT = Path(__file__).resolve().parents[1]
BOOT_HASH = 'faf06ecb17e0ccc9b621b3806431408a22cdb393c53d85e4ba988b6a33738eac'
SECOND_HASH = 'e007626638d8ebf43aabcd3eb57725510e8440b5fc6b6a6351a38f5067117bbc'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def listing(memory, start, end):
    cpu = MPU(memory=list(memory))
    disassembler = Disassembler(cpu)
    lines = []
    while start <= end:
        size, instruction = disassembler.instruction_at(start)
        lines.append('%04x  %-6s  %s' %
                     (start, bytes(memory[start:start + size]).hex(), instruction))
        start += size
    return '\n'.join(lines) + '\n'


def derive(boot, secondary, stack_pointer=0xf6):
    if sha(boot) != BOOT_HASH or sha(secondary) != SECOND_HASH:
        raise ValueError('Input does not match the currently analysed original DOS files')
    cpu = MPU()
    cpu.memory[0x0302:0x0302 + len(boot) - 2] = boot[2:]
    # The original bootstrap calls LOAD with A=0, X=1, Y=8 and secondary
    # address zero; this overrides the file header $d100 and loads at $0801.
    cpu.memory[0x0801:0x0801 + len(secondary) - 2] = secondary[2:]
    cpu.pc, cpu.sp = 0x035c, stack_pointer
    targets = (0x0819, 0x0100, 0x1ed5, 0x02ab)
    captured, instructions = [], 0
    for target in targets:
        while cpu.pc != target:
            if instructions >= 1000000:
                raise RuntimeError('CPU derivation exceeded bound at $%04x' % cpu.pc)
            cpu.step()
            instructions += 1
        memory = bytes(cpu.memory)
        captured.append(dict(pc=target, instructions=instructions,
                             memory=memory, ram_sha256=sha(memory),
                             stack_pointer=cpu.sp))
    return captured


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--files', type=Path, default=ROOT / 'Analysis' / 'Extracted' /
                        'flimbos_quest-trailer-audit' / 'files')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--native', type=Path, default=ROOT / 'Analysis' / 'Protection' /
                        'native-before-menu-01' / 'ram.bin')
    args = parser.parse_args()
    boot_path = args.files / '00--FLIMBO_S_QUEST-.prg'
    secondary_path = args.files / '01-COPYRIGHT_1990.prg'
    boot, secondary = boot_path.read_bytes(), secondary_path.read_bytes()
    args.out.mkdir(parents=True, exist_ok=False)
    stages = derive(boot, secondary)
    windows = ((0x0819, 0x0852), (0x0100, 0x0177),
               (0x1ed5, 0x1f48), (0x02ab, 0x02ff))
    report = dict(scope='Original-only CPU bootstrap derivation; stops before TIMEX IRQ timing',
                  boot_source=str(boot_path.resolve()), boot_sha256=sha(boot),
                  secondary_source=str(secondary_path.resolve()), secondary_sha256=sha(secondary),
                  tool_sha256=sha(Path(__file__).read_bytes()), stages=[])
    for stage, window in zip(stages, windows):
        filename = 'stage-%04x' % stage['pc']
        (args.out / (filename + '.bin')).write_bytes(stage['memory'])
        (args.out / (filename + '.txt')).write_text(
            listing(stage['memory'], *window), encoding='utf8')
        report['stages'].append({key: value for key, value in stage.items() if key != 'memory'})
    # The bootstrap's deliberate stack-return rewrite should be independent of
    # these plausible initial stack values. Compare code/data, excluding stack.
    report['stack_entry_checks'] = []
    reference = stages[0]['memory'][0x0801:0x155e]
    for stack_pointer in (0xf6, 0xf8, 0xfa, 0xfc, 0xfe):
        result = derive(boot, secondary, stack_pointer)[0]
        equal = result['memory'][0x0801:0x155e] == reference
        if not equal:
            raise RuntimeError('Secondary decode changed with initial stack pointer')
        report['stack_entry_checks'].append(dict(initial_sp=stack_pointer,
                                                  entry=result['pc'], decoded_secondary_equal=equal))
    if args.native.exists():
        native = args.native.read_bytes()
        region = stages[-1]['memory'][0x02ab:0x02ff]
        report['native_setup_comparison'] = dict(
            source=str(args.native.resolve()), sha256=sha(native),
            start=0x02ab, end_exclusive=0x02ff,
            equal=region == native[0x02ab:0x02ff])
        report['native_instruction_windows'] = []
        for start, end in ((0x0b43, 0x0ba4), (0x0400, 0x042c),
                           (0x01c0, 0x01fb)):
            (args.out / ('native-%04x.txt' % start)).write_text(
                listing(native, start, end), encoding='utf8')
            report['native_instruction_windows'].append([start, end])
    report['source_files_unchanged'] = (sha(boot_path.read_bytes()) == sha(boot)
                                        and sha(secondary_path.read_bytes()) == sha(secondary))
    (args.out / 'derivation.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
