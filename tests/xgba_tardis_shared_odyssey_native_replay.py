"""Authenticated native H&S→Odyssey→H&S→Odyssey saved checkpoint.
Private reviewed inputs only. All native outputs local."""
import argparse,subprocess,time
from pathlib import Path
from xgba_tardis_coordinator_replay import Driver,check,row,sha
from xgba_tardis_shared_transition import stage,native,decode_state,validate,read_roster
from xgba_tardis_odyssey_shared import validate_custody
p=argparse.ArgumentParser()
for k in ('binary','hns_rom','hns_save','od_rom','od_save','output'):p.add_argument(k,type=Path)
a=p.parse_args();a.output.mkdir(exist_ok=False);inputs=(a.hns_rom,a.hns_save,a.od_rom,a.od_save);before=tuple(sha(x) for x in inputs)
manifest=a.output/'worlds.tsv';manifest.write_text(row('heart-soul',a.hns_rom,a.hns_save)+row('odyssey',a.od_rom,a.od_save))
bridge=Path(__file__).resolve().parents[1]/'tools/xgba_tardis_shared_transition.py'
proc=subprocess.Popen([a.binary.resolve(),'--shared-saved',manifest.resolve(),'heart-soul',bridge],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
d=Driver(proc,a.output.resolve());log=[]
def run(seq):
    for pair in seq.split():
        k,n=pair.split('=');log.extend(d.step(k,int(n))[2])
def cmd(c):
    r=d.cmd(c);log.extend(r[2]);return r
def capture(name,kind='shot'):
    path=d.output/(name+('.ppm' if kind=='shot' else '.sav'));cmd(kind+' '+str(path))
    size={'shot':115215,'flash':131072,'fullflash':131088}[kind]
    for _ in range(200):
        if path.exists() and path.stat().st_size==size:break
        time.sleep(.05)
    check(path.exists() and path.stat().st_size==size,'capture size')
    return path.read_bytes()
def hns_arrive():run('-=1500 Start=8 -=90 A=8 -=180')
def od_arrive():run('-=1000 Start=1 -=90 A=1 -=180 A=1 -=180 -=180')
def talrega():
    run('A=1 -=100 A=1 -=100 A=1 -=100 Down=1 -=30 Down=1 -=30 Down=1 -=30 Down=1 -=30 A=8 -=120 A=8 -=150')
try:
    run('-=1500 Start=8 -=90 A=8 -=180 Up=12 -=100 Down=14 -=180 -=100 Down=17 -=24 Right=47 -=30 Up=1 -=12 A=8 -=100 A=8 -=100 A=8 -=100 A=8 -=100')
    run('B=8 -=100 B=8 -=100 Start=8 -=100 Down=1 -=20 Down=1 -=20 Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=150 A=1 -=500 A=1 -=150')
    h=capture('hns-checkpoint','flash');cmd('checkpoint');talrega()
    check(cmd('status')[:2]==('odyssey',2),'authenticated Talrega')
    od_arrive();o=capture('od-projected','flash')
    run('Start=1 -=100 Right=1 -=30 A=1 -=150');capture('od-party')
    run('A=1 -=100 A=1 -=150');capture('od-summary')
    run('Right=1 -=100');capture('od-blaze');run('Right=1 -=100');capture('od-moves')
    run('B=1 -=100 Right=1 -=30 A=1 -=100 B=1 -=120 Down=1 -=30 A=1 -=60 Right=1 -=30 A=1 -=100')
    capture('od-switched')
    run('B=1 -=100 B=1 -=100 Up=16 -=30 Start=1 -=100 Down=1 -=30 Down=1 -=30 A=1 -=150 A=1 -=150 A=1 -=600 A=1 -=150')
    on=capture('od-departure','flash');full=capture('od-departure-full','fullflash');cmd('checkpoint')
    run('A=1 -=100 A=1 -=100 A=1 -=100 B=1 -=120 A=1 -=100 A=1 -=100 Down=1 -=30 Down=1 -=30 Down=1 -=30 Down=1 -=30 Down=1 -=30 A=1 -=100 A=1 -=150 A=1 -=100 B=1 -=100')
    run('A=1 -=100 A=1 -=100 A=1 -=100 Down=1 -=30 Down=1 -=30 Down=1 -=30 Down=1 -=30 Down=1 -=30');capture('od-home')
    run('A=1 -=120 A=1 -=150 -=300');check(cmd('status')[:2]==('heart-soul',3),'authenticated home')
    hns_arrive();r=capture('hns-returned','flash')
    run('Start=8 -=100 A=1 -=150');capture('hns-return-party')
    run('A=1 -=100 A=1 -=150');capture('hns-origin-blaze')
    run('B=1 -=100 B=1 -=100 B=1 -=100 Down=1 -=20 A=1 -=150 Right=1 -=100');capture('hns-return-potion')
    run('Right=1 -=100 Right=1 -=100');capture('hns-return-machines')
    run('B=1 -=100 B=1 -=100 Start=1 -=100 Down=1 -=20 Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=150 A=1 -=500 A=1 -=150')
    rn=capture('hns-revisit-departure','flash');cmd('checkpoint');talrega()
    check(cmd('status')[:2]==('odyssey',4),'authenticated Talrega revisit')
    full2=capture('od-revisited-full','fullflash');od_arrive();e2=capture('od-revisited','flash')
    run('Start=1 -=100 Right=1 -=30 A=1 -=150');capture('od-revisit-party')
    op,doc=stage(None,'heart-soul','odyssey',1,h,a.od_save.read_bytes())
    rp,doc=stage(doc,'odyssey','heart-soul',2,on,h);eo,doc=stage(doc,'heart-soul','odyssey',3,rn,on)
    check(op==o and rp==r and eo==e2,'exact native projection/return/revisit')
    check(len(full)==len(full2)==131088 and full[131072:]==full2[131072:],'Native RTC trailer exact')
    check(set(read_roster(h,'hns').party)==set(read_roster(r,'hns').party) and read_roster(h,'hns').party!=read_roster(r,'hns').party,'actual native reordered party')
    check(read_roster(h,'hns').boxes==read_roster(r,'hns').boxes and len(validate(decode_state(doc)[0]))==9,'exact nine canonical ownership')
    local,slots=validate_custody(doc['odyssey_custody'])
    check(local==read_roster(a.od_save.read_bytes(),'od').party and tuple(read_roster(e2,'od').boxes[i] for i in slots)==tuple(m[:80] for m in local),'exact original native local custody')
    check(native(r,'hns')[2]==(('items',28,1),('machines',689,1),('machines',605,1),('machines',632,1)),'Potion and regional machines retained')
    proc.stdin.write('quit\n');proc.stdin.flush();check(proc.wait(timeout=10)==0,'clean close')
    check(tuple(sha(x) for x in inputs)==before,'private originals unchanged')
    print('PASS_NATIVE_ODYSSEY_SHARED_ROUNDTRIP canonical9 local_native2 reorder potion_escrow ability_blaze RTC16 exact')
except BaseException:proc.kill();raise
