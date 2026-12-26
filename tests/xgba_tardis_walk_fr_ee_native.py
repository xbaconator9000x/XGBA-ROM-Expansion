"""Private actual resident journey, no synthetic save data or travel input injection."""
from pathlib import Path
import argparse,subprocess,struct
from xgba_tardis_coordinator_replay import Driver,check,sha
from xgba_tardis_shared_transition import native,read_roster,stage
from xgba_tardis_fr_custody import starter_id
from xgba_tardis_shared_potion import identity
p=argparse.ArgumentParser()
for x in ('binary','manifest','output'):p.add_argument(x,type=Path)
a=p.parse_args();a.output.mkdir(exist_ok=False)
bridge=Path(__file__).resolve().parents[1]/'tools/xgba_tardis_shared_transition.py'
proc=subprocess.Popen([str(a.binary.resolve()),'--shared-resident',str(a.manifest.resolve()),'heart-soul',str(bridge)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
d=Driver(proc,a.output.resolve());logs=[]
def run(seq):
    for token in seq.split():
        k,n=token.split('=');r=d.step(k,int(n));logs.extend(r[2])
    return r
def rep(key,count,delay,repeat):return run((f'{key}={count} -={delay} ')*repeat)
def shot(name):d.shot(name)
def flash(name):
    p=d.output/(name+'.sav');r=d.cmd('flash '+str(p));check(any('FLASH CAPTURED' in x for x in r[2]),'native flash');return p.read_bytes()
try:
    run('-=1500 Start=8 -=90 A=8 -=180');h=flash('hns-source')
    d.cmd('checkpoint');rep('A',1,100,4);run('A=8 -=120 A=8 -=618 -=100')
    check(d.cmd('status')[:2]==('firered',2),'actual FR resident arrival');shot('FR-first');f=flash('FR-arrived')
    run('Down=16 -=20 Left=128 -=20 Up=160 -=100 Up=96 -=160');shot('Oak')
    rep('A',1,100,10);run('-=800');rep('A',1,100,12);rep('A',1,100,12);rep('A',1,100,6);rep('A',8,300,2);rep('A',8,300,6)
    rep('B',8,100,4);run('Down=17 -=20 Right=32 -=30 Up=1 -=20 A=8 -=300');shot('native-Bulbasaur-choice')
    rep('A',8,250,4);run('B=8 -=250');rep('A',8,200,4);rep('B',8,100,4);run('Start=8 -=200 A=8 -=200');rep('A',8,250,3);run('Start=8 -=100');rep('Down',1,20,3);rep('A',8,300,4);run('-=1200')
    acquired=flash('FR-acquired');g,s,bag=native(acquired,'fr');r=read_roster(acquired,'fr')
    check(len(r.party)==1 and r.party[0][84]==5 and g==3,'genuine native starter Save')
    starter_id(r.party[0],identity(acquired,s[0]));print('NATIVE FR ACQUIRED',g,sha(d.output/'FR-acquired.sav'),flush=True)
    run('Down=32 -=20 Left=32 -=20 Down=96 -=150');rep('A',8,180,14);rep('A',8,180,24);rep('A',8,250,16)
    rep('B',8,100,4);run('Down=64 -=200 Down=16 -=150 Right=64 -=30 Up=1 -=30 Start=8 -=100');rep('Down',1,20,3);rep('A',8,300,4);run('-=1200')
    rep('B',8,100,4);run('Start=8 -=100');rep('Down',8,30,3);run('A=8 -=150 A=8 -=150 A=8 -=1500 A=8 -=1800 A=8 -=200')
    n=flash('FR-native-door');g,s,bag=native(n,'fr');r=read_roster(n,'fr')
    check(g==4 and struct.unpack_from('<hhBB',n,s[1])==(20,14,3,0) and len(r.party)==1,'native FR door Save')
    starter_id(r.party[0],identity(n,s[0]));print('NATIVE FR DOOR',g,sha(d.output/'FR-native-door.sav'),flush=True)
    d.cmd('checkpoint');run('Up=1 -=30 A=1 -=100 A=1 -=100 A=1 -=100');shot('FR-menu');run('A=8 -=120');shot('FR-confirm-Hoenn');run('A=8 -=618 -=100')
    check(d.cmd('status')[:2]==('emerald',3),'actual direct FR→EE resident arrival')
    e=flash('EE-arrived');shot('EE-native-walk-out')
    cfg={l.split('\t')[0]:l.strip().split('\t')[1:] for l in a.manifest.read_text().splitlines()}
    _,doc=stage(None,'heart-soul','firered',1,h,Path(cfg['firered'][1]).read_bytes())
    want,doc=stage(doc,'firered','emerald',2,n,Path(cfg['emerald'][1]).read_bytes())
    check(e==want,'independent exact Hoenn projection')
    er=read_roster(e,'ee');check(len(er.party)==1 and struct.unpack_from('<II',r.party[0])==struct.unpack_from('<II',er.party[0]),'exact PID/OT native arrival')
    run('Start=8 -=100 A=8 -=120');shot('EE-native-party')
    check(sum(x.startswith('TRANSFER ') for x in logs)==2,'exact two authenticated native transfers')
    check(any('RESIDENT COMMIT emerald existing native context; verified native party' in x for x in logs),'live EE party RAM reconciliation')
    print('\n'.join(x for x in logs if x.startswith(('RESIDENT','TRANSFER','SHARED'))));print('PASS direct native FR starter acquisition → Hoenn resident, exact canonical projection',flush=True)
finally:
    proc.stdin.write('quit\n');proc.stdin.flush();proc.wait(timeout=10)
