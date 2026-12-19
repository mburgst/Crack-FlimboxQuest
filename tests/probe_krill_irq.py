"""Diagnostic only: watch non-loader writes during an original level load."""
from pathlib import Path
import sys, struct, json
from hidden_vice import HiddenViceBinary
from keyboard_snapshot import set_keys

folder=Path(sys.argv[1]);folder.mkdir(exist_ok=False,parents=True)
v=HiddenViceBinary(Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe'),folder/'vice.log',extra_cli=['-drive8type','1541','-drive8truedrive','-8',str(Path('Dist/FlimbosQuest-Krill-PAL-candidate04.d64').resolve())])
report={}
try:
    with v:
        v.restore(Path('Analysis/Native/krill-pal-trainers-01/effects-complete.vsf').resolve())
        key=b'JoyPort2Device';v.request(0x52,bytes([1,len(key)])+key+b'\4'+struct.pack('<I',0))
        set_keys(v,folder,'skip',['LEFT_ARROW'])
        v.resume_until(0x7660,timeout=30)
        report['entry']=v.registers();report['io_entry']=v.memory(0xdd00,0xdd03,bank='io').hex()
        print(report,flush=True)
        v.resume_until(0x21a3,timeout=20)
        irq=v.registers();sp=irq['SP'];stack=v.memory(0x100,0x1ff)
        ret=stack[(sp+2)&255]|stack[(sp+3)&255]<<8
        report['irq_entry']=irq;report['irq_return_pc']=hex(ret)
        before=v.memory(0xe0,0xf2);print('IRQ entry',irq,'return',hex(ret),flush=True)
        v.resume_until(ret,timeout=20)
        report['irq_return']=v.registers();report['irq_zp_before']=before.hex();report['irq_zp_after']=v.memory(0xe0,0xf2).hex()
        print('IRQ returned',report['irq_return'],report['irq_zp_before'],report['irq_zp_after'],flush=True)
        for lo,hi in [(0xe0,0xf0),(0xdd02,0xdd02)]:
            cp=v.checkpoint(lo,hi,operation=2)
            expression=b'PC < $7663 || PC >= $785d'
            v.request(0x22,struct.pack('<IB',cp,len(expression))+expression)
        try:v.resume_until(0x7638,timeout=30)
        except BaseException as exc:report['stop']=repr(exc)
        report['registers']=v.registers();report['io_stop']=v.memory(0xdd00,0xdd03,bank='io').hex()
        (folder/'ram.bin').write_bytes(v.memory(0,65535))
        v.snapshot(folder/'stopped.vsf')
        print(report,flush=True)
finally:
    report['closure']=v.close();(folder/'report.json').write_text(json.dumps(report,indent=2))
