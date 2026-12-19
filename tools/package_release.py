"""Seal the qualified local release, including sources, inputs and evidence."""
from pathlib import Path
import hashlib,json,zipfile
ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
report=json.loads((ROOT/'Analysis/FINAL-QUALIFICATION.json').read_text())
assert report['status']=='qualified_with_limits'
for name,expected in report['artifact_sha256'].items():
    assert sha((ROOT/name).read_bytes())==expected,name
for name,expected in report['evidence_reports'].items():
    assert sha((ROOT/name).read_bytes())==expected,('Qualification evidence changed',name)
name='FlimbosQuest-Original-Bitfire-Dali-2026-10-25'
output=ROOT/'Dist'/(name+'.zip')
if output.exists():raise FileExistsError('Preserve the existing release; choose a new archive version')
chosen={}
def add(path):
    if path.is_file():
        relative=path.relative_to(ROOT).as_posix()
        if relative in ('tools/build_loader.py','Source/loaderconfig.inc'):return
        chosen[relative]=path
def tree(relative):
    folder=ROOT/relative
    if folder.exists():
        for path in folder.rglob('*'):
            if any(part in ('__pycache__','.git','work','previous-evidence-15-files') for part in path.relative_to(folder).parts):continue
            add(path)
for path in ('README.txt','Build.cmd'):add(ROOT/path)
for folder in ('Original','Source','research','tests','Build/Game','Build/Extracted',
               'Build/Bitfire','Build/BitfireGame','tools/vendor/bitfire','tools/vendor/dali035',
               'tools/vendor/nibtools','Analysis/Resources','Analysis/Preservation',
               'Analysis/Extracted/flimbos_quest-trailer-audit',
               'Analysis/Protection/offline-chain-01','Analysis/Protection/native-before-menu-01',
               'Analysis/diagnosis'):
    tree(folder)
for path in (ROOT/'tools').glob('*'):
    if path.is_file():add(path)
for path in (ROOT/'Analysis').glob('*'):
    if path.is_file():add(path)
for folder in report['evidence_directories']:tree(folder)
for relative in report.get('evidence_files',[]):
    path=ROOT/relative
    assert path.is_file(),relative
    add(path)
for path in (ROOT/'Dist').glob('*'):
    if path.suffix.lower() in ('.d64','.txt') and 'SHA256' not in path.name:add(path)
paths=sorted(chosen)
for required in ('Analysis/FINAL-QUALIFICATION.json','tools/audit_nib.py',
                 'tools/vendor/nibtools/lz.c','tools/qualify_rebuild.py',
                 'Analysis/Native/original-pal-01/ram-05.bin',
                 'Analysis/Native/original-game-pal-03/ram-entry.bin',
                 'Analysis/Native/original-game-pal-04/ram-entry.bin'):
    assert required in chosen,('Missing reproducibility dependency',required)
assert len({path.casefold() for path in paths})==len(paths),'Case-insensitive duplicate paths'
entries=[]
for relative in paths:
    data=chosen[relative].read_bytes()
    entries.append({'path':relative,'bytes':len(data),'sha256':sha(data)})
manifest={'title':name,'date':'2026-10-25','files':entries,
          'qualification':report['status'],'limits':report['limits']}
manifest_data=(json.dumps(manifest,indent=2)+'\n').encode()
sums=''.join(item['sha256']+'  '+item['path']+'\n' for item in entries).encode()
with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    def write(relative,data):
        info=zipfile.ZipInfo(name+'/'+relative,date_time=(2026,10,25,0,0,0))
        info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16
        z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    for relative in paths:write(relative,chosen[relative].read_bytes())
    write('MANIFEST.json',manifest_data);write('SHA256SUMS.txt',sums)
with zipfile.ZipFile(output) as z:
    assert z.testzip() is None,'ZIP CRC failure'
    assert len(z.namelist())==len(entries)+2
    assert len(set(z.namelist()))==len(z.namelist())
    for item in entries:
        data=z.read(name+'/'+item['path'])
        assert len(data)==item['bytes'] and sha(data)==item['sha256'],item['path']
    assert z.read(name+'/MANIFEST.json')==manifest_data
    assert z.read(name+'/SHA256SUMS.txt')==sums
audit={'status':'pass','archive':str(output.relative_to(ROOT)),
       'bytes':output.stat().st_size,'sha256':sha(output.read_bytes()),
       'members':len(entries)+2,'every_member_hash_verified':True,'crc_verified':True,
       'manifest_sha256':sha(manifest_data),'qualification':report['status']}
(ROOT/'Analysis/package-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
(ROOT/'Dist/RELEASE-SHA256SUMS.txt').write_text(audit['sha256']+'  '+output.name+'\n'+
    ''.join(digest+'  '+Path(path).name+'\n' for path,digest in report['artifact_sha256'].items()))
print(json.dumps(audit,indent=2))
