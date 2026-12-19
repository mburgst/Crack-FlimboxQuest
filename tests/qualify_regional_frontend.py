"""Native master/individual-question/menu/docs checks; gameplay is separate."""
from pathlib import Path
import argparse, hashlib, json, re, struct
from hidden_vice import HiddenViceBinary
from frontend_input import select_master_and_options, start_action
from regional import add_regional_arguments, video_cli, verify_video

ROOT = Path(__file__).resolve().parents[1]
VICE = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    add_regional_arguments(p)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=False)
    binary = (a.build_folder / 'frontend.prg').read_bytes()
    labels = {name: int(value, 16) for name, value in re.findall(
        r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)',
        (a.build_folder / 'frontend-labels.txt').read_text(), re.M | re.I)}
    screen_address = labels.get('FRONT_SCREEN', 0xc800)
    doc_lines = re.findall(r'!text "([^"]*)",0', (ROOT / 'Source/game-docs.asm').read_text())
    page_count = int(re.search(r'(?m)^doc_page_count\s*=\s*(\d+)',
                              (ROOT / 'Source/game-docs.asm').read_text())[1])
    assert 1 <= page_count <= 9
    assert len(doc_lines) == page_count * 19 and all(len(line) <= 40 for line in doc_lines)
    report = dict(status='running', scope=__doc__, frontend_sha256=hashlib.sha256(binary).hexdigest(),
                  guide_word_count=len(' '.join(doc_lines).split()), guide_page_count=page_count, checks=[])
    v = HiddenViceBinary(VICE, a.out / 'vice.log', machine=a.video, extra_cli=video_cli(a.video))

    def save():
        (a.out / 'qualification.json').write_text(json.dumps(report, indent=2) + '\n')

    def capture(tag):
        v.screenshot(a.out / (tag + '.png'))
        (a.out / (tag + '.screen.bin')).write_bytes(v.memory(screen_address, screen_address + 999))

    def launch():
        v.write(0x2000, binary[2:])
        v.write(0x02e0, bytes.fromhex('78a93585012000204ce802'))
        v.set_registers(PC=0x02e0, SP=0xff, FL=0x24)

    def event(bits, target='menu_wait'):
        key = b'JoyPort2Device'
        v.request(0x52, bytes([1, len(key)]) + key + b'\4' + struct.pack('<I', 37))
        v.joystick(1, 255 ^ bits)
        v.resume_until(labels['wait_release'], timeout=30)
        v.joystick(1, 255)
        v.resume_until(labels[target] if isinstance(target, str) else target, timeout=30)

    try:
        with v:
            report['video_configuration'] = verify_video(v, a.video)
            v.resume_until(0xa474, timeout=60)
            launch()
            report['master_no'] = select_master_and_options(v, a.out, a.build_folder, master=False)
            capture('review-master-no')
            event(2)
            for _ in range(6):
                event(16)
                assert v.memory(0x2003, 0x200a) == bytes(8)
                event(2)
            event(8)
            assert v.memory(0x2003, 0x200a) == bytes(8)
            report['checks'].append('NO rejects trainer changes and starting-world changes')
            for _ in range(3):
                event(2)
            event(16, 'doc_wait')
            for page in range(page_count):
                assert v.memory(labels['doc_page'], labels['doc_page']) == bytes([page])
                screen = v.memory(screen_address, screen_address + 999)
                for row, line in enumerate(doc_lines[page * 19:(page + 1) * 19], 3):
                    text = line.upper()
                    expected_line = bytes(ord(c) & 63 if ord(c) >= 64 else ord(c) for c in text)
                    assert screen[row * 40:row * 40 + len(text)] == expected_line, (page, row, line)
                assert screen[24 * 40 + 6] == page + 49
                assert screen[24 * 40 + 11] == page_count + 48
                capture('docs-page-' + str(page + 1))
                if page != page_count - 1:
                    event(8, 'doc_wait')
            event(8, 'doc_wait')
            assert v.memory(labels['doc_page'], labels['doc_page']) == b'\0'
            event(4, 'doc_wait')
            assert v.memory(labels['doc_page'], labels['doc_page']) == bytes([page_count - 1])
            event(16)
            report['checks'].append('All guide pages accessible with master NO; forward/backward wrap works')
            report['every_guide_line_and_page_counter_verified'] = True
            report['game_action'] = start_action(v, a.out, a.build_folder, 'game')
            v.resume_until(0x02e8, timeout=30)
            assert v.registers()['A'] == 0

            launch()
            choices = [True, False, True, False, True, False]
            report['master_yes'] = select_master_and_options(v, a.out, a.build_folder,
                                                             master=True, flags=choices)
            capture('individual-answers-review')
            expected = bytearray([int(x) for x in choices] + [0, 1])
            event(2)
            for index in range(6):
                event(16)
                expected[index] ^= 1
                assert v.memory(0x2003, 0x200a) == expected
                event(2)
            for _ in range(6):
                event(8)
            assert v.memory(0x2009, 0x2009) == b'\6'
            event(8)
            assert v.memory(0x2009, 0x2009) == b'\0'
            event(4)
            assert v.memory(0x2009, 0x2009) == b'\6'
            capture('review-options-and-world7')
            report['checks'].append('Six independent answers/review toggles and both world wraps')
            for _ in range(4):
                event(2)
            assert v.memory(labels['selected_option'], labels['selected_option']) == b'\0'
            event(16)
            assert v.memory(0x2003, 0x200a) == bytes(8)
            report['checks'].append('Changing availability to NO clears six options and world')
            report['story_action'] = start_action(v, a.out, a.build_folder, 'story')
            v.resume_until(0x02e8, timeout=30)
            assert v.registers()['A'] == 1
            report['status'] = 'pass'
    except BaseException as error:
        report['status'] = 'fail'
        report['error'] = repr(error)
        try:
            report['failure_registers'] = v.registers()
            v.snapshot(a.out / 'failure.vsf')
            capture('failure')
        except BaseException as extra:
            report['capture_error'] = repr(extra)
        raise
    finally:
        report['closure'] = v.close()
        save()
    print(json.dumps({k: report[k] for k in ('status', 'frontend_sha256', 'checks')}, indent=2))


if __name__ == '__main__':
    main()
