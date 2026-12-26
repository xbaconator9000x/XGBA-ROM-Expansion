"""Replay actual native resident FR sole starter acquisition.
Inputs deliberately external, exact local ROMs and native saves. Controller
log is the recorded genuine play sequence; no diagnostic map warp/seeded mon."""
import argparse,subprocess
from pathlib import Path
from xgba_tardis_coordinator_replay import Driver,check,row,sha
from xgba_tardis_shared_transition import stage,read_roster,global_ids,native
from xgba_tardis_fr_custody import validate_custody,hns_project
p=argparse.ArgumentParser()
for k in ('binary','hns_rom','hns_save','fr_rom','fr_save','controller_log','output'):p.add_argument(k,type=Path)
a=p.parse_args();a.output.mkdir(exist_ok=False);src=(a.hns_rom,a.hns_save,a.fr_rom,a.fr_save);before=tuple(sha(x) for x in src)
m=a.output/'worlds.tsv';m.write_text(row('heart-soul',a.hns_rom,a.hns_save)+row('firered',a.fr_rom,a.fr_save))
bridge=Path(__file__).resolve().parents[1]/'tools/xgba_tardis_shared_transition.py'
proc=subprocess.Popen([a.binary.resolve(),'--shared-resident',m.resolve(),'heart-soul',bridge],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
d=Driver(proc,a.output.resolve());logs=[]
try:
    for line in a.controller_log.read_text().splitlines():
        line=line.strip()
        if not line:continue
        if line=='quit':break
        if line.startswith(('shot ','flash ')):
            k,n=line.split();at=d.output/(n+('.ppm' if k=='shot' else '.sav'));r=d.cmd(k+' '+str(at));check(any('CAPTURED' in x for x in r[2]),'native capture')
        elif '=' in line:
            for token in line.split():
                k,n=token.split('=');logs.extend(d.step(k,int(n))[2])
        else:logs.extend(d.cmd(line)[2])
    h=(d.output/'hns-before.sav').read_bytes();f=a.fr_save.read_bytes();n=(d.output/'fr-departure.sav').read_bytes();r=(d.output/'hns-returned.sav').read_bytes();rn=(d.output/'hns-resaved.sav').read_bytes();v=(d.output/'fr-revisit.sav').read_bytes()
    x,doc=stage(None,'heart-soul','firered',1,h,f);y,doc=stage(doc,'firered','heart-soul',2,n,h);z,doc=stage(doc,'heart-soul','firered',3,rn,n)
    check(x==(d.output/'fr-first.sav').read_bytes() and y==r and z==v==n,'exact native projected and returned Flash')
    check(not read_roster(h,'hns').party and len(read_roster(n,'fr').party)==len(read_roster(r,'hns').party)==len(read_roster(rn,'hns').party)==1,'one real acquired Pokémon')
    check(read_roster(r,'hns')==read_roster(rn,'hns') and len(global_ids(doc))==1,'no duplication and exact native Save')
    _,raw,_=validate_custody(doc['firered_custody']);check(raw==read_roster(n,'fr').party[0] and hns_project(raw)==read_roster(r,'hns').party[0] and raw[84]==6,'exact real starter source/projection and level')
    check(native(rn,'hns')[0]==native(r,'hns')[0]+1 and native(h,'hns')[2]==native(rn,'hns')[2],'native H&S Save advanced and Potion preserved')
    check(sum(x.startswith('TRANSFER ') for x in logs)==3 and sum(x.startswith('RESIDENT COMMIT ') for x in logs)==3 and any('live RAM byte writes=183' in x for x in logs),'actual changed live route')
    proc.stdin.write('quit\n');proc.stdin.flush();check(proc.wait(timeout=10)==0 and tuple(sha(x) for x in src)==before,'clean inputs unchanged')
    print('\n'.join(x for x in logs if x.startswith(('RESIDENT','TRANSFER','SEAMLESS'))))
    print('PASS_NATIVE_RESIDENT_ACQUISITION one real Lv6 Bulbasaur, exact native FR revisit, no guest boot/reset/injected input at travel')
except BaseException:proc.kill();raise
