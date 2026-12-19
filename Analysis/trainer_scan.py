from pathlib import Path
from itertools import groupby
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler
root=Path(__file__).resolve().parents[1]
b=(root/'Analysis/Resources/13-0803-9a7f.prg').read_bytes()[2:]
m=MPU();m.memory[0x803:0x803+len(b)]=b;d=Disassembler(m)
print('Repeated ranges >=32bytes')
start=0x803
for k,g in groupby(b):
    n=len(list(g))
    if n>=32:print(hex(start),hex(start+n-1),n,hex(k))
    start+=n
print('Keyboard and safety-sensitive code')
for lo,hi in [(0x7a00,0x7a7f),(0x7cc0,0x7e20),(0x1170,0x11c0)]:
    print('RANGE',hex(lo),hex(hi))
    a=lo
    while a<=hi:
        n,t=d.instruction_at(a);print(f'{a:04x} {bytes(m.memory[a:a+n]).hex():6} {t}');a+=n
