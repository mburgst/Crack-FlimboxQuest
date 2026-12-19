"""Read-only story workspace/serial-state diagnostic; not release qualification."""
from pathlib import Path
import struct,sys,json,re,hashlib
from hidden_vice import HiddenViceBinary
from frontend_input import start_action
folder=Path(sys.argv[1]);folder.mkdir(exist_ok=False,parents=True)
v=HiddenViceBinary(Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe'),folder/'vice.log',extra_cli=['-drive8type','1541','-drive8truedrive','-8',str(Path('Dist/FlimbosQuest-Krill-PAL-candidate04.d64').resolve())])
r={}
try:
 with v:
  v.restore(Path('Analysis/Native/krill-pal-story-sprites-01/frontend-story-release-keys.vsf').resolve())
  def sample(tag):
   ram=v.memory(0,65535);(folder/(tag+'.bin')).write_bytes(ram)
   r[tag]={'registers':v.registers(),'io':v.memory(0xdd00,0xdd03,bank='io').hex(),'shadows':[hashlib.sha256(ram[i:i+256]).hexdigest() for i in range(0xd000,0xdd00,256)]};print(tag,r[tag]['io'],r[tag]['registers'],flush=True)
  v.resume_until(0x1000,timeout=40);sample('story-entry')
  v.resume_until(0x1539,timeout=40);sample('story-scene')
  key=b'JoyPort2Device';v.request(0x52,bytes([1,len(key)])+key+b'\4'+struct.pack('<I',37));v.joystick(1,253)
  v.resume_until(0x214,timeout=30);sample('story-leave');v.joystick(1,255)
  v.resume_until(0x340,timeout=30);sample('story-return-entry')
  labels={k:int(x,16) for k,x in re.findall(r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)',Path('Build/Krill-PAL/early-labels.txt').read_text(),re.M|re.I)}
  v.resume_until(labels['io_load_index'],timeout=30);sample('return-load')
  r['primary_differences']=[hex(0xc800+i) for i,(a,b) in enumerate(zip((folder/'return-load.bin').read_bytes()[0xc800:0xcc00],(folder/'story-entry.bin').read_bytes()[0xd000:0xd400])) if a!=b]
  v.snapshot(folder/'return-load.vsf')
finally:
 r['closure']=v.close();(folder/'report.json').write_text(json.dumps(r,indent=2))
