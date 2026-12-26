"""Exact Odyssey native guest avatar + canonical return, local inputs only."""
import argparse,subprocess,struct
from pathlib import Path
from xgba_tardis_coordinator_replay import Driver,check,row,sha
from xgba_tardis_shared_transition import stage,native,read_roster
from xgba_tardis_shared_potion import identity
from xgba_tardis_odyssey_shared import validate_custody,banks
p=argparse.ArgumentParser()
for k in ('binary','hns_rom','hns_save','od_rom','od_save','output'):p.add_argument(k,type=Path)
a=p.parse_args();a.output.mkdir(exist_ok=False);inputs=(a.hns_rom,a.hns_save,a.od_rom,a.od_save);before=tuple(sha(x) for x in inputs)
manifest=a.output/'worlds.tsv';manifest.write_text(row('heart-soul',a.hns_rom,a.hns_save)+row('odyssey',a.od_rom,a.od_save));bridge=Path(__file__).resolve().parents[1]/'tools/xgba_tardis_shared_transition.py'
proc=subprocess.Popen([a.binary.resolve(),'--shared-saved',manifest.resolve(),'heart-soul',bridge],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
d=Driver(proc,a.output.resolve());transfers=[]
def run(seq):
    for pair in seq.split():
        k,n=pair.split('=');r=d.step(k,int(n));transfers.extend(x for x in r[2] if x.startswith('TRANSFER '));print(k,n,r[:2],r[2],flush=True)
def cap(n,kind='shot'):
    at=d.output/(n+('.ppm' if kind=='shot' else '.sav'));r=d.cmd(kind+' '+str(at));check(any('CAPTURED' in x for x in r[2]),kind+' capture');return at.read_bytes()
def hboot():run('-=1500 Start=8 -=90 A=8 -=180')
def oboot():run('-=1000 Start=1 -=90 A=1 -=180 A=1 -=180 -=180')
def outward():
    d.cmd('checkpoint');run('A=1 -=100 A=1 -=100 A=1 -=100 A=1 -=100 Down=1 -=30 Down=1 -=30 Down=1 -=30 Down=1 -=30');cap('travel-menu-'+str(len(transfers)));run('A=8 -=120 A=8 -=150')
try:
    hboot();h=cap('johto','flash');who=identity(h,native(h,'hns')[1][0]);outward();check(d.cmd('status')[:2]==('odyssey',2),'authenticated Talrega')
    oboot();o=cap('odyssey-first','flash');cap('odyssey-first')
    run('Left=16 -=60');cap('odyssey-left');run('Right=16 -=60 Up=1 -=30');cap('odyssey-right')
    run('Start=1 -=100 Down=1 -=30 Down=1 -=30 A=1 -=150 A=1 -=150 A=1 -=600 A=1 -=150');cap('odyssey-saved')
    n=cap('odyssey-native-save','flash');f=cap('odyssey-full','fullflash');check(native(n,'od')[0]>native(o,'od')[0],'actual native saved generation')
    d.cmd('checkpoint');run('A=1 -=100 A=1 -=100 A=1 -=100 B=1 -=120 A=1 -=100 A=1 -=100 Down=1 -=30 Down=1 -=30 Down=1 -=30 Down=1 -=30 Down=1 -=30 A=1 -=100 A=1 -=150 A=1 -=100 B=1 -=100');run('A=1 -=100 A=1 -=100 A=1 -=100 Down=1 -=30 Down=1 -=30 Down=1 -=30 Down=1 -=30 Down=1 -=30');cap('odyssey-home');run('A=1 -=120 A=1 -=150 -=300');check(d.cmd('status')[:2]==('heart-soul',3),'authenticated home')
    hboot();r=cap('johto-returned','flash');outward();check(d.cmd('status')[:2]==('odyssey',4),'authenticated revisit');oboot();v=cap('odyssey-revisit','flash');vf=cap('odyssey-revisit-full','fullflash');cap('odyssey-revisit')
    eo,doc=stage(None,'heart-soul','odyssey',1,h,a.od_save.read_bytes());er,doc=stage(doc,'odyssey','heart-soul',2,n,h);ev,doc=stage(doc,'heart-soul','odyssey',3,r,n)
    check(eo==o and er==r and ev==v==n and f==vf,'exact projection/save/return/revisit and RTC');check(read_roster(r,'hns')==read_roster(h,'hns'),'exact canonical source roster')
    for raw in (o,n,v):
        _,ss=banks(raw);check(identity(raw,ss[0])==who and raw[ss[1]+0x6a5]==7*who.gender,'native saved gender and graphics')
    local,slots=validate_custody(doc['odyssey_custody']);check(tuple(read_roster(v,'od').boxes[i] for i in slots)==tuple(m[:80] for m in local),'source originals custody')
    proc.stdin.write('quit\n');proc.stdin.flush();check(proc.wait(timeout=10)==0 and tuple(sha(x) for x in inputs)==before and len(transfers)==3,'clean process and untouched originals')
    print('PASS ODYSSEY NATIVE GUEST AVATAR',who.gender,transfers,'exact cold native flash/rtc/custody')
except BaseException:proc.kill();raise
