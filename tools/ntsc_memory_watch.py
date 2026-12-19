"""Native write watches for regional helper candidates, using original game flow."""
from pathlib import Path
import argparse,sys,json,hashlib,struct
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tests'))
from qualify_transitions import BufferedVice

def main():
 p=argparse.ArgumentParser();p.add_argument('--snapshot',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--utility-exec',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
 v=BufferedVice(Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe'),a.out/'vice.log',machine='ntsc',extra_cli=['-drive8type','1541','-drive8truedrive'])
 r=dict(status='running',snapshot=str(a.snapshot),snapshot_sha256=hashlib.sha256(a.snapshot.read_bytes()).hexdigest(),ranges=['0121..013f','0300..033f'])
 def save():(a.out/'watch.json').write_text(json.dumps(r,indent=2)+'\n')
 def frames(n):
  for i in range(n):v.resume_until(0x16ad,timeout=20)
  v.resume_until(0x15c4,timeout=20)
 def call(entry):
  old=v.registers();v.call(entry,timeout=30);v.set_registers(**{k:old[k] for k in ('PC','A','X','Y','SP','FL')})
 try:
  if v.__enter__():
   v.restore(a.snapshot)
   ranges=[(0x767e,0x7688)]if a.utility_exec else[(0x121,0x13f),(0x300,0x33f)]
   if a.utility_exec:r['ranges']=['767e..7688 execution']
   watch=[v.checkpoint(lo,hi,stop=False,operation=4 if a.utility_exec else 2)for lo,hi in ranges]
   frames(180);r['gameplay_hits']=[v.checkpoint_info(x)['hits']for x in watch];save()
   call(0x2a2b);call(0x25de);v.resume_until(0x7660,timeout=60);r['next_resource']=v.registers()['X'];v.resume_until(0x7638,timeout=60);v.resume_until(0x14a1,timeout=60);frames(180)
   r['transition_hits']=[v.checkpoint_info(x)['hits']for x in watch];r['status']='pass'if not any(r['transition_hits'])else'unsafe';r['registers']=v.registers()
   v.snapshot(a.out/'after-transition.vsf');(a.out/'ram.bin').write_bytes(v.memory(0,65535));v.screenshot(a.out/'after-transition.png')
 except BaseException as e:r['status']='fail';r['error']=repr(e);raise
 finally:r['closure']=v.close();save();print(json.dumps(r,indent=2))
if __name__=='__main__':main()
