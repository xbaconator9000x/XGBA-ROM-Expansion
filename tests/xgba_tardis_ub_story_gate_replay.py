"""Actual authenticated gated initial Unbound route (private local inputs).
The full escape storyline is not part of this replay. A separate diagnostic
executes the unchanged original escape tail; no flag writer is included.
Both actual fresh initial and ordinary postescape town diagnostic seed are
accepted, with the native saved flag selecting the appropriate door.
"""
import argparse,subprocess,time
from pathlib import Path
from xgba_tardis_coordinator_replay import Driver,check,row,sha
from xgba_tardis_shared_transition import stage,global_ids,native
from xgba_tardis_shared_potion import identity
from xgba_tardis_unbound_bag_witness import banks as ub_banks
from xgba_tardis_ub_story_gate import escape_checkpoint
p=argparse.ArgumentParser()
for k in ('binary','hns_rom','hns_save','ub_rom','ub_save','output'):p.add_argument(k,type=Path)
a=p.parse_args();a.output.mkdir(exist_ok=False)
inputs=(a.hns_rom,a.hns_save,a.ub_rom,a.ub_save);before=tuple(sha(x) for x in inputs)
manifest=a.output/'worlds.tsv';manifest.write_text(row('heart-soul',a.hns_rom,a.hns_save)+row('unbound',a.ub_rom,a.ub_save))
bridge=Path(__file__).resolve().parents[1]/'tools/xgba_tardis_shared_transition.py'
expected_gate=escape_checkpoint(a.ub_save.read_bytes())[0]
proc=subprocess.Popen([a.binary.resolve(),'--shared-saved',manifest.resolve(),'heart-soul',bridge],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
d=Driver(proc,a.output.resolve())
def run(seq):
    for token in seq.split():
        key,n=token.split('=');r=d.step(key,int(n));print(key,n,r[0:2],r[2],flush=True)
def cmd(c):return d.cmd(c)
def capture(n,flash=False,full=False):
    path=d.output/(n+('.sav' if flash or full else '.ppm'));cmd(('fullflash ' if full else 'flash ' if flash else 'shot ')+str(path));size=131088 if full else 131072 if flash else 115215
    for _ in range(200):
        if path.exists() and path.stat().st_size==size:break
        time.sleep(.05)
    check(path.exists() and path.stat().st_size==size,'native capture');return path.read_bytes()
def hboot():run('-=1500 Start=8 -=90 A=8 -=180')
def uboot():run('-=1000 Start=1 -=90 A=1 -=180 A=1 -=180 -=180')
def outward():
    prefix='g'+str(cmd('status')[1])+'-';cmd('checkpoint');run('A=1 -=100 A=1 -=100 A=1 -=100'+('' if prefix=='g1-' and before[1]=='ed9c651aa19139495d3f629177f7f1077df2541bb539354f8cf8db59c23fdc83' else ' A=1 -=100'));capture(prefix+'menu-before');run('Down=1 -=30 Down=1 -=30 Down=1 -=30');capture(prefix+'menu-select');run('A=8 -=120 A=8 -=150 -=300');capture(prefix+'after-select')
try:
    hboot()
    if before[1]=='ed9c651aa19139495d3f629177f7f1077df2541bb539354f8cf8db59c23fdc83':
        # Actual original male native H&S save predates the TARDIS template.
        # Enter/exit house, approach phonebox and perform native Save.
        run('Up=12 -=100 Down=14 -=180 -=100 Down=17 -=24 Right=47 -=30 Up=1 -=12 Start=8 -=100 Down=1 -=20 Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=150 A=1 -=500 A=1 -=150')
    h=capture('johto',True);outward();check(cmd('status')[:2]==('unbound',2),'authenticated gated Borrius')
    uboot();u=capture('first-active',True);capture('first-active');check(escape_checkpoint(u)[0] is expected_gate,'native arrival gate')
    # Save by the existing native object. No party in the first H&S state.
    run('Start=1 -=120 Down=1 -=20 A=1 -=120 A=1 -=120 A=1 -=600');n=capture('ub-native-departure',True);nf=capture('ub-native-departure-full',full=True);check(escape_checkpoint(n)[0] is expected_gate,'native departure escape state')
    cmd('checkpoint');run('A=1 -=100 A=1 -=100 A=1 -=100 Down=1 -=30 Down=1 -=30 Down=1 -=30 Down=1 -=30 Down=1 -=30 A=1 -=120 A=1 -=150 -=300');check(cmd('status')[:2]==('heart-soul',3),'authenticated gated home')
    hboot();r=capture('johto-returned',True);outward();check(cmd('status')[:2]==('unbound',4),'authenticated gated revisit');uboot();v=capture('ub-cold-revisit',True);vf=capture('ub-cold-revisit-full',full=True);capture('ub-cold-revisit')
    eu,state=stage(None,'heart-soul','unbound',1,h,a.ub_save.read_bytes(),ub_story_gate=True);er,state=stage(state,'unbound','heart-soul',2,n,h,ub_story_gate=True);ev,state=stage(state,'heart-soul','unbound',3,r,n,ub_story_gate=True)
    check(eu==u and er==r and ev==v==n and not global_ids(state),'exact gated roundtrip, no ownership')
    check(escape_checkpoint(v)[0] is expected_gate,'native cold revisit escape state')
    check(nf==vf and nf[:131072]==n,'Native departure/revisit complete Flash + RTC exact')
    who=identity(h,native(h,'hns')[1][0]);check(all(identity(raw,ub_banks(raw)[1][0])==who and raw[ub_banks(raw)[1][1]+0x6a5]==7*who.gender for raw in (u,n,v)),'Native saved normal avatar and identity persisted')
    proc.stdin.write('quit\n');proc.stdin.flush();check(proc.wait(timeout=10)==0 and tuple(sha(x) for x in inputs)==before,'clean exit and inputs preserved')
    print('PASS_NATIVE_UNBOUND_GATED_ROUTE 3 authenticated transfers, generation4, '+('postescape town' if expected_gate else 'preescape base')+', exact cold native Flash')
except BaseException:proc.kill();raise
