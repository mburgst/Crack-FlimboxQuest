"""Native game loading/IRQ checks against original-derived resource bytes."""
from pathlib import Path
import argparse, hashlib, json, shutil, struct, time
from hidden_vice import HiddenViceBinary
ROOT=Path(__file__).resolve().parents[1]
VICE=Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--folder',type=Path,required=True)
p.add_argument('--image',type=Path,default=ROOT/'Dist/FlimbosQuest-Bitfire-Dali.d64')
p.add_argument('--original',action='store_true')
a=p.parse_args();a.folder.mkdir(parents=True,exist_ok=False)
media=(a.folder/('working-copy'+a.image.suffix)).resolve();shutil.copyfile(a.image,media)
report={'disk_sha256':hashlib.sha256(media.read_bytes()).hexdigest(),'checks':[],'status':'running',
        'menu_selection':'PC override simulates key1; all following game code executes natively'}
def save(): (a.folder/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
v=HiddenViceBinary(VICE,a.folder/'vice.log',extra_cli=['-drive8type','1541','-drive8truedrive',
    '+autostart-handle-tde','-8',str(media)])
def capture(tag):
    ram=v.memory(0,65535);(a.folder/(tag+'.bin')).write_bytes(ram)
    v.screenshot(a.folder/(tag+'.png'));v.snapshot(a.folder/(tag+'.vsf'))
    return ram
def compare(tag,start,expected):
    actual=v.memory(start,start+len(expected)-1)
    diffs=[i for i,(x,y) in enumerate(zip(expected,actual)) if x!=y]
    report['checks'].append({'tag':tag,'start':hex(start),'bytes':len(expected),'differences':len(diffs),
                             'first_difference':hex(start+diffs[0]) if diffs else None})
    save()
    if diffs:raise AssertionError(tag+' differs')
def joy(bits):v.joystick(1,255^bits)
try:
    with v:
        try:
            for name,value in [('TrapDevice8',0),('Drive8TrueEmulation',1),('JoyPort2Device',37),
                               ('AutostartHandleTrueDriveEmulation',0),('Speed',0)]:
                name=name.encode();v.request(0x52,bytes([1,len(name)])+name+b'\4'+struct.pack('<I',value))
            joy(0);v.autostart(media);v.resume_until(0x01c0,timeout=60)
            compare('menu',0x6000,(ROOT/'Analysis/Resources/11-6000-6bff.prg').read_bytes()[2:])
            report['menu_registers']=v.registers();capture('menu');print('menu exact',flush=True)
            v.set_registers(PC=0x01ef);v.resume_until(0xac00,timeout=45)
            for file in sorted((ROOT/'Analysis/Resources').glob('10-*.prg')):
                b=file.read_bytes();compare(file.stem,int.from_bytes(b[:2],'little'),b[2:])
            capture('picture-loaded');print('picture exact',flush=True)
            music=v.checkpoint(0xb000,stop=False)
            v.resume_until(0xacef,timeout=60)
            data=(ROOT/('Analysis/Resources/13-0803-9a7f.prg' if a.original else 'Build/Game/13-0803-9a7f.prg')).read_bytes();start=int.from_bytes(data[:2],'little')
            # Runtime copies installed hardware parameters into the late resident.
            expected=bytearray(data[2:])
            # Use the source's explicit LDA/STA address pairs as the canonical
            # startup parameter transfer, independently of optional map shape.
            import re
            copy=(ROOT/'Source/bitfire-state-copy.asm').read_text()
            for src,dst in ([] if a.original else re.findall(r'lda \$([0-9a-f]+)\s+sta \$([0-9a-f]+)',copy,re.I)):
                expected[int(dst,16)-start]=v.memory(int(src,16),int(src,16))[0]
            compare('main including installed late loader',start,expected)
            report['loading_music_calls']=v.checkpoint_info(music)['hits'];v.delete_checkpoint(music)
            if report['loading_music_calls']<2:raise AssertionError('Loading IRQ music did not execute')
            capture('loading-complete');print('main exact; music calls',report['loading_music_calls'],flush=True)
            joy(16);v.resume_until(0x7900,timeout=15);joy(0)
            v.resume_until(0x7660,timeout=45);entry=v.registers();rid=entry['X']
            report['first_level_load_entry']=entry
            v.resume_until(0x7638,timeout=45)
            level=next((ROOT/'Analysis/Resources').glob(f'{rid:02x}-*.prg')).read_bytes()
            compare('first level resource',int.from_bytes(level[:2],'little'),level[2:])
            capture('first-level-loaded');print('first level exact',rid,flush=True)
            v.resume_until(0x7b2d,timeout=30);capture('game-title')
            # The original polls a release before accepting a new fire edge.
            joy(0);v.resume_until(0x818f,timeout=15);v.resume_until(0x8192,timeout=15)
            joy(16);v.resume_until(0x16ad,timeout=30);joy(0)
            for i in range(3):
                v.request(0xaa);time.sleep(2);regs=v.registers();capture(f'gameplay-{i}')
                report.setdefault('gameplay_registers',[]).append(regs)
                if regs['00']!=0x2f:raise AssertionError('Unexpected CPU DDR during gameplay')
            report['status']='pass'
        except BaseException as exc:
            report['status']='fail';report['error']=repr(exc)
            try:report['failure_registers']=v.registers();capture('failure')
            except BaseException as extra:report['capture_error']=repr(extra)
            save();raise
finally:
    report['closure']=v.close();save()
