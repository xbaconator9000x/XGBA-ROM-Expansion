"""Replay the actual native selected-Kris saved-checkpoint route. Private inputs only."""
import argparse,subprocess,time
from pathlib import Path
from xgba_tardis_coordinator_replay import Driver,check,row,sha
from xgba_tardis_shared_transition import stage,read_roster,global_ids,native
from xgba_tardis_shared_potion import identity
p=argparse.ArgumentParser()
for k in ('binary','hns_rom','hns_save','fr_rom','fr_save','output'):p.add_argument(k,type=Path)
a=p.parse_args();a.output.mkdir(exist_ok=False)
inputs=(a.hns_rom,a.hns_save,a.fr_rom,a.fr_save);before=tuple(sha(x) for x in inputs)
manifest=a.output/'worlds.tsv';manifest.write_text(row('heart-soul',a.hns_rom,a.hns_save)+row('firered',a.fr_rom,a.fr_save))
proc=subprocess.Popen([a.binary.resolve(),'--shared-saved',manifest.resolve(),'heart-soul',Path(__file__).resolve().parents[1]/'tools/xgba_tardis_shared_transition.py'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
d=Driver(proc,a.output.resolve())
def run(seq):
    for pair in seq.split():
        k,n=pair.split('=');d.step(k,int(n))
def cmd(c):return d.cmd(c)
def capture(n,flash=False):
    path=d.output/(n+('.sav' if flash else '.ppm'));cmd(('flash ' if flash else 'shot ')+str(path));size=131072 if flash else 115215
    for _ in range(200):
        if path.exists() and path.stat().st_size==size:break
        time.sleep(.05)
    check(path.exists() and path.stat().st_size==size,'native capture');return path.read_bytes()
def arrived(w,g):
    for _ in range(10):
        if cmd('status')[:2]==(w,g):return
        run('-=200')
    raise ValueError('Native guest route did not arrive')
def boot_hns():run('-=1500 Start=8 -=90 A=8 -=180')
def boot_fr():run('-=1000 Start=1 -=90 A=1 -=180 A=1 -=180 -=180 A=1 -=400 B=1 -=400')
def kanto_trip():
    cmd('checkpoint');run('A=1 -=100 A=1 -=100 A=1 -=100 A=8 -=120 A=8 -=150 A=8 -=200');arrived('firered',2 if not stage_number else 4)
try:
    stage_number=0;boot_hns();capture('johto-native');h=capture('johto-before',True);kanto_trip();boot_fr();capture('kanto-kris-arrival');f=capture('kanto-kris-arrival',True)
    run('Right=240 -=20 Down=96 -=20 Left=16 -=20 Up=1 -=20');capture('kanto-box-visible')
    run('Start=1 -=90 Down=1 -=20 Down=1 -=20 Down=1 -=20 A=1 -=200 A=1 -=200 A=1 -=500 A=1 -=800');n=capture('kanto-departure',True);cmd('checkpoint')
    run('A=1 -=100 A=1 -=100 A=1 -=100 A=1 -=60 Down=1 -=25 Down=1 -=25 Down=1 -=25 Down=1 -=25 Down=1 -=25');capture('return-select');run('A=8 -=120 A=8 -=150');arrived('heart-soul',3)
    boot_hns();capture('johto-kris-return');b=capture('johto-kris-return',True);stage_number=1;kanto_trip();boot_fr();capture('kanto-kris-revisit');v=capture('kanto-kris-revisit',True)
    e,state=stage(None,'heart-soul','firered',1,h,a.fr_save.read_bytes());back,state=stage(state,'firered','heart-soul',2,n,h);cold,state=stage(state,'heart-soul','firered',3,b,n)
    check(e==f and back==b and cold==v==n,'Exact full native staged projections and Kanto cold saved Flash')
    check(read_roster(h,'hns')==read_roster(b,'hns') and native(h,'hns')[2]==native(b,'hns')[2] and len(global_ids(state))==1,'Exact one owned starter and Potion')
    check(all(identity(x,native(x,k)[1][0])==identity(h,native(h,'hns')[1][0]) for x,k in ((b,'hns'),(f,'fr'),(v,'fr'))) and identity(h,native(h,'hns')[1][0]).gender==1,'Native selected female identity')
    proc.stdin.write('quit\n');proc.stdin.flush();check(proc.wait(timeout=10)==0 and tuple(sha(x) for x in inputs)==before,'Clean exit and original inputs unchanged')
    print('PASS_NATIVE_KRIS_AVATAR 3 authenticated transfers generation4, exact native FR Flash, 1 global Cyndaquil, Potion1, female identity')
except BaseException:proc.kill();raise
