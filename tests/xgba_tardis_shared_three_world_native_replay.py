"""Actual H&S→EE→FR→H&S→EE private native replay. Exact reviewed inputs only.
This reproduces the native phonebox route, stock FR Trainer Memo, TM Case,
Potion Toss, actual Save/return, and Johto origin + regional TM restoration."""
import argparse,subprocess,time
from pathlib import Path
from xgba_tardis_coordinator_replay import Driver,check,row,sha
from xgba_tardis_shared_transition import stage,native,decode_state,validate,read_roster,read_pocket,digest,FR_KEY,FR_TM_CASE
p=argparse.ArgumentParser()
for k in ('binary','hns_rom','hns_save','ee_rom','ee_save','fr_rom','fr_save','output'):p.add_argument(k,type=Path)
a=p.parse_args();a.output.mkdir(exist_ok=False);inputs=(a.hns_rom,a.hns_save,a.ee_rom,a.ee_save,a.fr_rom,a.fr_save);before=tuple(sha(x) for x in inputs)
manifest=a.output/'worlds.tsv';manifest.write_text(row('heart-soul',a.hns_rom,a.hns_save)+row('emerald',a.ee_rom,a.ee_save)+row('firered',a.fr_rom,a.fr_save))
bridge=Path(__file__).resolve().parents[1]/'tools/xgba_tardis_shared_transition.py'
process=subprocess.Popen([a.binary.resolve(),'--shared-saved',manifest.resolve(),'heart-soul',bridge],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
d=Driver(process,a.output.resolve());log=[]
def run(seq):
    for pair in seq.split():
        k,n=pair.split('=');r=d.step(k,int(n));log.extend(r[2])
def cmd(c):
    r=d.cmd(c);log.extend(r[2]);return r
def capture(name,flash=False):
    path=d.output/(name+('.sav' if flash else '.ppm'));cmd(('flash ' if flash else 'shot ')+str(path))
    size=131072 if flash else 115215
    for _ in range(200):
        if path.exists() and path.stat().st_size==size:break
        time.sleep(.05)
    check(path.exists() and path.stat().st_size==size,'complete capture')
    return path.read_bytes()
try:
    run('-=1500 Start=8 -=90 A=8 -=180 Up=12 -=100 Down=14 -=180 -=100 Down=17 -=24 Right=47 -=30 Up=1 -=12 A=8 -=100 A=8 -=100 A=8 -=100 A=8 -=100')
    run('B=8 -=100 B=8 -=100 Start=8 -=100 Down=1 -=20 Down=1 -=20 Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=150 A=1 -=500 A=1 -=150')
    h=capture('hns-checkpoint',True);check(native(h,'hns')[0]==3,'native H&S Save');cmd('checkpoint')
    run('A=1 -=100 A=1 -=100 A=1 -=100 Down=1 -=30');capture('hns-hoenn-selected')
    run('A=8 -=120 A=8 -=150');check(cmd('status')[:2]==('emerald',2),'authenticated Hoenn outbound')
    run('-=1000 Start=8 -=100 A=8 -=180 A=8 -=150 A=8 -=300');e=capture('ee-projected',True)
    run('Start=1 -=100 Down=1 -=20 A=1 -=150');capture('ee-native-potion')
    run('Right=1 -=90 Right=1 -=90');capture('ee-native-machine-pocket')
    run('B=1 -=100 B=1 -=100 Start=1 -=100 Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=120 A=1 -=500 A=1 -=600 A=1 -=150')
    en=capture('ee-departure',True);check(native(en,'ee')[0]==2,'Hoenn native Save');cmd('checkpoint')
    run('A=1 -=100 A=1 -=100 A=1 -=100');capture('ee-direct-kanto-selected')
    run('A=8 -=120 A=8 -=150');check(cmd('status')[:2]==('firered',3),'authenticated direct Hoenn-Kanto')
    run('-=1000 Start=1 -=100 A=1 -=150 Start=1 -=100 Start=8 -=100 A=1 -=300 Start=1 -=100 A=1 -=400 Start=1 -=100 B=1 -=400 Start=1 -=100')
    f=capture('fr-projected',True)
    run('A=1 -=150');capture('fr-five-party');run('A=1 -=100 A=1 -=150');capture('fr-trainer-memo')
    run('B=1 -=100 B=1 -=100 Down=1 -=20 A=1 -=150 B=1 -=100 B=1 -=100 Down=1 -=20 A=1 -=150');capture('fr-potion')
    run('Right=1 -=100');capture('fr-tm-case-key');run('A=1 -=100 A=1 -=150');capture('fr-native-tm-case')
    run('B=1 -=120 Left=1 -=120 A=1 -=100 Down=1 -=20 Down=1 -=20 A=1 -=100');capture('fr-toss-confirm')
    run('A=1 -=100 A=1 -=100 B=1 -=100 B=1 -=100 Start=1 -=100 Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=150 A=1 -=150 A=1 -=600 A=1 -=800')
    before_walk=capture('fr-native-save',True);check(native(before_walk,'fr')[0]==2 and native(before_walk,'fr')[2]==(('machines',312,1),),'native FR Toss and Save')
    run('B=1 -=100 Up=17 -=180 Down=17 -=180 Right=160 -=20 Right=64 -=20 Down=80 -=20 Start=1 -=100 A=1 -=120 A=1 -=120 A=1 -=120 A=1 -=120 A=1 -=800')
    n=capture('fr-phonebox-save',True);check(native(n,'fr')[0]==3,'native Save at return box');cmd('checkpoint')
    run('A=1 -=100 A=1 -=100 A=1 -=100 A=1 -=60 Down=1 -=25 Down=1 -=25 Down=1 -=25 Down=1 -=25 Down=1 -=25');capture('fr-return-selected')
    run('A=8 -=120 A=8 -=150');check(cmd('status')[:2]==('heart-soul',4),'authenticated return')
    run('-=1500 Start=8 -=90 A=8 -=180');r=capture('hns-returned',True);capture('hns-return-cold')
    run('Start=8 -=100 A=1 -=150');capture('hns-return-party')
    run('B=1 -=100 Down=1 -=20 A=1 -=150 Right=1 -=100 Right=1 -=90 Right=1 -=90');capture('hns-return-machines')
    run('B=1 -=100 Up=1 -=20 A=1 -=150 A=1 -=100 A=1 -=150');capture('hns-return-memo')
    run('B=1 -=100 B=1 -=100 B=1 -=100 B=1 -=100 Start=1 -=100 Down=1 -=20 Down=1 -=20 Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=150 A=1 -=500 A=1 -=150')
    rn=capture('hns-revisit-departure',True);check(native(rn,'hns')[0]==4,'Johto native revisit Save');cmd('checkpoint')
    run('A=1 -=100 A=1 -=100 A=1 -=100 Down=1 -=30');capture('hns-revisit-selected')
    run('A=8 -=120 A=8 -=150');result=cmd('status')
    if result[:2]==('heart-soul',4):run('-=200');result=cmd('status')
    check(result[:2]==('emerald',5),'authenticated Hoenn revisit')
    run('-=1000 Start=8 -=100 A=8 -=180 A=8 -=150 A=8 -=300');ee2=capture('ee-revisited',True)
    run('Start=1 -=100 Down=1 -=20 A=1 -=150');capture('ee-revisit-empty-items');run('Right=1 -=90 Right=1 -=90');capture('ee-revisit-dive')
    ep,doc=stage(None,'heart-soul','emerald',1,h,a.ee_save.read_bytes());fp,doc=stage(doc,'emerald','firered',2,en,a.fr_save.read_bytes());rp,doc=stage(doc,'firered','heart-soul',3,n,h);eo,doc=stage(doc,'heart-soul','emerald',4,rn,en)
    check(e==ep and f==fp and r==rp and ee2==eo,'all exact native projections incl revisit')
    check(read_roster(r,'hns')==read_roster(h,'hns')==read_roster(rn,'hns'),'exact nine canonical records')
    check(native(r,'hns')[2]==(('machines',689,1),('machines',605,1),('machines',632,1)),'Johto native local machines restored')
    check(native(ee2,'ee')[2]==(('machines',689,1),('machines',605,1)),'Hoenn revisit local Dive retained and Potion absent')
    g,slots,_=native(n,'fr');check(read_pocket(n,slots,FR_KEY,'fr')==((FR_TM_CASE,1),),'FR TM Case local')
    pc,bag=decode_state(doc)
    check(pc.generation==5 and len(validate(pc))==9 and dict(bag.buckets)['johto']==(('machines',689,1),) and dict(bag.buckets)['hoenn']==(('machines',689,1),),'canonical distinct regions')
    check([x for x in log if x.startswith('TRANSFER ')]==['TRANSFER heart-soul emerald generation=1 released_input=1','TRANSFER emerald firered generation=2 released_input=1','TRANSFER firered heart-soul generation=3 released_input=1','TRANSFER heart-soul emerald generation=4 released_input=1'],'authenticated four requests')
    process.stdin.write('quit\n');process.stdin.flush();check(process.wait(timeout=10)==0,'clean close')
    check(tuple(sha(path) for path in inputs)==before,'original inputs unchanged')
    print('PASS_NATIVE_THREE_WORLD_SHARED_ROUNDTRIP party5 boxed4 potion_toss actual_save tm_case_local origin_exact regional_HM_revisit generation5')
except BaseException:process.kill();raise
