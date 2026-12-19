"""Fence original input edges, capture initialization, and watch CPU DDR writes."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import time
from hidden_vice import HiddenViceBinary
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler

ROOT = Path(__file__).resolve().parents[1]
VICE = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')


def format_history(data, register_ids):
    """Decode VICE API v2 history, preserving fetched self-modified opcodes."""
    count = struct.unpack_from('<I', data)[0]
    offset, rows = 4, []
    cpu = MPU()
    disassembler = Disassembler(cpu)
    for _ in range(count):
        size = data[offset]
        record = data[offset + 1:offset + 1 + size]
        register_count = struct.unpack_from('<H', record)[0]
        position, values = 2, {}
        for _ in range(register_count):
            register_size = record[position]
            register = record[position + 1:position + 1 + register_size]
            values[register[0]] = int.from_bytes(register[1:], 'little')
            position += register_size + 1
        cycles = struct.unpack_from('<Q', record, position)[0]
        position += 8
        instruction_size = record[position]
        position += 1
        fetched = record[position:position + instruction_size]
        pc = values[register_ids['PC']]
        cpu.memory[pc:pc + len(fetched)] = fetched
        length, instruction = disassembler.instruction_at(pc)
        fields = ' '.join('%s=%04x' % (name, values.get(register_ids[name], 0))
                          for name in ('A', 'X', 'Y', 'SP', 'FL'))
        rows.append('%12d %04x %-6s %-18s %s' %
                    (cycles, pc, fetched[:length].hex(), instruction, fields))
        offset += size + 1
    if offset != len(data):
        raise ValueError('Unconsumed VICE history bytes')
    return '\n'.join(rows) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--from-irq', action='store_true',
                        help='Snapshot is already stopped at first $16ad IRQ')
    parser.add_argument('--from-tail', action='store_true',
                        help='Snapshot is already stopped at IRQ tail $1c57')
    parser.add_argument('--patch-sdr', action='store_true',
                        help='Diagnostic only: replace CIA2 SDR protection read with original successful value')
    parser.add_argument('--history-count', type=int, default=80)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    report = {'snapshot': str(args.snapshot.resolve()),
              'snapshot_sha256': hashlib.sha256(args.snapshot.read_bytes()).hexdigest(),
              'scope': 'Native original input/code; no game memory/register writes',
              'captures': [], 'status': 'running'}
    vice = HiddenViceBinary(VICE, args.out / 'vice.log', extra_cli=[
        '-drive8type', '1541', '-drive8truedrive', '+autostart-handle-tde'])

    def save():
        (args.out / 'diagnosis.json').write_text(json.dumps(report, indent=2) + '\n')

    def capture(tag, event=None):
        registers = vice.registers()
        ram = vice.memory(0, 65535)
        (args.out / (tag + '.bin')).write_bytes(ram)
        vice.snapshot(args.out / (tag + '.vsf'))
        vice.screenshot(args.out / (tag + '.png'))
        item = dict(tag=tag, registers=registers, ram_sha256=hashlib.sha256(ram).hexdigest(),
                    stack_hex=ram[0x100:0x140].hex(), event=event)
        try:
            history = vice.request(0x86, struct.pack('<BI', 0, args.history_count))
            (args.out / (tag + '.history.bin')).write_bytes(history)
            (args.out / (tag + '.history.txt')).write_text(format_history(history, vice.reg_ids))
            item['history_bytes'] = len(history)
        except RuntimeError as error:
            item['history_error'] = str(error)
        report['captures'].append(item)
        save()
        print(json.dumps(item), flush=True)

    def run_to_any(identifiers, timeout=20):
        # Match STOP only after a new, relevant checkpoint event. A synchronous
        # request may leave an older asynchronous STOP in the TCP stream.
        vice.events.clear()
        vice.request(0xaa)
        deadline = time.monotonic() + timeout
        triggered = None
        while True:
            if vice.events:
                response, body = vice.events.pop(0)
            else:
                try:
                    response, error, _, body = vice.receive(deadline)
                except TimeoutError:
                    registers = vice.registers()
                    return dict(checkpoint=None, pc=registers['PC'], timed_out=True)
                if error:
                    raise RuntimeError('VICE asynchronous error %s' % error)
            if response == 0x61:
                raise RuntimeError('CPU JAM')
            if response == 0x11 and len(body) >= 13 and body[4] and body[9]:
                ident = struct.unpack_from('<I', body)[0]
                if ident in identifiers:
                    triggered = ident
            if response == 0x62 and triggered is not None:
                return dict(checkpoint=triggered, pc=struct.unpack_from('<H', body)[0])

    try:
        with vice:
            vice.restore(args.snapshot.resolve())
            if args.patch_sdr:
                before = vice.memory(0x26b7, 0x26b8)
                if before != b'\xb1\x7c':
                    raise ValueError('CIA2 SDR protection instruction differs from analysed original')
                vice.write(0x26b7, b'\xa9\xff')
                report['scope'] = 'Causal diagnostic: two-byte original-derived CIA2 SDR protection patch'
                report['patch'] = {'address': '$26b7', 'before': before.hex(), 'after': 'a9ff',
                                   'basis': 'Original native read of CIA2 SDR mirror returned $ff'}
            if not (args.from_irq or args.from_tail):
                name = b'JoyPort2Device'
                vice.request(0x52, bytes([1, len(name)]) + name + b'\4' + struct.pack('<I', 37))
                vice.joystick(1, 255)
                vice.resume_until(0x818f, timeout=20)
                # Execute the edge-latch store, stopping before its RTS. No step
                # command and no stale STOP ambiguity are involved.
                vice.resume_until(0x8192, timeout=20)
                report['release_latch'] = vice.memory(0x818c, 0x818c).hex()
                vice.joystick(1, 239)
                vice.resume_until(0x1400, timeout=20)
                vice.joystick(1, 255)
                capture('1400-entry')
            watch = vice.checkpoint(0, operation=2)
            bad_code = vice.checkpoint(0xb1ab)
            checkpoints = ([('792e-rti', 0x792e), ('7919-wait-rts', 0x7919),
                            ('14a1-init-continuation', 0x14a1), ('2a8a-setup', 0x2a8a),
                            ('2b75-setup-rts', 0x2b75), ('14a4-after-setup', 0x14a4),
                            ('15c4-main-loop', 0x15c4)] if args.from_tail else
                           [('19ad-second-irq', 0x19ad), ('1a59-third-irq', 0x1a59),
                            ('1a89-fourth-irq', 0x1a89), ('1c57-tail', 0x1c57),
                            ('15c4-main-loop', 0x15c4)] if args.from_irq else
                           [('149d-before-cli', 0x149d), ('16ad-first-irq', 0x16ad),
                            ('15c4-main-loop', 0x15c4)])
            for tag, address in checkpoints:
                checkpoint = vice.checkpoint(address)
                event = run_to_any({watch, bad_code, checkpoint}, timeout=8)
                capture(tag if event['checkpoint'] == checkpoint else
                        'timeout' if event.get('timed_out') else
                        'bad-code-entry' if event['checkpoint'] == bad_code else 'ddr-write', event)
                vice.delete_checkpoint(checkpoint)
                if event['checkpoint'] == watch:
                    report['status'] = 'unexpected-ddr-write'
                    break
                if event.get('timed_out'):
                    report['status'] = 'checkpoint-timeout'
                    break
                if event['checkpoint'] == bad_code:
                    report['status'] = 'bad-code-entry'
                    break
            else:
                report['status'] = 'reached-main-loop'
            vice.delete_checkpoint(watch)
            vice.delete_checkpoint(bad_code)
            if report['status'] == 'reached-main-loop':
                vice.request(0xaa)
                time.sleep(1)
                capture('live-gameplay')
    except BaseException as error:
        report['status'] = 'error'
        report['error'] = repr(error)
        try:
            capture('failure')
        except BaseException as secondary:
            report['capture_error'] = repr(secondary)
        raise
    finally:
        report['closure'] = vice.close()
        save()


if __name__ == '__main__':
    main()
