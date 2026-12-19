"""Bounded access map from working snapshots, to choose loader workspace."""
from pathlib import Path
import sys,json,struct
from hidden_vice import HiddenViceBinary
folder=Path(sys.argv[1]);folder.mkdir(exist_ok=False,parents=True)
r={}
for phase,snapshot,irq in [('title','main-loaded.vsf',0xad0f),('game','gameplay-2.vsf',0x1c8a)]:
 v=HiddenViceBinary(Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe'),folder/(phase+'.log'),extra_cli=['-drive8type','1541','-drive8truedrive','-8',str(Path('Dist/FlimbosQuest-Krill-PAL-candidate04.d64').resolve())])
 try:
  with v:
   v.restore(Path('Analysis/Native/krill-pal-native-03',snapshot).resolve())
   v.resume_until(irq,timeout=30)
   cps={i:v.checkpoint(i,stop=False,operation=3) for i in range(0x60,0x80)}
   for _ in range(30):v.resume_until(irq,timeout=30)
   hits={hex(i):v.checkpoint_info(cp)['hits'] for i,cp in cps.items()}
   r[phase]={'hits':{i:n for i,n in hits.items() if n},'unused':[i for i,n in hits.items() if not n]}
   print(phase,r[phase],flush=True)
 finally:r[phase]['closure']=v.close();(folder/'report.json').write_text(json.dumps(r,indent=2))
