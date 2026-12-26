"""Actual native H&S -> Unbound -> H&S -> Unbound saved checkpoint proof.
Private reviewed inputs only; source and screenshot output are separable."""
import argparse,subprocess,time
from pathlib import Path
from xgba_tardis_coordinator_replay import Driver,check,row,sha
from xgba_tardis_shared_transition import stage,native,decode_state,validate,read_roster
from xgba_tardis_ub_shared import ub_roster
p=argparse.ArgumentParser()
for k in ('binary','hns_rom','hns_save','ub_rom','ub_save','output'):p.add_argument(k,type=Path)
a=p.parse_args();a.output.mkdir(exist_ok=False)
inputs=(a.hns_rom,a.hns_save,a.ub_rom,a.ub_save);before=tuple(sha(x) for x in inputs)
manifest=a.output/'worlds.tsv';manifest.write_text(row('heart-soul',a.hns_rom,a.hns_save)+row('unbound',a.ub_rom,a.ub_save))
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
def arrive():
    run('-=1000 Start=1 -=90 A=1 -=180 A=1 -=180 -=180')
def hns_arrive():
    run('-=1500 Start=8 -=90 A=8 -=180')
def borrius():
    run('A=1 -=100 A=1 -=100 A=1 -=100 Down=1 -=30 Down=1 -=30 Down=1 -=30 A=8 -=120 A=8 -=150')
try:
    run('-=1500 Start=8 -=90 A=8 -=180 Up=12 -=100 Down=14 -=180 -=100 Down=17 -=24 Right=47 -=30 Up=1 -=12 A=8 -=100 A=8 -=100 A=8 -=100 A=8 -=100')
    run('B=8 -=100 B=8 -=100 Start=8 -=100 Down=1 -=20 Down=1 -=20 Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=150 A=1 -=500 A=1 -=150')
    h=capture('hns-checkpoint','flash');cmd('checkpoint');borrius()
    check(cmd('status')[:2]==('unbound',2),'authenticated Borrius')
    arrive();u=capture('ub-projected','flash')
    run('Start=1 -=100 A=1 -=150');capture('ub-party')
    run('Right=1 -=50 A=1 -=100 Down=1 -=30 A=1 -=60 Left=1 -=30 A=1 -=100');capture('ub-switched')
    run('B=1 -=100 Right=1 -=100 A=1 -=150');capture('ub-cube')
    run('A=1 -=100 Down=1 -=25 Down=1 -=25 A=1 -=90 A=1 -=90 A=1 -=90 A=1 -=90');capture('ub-tossed')
    run('B=1 -=100 B=1 -=100 Start=1 -=100 Right=1 -=40 A=1 -=120')
    # Actual menu navigation observed in manual proof; third icon is Save.
    run('A=1 -=120 A=1 -=500 A=1 -=150')
    un=capture('ub-departure','flash');uf=capture('ub-departure-full','fullflash');cmd('checkpoint')
    run('A=1 -=100 A=1 -=100 A=1 -=100 Down=1 -=30 Down=1 -=30 Down=1 -=30 Down=1 -=30 Down=1 -=30');capture('ub-home-choice')
    run('A=1 -=150 A=1 -=150 -=300');check(cmd('status')[:2]==('heart-soul',3),'authenticated home')
    hns_arrive();r=capture('hns-returned','flash')
    run('Start=8 -=100 A=1 -=150');capture('hns-return-party')
    run('B=1 -=100 Down=1 -=20 A=1 -=150');capture('hns-return-empty')
    run('Right=1 -=100 Right=1 -=90 Right=1 -=90');capture('hns-return-machines')
    run('B=1 -=100 B=1 -=100 Start=1 -=100 Down=1 -=20 Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=150 A=1 -=500 A=1 -=150')
    rn=capture('hns-revisit-departure','flash');cmd('checkpoint');borrius()
    check(cmd('status')[:2]==('unbound',4),'authenticated Borrius revisit')
    ef=capture('ub-revisited-full','fullflash');arrive()
    run('Start=1 -=100 A=1 -=150');capture('ub-revisit-party')
    run('B=1 -=100 Right=1 -=100 A=1 -=150');capture('ub-revisit-empty')
    ep,doc=stage(None,'heart-soul','unbound',1,h,a.ub_save.read_bytes())
    rp,doc=stage(doc,'unbound','heart-soul',2,un,h)
    eo,doc=stage(doc,'heart-soul','unbound',3,rn,un)
    check(ep==u and rp==r and eo==ef[:131072],'exact native projection/return/revisit')
    check(sum(m!=bytes(80) for m in ub_roster(u).boxes)==4 and sum(m!=bytes(80) for m in ub_roster(eo).boxes)==4,'four projected boxes retained')
    check(uf[131072:]==ef[131072:] and len(uf)==len(ef)==131088,'RTC preserved')
    check(set(read_roster(h,'hns').party)==set(read_roster(r,'hns').party) and read_roster(h,'hns').party!=read_roster(r,'hns').party,'actual native reorder')
    check(read_roster(h,'hns').boxes==read_roster(r,'hns').boxes and len(validate(decode_state(doc)[0]))==9,'all boxed retained')
    check(native(r,'hns')[2]==(('machines',689,1),('machines',605,1),('machines',632,1)) and native(eo,'ub')[2]==(),'Potion absent & machines recovered')
    check(ub_roster(eo).party==ub_roster(un).party,'UB revisit party order')
    proc.stdin.write('quit\n');proc.stdin.flush();check(proc.wait(timeout=10)==0,'clean close')
    check(tuple(sha(x) for x in inputs)==before,'original files unchanged')
    print('PASS_NATIVE_UNBOUND_SHARED_REVISIT party5 boxed4_canonical projected4 escrow0 reorder potion_toss RTC16 exact')
except BaseException:proc.kill();raise
