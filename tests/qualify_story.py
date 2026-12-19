"""Cold native Bitfire menu/story loading and original-resource comparison.

Story selection uses PC=$01d3 at the menu's keyboard wait; no game bytes are
injected. RAM is captured at PC=$1000 before the story's first instruction.
"""
from __future__ import annotations
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import shutil
import struct
import time

from hidden_vice import HiddenViceBinary


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compare(ram: bytes, resource: Path) -> dict:
    prg = resource.read_bytes()
    start = int.from_bytes(prg[:2], 'little')
    expected = prg[2:]
    actual = ram[start:start + len(expected)]
    differences = [{'address': f'{start + i:04x}', 'expected': wanted, 'actual': got}
                   for i, (wanted, got) in enumerate(zip(expected, actual)) if wanted != got]
    ranges = []
    for row in differences:
        address = int(row['address'], 16)
        if ranges and address == int(ranges[-1]['end'], 16) + 1:
            ranges[-1]['end'] = f'{address:04x}'
            ranges[-1]['bytes'] += 1
        else:
            ranges.append({'start': f'{address:04x}', 'end': f'{address:04x}', 'bytes': 1})
    return {'resource': str(resource.resolve()), 'start': f'{start:04x}',
            'end_exclusive': f'{start + len(expected):04x}', 'bytes': len(expected),
            'expected_sha256': sha(expected), 'actual_sha256': sha(actual),
            'byte_exact': actual == expected, 'mismatching_bytes': len(differences),
            'difference_ranges': ranges, 'first_differences': differences[:256]}


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument('--image', type=Path, default=root / 'Dist/FlimbosQuest-Bitfire-Dali.d64')
    parser.add_argument('--folder', type=Path,
                        default=root / 'Analysis/Native' / ('bitfire-story-' + datetime.now().strftime('%Y%m%dT%H%M%S')))
    parser.add_argument('--samples', type=int, default=6)
    parser.add_argument('--interval', type=float, default=.75)
    parser.add_argument('--device', type=int, choices=[8, 9, 10, 11], default=8)
    parser.add_argument('--passive', type=int, choices=[8, 9, 10, 11], action='append', default=[])
    parser.add_argument('--cold-basic', action='store_true',
                        help='Native KERNAL LOAD from selected device, then RUN; no image autostart')
    args = parser.parse_args()
    folder = args.folder.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    media = folder / 'working-copy.d64'
    shutil.copyfile(args.image.resolve(), media)
    passive = sorted(set(args.passive))
    if args.device in passive:
        parser.error('The active device cannot also be passive')
    extras = ['+autostart-handle-tde']
    for device in range(8, 12):
        extras += [f'-drive{device}type', '0']
    for device in [args.device] + passive:
        extras += [f'-drive{device}type', '1541', f'-drive{device}truedrive']
    extras += [f'-{args.device}', str(media)]
    passive_files = []
    for device in passive:
        path = folder / f'passive-{device}-ordinary-extraction.d64'
        shutil.copyfile(root / 'Dist/FlimbosQuest-Extracted-Dali.d64', path)
        extras += [f'-{device}', str(path)]
        passive_files.append({'device': device, 'path': str(path), 'before_sha256': sha(path.read_bytes())})
    report = {'scope': 'PAL true-drive 1541 coldboot; story branch selected by PC override',
              'input_image': str(args.image.resolve()), 'image_sha256': sha(media.read_bytes()),
              'emulator': r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe',
              'device': args.device, 'passive_devices': passive, 'passive_files': passive_files,
              'start_method': 'cold BASIC native KERNAL LOAD/RUN' if args.cold_basic or args.device != 8 else 'VICE image autostart',
              'drive': '1541', 'samples': [], 'status': 'running'}
    vice = HiddenViceBinary(Path(report['emulator']), folder / 'vice.log',
                            extra_cli=extras)

    def save() -> None:
        (folder / 'qualification.json').write_text(json.dumps(report, indent=2) + '\n')

    try:
        with vice:
            resources = [('AutostartHandleTrueDriveEmulation', 0), ('Speed', 0)]
            for device in [args.device] + passive:
                resources += [(f'TrapDevice{device}', 0), (f'Drive{device}TrueEmulation', 1)]
            for name, value in resources:
                key = name.encode('ascii')
                vice.request(0x52, bytes([1, len(key)]) + key + b'\4' + struct.pack('<I', value))
            if args.cold_basic or args.device != 8:
                vice.resume_until(0xa474, timeout=60)
                command = f'LOAD"*",{args.device},1\rRUN\r'.encode('ascii')
                report['basic_keyboard_command'] = command.decode('ascii')
                vice.key_buffer(command)
            else:
                vice.autostart(media)
            vice.resume_until(0x01c0, timeout=60)
            menu = vice.memory(0, 65535)
            (folder / 'ram-menu.bin').write_bytes(menu)
            vice.snapshot(folder / 'menu.vsf')
            vice.screenshot(folder / 'menu.png')
            report['menu_registers'] = vice.registers()
            report['menu_active_device_ba'] = menu[0xba]
            assert menu[0xba] == args.device, ('menu active device', menu[0xba], args.device)
            report['menu_comparison'] = compare(menu, root / 'Analysis/Resources/11-6000-6bff.prg')
            save()
            print('cold menu reached; exact=', report['menu_comparison']['byte_exact'], flush=True)
            vice.set_registers(PC=0x01d3)
            vice.resume_until(0x1000, timeout=60)
            story = vice.memory(0, 65535)
            (folder / 'ram-story-entry.bin').write_bytes(story)
            vice.snapshot(folder / 'story-entry.vsf')
            vice.screenshot(folder / 'story-entry.png')
            report['story_entry_registers'] = vice.registers()
            report['story_active_device_ba'] = story[0xba]
            assert story[0xba] == args.device, ('story active device', story[0xba], args.device)
            report['story_comparison'] = compare(story, root / 'Analysis/Resources/12-0800-cfff.prg')
            save()
            print('story entry reached; exact=', report['story_comparison']['byte_exact'], flush=True)
            for index in range(args.samples):
                vice.request(0xaa)
                time.sleep(args.interval)
                registers = vice.registers()
                ram = vice.memory(0, 65535)
                vice.snapshot(folder / f'story-{index:02}.vsf')
                vice.screenshot(folder / f'story-{index:02}.png')
                report['samples'].append({'sample': index, 'registers': registers,
                                           'ram_sha256': sha(ram),
                                           'screen_sha256': sha(ram[0x0400:0x0800]),
                                           'screenshot': f'story-{index:02}.png'})
                save()
                print('story sample', index, 'PC', hex(registers['PC']), flush=True)
            report['status'] = 'pass' if (report['story_comparison']['byte_exact'] and
                                         report['menu_comparison']['byte_exact']) else 'resource-memory-mismatch'
    except BaseException as error:
        report['status'] = 'error'
        report['error'] = repr(error)
        raise
    finally:
        report['closure'] = vice.close()
        report['working_image_after_sha256'] = sha(media.read_bytes())
        for row in passive_files:
            row['after_sha256'] = sha(Path(row['path']).read_bytes())
            row['unchanged'] = row['before_sha256'] == row['after_sha256']
        save()
        print(json.dumps({'folder': str(folder), 'status': report['status'],
                          'closure': report['closure']}, indent=2), flush=True)
    if report['status'] != 'pass':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
