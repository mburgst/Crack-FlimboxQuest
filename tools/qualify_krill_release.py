"""Collect hash-bound checks and freeze the compact Krill release artifacts."""
from pathlib import Path
import hashlib,json,shutil
ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def read(relative):
 p=ROOT/relative;b=p.read_bytes();return p,b,json.loads(b)

def main():
 manifests={r:read('Build/Krill-'+r.upper()+'/manifest.json')[2] for r in ('pal','ntsc')}
 disks={r:(ROOT/m['disk']).read_bytes() for r,m in manifests.items()}
 hashes={r:sha(b) for r,b in disks.items()}
 assert all(hashes[r]==m['disk_sha256'] for r,m in manifests.items())
 required=[]
 def add(label,relative,region=None,kind='image',expected_image=None):
  p,b,q=read(relative);assert q['status']=='pass',(label,q.get('error'))
  image=q.get('image_sha256',q.get('disk_sha256'))
  if kind=='image':assert image==(expected_image or hashes[region]),(label,image)
  elif kind=='frontend':assert q['frontend_sha256']==sha((ROOT/'Build'/('Krill-'+region.upper())/'frontend.prg').read_bytes())
  elif kind=='unit':
   for name,expected in q['inputs'].items():assert sha((ROOT/'Build/Krill-PAL'/name).read_bytes())==expected
  elif kind=='repro':assert q['image_sha256']==hashes
  if 'closure' in q:assert q['closure']['process_closed'],label
  row=dict(name=label,status='pass',report=p.relative_to(ROOT).as_posix(),report_sha256=sha(b))
  if image:row['image_sha256']=image
  for key in ('counter_hits','logical_increment_fields','logical_held_fields','drive_configuration','krill_install_status','guide_page_count','guide_word_count','loading_music_calls'):
   if key in q:row[key]=q[key]
  if q.get('transitions'):row['loaded_resources']=[t.get('resource',t.get('expected_resource')) for t in q['transitions']]
  required.append(row)
 for region in ('pal','ntsc'):
  for suffix in ('native','fallback','trainers','fallback-trainers','master-no','disabled-keys','story','header','cadence'):
   add(region+' '+suffix,'Analysis/Native/krill-rc2-'+region+'-'+suffix+'/qualification.json',region)
  add(region+' eight-page guide','Analysis/Native/krill-final-'+region+'-guide/qualification.json',region,'frontend')
  add(region+' DOS chains/BAM/source audit','Analysis/krill-rc2-'+region+'-disk-audit.json',region)
  audit=read('Analysis/krill-rc2-'+region+'-disk-audit.json')[2]
  assert audit['build_manifest_sha256']==sha((ROOT/('Build/Krill-'+region.upper()+'/manifest.json')).read_bytes())
 add('NTSC music-muted boot','Analysis/Native/krill-rc2-ntsc-muted/qualification.json','ntsc')
 add('NTSC music-muted cadence','Analysis/Native/krill-rc2-ntsc-muted-cadence/qualification.json','ntsc')
 add('1571 device9 with passive1541/1581','Analysis/Native/krill-rc2-pal-1571-device9/qualification.json','pal')
 d81=ROOT/'Build/KrillDeviceTests/FlimbosQuest-Krill-PAL-rc2.d81'
 d81_metadata=json.loads(d81.with_suffix('.json').read_text());assert d81_metadata['status']=='pass' and d81_metadata['source_d64_sha256']==hashes['pal']
 add('1581 with passive1541, exact DOS-file repack','Analysis/Native/krill-rc2-pal-1581-multidrive/qualification.json','pal',expected_image=sha(d81.read_bytes()))
 add('IRQ ROM/RAM context and sprite-shadow isolation','Analysis/krill-rc2-irq-isolation.json',kind='unit')
 add('byte-identical regional rebuild','Analysis/krill-rc2-reproducibility.json',kind='repro')
 for r,m in manifests.items():
  for relative,expected in m['source_inputs'].items():assert sha((ROOT/relative).read_bytes())==expected,relative
  for f in m['files']:
   if f['packing']=='dali':assert f['emitted_krill_memdecomp_byte_exact']
 old_pal=ROOT/'Dist/FlimbosQuest-Ultimate-PAL.d64'
 assert sha(old_pal.read_bytes())=='ee43607699c057e3314f0e8a530106772668153aa84942bb51a3b2f7047cb493'
 original=ROOT/'Original/flimbos_quest[system3_1990].g64'
 original_sha=sha(original.read_bytes());assert original_sha=='dd2df9fb359d6d2a3aab1ef4de23a7c3f6b855389d76ba0329f572a4f8f38700'
 artifacts={}
 for region,b in disks.items():
  out=ROOT/'Dist'/('FlimbosQuest-Ultimate-Krill-'+region.upper()+'.d64')
  if out.exists():assert out.read_bytes()==b
  else:
   with out.open('xb') as f:f.write(b)
  artifacts[out.relative_to(ROOT).as_posix()]=sha(b)
 result=dict(status='qualified_with_limits',title="Flimbo's Quest - Krill/Dali successor",date='2026-10-28',
             artifact_sha256=artifacts,required_checks=required,
             original_game_source_sha256=original_sha,prior_pal_backup_unchanged=True,
             loader='Krill r194 with author fixes, matching bundled Dali v0.3 streaming; independent Dali0.3.5 bootstrap',
             video_models=['PAL312x63 cycles (VICE VICIIModel1)','NTSC263x65 cycles (VICE VICIIModel4)'],
             compatibility=dict(native='Original IRQ display/music retained',
                                kernal='Helper load masks VIC IRQs; sprites hidden during game-file transfer; original music IRQs run',
                                physical_hardware_verified=False),
             limits=['VICE3.10 evidence is not physical SD2IEC/Ultimate/real-drive certification.',
                     'Old64-cycle NTSC and exact physical SID behavior are unqualified.',
                     '1581 evidence uses an exact ordinary-DOS D81 repack; the buddy package supplies D64 images.',
                     'No independent original flux capture was acquired; preservation provenance remains documented separately.'])
 (ROOT/'Analysis/KRILL-QUALIFICATION.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(dict(status=result['status'],checks=len(required),artifact_sha256=artifacts),indent=2))

if __name__=='__main__':main()
