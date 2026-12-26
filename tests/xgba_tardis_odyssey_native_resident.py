"""Actual native H&S→FR starter→Odyssey resident walk and exact projection.
No imported savestates or injected travel inputs. Operator can continue native story.
"""
from pathlib import Path
import argparse,subprocess,struct
from xgba_tardis_coordinator_replay import Driver,check,sha
from xgba_tardis_shared_transition import native,read_roster,stage,global_ids
p=argparse.ArgumentParser()
for n in ('binary','manifest','history','output'):p.add_argument(n,type=Path)
a=p.parse_args();a.output.mkdir(exist_ok=False);cfg={l.split('\t')[0]:l.strip().split('\t')[1:] for l in a.manifest.read_text().splitlines()};bridge=Path(__file__).resolve().parents[1]/'tools/xgba_tardis_shared_transition.py'
proc=subprocess.Popen([str(a.binary.resolve()),'--shared-resident',str(a.manifest.resolve()),'heart-soul',str(bridge)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True);d=Driver(proc,a.output.resolve());logs=[]
def run(line):
    for token in line.split():
        k,n=token.split('=');r=d.step(k,int(n));logs.extend(r[2])
def flash(name):
    p=d.output/(name+'.sav');r=d.cmd('flash '+str(p));check(any('FLASH CAPTURED' in x for x in r[2]),'native Flash');return p.read_bytes()
def manual(label):
    print('NATIVE HELD',label,flush=True)
    for x in __import__('sys').stdin:
        x=x.strip()
        if x=='continue':return
        if x=='quit':raise RuntimeError('operator closed')
        if x.startswith('shot '):d.shot(x.split()[1])
        elif x.startswith('flash '):flash(x.split()[1])
        elif '=' in x:run(x)
        else:print(d.cmd(x),flush=True)
        print('STEP DONE',flush=True)
try:
    for i,line in enumerate(a.history.read_text().splitlines(),1):
        if i>36:break
        if i==2:d.cmd('checkpoint')
        run(line)
        if i==1:h=flash('HNS-source')
        if i==3:check(d.cmd('status')[:2]==('firered',2),'native FR resident')
        if i==36:f=flash('FR-native-owned');check(len(read_roster(f,'fr').party)==1 and native(f,'fr')[0]==4,'actual native acquired FR starter');print('FR ACQUIRED',sha(d.output/'FR-native-owned.sav'),flush=True)
    _,doc=stage(None,'heart-soul','firered',1,h,Path(cfg['firered'][1]).read_bytes())
    d.cmd('checkpoint');run('Up=1 -=30 A=1 -=100 A=1 -=100 A=1 -=100');d.shot('FR-menu-before-OD');manual('Confirm native Odyssey exact menu')
    run('Down=1 -=30 Down=1 -=30 Down=1 -=30 A=8 -=120');d.shot('FR-choose-OD');manual('Confirm native Odyssey destination')
    run('A=8 -=618 -=100');print(d.cmd('status'),flush=True);d.shot('OD-arrival');actual=flash('OD-arrival');check(d.cmd('status')[:2]==('odyssey',3),'native OD arrived')
    want,doc=stage(doc,'firered','odyssey',2,f,Path(cfg['odyssey'][1]).read_bytes());check(actual==want,'OD exact whole native projection');check(len(read_roster(actual,'od').party)==1,'Native OD compatible party');print('OD NATIVE PASS',sha(d.output/'OD-arrival.sav'),global_ids(doc),flush=True)
    manual('Continue native Odyssey game')
finally:
    (a.output/'native-coordinator.log').write_text('\n'.join(logs)+'\n');proc.stdin.write('quit\n');proc.stdin.flush();proc.wait(timeout=10)
