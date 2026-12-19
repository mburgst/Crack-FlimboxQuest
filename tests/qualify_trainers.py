"""Native trainer effects, CIA hotkeys, and arrow-left progression qualification.

Start from a hash-bound real gameplay snapshot of the current Ultimate build.
The KEYBOARD1.1 fixture changes only emulator input state. Instruction-path
fixtures execute original game bytes and restore foreground CPU context; they
are explicitly not a manually played enemy collision or purchase.
"""
import argparse,hashlib,json,re,shutil,struct
from pathlib import Path
from qualify_transitions import BufferedVice
from keyboard_snapshot import set_keys
from regional import add_regional_arguments, video_cli, verify_video

ROOT=Path(__file__).resolve().parents[1]
VICE=Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')
KEYS=['F1','F3','F5','F7','COMMODORE','S']

def sha(b):return hashlib.sha256(b).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--snapshot',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--image',type=Path,default=ROOT/'Dist/FlimbosQuest-Ultimate-PAL.d64')
    p.add_argument('--skip-through-ending',action='store_true')
    p.add_argument('--master-mode',choices=('yes','no'),default='yes',
                   help='The source snapshot must have this frontend master choice')
    p.add_argument('--music-muted',action='store_true',
                   help='The source snapshot must have original attract-screen music mute enabled')
    add_regional_arguments(p)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    a.build_folder=a.build_folder.resolve()
    manifest=json.loads((a.build_folder/'manifest.json').read_text())
    labels=manifest['trainer_symbols'] if 'trainer_symbols' in manifest else {
        m.group(1):int(m.group(2),16) for m in re.finditer(r'\b(\w+)\s*=\s*\$([0-9a-fA-F]+)',(a.build_folder/'trainer-engine-labels.txt').read_text())}
    media=a.out/'working-copy.d64';shutil.copyfile(a.image,media)
    report=dict(scope=__doc__,status='running',image_sha256=sha(media.read_bytes()),
                snapshot=str(a.snapshot.resolve()),snapshot_sha256=sha(a.snapshot.read_bytes()),
                input_events=[],hotkeys=[],effects={},transitions=[],video=a.video,
                master_mode=a.master_mode,build_folder=str(a.build_folder),music_muted=a.music_muted,
                tick_fixture=dict(checkpoint='0x1c8a',
                                  meaning='Physical gameplay IRQ checkpoints; NTSC may hold logical updates with BIT; host time is not used'),
                input_fixture=dict(keyboard_joyport2_device=0,fire_joyport2_device=37,
                    reason='VICE3.10 I/O-simulation device37 forces upper CIA1 PA lines low; disable it during matrix input.',
                    simulated_fire_values='raw active-low lower five pins: neutral255, fire239'))
    assert report['image_sha256']==manifest['disk_sha256']
    parent_report=a.snapshot.resolve().parent/'qualification.json'
    assert parent_report.is_file(),'A hash-bound native gameplay qualification must accompany the snapshot'
    parent_data=json.loads(parent_report.read_text())
    parent_image=(parent_data.get('disk_sha256') or parent_data.get('image_sha256') or
                  parent_data.get('fresh_boot',{}).get('sha256'))
    assert parent_data['status']=='pass' and parent_image==report['image_sha256'], \
        ('Gameplay snapshot is not qualified against this exact disk',parent_report,parent_image)
    report['snapshot_parent_qualification']=dict(path=str(parent_report),sha256=sha(parent_report.read_bytes()),
                                               status=parent_data['status'],image_sha256=parent_image)
    v=BufferedVice(VICE,a.out/'vice.log',machine=a.video,extra_cli=[
        '-drive8type','1541','-drive8truedrive','+autostart-handle-tde','-8',str(media)]+video_cli(a.video))
    v.timeout_scale=3
    option=labels['trainer_options_runtime']
    def save():(a.out/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    def memory(lo,hi=None):return v.memory(lo,lo if hi is None else hi)
    def flags():return list(memory(option,option+7))
    def device(value):
        r=b'JoyPort2Device';v.request(0x52,bytes([1,len(r)])+r+b'\4'+struct.pack('<I',value))
    def keys(tag,names=()):
        device(0)
        row=set_keys(v,a.out,tag,names);report['input_events'].append(row);save()
    def frame(count=1):
        for _ in range(count):
            v.resume_until(0x1c8a,timeout=20)
            v.resume_until(0x15c4,timeout=20)
            v.resume_until(0x15c4,timeout=20) # Execute the once-per-field hook.
    def capture(tag):
        ram=memory(0,65535);(a.out/(tag+'.bin')).write_bytes(ram)
        v.snapshot(a.out/(tag+'.vsf'));v.screenshot(a.out/(tag+'.png'))
        return dict(registers=v.registers(),ram_sha256=sha(ram),flags=flags(),
                    current_world=ram[0x998c],next_resource=ram[0x02a7])
    def patches_match():
        values=flags()
        for patch in manifest['runtime_patch_sites']:
            expected=patch['on'] if values[patch['option']] else patch['off']
            address=int(patch['address'],16) if isinstance(patch['address'],str) else patch['address']
            assert memory(address)[0]==expected,patch
    def toggle(index,wanted):
        if flags()[index]==wanted:return
        before=flags();expected=before[:];expected[index]=wanted
        keys('toggle-%d-%d-down-%d'%(index,wanted,len(report['input_events'])),[KEYS[index]])
        frame(2);assert flags()==expected,(index,wanted,flags(),expected)
        keys('toggle-%d-%d-up-%d'%(index,wanted,len(report['input_events'])))
        frame(2);patches_match()
    def original_path(tag,start,stops,**registers):
        before=v.registers();v.set_registers(PC=start,**registers)
        try:
            reached=v.resume_until_any(stops,timeout=20)
            result=dict(stop=reached,registers=v.registers())
        finally:v.set_registers(**{k:before[k] for k in ('PC','A','X','Y','SP','FL')})
        report['effects'][tag]=result;save();return result
    def original_call(entry):
        before=v.registers();v.call(entry,timeout=20)
        v.set_registers(**{k:before[k] for k in ('PC','A','X','Y','SP','FL')})
    def timer():
        b=memory(0x24,0x25)
        return (b[1]>>4)*600+(b[1]&15)*60+(b[0]>>4)*10+(b[0]&15)
    def loaded(resource,irq_counter,music_counter,expected_irq=True):
        entry=v.registers();assert entry['X']==resource
        assert bool(entry['FL']&4)!=expected_irq
        irq=v.checkpoint_info(irq_counter)['hits'];music=v.checkpoint_info(music_counter)['hits']
        v.resume_until(0x7638,timeout=60);returned=v.registers()
        original_path=next((ROOT/'Analysis/Resources').glob('%02x-*.prg'%resource))
        expected_path=a.build_folder/original_path.name
        assert expected_path.exists(),('Missing regional resource',expected_path)
        expected=expected_path.read_bytes()
        lo=int.from_bytes(expected[:2],'little');actual=memory(lo,lo+len(expected)-3)
        assert actual==expected[2:]
        row=dict(resource=resource,bytes=len(actual),byte_exact=True,entry=entry,returned=returned,
                 expected_resource_sha256=sha(expected),original_resource_sha256=sha(original_path.read_bytes()),
                 transition_irq_calls=v.checkpoint_info(irq_counter)['hits']-irq,
                 music_calls=v.checkpoint_info(music_counter)['hits']-music,expected_irq_enabled=expected_irq)
        assert bool(returned['FL']&4)!=expected_irq
        if expected_irq:
            assert row['transition_irq_calls']>0
            assert (row['music_calls']==0) if a.music_muted else (row['music_calls']>0)
        report['transitions'].append(row);save()
    try:
        v.__enter__()
        v.restore(a.snapshot.resolve())
        report['emulator_video']=verify_video(v,a.video)
        # Native drive snapshots do not restore this global host resource.
        # A true-drive KERNAL run must not mix in virtual IEC traps.
        for resource,value in [('TrapDevice8',0),('Drive8TrueEmulation',1)]:
            encoded=resource.encode();v.request(0x52,bytes([1,len(encoded)])+encoded+b'\4'+struct.pack('<I',value))
        report['drive_resources']=dict(TrapDevice8=0,Drive8TrueEmulation=1)
        device(0);keys('initial-release');v.resume_until(0x15c4,timeout=30);frame(2)
        assert bool(memory(0x6b)[0]&0x80)==a.music_muted,'Snapshot music-mute mode differs'
        expected=(a.build_folder/'trainer-engine.prg').read_bytes()[2:]
        lo=labels['trainer_helper_start'];hi=labels['trainer_helper_end']
        # The indexed patch writer self-modifies its two operand bytes.
        low_size=labels['trainer_low_end']-labels['trainer_hook']
        helper=bytearray(memory(lo,hi-1));wanted=bytearray(expected[low_size:])
        at=labels['trainer_patch_store']-lo
        helper[at+1:at+3]=wanted[at+1:at+3]
        assert helper==wanted,'Snapshot does not contain this assembled trainer engine'
        master=int(a.master_mode=='yes')
        assert flags()==[0]*7+[master],('Use a fresh world0/all-off snapshot with the requested master choice',flags())
        report['initial']=capture('initial')
        if 'io' in v.banks:
            report['cia1_ddr']=list(v.memory(0xdc02,0xdc03,bank='io'))
            assert report['cia1_ddr']==[255,0]

        if not master:
            # These are real native matrix reads. NO must suppress every trainer
            # key and the original-code level-skip request, not just six flags.
            goals=[v.checkpoint(address,stop=False) for address in (0x2a2b,0x25de)]
            world=memory(0x998c)[0];next_resource=memory(0x02a7)[0]
            original_patches={int(row['address'],16):memory(int(row['address'],16))[0]
                              for row in manifest['runtime_patch_sites']}
            before_timer=timer()
            for key in KEYS+['LEFT_ARROW']:
                keys('master-no-'+key+'-down',[key]);frame(3)
                assert flags()==[0]*8,('Disabled master accepted key',key,flags())
                frame(5);assert flags()==[0]*8
                keys('master-no-'+key+'-release');frame(2)
                patches_match()
                assert all(memory(address)[0]==value for address,value in original_patches.items())
                assert memory(0x998c)[0]==world and memory(0x02a7)[0]==next_resource
                report['hotkeys'].append(dict(key=key,ignored=True,held_ignored=True));save()
            for ident in goals:
                assert v.checkpoint_info(ident)['hits']==0,'Disabled skip invoked original completion code'
                v.delete_checkpoint(ident)
            frame(75)
            assert timer()<before_timer,'Master NO unexpectedly froze the original timer'
            report['master_no']=dict(all_seven_keys_ignored=True,original_opcodes_unchanged=True,
                                     no_original_completion_calls=True,world_unchanged=True,
                                     timer_keeps_running=True)
            capture('master-no-complete');report['status']='pass';save()
            return

        # Keep native collision protection active while running long tests.
        for i in (3,0,1,2,4,5):
            key=KEYS[i]
            before=flags();expected=before[:];expected[i]=1
            keys('hotkey-%d-down'%i,[key]);frame(2)
            assert flags()==expected,(key,flags(),expected)
            held=flags();frame(3);assert flags()==held,'Held hotkey toggled repeatedly'
            patches_match();keys('hotkey-%d-release'%i);frame(2)
            keys('hotkey-%d-off'%i,[key]);frame(2);assert flags()==before
            keys('hotkey-%d-off-release'%i);frame(2);patches_match()
            report['hotkeys'].append(dict(key=key,on_off=True,held_debounced=True));save()
            if i==3:toggle(3,1)
        toggle(3,1)

        # The previous numeric bindings must not remain as aliases for C=/S.
        report['legacy_numeric_keys_ignored']=[]
        for key in ('1','2'):
            before=flags()
            keys('legacy-'+key+'-down',[key]);frame(2)
            assert flags()==before,('Replaced numeric hotkey is still active',key,flags(),before)
            frame(3);assert flags()==before
            keys('legacy-'+key+'-release');frame(2);patches_match()
            report['legacy_numeric_keys_ignored'].append(key);save()

        # These three assignments share PB5 but belong to distinct CIA rows.
        # Exercise them together so a row decoder cannot silently pair one key
        # with another option or repeat a toggle while the chord is held.
        before=flags();expected=before[:]
        for index in (1,4,5):expected[index]^=1
        chord=['F3','COMMODORE','S']
        keys('shared-column-chord-down',chord);frame(2)
        assert flags()==expected,('Shared-column chord altered the wrong options',flags(),expected)
        frame(4);assert flags()==expected,'Held shared-column chord toggled repeatedly'
        keys('shared-column-chord-release');frame(2);patches_match()
        keys('shared-column-chord-back',chord);frame(2)
        assert flags()==before
        keys('shared-column-chord-back-release');frame(2);patches_match()
        report['shared_column_chord']=dict(keys=chord,exact_three_options=True,
                                          others_unchanged=True,held_debounced=True,toggled_back=True)
        save()

        before=timer();frame(75);after=timer();assert after<before,(before,after)
        report['effects']['time_off']=dict(before_seconds=before,after_seconds=after)
        toggle(1,1);before=timer();frame(100);after=timer();assert after==before
        report['effects']['time_on']=dict(before_seconds=before,after_seconds=after);toggle(1,0)

        lives=memory(0x02af)[0]
        original_path('lives_off',0x15d5,[0x15d8]);assert memory(0x02af)[0]==lives-1
        original_call(0x272c);assert memory(0x02af)[0]==lives
        toggle(0,1);original_path('lives_on',0x15d5,[0x15d8]);assert memory(0x02af)[0]==lives;toggle(0,0)

        original_path('clear_owned_items_fixture',0x144b,[0x144d],X=0)
        assert memory(0x3f)[0]&1==0,'Collision-gate contrast needs no original shield item'
        toggle(3,0);r=original_path('collision_off',0x42cc,[0x42d5,0x43bf]);assert r['stop']==0x42d5
        toggle(3,1);r=original_path('collision_on',0x42cc,[0x42d5,0x43bf]);assert r['stop']==0x43bf
        assert memory(0x3f)[0]&2==0,'Range contrast needs no original weapon upgrade'
        r=original_path('range_off',0x18e0,[0x18eb]);assert r['registers']['A']==9
        toggle(4,1);r=original_path('range_on',0x18e0,[0x18eb]);assert r['registers']['A']==40;toggle(4,0)

        # Shop path contrast uses the real current balance, which is zero
        # in the standing-start fixture. Stop before dispatching any item.
        original_path('zero_balance_fixture',0x141f,[0x1428],A=0,X=2)
        balance=memory(0x02ab,0x02ad);assert balance==bytes(3),balance.hex()
        r=original_path('credits_off',0x226b,[0x22b0,0x22ad],X=0);assert r['stop']==0x22b0
        toggle(2,1);r=original_path('credits_on',0x226b,[0x22b0,0x22ad],X=0);assert r['stop']==0x22ad
        assert memory(0x02ab,0x02ad)==balance;toggle(2,0)

        shots=v.checkpoint(0x2519,stop=False)
        for enabled in (0,1):
            toggle(5,enabled);device(37);v.joystick(1,255);frame(5)
            before=v.checkpoint_info(shots)['hits'];v.joystick(1,239);frame(75)
            count=v.checkpoint_info(shots)['hits']-before
            report['effects']['held_fire_'+str(enabled)]=dict(native_shots=count,gameplay_irq_checkpoints=75,
                                                           tick_checkpoint='0x1c8a')
            v.joystick(1,255);frame(5);device(0);save()
        assert report['effects']['held_fire_0']['native_shots']==1
        assert report['effects']['held_fire_1']['native_shots']>1
        v.delete_checkpoint(shots);toggle(5,0)
        report['effects_complete']=capture('effects-complete')

        # With all six trainers enabled, exercise every requested skip path.
        for index in range(6):toggle(index,1)
        assert flags()==[1]*6+[0,1]
        irq=v.checkpoint(0x21a3,stop=False);music=v.checkpoint(0x5506,stop=False)
        for resource in range(1,8 if a.skip_through_ending else 2):
            keys('skip-%d-down'%resource,['LEFT_ARROW'])
            v.resume_until(0x2a2b,timeout=30) # Original action called by hotkey.
            v.resume_until(0x25de,timeout=30) # Original goal action follows.
            v.resume_until(0x7660,timeout=45);loaded(resource,irq,music)
            if resource<7:
                v.resume_until(0x14a1,timeout=45);frame(25)
                assert memory(0x998c)[0]==resource and memory(0x02a7)[0]==resource+1
                assert memory(0x15)[0]==0,'Held arrow-left triggered another transition'
                assert flags()==[1]*6+[0,1];patches_match()
                capture('world-%d-held-skip'%resource)
                keys('skip-%d-release'%resource);frame(2)
            else:
                v.resume_until(0x9080,timeout=45);v.resume_until(0x9699,timeout=60)
                capture('ending-fire-prompt');device(37);v.joystick(1,239)
                v.resume_until(0x2173,timeout=20);v.joystick(1,255);device(0)
                v.resume_until(0x7660,timeout=45);loaded(0,irq,music,expected_irq=False)
                v.resume_until(0x14a1,timeout=45);frame(25)
                assert memory(0x998c)[0]==0 and memory(0x02a7)[0]==1
                assert memory(0x15)[0]==0 and flags()==[1]*6+[0,1]
                report['wrapped_gameplay']=capture('wrapped-world0')
        v.delete_checkpoint(irq);v.delete_checkpoint(music)
        report['status']='pass'
    except BaseException as error:
        report['status']='fail';report['error']=repr(error)
        try:report['failure']=capture('failure')
        except BaseException as second:report['capture_error']=repr(second)
        raise
    finally:
        report['closure']=v.close();report['media_after_sha256']=sha(media.read_bytes())
        report['media_unchanged']=report['media_after_sha256']==report['image_sha256'];save()
        print(json.dumps({k:report[k] for k in ('status','image_sha256','closure')},indent=2),flush=True)

if __name__=='__main__':main()
