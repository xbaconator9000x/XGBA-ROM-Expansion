"""Private actual resident journey, no synthetic save data or travel input injection."""
from pathlib import Path
import argparse,subprocess,struct
from xgba_tardis_coordinator_replay import Driver,check,sha
from xgba_tardis_shared_transition import native,read_roster,stage
from xgba_tardis_fr_custody import starter_id
from xgba_tardis_shared_potion import identity
p=argparse.ArgumentParser()
for x in ('binary','manifest','output'):p.add_argument(x,type=Path)
p.add_argument('--interactive',action='store_true');a=p.parse_args();a.output.mkdir(exist_ok=False);control=(a.output/'controller.log').open('w',buffering=1)
bridge=Path(__file__).resolve().parents[1]/'tools/xgba_tardis_shared_transition.py'
proc=subprocess.Popen([str(a.binary.resolve()),'--shared-resident',str(a.manifest.resolve()),'heart-soul',str(bridge)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
d=Driver(proc,a.output.resolve());logs=[]
def run(seq):
    control.write(seq+'\n')
    for token in seq.split():
        k,n=token.split('=');r=d.step(k,int(n));logs.extend(r[2])
    return r
def rep(key,count,delay,repeat):return run((f'{key}={count} -={delay} ')*repeat)
def shot(name):d.shot(name)
def lcd():
    r=d.cmd('lcdhex');raw=[x for x in r[2] if len(x)==240*160*6];check(len(raw)==1,'exact native LCD read');return bytes.fromhex(raw[0])
def pixel(raw,x,y):return raw[3*(x+240*y):3*(x+240*y)+3]
def yesno(raw):
    # Reviewed native EE yes/no frame geometry, independent of dynamic text.
    points=[(162,66,(41,48,49)),(166,70,(255,250,255)),(190,70,(255,250,255)),(205,70,(255,250,255)),(212,108,(115,113,172))]
    return all(max(abs(a-b) for a,b in zip(pixel(raw,x,y),want))<=12 for x,y,want in points)
def text_box(raw):
    # Native EE message box: white interior, bright green border around y116.
    white=pixel(raw,20,118);border=pixel(raw,8,116)
    return min(white)>225 and border[1]>180 and border[0]<100 and border[2]>80
def manual_choice(name):
    print('NATIVE HELD FOR VISUAL CHECK',name,flush=True)
    for line in __import__('sys').stdin:
        line=line.strip()
        if line=='continue':return
        if line=='quit':raise RuntimeError('manual native route closed')
        if line.startswith('shot '):shot(line.split()[1])
        elif line.startswith('flash '):flash(line.split()[1])
        elif '=' in line:run(line)
        else:print(d.cmd(line),flush=True)
        print('NATIVE STEP DONE',flush=True)
def until_menu(name,limit=12):
    for k in range(limit):
        shot(name+'-probe%02d'%k)
        if yesno(lcd()):shot(name);return
        # At the end of a short batch, preserve live runtime for observed
        # native input rather than accidentally choosing the default Yes.
        if a.interactive and k==10:
            manual_choice(name)
            if yesno(lcd()):shot(name);return
        run('A=8 -=400')
    if a.interactive:
        manual_choice(name)
        if yesno(lcd()):shot(name);return
    raise RuntimeError('Native expected choice not visible: '+name)

def flash(name):
    p=d.output/(name+'.sav');r=d.cmd('flash '+str(p));check(any('FLASH CAPTURED' in x for x in r[2]),'native flash');return p.read_bytes()
try:
    run('-=1500 Start=8 -=90 A=8 -=180');h=flash('hns-source')
    d.cmd('checkpoint');rep('A',1,100,4);run('A=8 -=120 A=8 -=618 -=100')
    check(d.cmd('status')[:2]==('firered',2),'actual FR resident arrival');shot('FR-first');f=flash('FR-arrived')
    run('Down=16 -=20 Left=128 -=20 Up=160 -=100 Up=96 -=160');shot('Oak')
    rep('A',1,100,10);run('-=800');rep('A',1,100,12);rep('A',1,100,12);rep('A',1,100,6);rep('A',8,300,2);rep('A',8,300,6)
    rep('B',8,100,4);run('Down=17 -=20 Right=32 -=30 Up=1 -=20 A=8 -=300');shot('native-Bulbasaur-choice')
    rep('A',8,250,4);run('B=8 -=250');rep('A',8,200,4);rep('B',8,100,4);run('Start=8 -=200 A=8 -=200');rep('A',8,250,3);run('Start=8 -=100');rep('Down',1,20,3);rep('A',8,300,4);run('-=1200')
    acquired=flash('FR-acquired');g,s,bag=native(acquired,'fr');r=read_roster(acquired,'fr')
    check(len(r.party)==1 and r.party[0][84]==5 and g==3,'genuine native starter Save')
    starter_id(r.party[0],identity(acquired,s[0]));print('NATIVE FR ACQUIRED',g,sha(d.output/'FR-acquired.sav'),flush=True)
    run('Down=32 -=20 Left=32 -=20 Down=96 -=150');rep('A',8,180,14);rep('A',8,180,24);rep('A',8,250,16)
    rep('B',8,100,4);run('Down=64 -=200 Down=16 -=150 Right=64 -=30 Up=1 -=30 Start=8 -=100');rep('Down',1,20,3);rep('A',8,300,4);run('-=1200')
    rep('B',8,100,4);run('Start=8 -=100');rep('Down',8,30,3);run('A=8 -=150 A=8 -=150 A=8 -=1500 A=8 -=1800 A=8 -=200')
    n=flash('FR-native-door');g,s,bag=native(n,'fr');r=read_roster(n,'fr')
    check(g==4 and struct.unpack_from('<hhBB',n,s[1])==(20,14,3,0) and len(r.party)==1,'native FR door Save')
    starter_id(r.party[0],identity(n,s[0]));print('NATIVE FR DOOR',g,sha(d.output/'FR-native-door.sav'),flush=True)
    d.cmd('checkpoint');run('Up=1 -=30 A=1 -=100 A=1 -=100 A=1 -=100');shot('FR-menu');run('A=8 -=120');shot('FR-confirm-Hoenn');run('A=8 -=618 -=100')
    check(d.cmd('status')[:2]==('emerald',3),'actual direct FR→EE resident arrival')
    e=flash('EE-arrived');shot('EE-native-walk-out')
    cfg={l.split('\t')[0]:l.strip().split('\t')[1:] for l in a.manifest.read_text().splitlines()}
    _,doc=stage(None,'heart-soul','firered',1,h,Path(cfg['firered'][1]).read_bytes())
    want,doc=stage(doc,'firered','emerald',2,n,Path(cfg['emerald'][1]).read_bytes())
    check(e==want,'independent exact Hoenn projection')
    er=read_roster(e,'ee');check(len(er.party)==1 and struct.unpack_from('<II',r.party[0])==struct.unpack_from('<II',er.party[0]),'exact PID/OT native arrival')
    run('Start=8 -=100 A=8 -=120');shot('EE-native-party')
    # The following controller path was explored on a private diagnostic
    # native snapshot; this replay does not load any snapshot or alter RAM.
    # From the live resident Hoenn arrival, close native menus then play
    # the rival house and rescue story normally.
    run('B=8 -=150 B=8 -=100 Right=128 -=80 Down=16 -=30 Right=80 -=50 Up=144 -=100 Right=64 -=50 Up=16 -=180')
    rep('A',1,24,8);run('-=1');rep('A',8,150,5);run('B=8 -=100 Up=96 -=150 -=1');rep('A',8,300,2);run('Up=96 -=200')
    shot('EE-rival-upstairs')
    run('-=1 Down=32 -=30 Right=48 -=50 A=8 -=300 -=1');rep('A',8,400,12);run('-=1 A=8 -=600 Left=48 -=30 Up=48 -=180 Down=112 -=200')
    shot('EE-rival-meet-complete')
    run('-=1 Left=48 -=30 Up=144 -=200');rep('A',8,300,4);run('Up=64 -=300 -=1 A=8 -=1200 A=8 -=400 A=8 -=400')
    shot('EE-Birch-rescue')
    run('-=1 Left=64 -=30 Up=1 -=30 A=8 -=300');shot('EE-starter-select')
    run('-=1 Left=8 -=100 A=8 -=300 A=8 -=800 -=1 A=8 -=400');shot('EE-first-battle-active')
    rep('A',8,250,18);run('-=1 A=8 -=500')
    until_menu('EE-nickname-prompt')
    run('Down=8 -=50');check(yesno(lcd()),'native No nickname menu');shot('EE-nickname-no')
    run('A=8 -=400');until_menu('EE-rival-yes')
    run('A=8 -=400')
    for _ in range(10):
        if not text_box(lcd()):break
        run('A=8 -=400')
    shot('EE-Birch-finished')
    run('-=1 Start=8 -=100 A=8 -=200');shot('EE-two-native-party')
    run('B=8 -=150 Start=8 -=100 Down=8 -=30 Down=8 -=30 Down=8 -=30 -=1 B=8 -=100 Down=128 -=200 Down=16 -=30 Left=80 -=30 Up=16 -=100')
    run('-=1 Start=8 -=100 -=1 Down=8 -=30 Down=8 -=30 Down=8 -=30 A=8 -=400 A=8 -=400 A=8 -=400 A=8 -=1800')
    two=flash('EE-two-native-door');shot('EE-two-native-door')
    eg,es,eb=native(two,'ee');rr=read_roster(two,'ee')
    check(eg==2 and struct.unpack_from('<hhBB',two,es[1])==(2,17,0,9) and len(rr.party)==2,'native EE rescue two-party door Save')
    from xgba_tardis_ee_custody import treecko_id
    check(struct.unpack_from('<II',rr.party[0])==struct.unpack_from('<II',r.party[0]),'original native ownership retained')
    check(treecko_id(rr.party[1],identity(two,es[0]))!=struct.unpack_from('<II',rr.party[0]),'real new native Treecko')
    print('NATIVE EE TWO OWNED',eg,sha(d.output/'EE-two-native-door.sav'),flush=True)
    d.cmd('checkpoint');run('A=1 -=100 A=1 -=100 A=1 -=100 A=1 -=100');shot('EE-menu-before-select');
    if a.interactive:manual_choice('EE-native-menu-confirm')
    run('Down=1 -=30 Down=1 -=30');shot('EE-select-Unbound')
    run('A=8 -=120 A=8 -=618 -=100')
    if a.interactive and d.cmd('status')[:2]!=('unbound',4):manual_choice('EE-UB-transfer-recovery')
    check(d.cmd('status')[:2]==('unbound',4),'native direct EE→UB resident arrival')
    u=flash('UB-arrived');shot('UB-native-walk-out')
    want_ub,doc=stage(doc,'emerald','unbound',3,two,Path(cfg['unbound'][1]).read_bytes(),ub_story_gate=True)
    check(u==want_ub,'independent whole native UB projection')
    ur=read_roster(u,'ub');check(len(ur.party)==1 and struct.unpack_from('<II',ur.party[0])==struct.unpack_from('<II',rr.party[0]),'native UB compatible owned Bulbasaur')
    from xgba_tardis_shared_transition import global_ids
    check(len(global_ids(doc))==2,'canonical Treecko retained, unsupported move not silently substituted')
    print('NATIVE EE→UB exact projection, 2 canonical identities (Treecko exact escrow); compatible Bulbasaur native',flush=True)
    run('Start=8 -=100 A=8 -=120');shot('UB-native-party')
    if a.interactive:
        print('NATIVE SESSION READY FOR CONTINUED INPUT',flush=True)
        for line in __import__('sys').stdin:
            line=line.strip()
            if line=='quit':break
            if line.startswith('shot '):shot(line.split()[1])
            elif line.startswith('flash '):flash(line.split()[1])
            elif '=' in line:run(line)
            else:print(d.cmd(line),flush=True)
            print('NATIVE SESSION STEP DONE',flush=True)
    check(sum(x.startswith('TRANSFER ') for x in logs) >=3,'at least three authenticated native transfers')
    check(any('RESIDENT COMMIT emerald existing native context; verified native party' in x for x in logs),'live EE party RAM reconciliation')
    print('\n'.join(x for x in logs if x.startswith(('RESIDENT','TRANSFER','SHARED'))));print('PASS direct native FR starter acquisition → Hoenn resident, exact canonical projection',flush=True)
finally:
    proc.stdin.write('quit\n');proc.stdin.flush();proc.wait(timeout=10)
