"""Native input helpers for the master/individual trainer-question frontend.

Only emulator input state is changed. All choices are made through the shipped
keyboard/joystick code; this helper never writes frontend or trainer RAM.
"""
from pathlib import Path
import re
import struct
from keyboard_snapshot import set_keys
from regional import resource_integer


def frontend_labels(build_folder):
    return {name: int(value, 16) for name, value in re.findall(
        r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)',
        (Path(build_folder) / 'frontend-labels.txt').read_text(), re.M | re.I)}


def _device(vice, value):
    name = b'JoyPort2Device'
    vice.request(0x52, bytes([1, len(name)]) + name + b'\4' + struct.pack('<I', value))


def _tag(folder, base):
    folder = Path(folder)
    candidate = base
    index = 0
    while (folder / (candidate + '-before.vsf')).exists():
        index += 1
        candidate = base + '-' + str(index)
    return candidate


def _answer(vice, folder, labels, yes, tag):
    _device(vice, 0)
    event = set_keys(vice, Path(folder), _tag(folder, tag + '-down'), ['Y' if yes else 'N'])
    vice.resume_until(labels['wait_release'], timeout=30)
    released = set_keys(vice, Path(folder), _tag(folder, tag + '-release'))
    return dict(answer='YES' if yes else 'NO', down=event, release=released)


def select_master_and_options(vice, folder, build_folder, master=False, flags=None,
                              start_world=0, at_prompt=False):
    """Answer master and six individual questions, ending at the review menu.

    start_world is zero based. A master-NO game must retain the ordinary world0
    start and all six inactive trainers. When master is YES, every flag receives
    its own explicit answer, including the all-off configuration.
    """
    labels = frontend_labels(build_folder)
    flags = [False] * 6 if flags is None else [bool(value) for value in flags]
    assert len(flags) == 6 and 0 <= start_world <= 6
    assert master or (not any(flags) and start_world == 0), 'Master NO requires a clean game'
    if not at_prompt:
        vice.resume_until(labels['wizard_master_wait'], timeout=90)
    screenshots=[]
    def capture_prompt(stem):
        path=Path(folder)/(stem+'.png')
        index=0
        while path.exists():
            index+=1
            path=Path(folder)/(stem+'-'+str(index)+'.png')
        vice.screenshot(path)
        screenshots.append(path.name)
    capture_prompt('wizard-master-prompt')
    events = [_answer(vice, folder, labels, master, 'wizard-master')]
    if master:
        for index, enabled in enumerate(flags):
            vice.resume_until(labels['wizard_option_wait'], timeout=30)
            actual_index = vice.memory(labels['wizard_question_index'], labels['wizard_question_index'])[0]
            assert actual_index == index, ('Individual trainer question index', actual_index, index)
            capture_prompt('wizard-trainer-'+str(index)+'-prompt')
            events.append(_answer(vice, folder, labels, enabled, 'wizard-trainer-' + str(index)))
    vice.resume_until(labels['menu_wait'], timeout=30)
    if start_world:
        def joy(bits):
            _device(vice, 37)
            vice.joystick(1, 255 ^ bits)
            vice.resume_until(labels['wait_release'], timeout=30)
            vice.joystick(1, 255)
            vice.resume_until(labels['menu_wait'], timeout=30)
        # World selection follows master and the six trainer rows.
        selected = vice.memory(labels['selected_option'], labels['selected_option'])[0]
        while selected != 7:
            joy(2)
            selected = vice.memory(labels['selected_option'], labels['selected_option'])[0]
        for _ in range(start_world):
            joy(8)
    expected = bytes([int(value) for value in flags] + [start_world, int(master)])
    actual = vice.memory(0x2003, 0x200a)
    assert actual == expected, ('Frontend choices differ', list(actual), list(expected))
    return dict(master='YES' if master else 'NO', individual_answers=[bool(x) for x in flags],
                start_world=start_world, expected_options=list(expected), input_events=events,
                prompt_screenshots=screenshots,
                only_emulator_input_changed=True)


def start_action(vice, folder, build_folder, action='game'):
    """Press/release the shipped F1/F3 action; caller waits for the load target."""
    assert action in ('game', 'story')
    labels = frontend_labels(build_folder)
    _device(vice, 0)
    key = 'F1' if action == 'game' else 'F3'
    event = set_keys(vice, Path(folder), _tag(folder, 'frontend-' + action + '-down'), [key])
    vice.resume_until(labels['wait_release'], timeout=30)
    released = set_keys(vice, Path(folder), _tag(folder, 'frontend-' + action + '-release'))
    return dict(action=action, down=event, release=released, only_emulator_input_changed=True)


def mute_attract_music(vice, folder, muted=True):
    """Use original attract-screen F1 to set music mute before starting play.

    Call after reaching original attract code$7b2d and before its new fire edge.
    The F1 handler at$7b01/$7b19 is original code, not the in-game lives trainer.
    No C64 RAM is written by this fixture.
    """
    previous_device = resource_integer(vice, 'JoyPort2Device')
    before = vice.memory(0x6b, 0x6b)[0]
    result = dict(requested_muted=bool(muted), before_6b=before,
                  original_handler='7b01 LDA6b/EOR80 ->7b19 STA6b', only_emulator_input_changed=True)
    if bool(before & 0x80) != bool(muted):
        _device(vice, 0)
        result['down'] = set_keys(vice, Path(folder), _tag(folder, 'attract-mute-F1-down'), ['F1'])
        vice.resume_until(0x7b01, timeout=30)
        vice.resume_until(0x7b1b, timeout=30)  # Original STA$6b has executed.
        result['after_6b'] = vice.memory(0x6b, 0x6b)[0]
        assert bool(result['after_6b'] & 0x80) == bool(muted)
        result['release'] = set_keys(vice, Path(folder), _tag(folder, 'attract-mute-F1-release'))
        vice.resume_until(0x7b1e, timeout=30)  # Original release/debounce path.
        _device(vice, previous_device)
        if previous_device == 37:
            vice.joystick(1, 255)
    else:
        result.update(after_6b=before, already_in_requested_state=True)
    return result
