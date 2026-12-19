"""Device-response fixture: ignore only the installer execution probe.

The complete C64 program remains unchanged. A fully emulated serial drive
has its probe RAM byte restored before the original RTS, modelling the unchanged
M-R response of a device ignoring this unknown M-E command. CPU registers and
program counters are untouched. This is not SD2IEC emulation.
"""
import hashlib
import struct
import time


def ignore_krill_probe(vice, device):
    space = device - 7
    response = vice.request(0x12, struct.pack('<HHBBBBB', 0x0212, 0x0212, 1, 1, 4, 0, space))
    ident = struct.unpack_from('<I', response)[0]
    vice.events.clear()
    vice.request(0xaa)
    deadline, hit = time.monotonic() + 60, False
    while True:
        if vice.events:
            command, body = vice.events.pop(0)
        else:
            command, error, _, body = vice.receive(deadline)
            assert not error
        if command == 0x11 and len(body) >= 13 and body[4]:
            hit = struct.unpack_from('<I', body)[0] == ident
        if command == 0x62 and hit:
            break
    vice.delete_checkpoint(ident)
    probe = vice.request(0x01, struct.pack('<BHHBH', 0, 0x020a, 0x0212, space, 0))[2:]
    assert probe == bytes.fromhex('a9ff4d00038d000360'), probe.hex()
    complemented = vice.request(0x01, struct.pack('<BHHBH', 0, 0x0300, 0x0300, space, 0))[2:]
    original = bytes([complemented[0] ^ 255])
    main_before, ram_before = vice.registers(), vice.memory(0, 65535)
    vice.request(0x02, struct.pack('<BHHBH', 0, 0x0300, 0x0300, space, 0) + original)
    main_after, ram_after = vice.registers(), vice.memory(0, 65535)
    assert main_before == main_after and ram_before == ram_after
    assert vice.request(0x01, struct.pack('<BHHBH', 0, 0x0300, 0x0300, space, 0))[2:] == original
    return dict(kind='Device ignores execution probe; full serial emulation throughout',
                device=device, drive_probe_return='0x0212',
                response='Restore drive $0300 before original RTS; next M-R returns unchanged value',
                original_probe_bytes=probe.hex(), drive_ram_0300=original.hex(),
                c64_registers_and_ram_unchanged_by_fixture=True,
                c64_ram_sha256=hashlib.sha256(ram_before).hexdigest(),
                physical_sd2iec_emulated=False)
