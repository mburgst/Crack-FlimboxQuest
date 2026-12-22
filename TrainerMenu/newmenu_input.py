"""Input helpers for the TrainerMenuKit frontend, same interface as
tests/frontend_input.py, so tests/qualify_ultimate_game.py runs unchanged.

Only emulator input is changed (KEYBOARD snapshot matrix, joystick through
the monitor). No C64 RAM is written.
"""
from pathlib import Path
import os
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.append(str(ROOT.parent / 'TrainerMenuKit/tests'))
from keyboard_matrix import set_keys  # noqa: E402

MENU = ROOT / os.environ.get('FLIMBO_MENU_BUILD', 'Build/TrainerMenu')
KIT = MENU / 'kit'


def _labels(path):
    return {n: int(v, 16) for n, v in re.findall(r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)', Path(path).read_text(), re.M | re.I)}


def frontend_labels(build_folder):
    tag = Path(build_folder).name.split('-')[-1].upper()
    labels = _labels(MENU / tag / 'frontend-labels.txt')
    kit = _labels(KIT / 'trainer-menu.labels')
    labels.update({'kit_' + k: v for k, v in kit.items()})
    labels['wizard_master_wait'] = kit['tm_frame']
    return labels


def _device(vice, value):
    name = b'JoyPort2Device'
    vice.request(0x52, bytes([1, len(name)]) + name + b'\4' + struct.pack('<I', value))


def _frames(vice, labels, n):
    for _ in range(n):
        vice.resume_until(labels['kit_tm_frame'], timeout=30)


def _press(vice, folder, labels, key):
    _device(vice, 0)
    set_keys(vice, Path(folder) / 'kbd', [key])
    _frames(vice, labels, 2)
    set_keys(vice, Path(folder) / 'kbd', [])
    _frames(vice, labels, 10)


def _show(vice, folder, name):
    for _ in range(3):
        vice.run_instructions(60000)
    assert vice.memory(0xd011, 0xd011, 'io')[0] & 0x10, 'guide display is blanked'
    vice.screenshot(Path(folder) / name)


def _values(vice, labels):
    base = labels['kit_tm_values']
    return list(vice.memory(base, base + 8))


def select_master_and_options(vice, folder, build_folder, master=False, flags=None,
                              start_world=0, at_prompt=False):
    """Set master, the six trainers and the start world with the menu hotkeys,
    then visit the guide (D) once: leaving the menu writes $2003..$200a."""
    labels = frontend_labels(build_folder)
    flags = [False] * 6 if flags is None else [bool(f) for f in flags]
    assert len(flags) == 6 and 0 <= start_world <= 6
    assert master or (not any(flags) and start_world == 0)
    folder = Path(folder)
    if not at_prompt:
        vice.resume_until(labels['kit_tm_frame'], timeout=90)
    _device(vice, 0)
    _frames(vice, labels, 20)
    defaults = _values(vice, labels)
    assert defaults == [0, 0, 0, 0, 0, 0, 0, 0, 1], ('menu defaults', defaults)
    vice.screenshot(folder / 'newmenu-01-defaults.png')
    events = []
    if master:
        _press(vice, folder, labels, 'T')
        events.append('T')
    for index, enabled in enumerate(flags):
        if enabled:
            _press(vice, folder, labels, str(index + 1))
            events.append(str(index + 1))
    for _ in range(start_world):
        _press(vice, folder, labels, '7')
        events.append('7')
    values = _values(vice, labels)
    want = [int(master), 0] + [int(f) for f in flags] + [start_world + 1]
    assert values == want, ('menu values', values, want)
    vice.screenshot(folder / 'newmenu-02-selected.png')
    # Guide: D leaves the menu (stores written), page right, D returns.
    set_keys(vice, folder / 'kbd', ['D'])
    vice.resume_until(labels['kit_tm_exit'], timeout=30)
    set_keys(vice, folder / 'kbd', [])
    vice.resume_until(labels['show_docs'], timeout=30)
    vice.resume_until(labels['doc_wait'], timeout=30)
    stored = list(vice.memory(0x2003, 0x200a))
    _show(vice, folder, 'newmenu-03-guide-page1.png')
    _device(vice, 37)
    vice.joystick(1, 255 ^ 8)
    vice.resume_until(labels['wait_release'], timeout=30)
    vice.joystick(1, 255)
    _device(vice, 0)
    vice.resume_until(labels['doc_wait'], timeout=30)
    page = vice.memory(labels['doc_page'], labels['doc_page'])[0]
    assert page == 1, ('guide page after RIGHT', page)
    _show(vice, folder, 'newmenu-04-guide-page2.png')
    set_keys(vice, folder / 'kbd', ['D'])
    vice.resume_until(labels['wait_release'], timeout=30)
    set_keys(vice, folder / 'kbd', [])
    vice.resume_until(0x2013, timeout=30)          # TM_RESUME
    _frames(vice, labels, 15)
    assert _values(vice, labels) == want, 'values kept after the guide'
    expected = [int(f) if master else 0 for f in flags] + [start_world if master else 0, int(master)]
    assert stored == expected, ('stored before guide', stored, expected)
    return dict(master='YES' if master else 'NO', individual_answers=flags, start_world=start_world,
                expected_options=expected, hotkeys=events, guide_pages_checked=2,
                stored_on_guide_exit=stored, only_emulator_input_changed=True)


def start_action(vice, folder, build_folder, action):
    key = {'game': 'F1', 'story': 'F3'}[action]
    labels = frontend_labels(build_folder)
    _device(vice, 0)
    set_keys(vice, Path(folder) / 'kbd', [key])
    vice.resume_until(labels['kit_tm_exit'], timeout=30)
    set_keys(vice, Path(folder) / 'kbd', [])
    vice.resume_until(labels['leave_menu'], timeout=30)
    return dict(action=action, input=key + ' hotkey')
