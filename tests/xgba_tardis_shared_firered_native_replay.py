"""Actual shared H&S↔stock FR private replay. Exact reviewed inputs only.
This reproduces the native phonebox route, stock FR Trainer Memo, TM Case,
Potion Toss, actual Save/return, and Johto origin + regional TM restoration."""
import argparse,subprocess,time
from pathlib import Path
from xgba_tardis_coordinator_replay import Driver,check,row,sha
from xgba_tardis_shared_transition import stage,native,decode_state,validate,read_roster,read_pocket,digest,FR_KEY,FR_TM_CASE
p=argparse.ArgumentParser()
for k in ('binary','hns_rom','hns_save','fr_rom','fr_save','output'):p.add_argument(k,type=Path)
a=p.parse_args();a.output.mkdir(exist_ok=False);inputs=(a.hns_rom,a.hns_save,a.fr_rom,a.fr_save);before=tuple(sha(x) for x in inputs)
manifest=a.output/'worlds.tsv';manifest.write_text(row('heart-soul',a.hns_rom,a.hns_save)+row('firered',a.fr_rom,a.fr_save))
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
    run('A=1 -=100 A=1 -=100 A=1 -=100');capture('hns-kanto-selected')
    run('A=8 -=120 A=8 -=150');check(cmd('status')[:2]==('firered',2),'authenticated outbound')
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
    run('A=8 -=120 A=8 -=150');check(cmd('status')[:2]==('heart-soul',3),'authenticated return')
    run('-=1500 Start=8 -=90 A=8 -=180');r=capture('hns-returned',True);capture('hns-return-cold')
    run('Start=8 -=100 A=1 -=150');capture('hns-return-party')
    run('B=1 -=100 Down=1 -=20 A=1 -=150 Right=1 -=100 Right=1 -=90 Right=1 -=90');capture('hns-return-machines')
    run('B=1 -=100 Up=1 -=20 A=1 -=150 A=1 -=100 A=1 -=150');capture('hns-return-memo')
    expected,doc=stage(None,'heart-soul','firered',1,h,a.fr_save.read_bytes());returned,doc=stage(doc,'firered','heart-soul',2,n,h)
    check(f==expected and r==returned and read_roster(r,'hns')==read_roster(h,'hns'),'exact projected/returned native Flash and nine roster records')
    check(native(r,'hns')[2]==(('machines',689,1),('machines',605,1),('machines',632,1)),'Hoenn/Johto adapted machine escrow restored, Potion gone')
    g,slots,_=native(n,'fr');check(read_pocket(n,slots,FR_KEY,'fr')==((FR_TM_CASE,1),),'FR TM Case local')
    check(doc['pc']['generation']==3 and len(validate(decode_state(doc)[0]))==9,'canonical ownership')
    check([x for x in log if x.startswith('TRANSFER ')]==['TRANSFER heart-soul firered generation=1 released_input=1','TRANSFER firered heart-soul generation=2 released_input=1'],'authenticated request receipts')
    process.stdin.write('quit\n');process.stdin.flush();check(process.wait(timeout=10)==0,'clean close')
    check(tuple(sha(path) for path in inputs)==before,'original inputs unchanged')
    print('PASS_NATIVE_FR_SHARED_ROUNDTRIP party5 boxed4 potion_toss actual_save tm_case_local origin_exact generation3')
except BaseException:process.kill();raise
