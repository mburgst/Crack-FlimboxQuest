"""Repack the exact qualified-build DOS files for a native 1581 test."""
from pathlib import Path
import argparse,json,hashlib,subprocess
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
m=json.loads(a.manifest.read_text());build=a.manifest.resolve().parent;a.out=a.out.resolve();a.out.parent.mkdir(parents=True,exist_ok=True);assert not a.out.exists()
c1541=Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\c1541.exe')
def run(cmd):
 r=subprocess.run([str(x) for x in cmd],capture_output=True);assert r.returncode==0,r.stderr.decode(errors='replace')
run([c1541,'-format','flimbo ultimate,fu','d81',a.out])
files={'START':(build/'boot-packed.prg').read_bytes()}
cmd=[c1541,'-attach',a.out,'-write',build/'boot-packed.prg','start']
for row in m['files']:
 b=(build/row['packed_file']).read_bytes();assert hashlib.sha256(b).hexdigest()==row['packed_sha256'];files[row['dos_name']]=b
 cmd+=['-write',build/row['packed_file'],row['dos_name'].lower()]
run(cmd)
image=a.out.read_bytes();assert len(image)==819200
def sector(t,s):assert 1<=t<=80 and 0<=s<40;at=((t-1)*40+s)*256;return image[at:at+256]
t,s=sector(40,0)[:2];seen=set();loaded={}
while t:
 d=sector(t,s);t,s=d[:2]
 for at in range(2,256,32):
  if not d[at]&7:continue
  name=d[at+3:at+19].rstrip(b'\xa0').decode('ascii');assert name in files and name not in loaded
  nt,ns=d[at+1:at+3];raw=bytearray()
  while nt:
   assert (nt,ns) not in seen;seen.add((nt,ns));b=sector(nt,ns)
   raw+=b[2:] if b[0] else b[2:b[1]+1];nt,ns=b[:2]
  assert raw==files[name],name;loaded[name]=hashlib.sha256(raw).hexdigest()
assert set(loaded)==set(files)
result=dict(status='pass',scope='Exact DOS-file repack for 1581 qualification; not a new preservation source',image=str(a.out),sha256=hashlib.sha256(image).hexdigest(),source_d64_sha256=m['disk_sha256'],all_file_chains_byte_exact=True,files=loaded)
a.out.with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k] for k in ('status','image','sha256')},indent=2))
