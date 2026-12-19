"""Build an original-derived Dali/Bitfire disk; retain exact patch provenance."""
from pathlib import Path
import hashlib, json, subprocess
ROOT=Path(__file__).resolve().parents[1]
ACME=Path(r'C:\C64\Tools\Assembler\acme0.95.6win\acme\acme.exe')
DALI=ROOT/'tools/vendor/dali035/bin/dali035.exe'
OUT=ROOT/'Build/Game';DIST=ROOT/'Dist'
def sha(b):return hashlib.sha256(b).hexdigest()
def run(args):
    p=subprocess.run([str(x) for x in args],cwd=ROOT,capture_output=True)
    log.append('$ '+subprocess.list2cmdline([str(x) for x in args])+'\n'+p.stdout.decode(errors='replace')+p.stderr.decode(errors='replace'))
    (OUT/'build.log').write_text('\n'.join(log),encoding='utf8')
    if p.returncode:raise RuntimeError('Build failed; see Build/Game/build.log')
    return p.stdout
OUT.mkdir(parents=True,exist_ok=True);DIST.mkdir(exist_ok=True);log=[]
run([ACME,'-f','cbm','-o',OUT/'game-resident.prg','--labeldump',OUT/'game-resident-labels.txt','Source/game-loader.asm'])
run([ACME,'-f','cbm','-o',OUT/'resident.prg','--labeldump',OUT/'resident-labels.txt','Source/loader-wrapper.asm'])
run([ACME,'-f','cbm','-o',OUT/'boot.prg','--labeldump',OUT/'boot-labels.txt','Source/boot.asm'])
run([DALI,'--sfx','$080d','--01','$37','-o',OUT/'boot-packed.prg',OUT/'boot.prg'])
files=[];patches=[]
for source in sorted((ROOT/'Analysis/Resources').glob('??-????-????.prg')):
    data=bytearray(source.read_bytes());rid=int(source.name[:2],16)
    if rid==0x13:
        origin=int.from_bytes(data[:2],'little');offset=0x7660-origin+2
        if data[offset:offset+3]!=bytes.fromhex('a90085'):raise ValueError('Original load hook bytes differ')
        replacement=(OUT/'game-resident.prg').read_bytes()[2:]
        patches.append({'source':source.name,'address':'7660','end_exclusive':'7900',
                        'before_sha256':sha(data[offset:offset+len(replacement)]),'after_sha256':sha(replacement),
                        'bytes':len(replacement),'replacement':'Build/Game/game-resident.prg',
                        'reason':'Replace reserved original in-game loader with Bitfire; screen RAM stays free'})
        data[offset:offset+len(replacement)]=replacement
        check=0x26b7-origin+2
        if data[check:check+2]!=bytes.fromhex('b17c'):raise ValueError('Original CIA read bytes differ')
        patches.append({'source':source.name,'address':'26b7','before':'b17c','after':'a9ff',
                        'reason':'Use verified original successful CIA2 SDR value; avoid dependency on removed loader hardware state'})
        data[check:check+2]=bytes.fromhex('a9ff')
        for address in (0x16c6,0x1a9c,0x1db3,0x7df3,0x7f0b):
            at=address-origin+2
            if data[at-1:at+1]!=bytes.fromhex('29fc'):raise ValueError('Original VIC-bank mask differs')
            data[at]=0
            patches.append({'source':source.name,'address':f'{address:04x}','before':'fc','after':'00',
                            'reason':'Keep VIC bank unchanged while clearing IEC output-latch bits as required by Bitfire IRQ loading'})
        at=0x79bc-origin+2
        if data[at:at+3]!=bytes.fromhex('ad00dd'):raise ValueError('Original initial VIC-bank read differs')
        data[at:at+3]=bytes.fromhex('a903ea')
        patches.append({'source':source.name,'address':'79bc','before':'ad00dd','after':'a903ea',
                        'reason':'Select the same initial VIC bank without latching IEC input bits'})
    raw=OUT/source.name;raw.write_bytes(data)
    packed=raw.with_suffix('.lz');run([DALI,'-o',packed,raw])
    files.append({'index':len(files),'resource_id':rid,'source':source.name,'source_sha256':sha(source.read_bytes()),
                  'patched_sha256':sha(data),'packed_file':packed.name,'packed_bytes':packed.stat().st_size,
                  'packed_sha256':sha(packed.read_bytes())})
if [x['resource_id'] for x in files]!=list(range(8))+[16]*4+[17,18,19]:raise ValueError('Resource order differs from adapter ABI')
disk=DIST/'FlimbosQuest-Bitfire-Dali.d64'
args=[ROOT/'Build/Bitfire/d64write.exe','-c',disk,'-h','FLIMBOS QUEST','-i','FQ','--side','1','--boot',OUT/'boot-packed.prg']
for item in files:args+=['-b',OUT/item['packed_file']]
run(args)
report={'status':'built; native qualification pending','original_only':True,'files':files,'patches':patches,
        'disk':str(disk.relative_to(ROOT)),'disk_bytes':disk.stat().st_size,'disk_sha256':sha(disk.read_bytes()),
        'boot_packed_bytes':(OUT/'boot-packed.prg').stat().st_size,'resident_bytes':(OUT/'resident.prg').stat().st_size-2}
(OUT/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
