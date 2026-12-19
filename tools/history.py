import sys,struct
from pathlib import Path
from py65.disassembler import Disassembler
from py65.devices.mpu6502 import MPU
b=Path(sys.argv[1]).read_bytes();off=4;num=int.from_bytes(b[:4],'little');m=MPU();d=Disassembler(m)
for i in range(num):
    size=b[off];end=off+size+1;off+=1;n=int.from_bytes(b[off:off+2],'little');off+=2;r={}
    for j in range(n):
        s=b[off];p=b[off+1:off+1+s];r[p[0]]=int.from_bytes(p[1:],'little');off+=s+1
    cycles=int.from_bytes(b[off:off+8],'little');off+=8;s=b[off];off+=1;ins=b[off:off+s];off=end
    pc=r[3];m.memory[pc:pc+len(ins)]=ins
    print(f'{cycles:10d} {pc:04x} {ins.hex():6} {d.instruction_at(pc)[1]:18} A={r.get(0,0):02x} X={r.get(1,0):02x} Y={r.get(2,0):02x} SP={r.get(4,0):02x}')
