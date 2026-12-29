"""Actual native Potion/friendship continuity on exact mutated source owner."""
import os,subprocess,shutil,time,json
from pathlib import Path
from xgba_same_player_potion_mutation import *
from xgba_paged_pc import DurabilityUncertain
from test_xgba_three_resident_prepared import PreparedThree

def run():
    base=Path(os.environ['XGBA_R130_ROOT']);out=Path(os.environ.get('XGBA_R135_OUT',str(base/'r135-live')));out.mkdir(mode=0o700,exist_ok=False)
    f=PreparedThree();f.setUp()
    try:
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        prior=base/'XGBA-R135-native-potion-source-owner-private.json';original=prior.read_bytes();path=out/'owner.json';path.write_bytes(original);path.chmod(0o600)
        oldbag=json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']
        retired=tuple(tuple(x) for x in dict(oldbag['buckets'])[GG]);owner=PotionOwner(path,f.extended,tuple(f.owner.carts.values()),t,retired)
        st,fl,initial,bag=owner.recover_joint();require(initial=='727aa1735eb4cd3cd0a514c99cbab466a03b483ebf950d87e9d3c374c2f55b45','exact actual mutation source owner required')
        def backup(name):
            target=out/name;shutil.copyfile(path,target);target.chmod(0o600)
        backup('before-owner.private.json')
        p=subprocess.Popen([str(base/'r135-potion-probe'),str(base/'pair2/rr-selector.gba'),str(base/'pair2/gg-selector.gba'),
            str(base/'r134-mutation-live/potion-native.sav'),str(base/'r133-live2/saved-0.private.sav'),str(base/'r129-prepared-portal.private.gba'),
            str(base/'r133-live2/saved-1.private.sav'),str(path),initial,'--rr-potion'],cwd=out,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
        log=(out/'native.log').open('w');control=(out/'controls.txt').open('w')
        def send(cmd):control.write(cmd);control.flush();p.stdin.write(cmd);p.stdin.flush()
        def until(want):
            while True:
                line=p.stdout.readline()
                if not line:raise RuntimeError('native process ended before '+want)
                log.write(line);log.flush();print(line,end='',flush=True)
                if want in line:return
        def wait_file(file,seconds=180):
            for _ in range(seconds*10):
                if file.exists() and file.stat().st_size:return
                if p.poll() is not None:raise RuntimeError('native host stopped before '+file.name)
                time.sleep(.1)
            raise RuntimeError('awaiting '+file.name)
        def snapshot(k):return (out/(k+'.bin')).read_bytes()
        try:
            until('THREE SAME-PLAYER')
            send('step Up 8\nstep - 30\nstep A 8\nstep - 120\nstep A 8\nstep - 80\nstep A 8\nstep - 80\n'+
                 'step Down 8\nstep - 30\n'*5+'step A 8\nstep - 80\nstep A 8\nstep - 120\nrequest\n')
            until('awaiting owner plan')
            raw={'rr-request':snapshot('source-request-0'),'hns-frozen':snapshot('target-frozen-0'),'hns-boarded':snapshot('hns-boarded'),
                 'gg-frozen':snapshot('other-frozen-0'),'gg-boarded':snapshot('gg-boarded')}
            oam={'hns-boarded':tuple((out/('hns-boarded.'+ext)).read_bytes() for ext in ('oam','vram'))}
            sha,s,fs,b,candidate=owner.prepare_hns_potion(raw,oam);print('combined friendship/Potion candidate',digest(candidate),digest(fs[HNS]),flush=True)
            (out/'candidate.bin').write_bytes(candidate);send('stage candidate.bin\n');until('awaiting durable publication')
            require(owner.recover_joint()[2]==sha,'owner changed before native stage')
            try:receipt=owner.publish_hns_potion(raw,oam,snapshot('target-staged-0'))
            except DurabilityUncertain:raise
            except Exception:send('abort\n');until('ROLLBACK');raise
            print('actual H&S active Potion owner',receipt,flush=True);backup('arrival-owner.private.json')
            send('commit owner.json '+receipt+'\n');until('native walkout no reset')
            send('step Start 8\nstep - 60\nstep A 8\nstep - 100\nshot bag-initial.ppm\nstep Right 8\nstep - 50\nshot bag-medicine.ppm\n')
            wait_file(out/'bag-medicine.ppm');print('Native medicine pocket ready for visual review',flush=True)
            wait_file(out/'bag-reviewed.txt')
            require((out/'bag-reviewed.txt').read_text().strip()=='Potion','native Potion UI evidence unresolved')
            send('tap B 2\nstep - 100\nstep Start 8\nstep - 70\nshot closed-field.ppm\nstep Start 8\nstep - 70\nshot save-menu.ppm\n')
            wait_file(out/'save-menu.ppm');print('Native H&S Save menu ready',flush=True);wait_file(out/'choose.txt')
            downs=int((out/'choose.txt').read_text());require(0<=downs<=7,'save menu count differs')
            send(('step Down 8\nstep - 30\n'*downs)+'step A 8\nstep - 100\nstep A 8\nstep - 120\nstep A 8\nstep - 1200\nstep A 8\nstep - 120\nsnap saved.bin\nstep - 240\nsnap stable.bin\nshot saved.ppm\n')
            wait_file(out/'saved.ppm');saved=snapshot('saved');stable=snapshot('stable')
            receipt=owner.ordinary_hns_potion_save(saved,stable)
            (out/'saved.private.sav').write_bytes(flash(saved));backup('final-owner.private.json')
            print('durable H&S Potion Save',receipt,digest(flash(saved)),flush=True)
            send('saveack owner.json '+receipt+'\n');until('ordinary native Save owner lineage advanced')
            q=out/'cold-hns';q.mkdir()
            controls='step - 1200\nstep Start 8\nstep - 90\nstep A 8\nstep - 180\nstep A 8\nstep - 200\np\nsnap cold.bin\nshot cold.ppm\nquit\n'
            (q/'controls.txt').write_text(controls)
            with (q/'native.log').open('w') as stream:
                subprocess.run([str(base/'r129-native-probe2'),str(base/'r129-prepared-portal.private.gba'),str(out/'saved.private.sav'),digest(flash(saved))],cwd=q,input=controls,text=True,stdout=stream,stderr=subprocess.STDOUT,check=True)
            print('independent H&S Potion cold receipt',owner.verify_cold_hns_potion((q/'cold.bin').read_bytes()),flush=True)
            send('quit\n');p.stdin.close()
            for line in p.stdout:log.write(line);log.flush();print(line,end='',flush=True)
            require(p.wait()==0 and prior.read_bytes()==original,'native continuity or source owner changed')
        finally:
            if p.poll() is None:p.terminate();p.wait()
            log.close();control.close()
    finally:f.doCleanups()
if __name__=='__main__':run()
