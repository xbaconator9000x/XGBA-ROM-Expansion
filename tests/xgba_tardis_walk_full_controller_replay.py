"""Replay the genuine trial5 controller history, validate every native Save and transfer.
No savestate imports, seeding, or hidden controller input during travel.
"""
from pathlib import Path
import argparse,subprocess,struct
from xgba_tardis_coordinator_replay import Driver,check,sha
from xgba_tardis_shared_transition import native,read_roster,stage,global_ids
from xgba_tardis_party import unpack_record
p=argparse.ArgumentParser();p.add_argument('--interactive',action='store_true');p.add_argument('--odyssey',action='store_true')
for name in ('binary','manifest','history','output'):p.add_argument(name,type=Path)
a=p.parse_args();a.output.mkdir(exist_ok=False)
bridge=Path(__file__).resolve().parents[1]/'tools/xgba_tardis_shared_transition.py'
proc=subprocess.Popen([str(a.binary.resolve()),'--shared-resident',str(a.manifest.resolve()),'heart-soul',str(bridge)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
d=Driver(proc,a.output.resolve());cfg={l.split('\t')[0]:l.strip().split('\t')[1:] for l in a.manifest.read_text().splitlines()};logs=[];doc=None;members={};saved={}
def capture(name,mode,qty,count,gen=None):
    path=d.output/(name+'.sav');r=d.cmd('flash '+str(path));check(any('FLASH CAPTURED' in x for x in r[2]),'native Flash capture');b=path.read_bytes();g,s,bag=native(b,mode);roster=read_roster(b,mode);item=28 if mode in ('hns','ee') else 13
    check((gen is None or g==gen) and bag==(() if mode=='od' else (('items',item,qty),)) and len(roster.party)==count,f'{name}: generation/party/item actual {g}/{len(roster.party)}/{bag}')
    saved[name]=b;print(name,'native',g,sha(path),flush=True);d.shot(name);return b
def transfer(world,generation,source,target,source_saved,dest_fixture,mode,qty,count):
    global doc
    check(d.cmd('status')[:2]==(world,generation),f'Native route {source}->{target}')
    b=capture(target+'-'+str(generation),mode,qty,count)
    want,doc=stage(doc,source,target,generation-1,source_saved,dest_fixture,ub_story_gate='unbound' in (source,target))
    check(b==want,'Exact independent whole Flash projection '+target);print('GLOBAL',global_ids(doc),flush=True);return b
def sequence(line):
    for token in line.split():
        k,n=token.split('=');r=d.step(k,int(n));logs.extend(r[2])
def lcd():
    r=d.cmd('lcdhex');raw=[x for x in r[2] if len(x)==240*160*6];check(len(raw)==1,'exact LCD');return bytes.fromhex(raw[0])
def px(raw,x,y):return raw[3*(x+240*y):3*(x+240*y)+3]
def yesno(raw):
    points=[(162,66,(41,48,49)),(166,70,(255,250,255)),(190,70,(255,250,255)),(205,70,(255,250,255)),(212,108,(115,113,172))]
    return all(max(abs(a-b) for a,b in zip(px(raw,x,y),want))<=12 for x,y,want in points)
def message(raw):
    white=px(raw,20,118);border=px(raw,8,116);return min(white)>225 and border[1]>180 and border[0]<100 and border[2]>80
def until_choice():
    for _ in range(40):
        if yesno(lcd()):return
        sequence('A=8 -=400')
    raise RuntimeError('Native Birch expected choice not found')
def manual(label):
    if not a.interactive:return
    print('NATIVE HELD',label,flush=True)
    for x in __import__('sys').stdin:
        x=x.strip()
        if x=='continue':return
        if x=='quit':raise RuntimeError('operator closed')
        if x.startswith('shot '):d.shot(x.split()[1])
        elif '=' in x:sequence(x)
        else:print(d.cmd(x),flush=True)
        print('STEP DONE',flush=True)
try:
    for i,line in enumerate(a.history.read_text().splitlines(),1):
        if i>162:break
        if i in (2,37,84,92,117,161):d.cmd('checkpoint')
        if i==58:
            until_choice();d.shot('EE-nickname-actual');sequence('Down=8 -=50');check(yesno(lcd()),'native nickname No');sequence('A=8 -=400');until_choice();d.shot('EE-rival-actual');sequence('A=8 -=400')
            for _ in range(14):
                if not message(lcd()):break
                sequence('A=8 -=400')
            d.shot('EE-Birch-field');manual('Confirm Birch dialogue closed')
        elif 58<i<=80:continue
        else:sequence(line)
        if i==1:h=capture('HNS-origin','hns',1,0)
        if i==4:transfer('firered',2,'heart-soul','firered',h,Path(cfg['firered'][1]).read_bytes(),'fr',1,0)
        if i==36:f=capture('FR-native-owned','fr',1,1,4);members['fr']=struct.unpack_from('<II',read_roster(f,'fr').party[0])
        if i==39:transfer('emerald',3,'firered','emerald',f,Path(cfg['emerald'][1]).read_bytes(),'ee',1,1)
        if i==83:e=capture('EE-native-two','ee',1,2,2);rr=read_roster(e,'ee');check(struct.unpack_from('<II',rr.party[0])==members['fr'],'Bulbasaur ownership');members['ee']=struct.unpack_from('<II',rr.party[1])
        if i==87:transfer('unbound',4,'emerald','unbound',e,Path(cfg['unbound'][1]).read_bytes(),'ub',1,1)
        if i==91:u=capture('UB-native-gift','ub',2,1,2)
        if i==93:transfer('firered',5,'unbound','firered',u,f,'fr',2,1)
        if i==100:d.shot('FR-actual-battle-damaged');manual('Confirm actual wild damage before escape')
        if i==103:d.shot('FR-native-Bag2')
        if i==108:d.shot('FR-native-Potion-healed')
        if i==109:d.shot('FR-native-Bag1')
        if i==111:capture('FR-native-Potion-used','fr',1,1,5)
        if i==116:
            z=capture('FR-post-use-door','fr',1,1,6)
            if a.odyssey:
                d.cmd('checkpoint');sequence('A=1 -=100 A=1 -=100 A=1 -=100 A=8 -=100 A=8 -=100');d.shot('FR-OD-menu');manual('Confirm native Talrega menu')
                sequence('Down=1 -=30 Down=1 -=30 Down=1 -=30 A=8 -=120');d.shot('FR-OD-confirm');manual('Confirm Talrega selection')
                sequence('A=8 -=618 -=100');od=transfer('odyssey',6,'firered','odyssey',z,Path(cfg['odyssey'][1]).read_bytes(),'od',0,3)
                ro=read_roster(od,'od');check(struct.unpack_from('<II',ro.party[2])==members['fr'],'Imported native Bulbasaur retained third before Guild');check(len(global_ids(doc))==4,'Two prior exact owners plus two original Odyssey local native owners');print('OD NATURAL PAIR FIRST PASS',flush=True)
                manual('Continue native Odyssey Guild and TM')
                break
        if i==121:transfer('heart-soul',6,'firered','heart-soul',z,h,'hns',1,1)
        if i==156:d.shot('HNS-original-native-gift')
        if i==160:hh=capture('HNS-native-gift','hns',2,1,4)
        if i==162:
            result=transfer('firered',7,'heart-soul','firered',hh,z,'fr',2,1)
            party=read_roster(result,'fr').party[0];check(struct.unpack_from('<II',party)==members['fr'],'FR same actual Bulbasaur');check(global_ids(doc)==frozenset(members.values()),'Two exact global IDs, no loss or duplication')
            print('FR final friendship',unpack_record(party)[2]['G'][9],flush=True)
    if a.odyssey:print('OD PARTIAL: actual native resident arrival and subsequent ordinary manual gameplay',flush=True)
    else:check(d.cmd('status')[:2]==('firered',7),'Final route not accepted')
    if not a.odyssey:check(sum(x.startswith('TRANSFER ') for x in logs)==6,'Six native routes');check(sum('boot/reset/input injection=0' in x and 'RESIDENT COMMIT' in x for x in logs)==6,'Six resident commits')
    if not a.odyssey:print('PASS H&S→FR→EE→UB→FR item use→H&S gift→FR native replay, exact projected Flash and owner IDs',flush=True)
finally:
    (a.output/'native-coordinator.log').write_text('\n'.join(logs)+'\n');proc.stdin.write('quit\n');proc.stdin.flush();proc.wait(timeout=10)
