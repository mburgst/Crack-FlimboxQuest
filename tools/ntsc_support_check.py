"""Execute emitted regional helpers and original retuned SID players in flat6502.

This complements native qualification; it does not emulate VIC, CIA or SID sound.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
from py65.devices.mpu6502 import MPU
from ntsc_patches import build_support

ROOT = Path(__file__).resolve().parents[1]


def load(cpu, path):
    raw = path.read_bytes()
    address = int.from_bytes(raw[:2], 'little')
    cpu.memory[address:address + len(raw) - 2] = raw[2:]


def call(cpu, address, stop=0x0703, a=None):
    cpu.memory[0x0700:0x0704] = [0x20, address & 255, address >> 8, 0]
    cpu.pc = 0x0700
    if a is not None:
        cpu.a = a
    before = cpu.processorCycles
    for steps in range(100000):
        cpu.step()
        if cpu.pc == stop:
            return dict(instructions=steps + 1, cycles=cpu.processorCycles - before)
    raise AssertionError(('Unreturned original/helper routine', hex(address), hex(cpu.pc)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--support-folder', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    symbols = {name: int(value, 16) for name, value in re.findall(
        r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)',
        (args.support_folder / 'ntsc-support-labels.txt').read_text(), re.M | re.I)}
    report = dict(status='running', scope=__doc__, helper_cases=[], retuned_original_players=[])
    report['helper_sha256'] = {name: hashlib.sha256(
        (args.support_folder / (name + '.prg')).read_bytes()).hexdigest()
        for name in ('ntsc-high', 'ntsc-low')}
    support = build_support(args.support_folder, lambda source, name: None, 'ntsc')
    sfx_patch = next(patch for patch in support['patches'] if patch['address'] == 0x767e)
    for pause in (0, 1):
        for mute in (0, 0x80):
            cpu = MPU()
            cpu.sp = 0x20
            for name in ('ntsc-high', 'ntsc-low'):
                load(cpu, args.support_folder / (name + '.prg'))
            cpu.memory[0x32] = pause
            cpu.memory[0x6b] = mute
            cpu.memory[0x5506] = 0x60
            cpu.memory[0xb000] = 0x60
            cpu.memory[0x5104] = 0x60
            cpu.memory[0x767e:0x7689] = bytes.fromhex(sfx_patch['after'])
            cpu.memory[0x59] = 0x7f
            ticks = []
            music_calls = 0
            sfx_calls = 0
            for n in range(12):
                cpu.a, cpu.x, cpu.y = 0xa7, 0x35, 0x81
                call(cpu, symbols['ntsc_frame_gate'])
                assert (cpu.a, cpu.x, cpu.y, cpu.sp) == (0xa7, 0x35, 0x81, 0x20)
                held = bool(cpu.memory[0x32] & 0x80)
                assert cpu.memory[0x32] & 1 == pause
                assert cpu.memory[0x1b65] == pause
                assert cpu.memory[0x1c8a] == (0x24 if held else 0xe6)
                assert held == (n % 6 == 5)
                if not mute:
                    cpu.memory[0x5506] = 0x60
                    trace = call(cpu, symbols['ntsc_main_music'])
                    music_calls += trace['instructions'] > 5
                before_carry = cpu.p & 1
                trace = call(cpu, 0x767e)
                sfx_calls += trace['instructions'] > 4
                assert cpu.p & 1 == before_carry
                cpu.memory[0x59] = 0x7f
                call(cpu, symbols['ntsc_ending_tick'])
                assert cpu.memory[0x59] == (0x7f if held else 0)
                ticks.append(dict(phase=cpu.memory[symbols['ntsc_main_phase']], held=held))
            assert sum(not tick['held'] for tick in ticks) == 10
            if not mute:
                assert music_calls == 10
            assert sfx_calls == 10
            for held in (False, True):
                for death in (0, 1, 31):
                    cpu.memory[0x32] = pause | (0x80 if held else 0)
                    cpu.memory[0x3a] = death
                    cpu.sp = 0x20
                    call(cpu, symbols['ntsc_death_gate'],
                         stop=0x175e if held or death == 0 else 0x0703)
                    assert cpu.sp == 0x20
                    if not held and death:
                        assert cpu.a == death
            report['helper_cases'].append(dict(pause=pause, music_muted=bool(mute),
                                                logical_ticks=10, physical_fields=12,
                                                music_calls=music_calls, sfx_calls=sfx_calls,
                                                ticks=ticks))
    audit = json.loads((ROOT / 'Analysis/ntsc-sid-pitch.json').read_text())
    for player in audit['players']:
        for tune in range(7) if player['player'] == 'main' else range(1):
            cpu = MPU()
            cpu.sp = 0xff
            load(cpu, ROOT / player['source'])
            low = int(player['frequency_low_start'], 16)
            high = int(player['frequency_high_start'], 16)
            scaled = player['ntsc_scaled_candidate_words']
            cpu.memory[low:low + len(scaled)] = [word & 255 for word in scaled]
            cpu.memory[high:high + len(scaled)] = [word >> 8 for word in scaled]
            call(cpu, int(player['init'], 16), a=tune)
            max_instructions = 0
            for n in range(600):
                sample = call(cpu, int(player['play'], 16))
                max_instructions = max(max_instructions, sample['instructions'])
            assert cpu.sp == 0xff
            assert cpu.memory[low:low + len(scaled)] == [word & 255 for word in scaled]
            assert cpu.memory[high:high + len(scaled)] == [word >> 8 for word in scaled]
            report['retuned_original_players'].append(dict(player=player['player'], tune=tune,
                calls=600, max_instructions_per_call=max_instructions,
                final_sid_registers=bytes(cpu.memory[0xd400:0xd419]).hex()))
    report['status'] = 'pass'
    args.out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(status=report['status'], helper_cases=len(report['helper_cases']),
                         retuned_tunes=len(report['retuned_original_players']))))


if __name__ == '__main__':
    main()
