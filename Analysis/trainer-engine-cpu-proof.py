"""Execute emitted trainer6510 code, including master-NO and joystick ghost masking."""
from pathlib import Path
import hashlib,json,re
from py65.devices.mpu6502 import MPU
root=Path(__file__).resolve().parents[1]
labels={m.group(1):int(m.group(2),16) for m in re.finditer(r'\b(\w+)\s*=\s*\$([0-9a-fA-F]+)',(root/'Analysis/trainer-engine-labels.txt').read_text())}
program=(root/'Analysis/trainer-engine.prg').read_bytes()[2:]
original=(root/'Analysis/Resources/13-0803-9a7f.prg').read_bytes()[2:]
option=labels['trainer_options_runtime']

class Matrix(list):
    def __init__(self, values):
        super().__init__(values);self.rows={0:255,1:255,7:255};self.joystick_pins=255
    def __getitem__(self,k):
        if k==0xdc01:
            selected=super().__getitem__(0xdc00)&self.joystick_pins
            value=255
            for row in range(8):
                if not selected&(1<<row):value&=self.rows.get(row,255)
            return value
        return super().__getitem__(k)

def cpu(master=0):
    c=MPU();c.memory=Matrix([0]*65536);c.memory[0x803:0x803+len(original)]=original
    c.memory[0x1c0:0x2a7]=program[:231];c.memory[0x7879:0x7879+len(program)-231]=program[231:]
    c.sp=0x20;c.p=0x21;c.memory[0x31]=0;c.memory[0x998c]=0;c.memory[0xdc00]=0x7f
    c.memory[option+7]=master
    return c

def call(c,target):
    c.memory[0x2fc:0x300]=[0x20,target&255,target>>8,0xea];c.pc=0x2fc
    for count in range(20000):
        c.step()
        if c.pc==0x2ff:return count+1
    raise RuntimeError(('call timeout',hex(c.pc)))

def hook(c):
    c.memory[0x1e]=(c.memory[0x1e]+1)&3
    before=(c.x,c.y,c.sp,c.p&0x4d);port_before=c.memory[0xdc00]
    expected=0x15cb if c.memory[0x31] else 0x165c
    c.pc=labels['trainer_hook']
    for count in range(20000):
        c.step()
        if c.pc==expected:
            assert (c.x,c.y,c.sp,c.p&0x4d)==before
            assert c.memory[0xdc00]==(0x7f if c.memory[option+7] else port_before)
            return count+1
    raise RuntimeError(('hook timeout',hex(c.pc)))

def table(c,name):return c.memory[labels[name]:labels[name]+10]
c=cpu();los=table(c,'trainer_patch_lo');his=table(c,'trainer_patch_hi');off=table(c,'trainer_patch_off');on=table(c,'trainer_patch_on');idx=table(c,'trainer_patch_flag')
addresses=[lo+256*hi for lo,hi in zip(los,his)]
assert [c.memory[a] for a in addresses]==off
case_count=0
for master in (0,1):
    for bits in range(64):
        for world in range(7):
            c=cpu(master);supplied=[(bits>>i)&1 for i in range(6)]+[world,master]
            c.memory[option:option+8]=supplied
            call(c,labels['trainer_initialize'])
            expected=supplied if master else [0]*8
            assert c.memory[option:option+8]==expected
            assert [c.memory[a] for a in addresses]==[on[i] if expected[idx[i]] else off[i] for i in range(10)]
            assert c.memory[0x7984]==expected[6] and c.memory[0x7982]==(0 if expected[6] else 0x16)
            assert c.memory[0x250]==0x20
            case_count+=1

keys=[('F1',0,0x10),('F3',0,0x20),('F5',0,0x40),('F7',0,0x08),('C=',7,0x20),('S',1,0x20)]
c=cpu(1);call(c,labels['trainer_initialize']);c.x=0x67;c.y=0x89
c.memory.rows[0]=0xef;hook(c);assert c.memory[option]==0
c.memory.rows[0]=255;hook(c)
for i,(name,row,mask) in enumerate(keys):
    for expected in (1,0):
        before=c.memory[option:option+8];wanted=before[:];wanted[i]=expected
        c.memory.rows[row]=255^mask
        hook(c);assert c.memory[option:option+8]==wanted,(name,wanted,c.memory[option:option+8])
        hook(c);assert c.memory[option:option+8]==wanted,'held key retriggered'
        c.memory.rows[row]=255;hook(c)

# NO ignores every individual key and skip, even when bad startup bits were supplied.
no=cpu();no.memory[option:option+8]=[1]*7+[0];call(no,labels['trainer_initialize'])
for name,row,mask in keys+[('LEFT_ARROW',7,2)]:
    no.memory.rows[row]=255^mask;hook(no);hook(no)
    assert no.memory[option:option+8]==[0]*8 and no.memory[0x15]==0
    assert [no.memory[a] for a in addresses]==off
    no.memory.rows[row]=255;hook(no)

# The actual original completion routines execute; no goal-flag stubs.
c.memory[0x15]=0;c.memory[0x2709]=0;c.memory.rows[7]=253
hook(c);assert c.memory[0x15]==1 and c.memory[0x2709]==c.memory[0x73f9]
assert c.memory[0x7398:0x739a]==[1,1]
c.memory[0x15]=0;hook(c);assert c.memory[0x15]==0
c.memory.rows[7]=255;hook(c);c.memory.rows[7]=253;c.memory[0x31]=1
hook(c);assert c.memory[0x15]==0

# Grounded joystick directions cannot make a different trainer key appear.
ghost_cases=0
for pins in (0xfe,0xfd,0xfb,0xf7,0xef):
    for i,(name,row,mask) in enumerate(keys):
        c=cpu(1);c.memory.joystick_pins=pins;call(c,labels['trainer_initialize']);hook(c)
        c.memory.rows[row]=255^mask;hook(c)
        expected=[0]*6
        if pins&(1<<row):expected[i]=1
        assert c.memory[option:option+6]==expected,(hex(pins),name,c.memory[option:option+6])
        ghost_cases+=1

report=dict(status='pass',scope=__doc__,assembled_program_sha256=hashlib.sha256(program).hexdigest(),
    original_prg_sha256=hashlib.sha256((root/'Analysis/Resources/13-0803-9a7f.prg').read_bytes()).hexdigest(),
    option_world_combinations=case_count,patch_off_values_pristine_exact=True,
    master_no_ignores_all_keys_and_skip=True,master_no_clears_all_startup_options=True,
    hotkeys_press_hold_release_toggle_back=[k[0] for k in keys],foreground_X_Y_SP_C_D_I_V_preserved=True,
    arrow_left_runs_original_fullword_goal=True,arrow_left_hold_debounced=True,
    arrow_left_blocked_when_dying=True,scratch0250_preserved=True,joystick_ghost_cases=ghost_cases,
    limits=['Flat6510 execution with modeled CIA matrix/joystick reads, not physical-hardware certification.'])
(root/'Analysis/trainer-engine-cpu-proof.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
