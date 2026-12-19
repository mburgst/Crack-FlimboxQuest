"""Check documented C64 shop prices using unchanged original purchase code."""
from pathlib import Path
import hashlib
import json
from py65.devices.mpu6502 import MPU

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'Analysis/Resources/13-0803-9a7f.prg'
raw = source.read_bytes()
expected = '5b32f0d44394d172162577f7fd13c30beaa629957073e22df5d59f80675b0c31'
assert hashlib.sha256(raw).hexdigest() == expected
origin = int.from_bytes(raw[:2], 'little')
base = [0] * 65536
base[origin:origin + len(raw) - 2] = raw[2:]
rows = []
for index, name, price in [(0, 'super scroll', 2500), (2, 'super weapon', 350),
                           (3, 'scroll', 400), (4, 'extra time', 300),
                           (5, 'invulnerability', 250)]:
    cpu = MPU()
    cpu.memory[:] = base
    cpu.memory[0x02ab:0x02ae] = [0, 0x50, 0]  # Fixture cash5000, BCD005000.
    cpu.memory[0x3f] = 0                       # No already-owned item.
    cpu.memory[0x225a] = index
    cpu.x = index
    cpu.pc = 0x226b
    count = 0
    while cpu.pc not in (0x22aa, 0x22b0):
        cpu.step()
        count += 1
        assert count < 100
    assert cpu.pc == 0x22aa                    # Stop before sound/dispatch.
    bcd = f'{base[0x73bf + index]:02x}{base[0x73c5 + index]:02x}'
    after = ''.join(f'{value:02x}' for value in cpu.memory[0x02ab:0x02ae])
    assert int(bcd) == price and int(after) == 5000 - price
    target = base[0x73cb + index] + 256 * base[0x73d1 + index]
    rows.append(dict(index=index, item=name, price_decimal=price, price_bcd=bcd,
                     dispatch=f'{target:04x}', balance_before_bcd='005000',
                     balance_after_bcd=after, instructions=count))
result = dict(status='pass', source=source.relative_to(ROOT).as_posix(),
              source_sha256=expected,
              scope='Read original price tables and execute unmodified original decimal purchase-cost path226b..22aa; stop before shop-sound dispatch. Flat6502 proof, not native shop presentation.',
              price_high_table='73bf..73c4', price_low_table='73c5..73ca',
              dispatch_low_table='73cb..73d0', dispatch_high_table='73d1..73d6',
              rows=rows,
              title_controls=dict(scan_address='7aeb..7b20', keyboard_row='CIA1 PA=fe',
                  F1='PB4 toggles bit7 of6b at7b01', F3='PB5 toggles bit0 of6b at7b15'),
              manual_discrepancy='Kixx transcription lists weapon300/time350; original C64 executable has weapon350/time300. Invulnerability250 is present in code but absent from transcription price table.')
(ROOT / 'Analysis/docs-original-code-audit.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps(dict(status='pass', source_sha256=expected, prices={row['item']: row['price_decimal'] for row in rows}), indent=2))
