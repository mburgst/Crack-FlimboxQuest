"""Exercise emitted fallback bridges with distinct KERNAL and music state."""
from pathlib import Path
import argparse,re,json,hashlib
from py65.devices.mpu6502 import MPU

class BankedMemory(list):
    def __getitem__(self, address):
        if isinstance(address,int) and address in (0xfffe,0xffff) and super().__getitem__(1)&2:
            return 0 if address==0xfffe else 0xf1
        return super().__getitem__(address)

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--build',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
symbols={k:int(v,16) for k,v in re.findall(r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)',(a.build/'fallback-ram-irq-labels.txt').read_text(),re.M|re.I)}
rows=[]
for bank in (0x35,0x37):
    mem=BankedMemory([0]*65536);cpu=MPU(memory=mem)
    for name in ('fallback-irq.prg','fallback-ram-irq.prg'):
        b=(a.build/name).read_bytes();origin=int.from_bytes(b[:2],'little');mem[origin:origin+len(b)-2]=b[2:]
    # Simulated original handler preserves registers and selects the next IRQ.
    handler=bytes.fromhex('488a489848e680e6fda97f8d15cfa9008dfeffa9068dffff68a868aa6840')
    mem[0x500:0x500+len(handler)]=handler
    mem[0x600:0x600+3]=bytes.fromhex('e68140')
    # ROM prologue for the ordinary KERNAL IRQ entry.
    mem[0xf100:0xf108]=bytes.fromhex('488a4898484c8077')
    real=symbols['fallback_real_vector'];shim=symbols['fallback_ram_irq']
    mem[real:real+2]=(0x500).to_bytes(2,'little');mem[0xfffe:0x10000]=shim.to_bytes(2,'little')
    music=bytes(i^0xa5 for i in range(128));working=bytes(i^0x5a for i in range(128))
    mem[0x80:0x100]=working;mem[0xcec0:0xcf40]=music;mem[1]=bank
    mem[0xd019]=1;mem[0xd01a]=1
    cpu.pc=0x1234;cpu.a=0x45;cpu.x=0x23;cpu.y=0x67;cpu.sp=0xff;cpu.p=0x21
    assert len(mem)==65536
    for interrupt in range(2):
        before=(cpu.a,cpu.x,cpu.y,cpu.sp,cpu.p,cpu.pc)
        cpu.irq()
        for steps in range(10000):
            cpu.step()
            if cpu.pc==0x1234:break
        else:raise AssertionError(('Bridge failed to return',bank,hex(cpu.pc)))
        assert (cpu.a,cpu.x,cpu.y,cpu.sp,cpu.pc)==before[:4]+before[5:]
        # B is synthesized on stack and is not a physical 6502 status latch.
        assert cpu.p&0xef==before[4]&0xef
        assert bytes(mem[0x80:0x100])==working and mem[1]==bank
        expected=bytearray(music);expected[0]=(expected[0]+1)&255;expected[0x7d]=(expected[0x7d]+1)&255
        if interrupt:expected[1]=(expected[1]+1)&255
        assert bytes(mem[0xcec0:0xcf40])==expected,(bank,interrupt,[(hex(i+0x80),x,y) for i,(x,y) in enumerate(zip(mem[0xcec0:0xcf40],expected)) if x!=y])
        assert bytes(mem[real:real+2])==b'\x00\x06'
        assert bytes(mem[0xfffe:0x10000])==shim.to_bytes(2,'little')
        rows.append(dict(bank=hex(bank),interrupt=interrupt+1,registers_flags_stack_restored=True,
                         kernal_work_unchanged=True,music_state_advanced=True,next_vector_preserved=True))
result=dict(status='pass',scope=__doc__,cases=rows,
            inputs={n:hashlib.sha256((a.build/n).read_bytes()).hexdigest() for n in ('fallback-irq.prg','fallback-ram-irq.prg')})
a.out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
