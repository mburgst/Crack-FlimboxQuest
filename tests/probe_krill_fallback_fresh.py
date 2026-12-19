"""Cold diagnostic without restoring any snapshot after gameplay begins."""
from pathlib import Path
import struct,json,sys,re
from hidden_vice import HiddenViceBinary
from keyboard_snapshot import set_keys
from frontend_input import select_master_and_options,start_action
folder=Path(sys.argv[1]);folder.mkdir(exist_ok=False,parents=True)
image=Path('Dist/FlimbosQuest-Krill-PAL-candidate10.d64').resolve()
v=HiddenViceBinary(Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe'),folder/'vice.log',extra_cli=['-drive8type','1541','-drive8truedrive','+autostart-handle-tde','-8',str(image)])
r={'scope':__doc__,'game_memory_patched':True,'status':'running'}
def joy(bits):
 k=b'JoyPort2Device';v.request(0x52,bytes([1,len(k)])+k+b'\4'+struct.pack('<I',37));v.joystick(1,255^bits)
try:
 with v:
  labels={k:int(x,16) for k,x in re.findall(r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)',Path('Build/Krill-PAL/boot-labels.txt').read_text(),re.M|re.I)}
  key=b'TrapDevice8';v.request(0x52,bytes([1,len(key)])+key+b'\4'+struct.pack('<I',0))
  v.autostart(image);v.resume_until(labels['select_io'],timeout=60)
  set_keys(v,folder,'space',['SPACE']);v.resume_until(labels['installed']);set_keys(v,folder,'space-release')
  select_master_and_options(v,folder,Path('Build/Krill-PAL'));start_action(v,folder,Path('Build/Krill-PAL'))
  v.resume_until(0xacef,timeout=120);joy(16);v.resume_until(0x7900);joy(0)
  v.resume_until(0x7b2d,timeout=120);v.resume_until(0x818f);v.resume_until(0x8192);joy(16);v.resume_until(0x15c4,timeout=60);joy(0)
  b=Path('Build/KrillFallbackDiagnostic/driver.prg').read_bytes();v.write(0x7660,b[2:])
  for address in (0x16c6,0x1a9c,0x1db3,0x7df3,0x7f0b):v.write(address,b'\xfc')
  for entry in (0x2a2b,0x25de):
   before=v.registers();v.begin_call(entry);v.resume_until(0x2ff);v.set_registers(**{k:before[k] for k in ('PC','A','X','Y','SP','FL')})
  v.resume_until(0x7660,timeout=60)
  irq=v.checkpoint(0x21a3,stop=False)
  try:
   v.resume_until(0x7638,timeout=120)
   assert v.memory(0x7a80,0xc7ff)==Path('Build/Krill-PAL/01-7a80-c7ff.prg').read_bytes()[2:]
   r['status']='pass';r['irq_calls']=v.checkpoint_info(irq)['hits']
  except BaseException as exc:r['status']='fail';r['error']=repr(exc);r['registers']=v.registers()
  (folder/'ram.bin').write_bytes(v.memory(0,65535));v.snapshot(folder/'result.vsf');print(r,flush=True)
finally:r['closure']=v.close();(folder/'report.json').write_text(json.dumps(r,indent=2))
