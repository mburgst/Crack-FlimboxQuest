"""Diagnostic RAM successor for the observed KERNAL transition failure."""
from pathlib import Path
import struct,json,sys,re
from hidden_vice import HiddenViceBinary
from keyboard_snapshot import set_keys
folder=Path(sys.argv[1]);folder.mkdir(exist_ok=False,parents=True)
v=HiddenViceBinary(Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe'),folder/'vice.log',extra_cli=['-drive8type','1541','-drive8truedrive','-8',str(Path('Dist/FlimbosQuest-Krill-PAL-candidate10.d64').resolve())])
r={'scope':__doc__,'game_memory_patched':True,'status':'running'}
try:
 with v:
  v.restore(Path('Analysis/Native/krill-final-pal-fallback-trainers/effects-complete.vsf').resolve())
  key=b'TrapDevice8';v.request(0x52,bytes([1,len(key)])+key+b'\4'+struct.pack('<I',0))
  b=Path('Build/KrillFallbackDiagnostic/driver.prg').read_bytes();v.write(int.from_bytes(b[:2],'little'),b[2:])
  for address in (0x16c6,0x1a9c,0x1db3,0x7df3,0x7f0b):v.write(address,b'\xfc')
  key=b'JoyPort2Device';v.request(0x52,bytes([1,len(key)])+key+b'\4'+struct.pack('<I',0))
  set_keys(v,folder,'skip',['LEFT_ARROW']);v.resume_until(0x7660,timeout=30)
  v.write(0xd015,b'\0',bank='io')
  irq=v.checkpoint(0x21a3,stop=False);music=v.checkpoint(0x5506,stop=False)
  try:
   labels={k:int(x,16) for k,x in re.findall(r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)',Path('Build/KrillFallbackDiagnostic/labels.txt').read_text(),re.M|re.I)}
   v.resume_until(labels['resource'],timeout=60)
   r['helper_loaded']=True;print('Helper loaded with sprites disabled',flush=True)
   v.resume_until(0x7638,timeout=120)
   expected=Path('Build/Krill-PAL/01-7a80-c7ff.prg').read_bytes();assert v.memory(0x7a80,0xc7ff)==expected[2:]
   r['status']='pass';r['irq_calls']=v.checkpoint_info(irq)['hits'];r['music_calls']=v.checkpoint_info(music)['hits']
  except BaseException as exc:r['error']=repr(exc);r['registers']=v.registers()
  (folder/'ram.bin').write_bytes(v.memory(0,65535));v.snapshot(folder/'result.vsf');print(r,flush=True)
finally:r['closure']=v.close();(folder/'report.json').write_text(json.dumps(r,indent=2))
