import sys, json, hashlib, shutil, struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'))
from qualify_transitions import BufferedVice
out=ROOT/'Analysis/Native/trainer-lowram-proof-01';out.mkdir(exist_ok=False)
media=out/'working-copy.d64';shutil.copyfile(ROOT/'Dist/FlimbosQuest-Bitfire-Dali.d64',media)
report={'status':'running','source_sha256':hashlib.sha256(media.read_bytes()).hexdigest(),'checkpoints':[]}
v=BufferedVice(Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe'),out/'vice.log',extra_cli=['-drive8type','1541','-drive8truedrive','+autostart-handle-tde','-8',str(media)])
v.timeout_scale=3
def save():(out/'proof.json').write_text(json.dumps(report,indent=2)+'\n')
try:
    with v:
        for resource,value in [('JoyPort2Device',37),('TrapDevice8',0),('Drive8TrueEmulation',1),('AutostartHandleTrueDriveEmulation',0),('Speed',0)]:
            r=resource.encode();v.request(0x52,bytes([1,len(r)])+r+b'\4'+struct.pack('<I',value))
        v.autostart(media);v.resume_until(0x01c0,timeout=60);v.set_registers(PC=0x01ef);v.resume_until(0xacef,timeout=60)
        a=v.checkpoint(0x01c0,0x024f,stop=False,operation=2);b=v.checkpoint(0x0251,0x02a6,stop=False,operation=2)
        report['watch_ranges']=['01c0..024f','0251..02a6'];report['start']='ACEF after main resource loaded, before joystick fire/game init'
        v.joystick(1,239);v.resume_until(0x7900,timeout=20);v.joystick(1,255);v.resume_until(0x7b2d,timeout=45)
        v.resume_until(0x818f,timeout=20);v.resume_until(0x8192,timeout=20);v.joystick(1,239);v.resume_until(0x1400,timeout=20);v.joystick(1,255)
        for _ in range(150):v.resume_until(0x16ad,timeout=10)
        v.resume_until(0x15c4,timeout=20)
        report['initial_gameplay_writes']=[v.checkpoint_info(x)['hits'] for x in (a,b)];save()
        for entry in (0x2a2b,0x25de):
            before=v.registers();v.call(entry,timeout=30);v.set_registers(**{k:before[k] for k in ('PC','A','X','Y','SP','FL')})
        v.resume_until(0x7660,timeout=45);v.resume_until(0x7638,timeout=60);v.resume_until(0x14a1,timeout=45)
        for _ in range(150):v.resume_until(0x16ad,timeout=10)
        v.resume_until(0x15c4,timeout=20)
        report['through_resource1_writes']=[v.checkpoint_info(x)['hits'] for x in (a,b)]
        report['registers']=v.registers();(out/'ram.bin').write_bytes(v.memory(0,65535))
        v.screenshot(out/'gameplay.png');report['status']='pass' if report['through_resource1_writes']==[0,0] else 'writes-observed';save()
except BaseException as e:
    report['error']=repr(e);report['status']='error';raise
finally:
    report['closure']=v.close();save();print(json.dumps(report,indent=2),flush=True)
