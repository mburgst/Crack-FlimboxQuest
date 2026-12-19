"""Native standalone frontend checks; integration/game runtime is separate."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import struct
import time
from hidden_vice import HiddenViceBinary

ROOT = Path(__file__).resolve().parents[1]
VICE = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--binary', type=Path, default=ROOT / 'Build/Game/trainer-menu.prg')
    parser.add_argument('--labels', type=Path, default=ROOT / 'Build/Game/trainer-menu-labels.txt')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    labels = {name: int(value, 16) for name, value in re.findall(
        r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)',
        args.labels.read_text(), re.M | re.I)}
    binary = args.binary.read_bytes()
    doc_lines = re.findall(r'!text "([^"]*)",0', (ROOT / 'Source/game-docs.asm').read_text())
    assert len(doc_lines) == 57 and all(len(line) <= 40 for line in doc_lines)
    guide_words = len(' '.join(doc_lines[:38]).split())
    assert guide_words <= 180
    report = {'status': 'running', 'scope': __doc__,
              'frontend_sha256': hashlib.sha256(binary).hexdigest(),
              'guide_word_count': guide_words, 'checks': []}
    v = HiddenViceBinary(VICE, args.out / 'vice.log')

    def save():
        (args.out / 'qualification.json').write_text(json.dumps(report, indent=2) + '\n')

    def screen(tag):
        v.request(0xaa)
        time.sleep(.1)
        v.registers()
        v.screenshot(args.out / (tag + '.png'))
        (args.out / (tag + '.screen.bin')).write_bytes(v.memory(0xc800, 0xcbe7))

    def event(bits, target='menu_wait'):
        print('event', bits, target, flush=True)
        v.joystick(1, 255 ^ bits)
        v.resume_until(labels['wait_release'], timeout=20)
        v.joystick(1, 255)
        v.resume_until(labels[target] if isinstance(target, str) else target, timeout=20)

    try:
        if v.__enter__():
            v.resume_until(0xa474, timeout=60)
            for name, value in [('JoyPort2Device', 37), ('Speed', 0)]:
                key = name.encode()
                v.request(0x52, bytes([1, len(key)]) + key + b'\4' + struct.pack('<I', value))
            v.joystick(1, 255)
            v.write(0x2000, binary[2:])
            v.write(0x02e0, bytes.fromhex('78a93585012000204ce802'))
            v.set_registers(PC=0x02e0, SP=0xff, FL=0x24)
            v.resume_until(labels['menu_wait'], timeout=20)
            assert v.memory(0x2003, 0x2009) == bytes(7)
            screen('menu-default')
            for index in range(6):
                event(16)
                assert v.memory(0x2003 + index, 0x2003 + index) == b'\1'
                event(2)
            for _ in range(6):
                event(8)
            assert v.memory(0x2009, 0x2009) == b'\6'
            event(8)
            assert v.memory(0x2009, 0x2009) == b'\0'
            event(4)
            assert v.memory(0x2009, 0x2009) == b'\6'
            screen('menu-all-on-world7')
            report['checks'].append('Six toggles and start-world forward/backward wrap verified by joystick')
            for _ in range(3):
                event(2)
            event(16, 'doc_wait')
            for page in range(3):
                assert v.memory(labels['doc_page'], labels['doc_page']) == bytes([page])
                screen('docs-page-' + str(page + 1))
                if page != 2:
                    event(8, 'doc_wait')
            event(16)
            report['checks'].append('All three guide pages displayed; joystick fire returns to menu')
            event(1)
            event(16, 0x02e8)
            report['returned_action'] = v.registers()['A']
            assert report['returned_action'] == 1
            report['options_at_return'] = list(v.memory(0x2003, 0x2009))
            assert report['options_at_return'] == [1, 1, 1, 1, 1, 1, 6]
            report['checks'].append('Story action returns A=1 and preserves staged options')
            v.write(0x2000, binary[2:])
            v.set_registers(PC=0x02e0, SP=0xff, FL=0x24)
            v.resume_until(labels['menu_wait'], timeout=20)
            for _ in range(3):
                event(1)
            event(16, 0x02e8)
            assert v.registers()['A'] == 0
            report['checks'].append('Game action returns A=0 by joystick navigation')
            report['status'] = 'pass'
    except BaseException as error:
        report['status'] = 'fail'
        report['error'] = repr(error)
        try:
            report['failure_regs'] = v.registers()
            report['banks'] = v.banks
            report['failure_options'] = list(v.memory(0x2003, 0x2009))
            report['failure_saved_event'] = list(v.memory(labels['saved_event'], labels['saved_event']))
            v.snapshot(args.out / 'failure.vsf')
            (args.out / 'failure.bin').write_bytes(v.memory(0, 65535))
            if 'io' in v.banks:
                report['failure_cia1'] = list(v.memory(0xdc00, 0xdc03, bank='io'))
        except BaseException as extra:
            report['capture_error'] = repr(extra)
        raise
    finally:
        report['closure'] = v.close()
        save()
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
