"""Original-only monitor experiment, selecting a menu branch without a keyboard."""
import argparse, hashlib, json, shutil, struct, time
from pathlib import Path
from hidden_vice import HiddenViceBinary
VICE=Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--restore',type=Path)
p.add_argument('--image',type=Path)
p.add_argument('--folder',type=Path,required=True)
p.add_argument('--pc',type=lambda x:int(x,16))
p.add_argument('--until',type=lambda x:int(x,16))
p.add_argument('--samples',type=int,default=6)
p.add_argument('--interval',type=float,default=4)
p.add_argument('--joystick',type=int,default=0)
a=p.parse_args();a.folder.mkdir(parents=True,exist_ok=False)
report={'scope':'Monitor analysis; menu selection via PC override if specified',
        'restored':str(a.restore.resolve()) if a.restore else None,'pc_override':a.pc,'samples':[]}
extra=['-drive8type','1541','-drive8truedrive','+autostart-handle-tde']
if a.image:
    media=(a.folder/('working-copy'+a.image.suffix)).resolve();shutil.copyfile(a.image,media)
    extra+=['-8',str(media)]
v=HiddenViceBinary(VICE,a.folder/'vice.log',extra_cli=extra)
try:
    with v:
        if a.restore:v.restore(a.restore.resolve())
        else:
            for name,value in [('TrapDevice8',0),('Drive8TrueEmulation',1),
                               ('AutostartHandleTrueDriveEmulation',0),('Speed',0)]:
                name=name.encode('ascii')
                v.request(0x52,bytes([1,len(name)])+name+b'\4'+struct.pack('<I',value))
            v.autostart(media);v.resume_until(0x01c0,timeout=60)
            print('fresh menu',flush=True)
        if a.pc is not None:v.set_registers(PC=a.pc)
        if a.until is not None:
            v.resume_until(a.until,timeout=60)
            ram=v.memory(0,65535);(a.folder/'ram-entry.bin').write_bytes(ram)
            v.snapshot(a.folder/'entry.vsf');v.screenshot(a.folder/'entry.png')
            print('entry',hex(a.until),flush=True)
        if a.joystick:
            name=b'JoyPort2Device'
            v.request(0x52,bytes([1,len(name)])+name+b'\4'+struct.pack('<I',37))
            v.joystick(1,255)
        for i in range(a.samples):
            if a.joystick and i==1:v.joystick(1,255^a.joystick)
            if a.joystick and i==2:v.joystick(1,255)
            v.request(0xaa);time.sleep(a.interval)
            regs=v.registers();ram=v.memory(0,65535)
            (a.folder/f'ram-{i:02}.bin').write_bytes(ram)
            v.snapshot(a.folder/f'state-{i:02}.vsf');v.screenshot(a.folder/f'screen-{i:02}.png')
            report['samples'].append({'sample':i,'registers':regs,'ram_sha256':hashlib.sha256(ram).hexdigest()})
            (a.folder/'trace.json').write_text(json.dumps(report,indent=2)+'\n')
            print('sample',i,'PC',hex(regs['PC']),flush=True)
finally:
    report['closure']=v.close()
    (a.folder/'trace.json').write_text(json.dumps(report,indent=2)+'\n')
