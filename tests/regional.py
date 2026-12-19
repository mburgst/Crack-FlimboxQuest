"""Shared explicit video-standard selection and runtime evidence for native tests.

VICE's documented C64 switches select MachineVideoStandard1/2/3 for PAL,
NTSC and old NTSC.  Set the matching power-grid frequency as well, and query
the running emulator after startup/restore so a PAL snapshot cannot silently
turn an intended NTSC qualification into another PAL run.
Primary reference: https://vice-emu.sourceforge.io/manual/vice.pdf,
C64 command-line options; https://vice-emu.sourceforge.io/vice_13.html,
binary Resource Get0x51.
"""
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
VIDEO_STANDARDS = {'pal': 1, 'ntsc': 2, 'ntscold': 3}


def add_regional_arguments(parser, *, build_folder=True):
    parser.add_argument('--video', choices=tuple(VIDEO_STANDARDS), default='pal',
                        help='Explicit emulator video standard; verified after any snapshot restore')
    if build_folder:
        parser.add_argument('--build-folder', type=Path, default=ROOT / 'Build/Regional-PAL',
                            help='Build manifest, regional resource PRGs and generated symbols')


def video_cli(video):
    assert video in VIDEO_STANDARDS
    return ['-power50' if video == 'pal' else '-power60']


def resource_integer(vice, name):
    encoded = name.encode('ascii')
    result = vice.request(0x51, bytes([len(encoded)]) + encoded)
    assert len(result) >= 2 and result[0] == 1, (name, result.hex())
    length = result[1]
    assert len(result) == 2 + length and 1 <= length <= 4
    return int.from_bytes(result[2:], 'little')


def verify_video(vice, video):
    actual = resource_integer(vice, 'MachineVideoStandard')
    expected = VIDEO_STANDARDS[video]
    assert actual == expected, ('Snapshot/emulator video standard mismatch', video, actual, expected)
    power = resource_integer(vice, 'MachinePowerFrequency')
    assert power == (50 if video == 'pal' else 60), ('Power frequency mismatch', video, power)
    return dict(requested=video, MachineVideoStandard=actual,
                MachinePowerFrequency=power, VICIIModel=resource_integer(vice, 'VICIIModel'))


def emulated_clock(vice):
    """Return the latest main-CPU history timestamp in emulated CPU cycles.

    Uses the same VICE3.10 extended-history record layout as tools/history.py.
    It does not use host elapsed time, which includes monitor and process load.
    """
    data = vice.request(0x86, struct.pack('<BI', 0, 1))
    assert len(data) >= 5 and int.from_bytes(data[:4], 'little') == 1, 'No CPU history timestamp'
    end = 5 + data[4]
    cursor = 5
    register_count = int.from_bytes(data[cursor:cursor + 2], 'little')
    cursor += 2
    for _ in range(register_count):
        cursor += data[cursor] + 1
    assert cursor + 8 <= end <= len(data), 'Malformed CPU history clock record'
    return int.from_bytes(data[cursor:cursor + 8], 'little')


def sample_irq_ticks(vice, address, count=60):
    """Measure cycles per repeated native IRQ checkpoint, with no RAM edits."""
    assert count > 0
    vice.resume_until(address, timeout=30)
    first = emulated_clock(vice)
    for _ in range(count):
        vice.resume_until(address, timeout=30)
    last = emulated_clock(vice)
    assert last > first
    return dict(checkpoint=hex(address), ticks=count, elapsed_cpu_cycles=last - first,
                mean_cpu_cycles_per_tick=(last - first) / count,
                method='VICE main-CPU history clock, emulated cycles; no host-time estimate')
