"""Original-byte-guarded regional game patches and tiny raw support resources.

This module never reads a third-party crack. Its patch guards describe the
decoded original resources; the enclosing builder applies them to its own
original-derived PAL base. See Analysis/ntsc-baseline-* and title-sync-*.
"""
from pathlib import Path
import re
import hashlib


def _labels(path):
    return {name: int(value, 16) for name, value in re.findall(
        r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)', path.read_text(), re.M | re.I)}


def build_support(out, assemble, video='ntsc', high_address=0x0300, source='Source/ntsc-support.asm'):
    if video == 'pal':
        return dict(files=[], patches=[], symbols={})
    assert video in ('ntsc', 'ntscold')
    out = Path(out)
    assemble(source, 'ntsc-support')
    symbols = _labels(out / 'ntsc-support-labels.txt')
    binary = (out / 'ntsc-support.prg').read_bytes()
    assert int.from_bytes(binary[:2], 'little') == high_address
    assert symbols['ntsc_high_end'] <= high_address + 0x40
    high_size = 0x40
    low_size = symbols['ntsc_low_end'] - 0x0121
    assert low_size <= 0x1f and len(binary) == 2 + high_size + low_size
    (out / 'ntsc-high.prg').write_bytes(binary[:2 + high_size])
    (out / 'ntsc-low.prg').write_bytes(b'\x21\x01' + binary[2 + high_size:])
    patches = []

    def patch(resource_id, address, before, after, reason):
        patches.append(dict(resource_id=resource_id, address=address,
                            before=before, after=after, reason=reason))

    def jsr(address):
        return '20' + int(address).to_bytes(2, 'little').hex()

    for address in (0xacdd, 0xacf6):
        patch(0x10, address, '2c11d010fb', 'ad12d030fb',
              'NTSC foreground cannot observe D011 high while bottom IRQ owns lines256-262')
    patch(0x10, 0xad88, '2000b0', jsr(symbols['ntsc_title_music']),
          'Run the original title SID player on five of six NTSC fields')
    patch(0x12, 0x10dc, '2000c0', jsr(symbols['ntsc_title_music']),
          'Use the story-selected title music gate for the original C000 player')
    for address in (0x16ad, 0x1d7a, 0x7cb7, 0x7efb):
        patch(0x13, address, '85038604', jsr(symbols['ntsc_frame_gate']) + 'ea',
              'Preserve all raster IRQ rendering while holding original logic one field in six')
    patch(0x13, 0x21a3, '850384058604', jsr(symbols['ntsc_frame_gate']) + '8405ea',
          'Clock transition audio independently of music enable while preserving its original register saves')
    patch(0x13, 0x1b64, 'a432', 'a000',
          'Display only the genuine user-pause bit cached by the regional frame gate')
    patch(0x13, 0x16fe, 'a53af05c', jsr(symbols['ntsc_death_gate']) + 'ea',
          'Hold the original death countdown on the same one-in-six logical fields')
    # This is our pinned PAL conversion's inactive Bitfire utility hook, not
    # pristine game code. CONFIG_GAPS=1 only calls it from generic link_player;
    # this conversion retains the original game IRQs instead of that handler.
    patch(0x13, 0x767e, 'ee6577d003ee66774c0308', '243230034c045160eaeaea',
          'Reclaim inactive converted Bitfire music hook for a temporary-pause-bit SFX gate')
    patch(0x13, 0x2a6f, '4c0451', '4c7e76',
          'Clock the original SFX sequencer on five of six fields; retain original tone commands')
    for address in (0x22c3, 0x2a5d, 0x7ce3, 0x7f90):
        patch(0x13, address, '200655', jsr(symbols['ntsc_main_music']),
              'Call the original main SID player on five of six NTSC fields')
    patch(7, 0x91e5, '200655', jsr(symbols['ntsc_main_music']),
          'Keep ending music at the original approximate50Hz tick rate')
    for address in (0x9196, 0x96bb):
        patch(7, address, '85038604', jsr(symbols['ntsc_frame_gate']) + 'ea',
              'Advance the ending logical clock while retaining every native raster field')
    patch(7, 0x9209, 'a9008559', jsr(symbols['ntsc_ending_tick']) + 'ea',
          'Clock ending foreground waits from the logical music tick, with all raster IRQs retained')
    patch(7, 0x96e7, 'a9008559200655',
          jsr(symbols['ntsc_main_music']) + jsr(symbols['ntsc_ending_tick']) + 'ea',
          'Use the same post-music logical ending tick in the alternate ending IRQ')
    # These are contiguous split low/high note tables, not instruction streams.
    # Read-only original-player audits and600 calls/tune are recorded separately.
    pitch_tables = []
    root = Path(__file__).resolve().parents[1]
    for resource_id, source, low, count, guard in [
        (0x13, '13-0803-9a7f.prg', 0x5b57, 96,
         '8154c6bce45e204e7ca430b18481de79277815513b8cfd089c2466443ec07d52'),
        (0x10, '10-b000-c7ff.prg', 0xb0f3, 95,
         '3a92503b13daeeca5edbf9a64ce6ba231646c1a704d28a78142653d44bc559ed'),
        (0x12, '12-0800-cfff.prg', 0xc0f3, 95,
         '3a92503b13daeeca5edbf9a64ce6ba231646c1a704d28a78142653d44bc559ed')]:
        raw = (root / 'Analysis/Resources' / source).read_bytes()
        origin = int.from_bytes(raw[:2], 'little')
        at = low - origin + 2
        before = raw[at:at + 2 * count]
        assert len(before) == 2 * count and hashlib.sha256(before).hexdigest() == guard
        words = [before[i] | before[count + i] << 8 for i in range(count)]
        scaled = [(word * 985248 + 1022730 // 2) // 1022730 for word in words]
        after = bytes(word & 255 for word in scaled) + bytes(word >> 8 for word in scaled)
        patch(resource_id, low, before.hex(), after.hex(),
              'Scale original nominal SID note frequencies for the PAL/NTSC clock ratio985248/1022730')
        pitch_tables.append(dict(resource_id=resource_id, low_address=low, high_address=low + count,
                                 words=count, original_split_sha256=guard,
                                 ntsc_split_sha256=hashlib.sha256(after).hexdigest()))
    return dict(files=[dict(name='ntsc-high', role='NTSC logic/ending timing', packing='raw'),
                       dict(name='ntsc-low', role='NTSC title/main music timing', packing='raw')],
                patches=patches,
                symbols={k: v for k, v in symbols.items() if k.startswith('ntsc_')},
                install=dict(indices=[19, 20], original_resource=0x11,
                             title_jump_high_address=symbols['ntsc_title_music_jump'] + 2,
                             story_jump_high_value=0xc0),
                mutable_state=[symbols['ntsc_title_phase'], symbols['ntsc_main_phase']],
                owned_pause_mask=0x80,
                converted_utility_slots=[dict(address=0x767e, length=11,
                    source='pinned original-derived PAL Bitfire conversion',
                    original_bitfire_symbol='link_music_play',
                    inactive_reason='CONFIG_GAPS=1 generic link_player is not installed')],
                nominal_pitch_tables=pitch_tables,
                clock_scale=dict(pal=985248, ntsc=1022730, rounding='nearest integer'),
                counter_domains=dict(raster_irqs='native NTSC every field',
                                     gameplay_phase_1e='five fields of six',
                                     main_music='five fields of six',
                                     timer='original49 logical calls per decrement',
                                     ending_wait='five fields of six',
                                     sound_effect_player='five fields of six; original unscaled tone commands'))
