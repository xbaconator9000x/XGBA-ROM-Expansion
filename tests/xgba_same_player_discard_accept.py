"""Native R136 exact H&S discard -> RR, no artificial HP/story edits."""
import os,subprocess,shutil,time,json
from pathlib import Path
from xgba_same_player_potion_discard import *
from xgba_paged_pc import DurabilityUncertain
from test_xgba_three_resident_prepared import PreparedThree

def run():
    base=Path(os.environ['XGBA_R130_ROOT']);out=Path(os.environ.get('XGBA_R136_OUT',str(base/'r136-return')));out.mkdir(mode=0o700,exist_ok=False)
    f=PreparedThree();f.setUp()
    try:
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        prior=base/'XGBA-R136-native-discard-owner-private.json';original=prior.read_bytes();path=out/'owner.json';path.write_bytes(original);path.chmod(0o600)
        oldbag=json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']
        retired=tuple(tuple(x) for x in dict(oldbag['buckets'])[GG]);owner=DiscardOwner(path,f.extended,tuple(f.owner.carts.values()),t,retired)
        st,fl,initial,bag=owner.recover_joint()
        require(initial=='548e4b66d89d2a42cb0a6a3563afc424218e907b82ed3036c71e100ad119e70d','exact actual discard owner required')
        def backup(name):
            target=out/name;shutil.copyfile(path,target);target.chmod(0o600)
        backup('before-owner.private.json')
        p=subprocess.Popen([str(base/'r136-discard-probe'),str(base/'pair2/rr-selector.gba'),str(base/'pair2/gg-selector.gba'),
            str(base/'r136-potion-live/rr.sav'),str(base/'r136-potion-live/gg.sav'),str(base/'r129-prepared-portal.private.gba'),
            str(base/'r136-potion-live/discarded.private.sav'),str(path),initial],cwd=out,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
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
            until('exact discard H&S active')
            send('step Up 1\nstep - 20\nstep A 8\nstep - 100\ntap A 3\nstep - 100\nstep A 8\nstep - 100\nstep A 8\nstep - 100\ntap Down 5\nstep - 30\nstep A 8\nstep - 100\nstep A 8\nstep - 120\nrequest\n')
            until('frozen awaiting owner plan')
            raw={k:snapshot(k) for k in ('hns-request','rr-boarded','rr-frozen','gg-boarded','gg-frozen')}
            oam={'hns-request':tuple((out/('hns-boarded.'+ext)).read_bytes() for ext in ('oam','vram'))}
            sha,s,fs,b,candidate=owner.prepare_rr_discard(raw,oam);print('actual RR empty medicine candidate',digest(candidate),digest(fs[RR]),flush=True)
            (out/'candidate.bin').write_bytes(candidate);send('stage candidate.bin\n');until('awaiting durable owner publication')
            require(owner.recover_joint()[2]==sha,'owner changed before actual native stage')
            try:receipt=owner.publish_rr_discard(raw,oam,snapshot('rr-staged'))
            except DurabilityUncertain:raise
            except Exception:send('abort\n');until('ROLLBACK');raise
            print('actual RR active discard owner',receipt,flush=True);backup('arrival-owner.private.json')
            send('commit owner.json '+receipt+'\n');until('native walkout and actual departure lineage')
            send('shot arrival.ppm\nstep Start 8\nstep - 60\nshot menu.ppm\n')
            wait_file(out/'menu.ppm');print('Native RR menu ready for visual review',flush=True)
            wait_file(out/'bag-select.txt')
            downs=int((out/'bag-select.txt').read_text());require(0<=downs<=7,'bag menu count differs')
            send(('step Down 8\nstep - 30\n'*downs)+'step A 8\nstep - 100\nshot bag-initial.ppm\n')
            wait_file(out/'bag-initial.ppm');print('Native RR Bag ready for visual review',flush=True)
            wait_file(out/'bag-reviewed.txt');require((out/'bag-reviewed.txt').read_text().strip()=='empty','native empty Bag UI evidence unresolved')
            send('tap B 2\nstep - 100\nstep Start 8\nstep - 70\nshot closed-field.ppm\nstep Start 8\nstep - 70\nshot save-menu.ppm\n')
            wait_file(out/'save-menu.ppm');print('Native RR Save menu ready',flush=True);wait_file(out/'save-select.txt')
            downs=int((out/'save-select.txt').read_text());require(0<=downs<=7,'save menu count differs')
            send(('step Down 8\nstep - 30\n'*downs)+'step A 8\nstep - 100\nstep A 8\nstep - 120\nstep A 8\nstep - 1200\nstep A 8\nstep - 120\nsnap saved.bin\nstep - 240\nsnap stable.bin\nshot saved.ppm\n')
            wait_file(out/'saved.ppm');saved=snapshot('saved');stable=snapshot('stable')
            receipt=owner.ordinary_rr_discard_save(saved,stable);print('durable ordinary RR discard Save',receipt,digest(flash(saved)),flush=True)
            (out/'saved.private.sav').write_bytes(flash(saved));backup('final-owner.private.json')
            send('saveack owner.json '+receipt+'\n');until('ordinary RR Save owner lineage advanced')
            q=out/'cold';q.mkdir()
            controls='# r134-rr-cold runs this fixed controller sequence internally.\nstep - 900\nstep Start 15\nstep - 60\nstep A 8\nstep - 140\nstep A 12\nstep - 75\nstep A 10\nstep - 155\nstep A 10\nstep - 395\n# Read exact cold.bin; no additional LCD recording or inputs.\n'
            (q/'controls.txt').write_text(controls)
            with (q/'native.log').open('w') as stream:
                subprocess.run([str(base/'r134-rr-cold'),str(base/'pair2/rr-selector.gba'),str(out/'saved.private.sav'),digest(flash(saved)),'cold.bin'],cwd=q,text=True,stdout=stream,stderr=subprocess.STDOUT,check=True)
            print('independent RR discard cold receipt',owner.verify_cold_rr_discard((q/'cold.bin').read_bytes()),flush=True)
            send('quit\n');p.stdin.close()
            for line in p.stdout:log.write(line);log.flush();print(line,end='',flush=True)
            require(p.wait()==0 and prior.read_bytes()==original,'native continuity or source owner changed')
        finally:
            if p.poll() is None:p.terminate();p.wait()
            log.close();control.close()
    finally:f.doCleanups()
if __name__=='__main__':run()
