"""Owned native NTSC baseline diagnostic of the immutable PAL release."""
from pathlib import Path
import sys, argparse, hashlib, json, re, shutil, struct, subprocess
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'))
from qualify_transitions import BufferedVice as HiddenViceBinary
from keyboard_snapshot import set_keys
from ntsc_patches import build_support

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--out',type=Path,required=True)
 p.add_argument('--image',type=Path,default=ROOT/'Dist/Backup-PAL-2026-10-25/FlimbosQuest-Ultimate-PAL-25e95bb6.d64')
 p.add_argument('--labels',type=Path,default=ROOT/'Build/Game/trainer-menu-labels.txt')
 p.add_argument('--video',default='ntsc',choices=['pal','ntsc','ntscold'])
 p.add_argument('--title-sync',action='store_true')
 p.add_argument('--support',action='store_true')
 p.add_argument('--transition',action='store_true')
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
 labels={n:int(v,16) for n,v in re.findall(r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)',a.labels.read_text(),re.M|re.I)}
 media=(a.out/'working-copy.d64').resolve();shutil.copyfile(a.image,media)
 d=dict(status='running',video=a.video,image_sha256=hashlib.sha256(media.read_bytes()).hexdigest(),events=[],irq_samples={})
 support=None
 if a.support:
  def assemble(source,name):
   subprocess.run([r'C:\C64\Tools\Assembler\acme0.95.6win\acme\acme.exe','-f','cbm','-o',str(a.out/(name+'.prg')),'--labeldump',str(a.out/(name+'-labels.txt')),source],cwd=ROOT,check=True)
  support=build_support(a.out,assemble,a.video)
  d['diagnostic_support_ram_patches']=True
 v=HiddenViceBinary(Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe'),a.out/'vice.log',machine=a.video,extra_cli=['-drive8type','1541','-drive8truedrive','+autostart-handle-tde','-8',str(media)])
 def save():(a.out/'probe.json').write_text(json.dumps(d,indent=2)+'\n')
 def resource(name,value):
  k=name.encode();v.request(0x52,bytes([1,len(k)])+k+b'\4'+struct.pack('<I',value))
 def joy(bits):resource('JoyPort2Device',37);v.joystick(1,255^bits)
 def capture(tag):
  regs=v.registers();d['events'].append(dict(tag=tag,registers=regs))
  (a.out/(tag+'.bin')).write_bytes(v.memory(0,65535));v.snapshot(a.out/(tag+'.vsf'));v.screenshot(a.out/(tag+'.png'));save()
 def until(pc,tag,timeout=60):v.resume_until(pc,timeout=timeout);capture(tag)
 try:
  if v.__enter__():
   for name,value in [('TrapDevice8',0),('Drive8TrueEmulation',1),('AutostartHandleTrueDriveEmulation',0),('Speed',0)]:resource(name,value)
   joy(0);v.autostart(media);until(labels['menu_wait'],'menu')
   resource('JoyPort2Device',0);set_keys(v,a.out,'f1',['F1']);v.resume_until(labels['wait_release'],timeout=20);set_keys(v,a.out,'release')
   until(0xac00,'picture')
   if support:
    for name in ('ntsc-high','ntsc-low'):
     raw=(a.out/(name+'.prg')).read_bytes();v.write(int.from_bytes(raw[:2],'little'),raw[2:])
    for patch in support['patches']:
     if patch['resource_id']==0x10:
      before=bytes.fromhex(patch['before']);assert v.memory(patch['address'],patch['address']+len(before)-1)==before
      v.write(patch['address'],bytes.fromhex(patch['after']))
   elif a.title_sync:
    for address in (0xacdd,0xacf6):
     assert v.memory(address,address+4)==bytes.fromhex('2c11d010fb')
     v.write(address,bytes.fromhex('ad12d030fb'))
    d['diagnostic_title_sync_patches']=['acdd','acf6'];save()
   music=v.checkpoint(0xb000,stop=False);until(0xacef,'main')
   if support:
    for patch in support['patches']:
     if patch['resource_id']==0x13:
      before=bytes.fromhex(patch['before']);assert v.memory(patch['address'],patch['address']+len(before)-1)==before
      v.write(patch['address'],bytes.fromhex(patch['after']))
   d['title_loading_music_calls']=v.checkpoint_info(music)['hits'];v.delete_checkpoint(music)
   joy(16);until(0x7900,'initial-game');joy(0);until(0x7660,'first-load');until(0x7638,'first-return');until(0x7b2d,'attract')
   until(0x818f,'attract-release');until(0x8192,'attract-ready');joy(16);until(0x16ad,'game-irq');joy(0);until(0x15c4,'gameplay')
   for pc in (0x16ad,0x1a89,0x1c8a):
    samples=[]
    for _ in range(8):v.resume_until(pc,timeout=15);samples.append(v.registers())
    d['irq_samples'][hex(pc)]=samples;save()
   for i in range(60):v.resume_until(0x16ad,timeout=15)
   until(0x15c4,'gameplay-60-fields')
   if a.transition:
    for i in range(100):v.resume_until(0x16ad,timeout=15)
    v.resume_until(0x15c4,timeout=15)
    for pc in (0x2a2b,0x25de):
     old=v.registers();v.call(pc,timeout=30);v.set_registers(**{k:old[k]for k in('PC','A','X','Y','SP','FL')})
    until(0x7660,'next-load');until(0x7638,'next-return');until(0x14a1,'next-gameplay')
   d['status']='pass'
 except BaseException as e:
  d['status']='fail';d['error']=repr(e)
  try:capture('failure')
  except BaseException as second:d['capture_error']=repr(second)
  raise
 finally:d['closure']=v.close();save();print(json.dumps(d,indent=2),flush=True)
if __name__=='__main__':main()
