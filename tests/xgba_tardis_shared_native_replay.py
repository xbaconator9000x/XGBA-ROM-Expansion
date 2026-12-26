"""Private native H&S/EE integrated checkpoint acceptance. No donor files shipped.

Pass compiled modified mGBA coordinator, exact prepared H&S ROM, staged H&S
native arrival Flash, clean prepared EE ROM, actual EE arrival Flash, and a
new private output folder. The diagnostic source arrival is built by
xgba_tardis_shared_diagnostic_warp.py from a native deposit and native New
Bark arrival; no gameplay claims are made about that preparation.
"""
from pathlib import Path
import argparse,subprocess,time,sys
from xgba_tardis_coordinator_replay import Driver,check,row,sha
from xgba_tardis_shared_transition import stage,native,decode_state,validate,read_roster,digest
p=argparse.ArgumentParser()
for key in ('binary','hns_rom','hns_save','ee_rom','ee_save','output'):p.add_argument(key,type=Path)
a=p.parse_args();a.output.mkdir(exist_ok=False);inputs=(a.hns_rom,a.hns_save,a.ee_rom,a.ee_save);before=tuple(sha(x) for x in inputs)
manifest=a.output/'worlds.tsv';manifest.write_text(row('heart-soul',a.hns_rom,a.hns_save)+row('emerald',a.ee_rom,a.ee_save))
bridge=Path(__file__).resolve().parents[1]/'tools/xgba_tardis_shared_transition.py'
process=subprocess.Popen([a.binary.resolve(),'--shared-saved',manifest.resolve(),'heart-soul',bridge],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
d=Driver(process,a.output.resolve());log=[]
def run(seq):
    result=None
    for pair in seq.split():
        k,n=pair.split('=');result=d.step(k,int(n));log.extend(result[2])
    return result
def cmd(c):
    r=d.cmd(c);log.extend(r[2]);return r
def capture(name,flash=False):
    suffix='.sav' if flash else '.ppm';path=d.output/(name+suffix)
    cmd(('flash ' if flash else 'shot ')+str(path))
    # A capture may be flushed just after the preceding status line on a
    # freshly cold-mounted core; insist on complete byte length, never read a partial LCD.
    expected=131072 if flash else 115215
    for _ in range(200):
        if path.exists() and path.stat().st_size==expected:break
        time.sleep(.05)
    check(path.exists() and path.stat().st_size==expected,'complete private capture')
    if not flash:check(path.read_bytes().startswith(b'P6\n240 160\n255\n'),'LCD header')
    return path.read_bytes()
try:
    run('-=1500 Start=8 -=90 A=8 -=180 Up=12 -=100 Down=14 -=180 -=100 Down=17 -=24 Right=47 -=30 Up=1 -=12 A=8 -=100 A=8 -=100 A=8 -=100 A=8 -=100')
    run('B=8 -=100 B=8 -=100 Start=8 -=100')
    run('Down=1 -=20 Down=1 -=20 Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=150 A=1 -=500 A=1 -=150')
    h=capture('hns-checkpoint',True);check(native(h,'hns')[0]==3 and len(read_roster(h,'hns').party)==5 and len(validate(decode_state(stage(None,'heart-soul','emerald',1,h,a.ee_save.read_bytes())[1])[0]))==9,'native H&S saved witness')
    cmd('checkpoint')
    run('A=1 -=100 A=1 -=100 A=1 -=100 Down=1 -=30 A=8 -=120 A=8 -=150')
    check(cmd('status')[:2]==('emerald',2),'authenticated outbound')
    run('-=1000 Start=8 -=100 A=8 -=180 A=8 -=150 A=8 -=300')
    capture('ee-arrival');e=capture('ee-projected-native',True)
    run('Start=1 -=100 A=1 -=150');capture('ee-five-party')
    run('B=1 -=100 Down=1 -=20 A=1 -=150');capture('ee-potion-bag')
    run('A=1 -=100 Down=1 -=25 A=1 -=100');capture('ee-toss-confirm')
    run('A=1 -=100 A=1 -=100 A=1 -=100 B=1 -=100 B=1 -=100 Start=1 -=100')
    run('Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=120 A=1 -=500 A=1 -=600 A=1 -=150')
    n=capture('ee-native-saved',True);check(native(n,'ee')[0]==2 and not native(n,'ee')[2],'actual native Potion toss and Save')
    cmd('checkpoint')
    run('A=1 -=120 A=1 -=120 A=1 -=120 B=1 -=100 A=1 -=100 A=1 -=100 A=1 -=100 A=1 -=100 Down=1 -=30 Down=1 -=30 Down=1 -=30 Down=1 -=30 Down=1 -=30')
    capture('ee-return-selected')
    run('A=8 -=120 A=8 -=150')
    check(cmd('status')[:2]==('heart-soul',3),'authenticated return')
    run('-=1500 Start=8 -=90 A=8 -=180');capture('hns-return-cold')
    r=capture('hns-returned',True)
    run('Start=8 -=100 A=1 -=150');capture('hns-return-party')
    run('B=1 -=100 Down=1 -=20 A=1 -=150');capture('hns-return-bag')
    ep,doc=stage(None,'heart-soul','emerald',1,h,a.ee_save.read_bytes());rp,final=stage(doc,'emerald','heart-soul',2,n,h)
    check(e==ep and r==rp and read_roster(h,'hns')==read_roster(r,'hns') and not native(r,'hns')[2],'exact native projection, return and ownership')
    check(len(validate(decode_state(final)[0]))==9 and final['pc']['generation']==3,'single canonical owner')
    transfers=[x for x in log if x.startswith('TRANSFER ')]
    check(transfers==['TRANSFER heart-soul emerald generation=1 released_input=1','TRANSFER emerald heart-soul generation=2 released_input=1'],'native route receipts')
    process.stdin.write('quit\n');process.stdin.flush();check(process.wait(timeout=10)==0,'clean close')
    check(tuple(sha(x) for x in inputs)==before,'original local inputs unchanged')
    print('PASS_ACTUAL_NATIVE_SHARED_ROUNDTRIP 5party=1 4boxed=1 native_toss=1 source_save_gen=3 ee_save_gen=2 canonical_generation=3 exact_return=1')
    print('private output fingerprints',digest(h),digest(e),digest(n),digest(r))
except BaseException:
    process.kill();raise
