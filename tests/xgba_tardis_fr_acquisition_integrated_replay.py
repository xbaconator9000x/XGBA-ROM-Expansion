"""Native H&S→FR starter choice/rival→H&S→FR cold return, exact local inputs."""
import argparse,subprocess,time
from pathlib import Path
from xgba_tardis_coordinator_replay import Driver,check,row,sha
from xgba_tardis_shared_transition import stage,read_roster,global_ids,native
p=argparse.ArgumentParser()
for k in ('binary','hns_rom','hns_save','fr_rom','fr_save','output'):p.add_argument(k,type=Path)
p.add_argument('--dex',action='store_true');a=p.parse_args();a.output.mkdir(exist_ok=False);inputs=(a.hns_rom,a.hns_save,a.fr_rom,a.fr_save);before=tuple(sha(x) for x in inputs)
manifest=a.output/'worlds.tsv';manifest.write_text(row('heart-soul',a.hns_rom,a.hns_save)+row('firered',a.fr_rom,a.fr_save))
bridge='xgba_tardis_shared_transition.py'
if a.dex:
    from xgba_tardis_shared_dex_transition import stage
    bridge='xgba_tardis_shared_dex_transition.py'
proc=subprocess.Popen([a.binary.resolve(),'--shared-saved',manifest.resolve(),'heart-soul',Path(__file__).resolve().parents[1]/'tools'/bridge],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
d=Driver(proc,a.output.resolve());log=[]
def run(seq):
    for pair in seq.split():
        k,n=pair.split('=');log.extend(d.step(k,int(n))[2])
def cmd(c):
    x=d.cmd(c);log.extend(x[2]);return x
def arrived(w,g):
    for _ in range(10):
        if cmd('status')[:2]==(w,g):return
        run('-=200')
    raise ValueError('Native guest route did not arrive')
def capture(n,flash=False):
    path=d.output/(n+('.sav' if flash else '.ppm'));cmd(('flash ' if flash else 'shot ')+str(path));size=131072 if flash else 115215
    for _ in range(200):
        if path.exists() and path.stat().st_size==size:break
        time.sleep(.05)
    check(path.exists() and path.stat().st_size==size,'native capture');return path.read_bytes()
def a_repeat(n,delay=200):run(' '.join(['A=1 -='+str(delay)]*n))
def fr_boot():run('-=1000 Start=1 -=90 A=1 -=180 A=1 -=180 -=180 A=1 -=400 B=1 -=400')
try:
    run('-=1500 Start=8 -=90 A=8 -=180 Up=12 -=100 Down=14 -=180 -=100 Down=17 -=24 Right=47 -=30 Up=1 -=12 A=8 -=100 A=8 -=100 A=8 -=100 A=8 -=100')
    run('B=8 -=100 B=8 -=100 Start=8 -=100 Down=1 -=20 Down=1 -=20 Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=150 A=1 -=500 A=1 -=150')
    h=capture('hns-checkpoint',True);cmd('checkpoint');run('A=1 -=100 A=1 -=100 A=1 -=100 A=8 -=120 A=8 -=150');arrived('firered',2)
    fr_boot();f=capture('fr-projected',True);capture('fr-johto-arrival')
    run('Right=160 -=20 Up=100 -=120 Right=64 -=20 Up=160 -=100 Left=112 -=20 Up=48 -=100');a_repeat(5,100);run('A=1 -=500');a_repeat(6,100);run('-=800');a_repeat(8,100);capture('oak-lab');a_repeat(10,100)
    run('B=1 -=100 B=1 -=100 B=1 -=100 B=1 -=100 Down=17 -=20 Right=32 -=30 Up=1 -=20 A=1 -=100 -=300 Down=48 -=60 Right=32 -=30 Up=32 -=30 A=1 -=100')
    a_repeat(2,100);a_repeat(2);capture('starter-confirm');a_repeat(3)
    run('-=250 Down=1 -=20');a_repeat(4);run('-=150 A=1 -=100 B=1 -=100 Start=1 -=100 A=1 -=150');capture('party-six')
    run('B=1 -=100 Down=1 -=30 Down=1 -=30 Down=1 -=30 A=1 -=200 A=1 -=200 A=1 -=500 A=1 -=800');s=capture('starter-native',True)
    check(read_roster(f,'fr').party==read_roster(s,'fr').party[:5] and len(read_roster(s,'fr').party)==6,'Five originals plus native sixth starter')
    run('Down=32 -=20 Left=32 -=20 Down=96 -=120');a_repeat(4);run('A=1 -=300');a_repeat(4);a_repeat(6);a_repeat(14);capture('rival-turn');a_repeat(14);capture('rival-after')
    a_repeat(7,300);run('B=1 -=120 Down=96 -=200 Start=1 -=100 A=1 -=200 A=1 -=200 A=1 -=500 A=1 -=800');rival=capture('rival-native',True)
    check(read_roster(rival,'fr').party[0][84]==9,'Native actual rival battle raised lead to level9')
    run('Right=64 -=20 Up=1 -=30 Start=1 -=100 Down=1 -=20 Down=1 -=20 Down=1 -=20 A=1 -=200 A=1 -=200 A=1 -=500 A=1 -=800');cmd('checkpoint')
    run('B=1 -=100 B=1 -=100 Start=1 -=100 Start=1 -=100 Down=1 -=30 Down=1 -=30 Down=1 -=30 A=1 -=200 A=1 -=200 A=1 -=500 A=1 -=800')
    n=capture('fr-departure',True);check(native(n,'fr')[0]==4,'Native saved checkpoint at phonebox');cmd('checkpoint')
    run('A=1 -=100 A=1 -=100 A=1 -=100 A=1 -=60 Down=1 -=25 Down=1 -=25 Down=1 -=25 Down=1 -=25 Down=1 -=25');capture('fr-home');run('A=8 -=120 A=8 -=150');arrived('heart-soul',3)
    run('-=1500 Start=8 -=90 A=8 -=180');r=capture('hns-returned',True)
    run('Start=8 -=100 A=1 -=150');capture('hns-return-party');run('A=1 -=100 A=1 -=150');capture('hns-return-origin')
    run('B=1 -=100 B=1 -=100 B=1 -=100 Start=1 -=100 Down=1 -=20 Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=150 A=1 -=500 A=1 -=150');cmd('checkpoint')
    run('A=1 -=100 A=1 -=100 A=1 -=100 A=8 -=120 A=8 -=150')
    run('B=1 -=120 Left=16 -=20 Up=32 -=20 Right=16 -=20 Up=1 -=20 Start=1 -=100')
    run('Down=1 -=20 Down=1 -=20 Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=150 A=1 -=500 A=1 -=150')
    rn=capture('hns-revisit-departure',True);cmd('checkpoint')
    run('A=1 -=100 A=1 -=100 A=1 -=100 A=8 -=120 A=8 -=150 -=300');arrived('firered',4)
    fr_boot();again=capture('fr-revisited',True);capture('fr-johto-revisit');run('Start=1 -=100 A=1 -=150');capture('fr-revisit-party')
    ep,doc=stage(None,'heart-soul','firered',1,h,a.fr_save.read_bytes());rp,doc=stage(doc,'firered','heart-soul',2,n,h);q,doc=stage(doc,'heart-soul','firered',3,rn,n)
    check(ep==f and rp==r and q==n==again,'Exact native Flash cold roundtrip with full Kanto story and acquisition')
    check(len(global_ids(doc))==10 and read_roster(r,'hns').party[0][84]==9,'Ten owned identities, Lv9 preserved')
    if a.dex:check(doc['dex']['seen']==[1,4] and doc['dex']['caught']==[1],'Native observed Bulbasaur/Charmander Dex flags shared')
    proc.stdin.write('quit\n');proc.stdin.flush();check(proc.wait(timeout=10)==0,'Clean close')
    check(tuple(sha(x) for x in inputs)==before,'Original inputs immutable')
    print('PASS_NATIVE_TARDIS_FR_ACQUISITION 3 authenticated transfers generation4, 10 global identities, LV9 persisted, exact entire FR 131072B cold Flash')
except BaseException:proc.kill();raise
