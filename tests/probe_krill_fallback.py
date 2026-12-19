"""Diagnostic of the shipped hold-Space KERNAL selection and first load."""
from pathlib import Path
import struct,sys,json,re
from hidden_vice import HiddenViceBinary
from keyboard_snapshot import set_keys
folder=Path(sys.argv[1]);folder.mkdir(exist_ok=False,parents=True)
image=Path('Dist/FlimbosQuest-Krill-PAL-candidate06.d64').resolve()
v=HiddenViceBinary(Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe'),folder/'vice.log',extra_cli=['-drive8type','1541','-drive8truedrive','-8',str(image)])
r={}
try:
 with v:
  labels={k:int(x,16) for k,x in re.findall(r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)',Path('Build/Krill-PAL/boot-labels.txt').read_text(),re.M|re.I)}
  v.autostart(image);v.resume_until(labels['select_io'],timeout=30)
  set_keys(v,folder,'space',['SPACE']);v.resume_until(labels['installed'],timeout=30)
  r['boot']=v.registers();set_keys(v,folder,'release')
  # Early call/return addresses are fixed in this diagnostic's candidate06.
  v.resume_until(0x4f6,timeout=45)
  r['return']=v.registers();r['io']=v.memory(0xdd00,0xdd03,bank='io').hex();r['kernal_zp']=v.memory(0x90,0xdf).hex()
  (folder/'ram.bin').write_bytes(v.memory(0,65535));v.snapshot(folder/'returned.vsf')
  print(r,flush=True)
finally:
 r['closure']=v.close();(folder/'report.json').write_text(json.dumps(r,indent=2))
