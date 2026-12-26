"""Continuous actual five-world shared saved-checkpoint proof, eight trips.
Private exact reviewed ROM/save inputs; all capture outputs stay local."""
import argparse,subprocess,time
from pathlib import Path
from xgba_tardis_coordinator_replay import Driver,check,row,sha
from xgba_tardis_shared_transition import stage,native,decode_state,validate,read_roster,read_pocket,FR_KEY,FR_TM_CASE
from xgba_tardis_odyssey_shared import validate_custody
p=argparse.ArgumentParser()
for k in ('binary','hns_rom','hns_save','ee_rom','ee_save','fr_rom','fr_save','ub_rom','ub_save','od_rom','od_save','output'):p.add_argument(k,type=Path)
a=p.parse_args();a.output.mkdir(exist_ok=False);inputs=(a.hns_rom,a.hns_save,a.ee_rom,a.ee_save,a.fr_rom,a.fr_save,a.ub_rom,a.ub_save,a.od_rom,a.od_save);before=tuple(sha(x) for x in inputs)
manifest=a.output/'worlds.tsv';manifest.write_text(''.join(row(n,r,s) for n,r,s in zip(('heart-soul','emerald','firered','unbound','odyssey'),inputs[::2],inputs[1::2])))
bridge=Path(__file__).resolve().parents[1]/'tools/xgba_tardis_shared_transition.py'
proc=subprocess.Popen([a.binary.resolve(),'--shared-saved',manifest.resolve(),'heart-soul',bridge],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
d=Driver(proc,a.output.resolve());log=[]
def run(seq):
    for pair in seq.split():
        k,n=pair.split('=');log.extend(d.step(k,int(n))[2])
def cmd(c):
    r=d.cmd(c);log.extend(r[2]);return r
def arrived(world,gen):
    for _ in range(10):
        if cmd('status')[:2]==(world,gen):return
        run('-=200')
    raise ValueError('Native guest route did not reach '+world)
def capture(name,kind='shot'):
    path=d.output/(name+('.ppm' if kind=='shot' else '.sav'));cmd(kind+' '+str(path))
    size={'shot':115215,'flash':131072,'fullflash':131088}[kind]
    for _ in range(200):
        if path.exists() and path.stat().st_size==size:break
        time.sleep(.05)
    check(path.exists() and path.stat().st_size==size,'capture size')
    return path.read_bytes()
def hns_arrive():run('-=1500 Start=8 -=90 A=8 -=180')
def ee_arrive():run('-=1000 Start=8 -=100 A=8 -=180 A=8 -=150 A=8 -=300')
def cfru_arrive():run('-=1000 Start=1 -=90 A=1 -=180 A=1 -=180 -=180')
def ee_save():
    run('B=1 -=100 B=1 -=100 Start=1 -=100 Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=120 A=1 -=500 A=1 -=600 A=1 -=150')
def ub_save():
    run('B=1 -=100 B=1 -=100 Start=1 -=100 Right=1 -=40 A=1 -=120 A=1 -=120 A=1 -=500 A=1 -=150')
def ub_to_od(n):
    run('A=1 -=100 A=1 -=100 A=1 -=100 Down=1 -=30 Down=1 -=30 Down=1 -=30');capture(n)
    run('A=1 -=150 A=1 -=150 -=300')
try:
    run('-=1500 Start=8 -=90 A=8 -=180 Up=12 -=100 Down=14 -=180 -=100 Down=17 -=24 Right=47 -=30 Up=1 -=12 A=8 -=100 A=8 -=100 A=8 -=100 A=8 -=100')
    run('B=8 -=100 B=8 -=100 Start=8 -=100 Down=1 -=20 Down=1 -=20 Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=150 A=1 -=500 A=1 -=150')
    h=capture('hns-checkpoint','flash');cmd('checkpoint')
    run('A=1 -=100 A=1 -=100 A=1 -=100 Down=1 -=30');capture('hns-hoenn-selected');run('A=8 -=120 A=8 -=150');arrived('emerald',2)
    ee_arrive();e=capture('ee-projected','flash')
    run('Start=1 -=100 Down=1 -=20 A=1 -=150');capture('ee-potion')
    run('Right=1 -=90 Right=1 -=90');capture('ee-machine');ee_save();en=capture('ee-departure','flash');cmd('checkpoint')
    run('A=1 -=100 A=1 -=100 A=1 -=100');capture('ee-direct-kanto');run('A=8 -=120 A=8 -=150');arrived('firered',3)
    run('-=1000 Start=1 -=100 A=1 -=150 Start=1 -=100 Start=8 -=100 A=1 -=300 Start=1 -=100 A=1 -=400 Start=1 -=100 B=1 -=400 Start=1 -=100')
    f=capture('fr-projected','flash')
    run('A=1 -=150');capture('fr-party');run('A=1 -=100 A=1 -=150');capture('fr-summary')
    run('B=1 -=100 B=1 -=100 Down=1 -=20 A=1 -=150 B=1 -=100 B=1 -=100 Down=1 -=20 A=1 -=150');capture('fr-potion')
    run('Right=1 -=100 A=1 -=100 A=1 -=150');capture('fr-tm-case')
    run('B=1 -=120 Left=1 -=120 A=1 -=100 Down=1 -=20 Down=1 -=20 A=1 -=100');capture('fr-toss')
    run('A=1 -=100 A=1 -=100 B=1 -=100 B=1 -=100 Start=1 -=100 Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=150 A=1 -=150 A=1 -=600 A=1 -=800')
    ff=capture('fr-native-save','flash');check(native(ff,'fr')[2]==(('machines',312,1),),'Potion consumed once in native Kanto')
    run('B=1 -=100 Up=17 -=180 Down=17 -=180 Right=160 -=20 Right=64 -=20 Down=80 -=20 Start=1 -=100 A=1 -=120 A=1 -=120 A=1 -=120 A=1 -=120 A=1 -=800')
    fn=capture('fr-phonebox-save','flash');cmd('checkpoint')
    run('A=1 -=100 A=1 -=100 A=1 -=100 A=1 -=60 Down=1 -=25 Down=1 -=25');capture('fr-direct-borrius');run('A=8 -=120 A=8 -=150');arrived('unbound',4)
    cfru_arrive();u=capture('ub-projected','flash')
    run('Start=1 -=100 A=1 -=150');capture('ub-party')
    run('A=1 -=100 A=1 -=120 Right=1 -=100');capture('ub-blaze')
    run('Right=1 -=100');capture('ub-moves')
    run('B=1 -=120 Down=1 -=30 A=1 -=60 Right=1 -=30 A=1 -=100');capture('ub-switched')
    run('B=1 -=100 Right=1 -=100 A=1 -=150');capture('ub-empty-cube');ub_save()
    un=capture('ub-departure','flash');uf=capture('ub-departure-full','fullflash');cmd('checkpoint')
    ub_to_od('ub-direct-talrega');arrived('odyssey',5)
    cfru_arrive();o=capture('od-projected','flash')
    run('Start=1 -=100 Right=1 -=30 A=1 -=150');capture('od-party')
    run('A=1 -=100 A=1 -=150 Right=1 -=100');capture('od-blaze')
    run('Right=1 -=100');capture('od-moves')
    run('B=1 -=120 Down=1 -=30 A=1 -=60 Down=1 -=30 A=1 -=100');capture('od-switched')
    run('B=1 -=100 B=1 -=100 Start=1 -=100 Down=1 -=30 A=1 -=120');capture('od-empty-items')
    run('B=1 -=100 B=1 -=100 Up=16 -=30 Start=1 -=100 Down=1 -=30 Down=1 -=30 A=1 -=150 A=1 -=150 A=1 -=600 A=1 -=150')
    on=capture('od-departure','flash');of=capture('od-departure-full','fullflash');cmd('checkpoint')
    run('A=1 -=100 A=1 -=100 A=1 -=100 B=1 -=120 A=1 -=100 A=1 -=100 A=1 -=100 Down=1 -=30 Down=1 -=30 Down=1 -=30 Down=1 -=30 Down=1 -=30');capture('od-home')
    run('A=1 -=120 A=1 -=150 -=300');arrived('heart-soul',6)
    hns_arrive();r=capture('hns-returned','flash')
    run('Start=8 -=100 A=1 -=150');capture('hns-return-party')
    run('A=1 -=100 A=1 -=150');capture('hns-return-origin')
    run('B=1 -=100 B=1 -=100 B=1 -=100 Down=1 -=20 A=1 -=150 Right=1 -=100');capture('hns-empty-medicine')
    run('Right=1 -=100 Right=1 -=100');capture('hns-machines')
    run('B=1 -=100 B=1 -=100 Start=1 -=100 Down=1 -=20 Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=150 A=1 -=500 A=1 -=150')
    rn=capture('hns-revisit-departure','flash');cmd('checkpoint')
    run('A=1 -=100 A=1 -=100 A=1 -=100 Down=1 -=30 A=8 -=120 A=8 -=150');arrived('emerald',7)
    ee_arrive();e2=capture('ee-revisited','flash')
    run('Start=1 -=100 Down=1 -=20 A=1 -=150');capture('ee-revisit-empty')
    run('Right=1 -=90 Right=1 -=90');capture('ee-revisit-machines');ee_save()
    een=capture('ee-revisit-departure','flash');cmd('checkpoint')
    run('A=1 -=100 A=1 -=100 A=1 -=100 Down=1 -=30 Down=1 -=30');capture('ee-direct-borrius')
    run('A=8 -=120 A=8 -=150');arrived('unbound',8)
    cfru_arrive();u2=capture('ub-revisited','flash');uf2=capture('ub-revisited-full','fullflash')
    run('Start=1 -=100 A=1 -=150');capture('ub-revisit-party')
    run('B=1 -=100 Right=1 -=100 A=1 -=150');capture('ub-revisit-empty');ub_save()
    uun=capture('ub-revisit-departure','flash');cmd('checkpoint');ub_to_od('ub-revisit-talrega');arrived('odyssey',9)
    of2=capture('od-revisited-full','fullflash');cfru_arrive();o2=capture('od-revisited','flash')
    run('Start=1 -=100 Right=1 -=30 A=1 -=150');capture('od-revisit-party')
    ep,doc=stage(None,'heart-soul','emerald',1,h,a.ee_save.read_bytes())
    fp,doc=stage(doc,'emerald','firered',2,en,a.fr_save.read_bytes())
    up,doc=stage(doc,'firered','unbound',3,fn,a.ub_save.read_bytes())
    op,doc=stage(doc,'unbound','odyssey',4,un,a.od_save.read_bytes())
    rp,doc=stage(doc,'odyssey','heart-soul',5,on,h)
    ep2,doc=stage(doc,'heart-soul','emerald',6,rn,en)
    up2,doc=stage(doc,'emerald','unbound',7,een,un)
    op2,doc=stage(doc,'unbound','odyssey',8,uun,on)
    check((ep,fp,up,op,rp,ep2,up2,op2)==(e,f,u,o,r,e2,u2,o2),'Eight exact native Flash projections')
    check(uf[131072:]==uf2[131072:] and of[131072:]==of2[131072:],'Both native RTC trailers exact')
    check(set(read_roster(h,'hns').party)==set(read_roster(r,'hns').party) and read_roster(h,'hns').party!=read_roster(r,'hns').party and read_roster(h,'hns').boxes==read_roster(r,'hns').boxes,'Exact roster and native reorder')
    pc,bag=decode_state(doc);local,slots=validate_custody(doc['odyssey_custody'])
    check(len(validate(pc))==9 and pc.generation==9 and local==read_roster(a.od_save.read_bytes(),'od').party and tuple(read_roster(o2,'od').boxes[i] for i in slots)==tuple(m[:80] for m in local),'Nine canonical and two exact local custody')
    check(native(r,'hns')[2]==(('machines',689,1),('machines',605,1),('machines',632,1)) and native(e2,'ee')[2]==(('machines',689,1),('machines',605,1)) and native(u2,'ub')[2]==(),'Potion gone, region-local machines retained')
    g,s,_=native(fn,'fr');check(read_pocket(fn,s,FR_KEY,'fr')==((FR_TM_CASE,1),),'Kanto local TM Case')
    check(dict(bag.buckets)['johto']==dict(bag.buckets)['hoenn']==(('machines',689,1),),'Independent native machine semantics')
    proc.stdin.write('quit\n');proc.stdin.flush();check(proc.wait(timeout=10)==0,'clean close')
    check(tuple(sha(x) for x in inputs)==before,'original inputs unchanged')
    print('PASS_NATIVE_FIVE_WORLD_CONTINUOUS_SHARED canonical9 local2 transfers8 generation9 direct_routes RTCx2 potion_toss regional_HM native_reorders exact')
except BaseException:proc.kill();raise
