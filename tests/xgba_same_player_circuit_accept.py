"""Exact private native RR→fresh Ghost→Johto→RR completed circuit. Human-read menu
screen prompts are recorded as numeric native Down counts, not synthetic input.
"""
import os,subprocess,shutil,time
from pathlib import Path
from xgba_same_player_three_owner import *
from xgba_paged_pc import DurabilityUncertain
from test_xgba_three_resident_prepared import PreparedThree

def run():
    base=Path(os.environ['XGBA_R130_ROOT']);out=Path(os.environ.get('XGBA_R134_OUT',str(base/'r134-live')));out.mkdir(mode=0o700,exist_ok=False)
    f=PreparedThree();f.setUp()
    try:
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        prior=base/'XGBA-R132-scoped-return-owner-private.json';original=prior.read_bytes();path=out/'owner.json';path.write_bytes(original);path.chmod(0o600)
        old=ReturnOwner(path,f.extended,tuple(f.owner.carts.values()),t);oldbag=old.recover_joint()[3]
        owner=ThreeOwner(path,f.extended,tuple(f.owner.carts.values()),t,dict(oldbag.buckets)[GG])
        gp=base/'r132-gg-new';blank=(gp/'ghost-native-seed.sav').read_bytes();seed=(gp/'ghost-sealed-first-visit.sav').read_bytes()
        initial=owner.register_fresh(old,blank,seed,(gp/'cold/cold.bin').read_bytes())
        print('registered same-player three-world owner',initial,flush=True)
        def backup(name):
            target=out/name;shutil.copyfile(path,target);target.chmod(0o600)
        backup('before-owner.private.json')
        p=subprocess.Popen([str(base/'r134-circuit-probe'),str(base/'pair2/rr-selector.gba'),str(base/'pair2/gg-selector.gba'),
             str(base/'r132-live3/saved.private.sav'),str(gp/'ghost-sealed-first-visit.sav'),str(base/'r129-prepared-portal.private.gba'),
             str(base/'r131-live/saved.private.sav'),str(path),initial,'--complete-circuit'],cwd=out,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
        log=(out/'native.log').open('w');control=(out/'controls.txt').open('w')
        def send(cmd):control.write(cmd);control.flush();p.stdin.write(cmd);p.stdin.flush()
        def until(want):
            while True:
                line=p.stdout.readline()
                if not line:raise RuntimeError('native process ended before '+want)
                log.write(line);log.flush();print(line,end='',flush=True)
                if want in line:return
        def wait_file(path,seconds=120):
            for _ in range(seconds*10):
                if path.exists() and path.stat().st_size:return
                if p.poll() is not None:raise RuntimeError('native host stopped before '+path.name)
                time.sleep(.1)
            raise RuntimeError('awaiting '+path.name)
        def snap(name):return (out/(name+'.bin')).read_bytes()
        def publish(phase,raw,oam,prepare,publish):
            sha,st,fl,bag,candidate=prepare(raw,oam);print('target candidate',phase,digest(candidate),digest(fl[st.active]),flush=True)
            (out/f'candidate-{phase}.bin').write_bytes(candidate);send(f'stage candidate-{phase}.bin\n');until('awaiting durable publication')
            require(owner.recover_joint()[2]==sha,'owner changed before native stage')
            try:receipt=publish(raw,oam,snap(f'target-staged-{phase}'))
            except DurabilityUncertain:raise
            except Exception:send('abort\n');until('ROLLBACK');raise
            backup(f'arrival-owner-{phase}.private.json');print('actual arrival owner',phase,receipt,flush=True)
            send('commit owner.json '+receipt+'\n');until('native walkout no reset')
        def normal_save(phase,save):
            send(f'step Start 8\nstep - 60\nshot menu-{phase}.ppm\n')
            wait_file(out/f'menu-{phase}.ppm')
            print('Native menu ready; read and provide Down count',phase,flush=True)
            choose=out/f'choose-{phase}.txt'
            if phase<2:
                # Reconstruct only the necessary same-host lineage, with
                # exact prior native UI evidence and receipts, not fresh QA.
                reference=base/'r133-live2'/f'menu-{phase}.ppm'
                require((out/f'menu-{phase}.ppm').read_bytes()==reference.read_bytes(),'R133 native menu replay differs')
                choose.write_text((base/'r133-live2'/f'choose-{phase}.txt').read_text())
            wait_file(choose,180);downs=int(choose.read_text())
            require(0<=downs<=7,'native menu count outside reviewed range')
            send(('step Down 8\nstep - 30\n'*downs)+
                 'step A 8\nstep - 100\nstep A 8\nstep - 120\nstep A 8\nstep - 1200\nstep A 8\nstep - 120\n'+
                 f'snap saved-{phase}.bin\nstep - 240\nsnap stable-{phase}.bin\nshot saved-{phase}.ppm\n')
            wait_file(out/f'saved-{phase}.ppm')
            saved=snap(f'saved-{phase}');stable=snap(f'stable-{phase}');receipt=save(saved,stable)
            (out/f'saved-{phase}.private.sav').write_bytes(flash(saved));backup(f'final-owner-{phase}.private.json')
            print('durable ordinary Save receipt',phase,receipt,digest(flash(saved)),flush=True)
            send('saveack owner.json '+receipt+'\n');until('ordinary native Save owner lineage advanced')
            return receipt
        def cold_ghost():
            q=out/'cold-ghost';q.mkdir()
            controls='step - 300\nstep Start 1\nstep - 30\ntap A 1\nstep - 180\ntap A 8\nstep - 600\ntap A 12\nstep - 600\ntap B 6\nstep - 100\np\nsnap cold.bin\nshot cold.ppm\nquit\n'
            (q/'controls.txt').write_text(controls)
            with (q/'native.log').open('w') as stream:
                subprocess.run([str(base/'r132-gg-fresh'),str(base/'pair2/gg-selector.gba'),str(out/'saved-0.private.sav')],cwd=q,input=controls,text=True,stdout=stream,stderr=subprocess.STDOUT,check=True)
            print('independent Ghost cold receipt',owner.verify_cold_ghost((q/'cold.bin').read_bytes()),flush=True)
        def cold_hns():
            q=out/'cold-hns';q.mkdir()
            controls='step - 1200\nstep Start 8\nstep - 90\nstep A 8\nstep - 180\nstep A 8\nstep - 200\np\nsnap cold.bin\nshot cold.ppm\nquit\n'
            (q/'controls.txt').write_text(controls)
            with (q/'native.log').open('w') as stream:
                subprocess.run([str(base/'r129-native-probe2'),str(base/'r129-prepared-portal.private.gba'),str(out/'saved-1.private.sav'),digest((out/'saved-1.private.sav').read_bytes())],cwd=q,input=controls,text=True,stdout=stream,stderr=subprocess.STDOUT,check=True)
            print('independent final H&S cold receipt',owner.verify_cold_final_hns((q/'cold.bin').read_bytes()),flush=True)
        try:
            until('THREE SAME-PLAYER')
            send('step Up 8\nstep - 30\nstep A 8\nstep - 120\nstep A 8\nstep - 80\nstep A 8\nstep - 80\nstep Down 8\nstep - 30\nstep Down 8\nstep - 30\nstep A 8\nstep - 80\nstep A 8\nstep - 120\nrequest\n')
            until('awaiting owner plan')
            oam={'hns-boarded':tuple((out/('hns-boarded.'+ext)).read_bytes() for ext in ('oam','vram'))}
            raw={'rr-request':snap('source-request-0'),'gg-frozen':snap('target-frozen-0'),'gg-boarded':snap('gg-boarded'),
                 'hns-frozen':snap('other-frozen-0'),'hns-boarded':snap('hns-boarded')}
            publish(0,raw,oam,owner.prepare_ghost,owner.publish_ghost)
            require(normal_save(0,owner.ordinary_ghost_save)=='6e223a43f9c6a376cec40bb59b99adee7fbc1a2dd414151fddf72ff9417a50ae','R133 Ghost owner replay differs')
            # Actual prior RR departure remains frozen; native Ghost goes to Home Johto.
            send('armnext\nstep Up 8\nstep - 30\nstep A 8\nstep - 120\nstep A 8\nstep - 80\nstep A 8\nstep - 80\n'+
                 'step Down 8\nstep - 30\n'*5+'step A 8\nstep - 80\nstep A 8\nstep - 120\nrequest\n')
            until('awaiting owner plan')
            raw={'gg-request':snap('source-request-1'),'hns-frozen':snap('target-frozen-1'),'hns-boarded':snap('hns-boarded'),
                 'rr-frozen':snap('other-frozen-1'),'rr-departure':snap('source-departure-0')}
            publish(1,raw,oam,owner.prepare_hns_after_ghost,owner.publish_hns_after_ghost)
            require(normal_save(1,owner.ordinary_second_hns_save)=='31e315b3857d30a039e36343c0a63c8c055362963b2b024febf6efbce38f9d31','R133 H&S owner replay differs')
            require(path.read_bytes()==(base/'XGBA-R133-three-same-player-owner-private.json').read_bytes(),'actual same-host replay must reach preserved R133 owner byte-for-byte')
            print('Preserved R133 gen24 owner byte-for-byte reconstructed in same host',flush=True)
            # Actual H&S request returns to RR which departed towards Ghost,
            # not H&S. This is the independent per-world lineage reuse.
            send('armnext\nstep Up 1\nstep - 20\nstep A 8\nstep - 100\ntap A 3\nstep - 100\nstep A 8\nstep - 100\nstep A 8\nstep - 100\ntap Down 5\nstep - 30\nstep A 8\nstep - 100\nstep A 8\nstep - 120\nrequest\n')
            until('awaiting owner plan')
            raw={'hns-request':snap('source-request-2'),'rr-frozen':snap('target-frozen-2'),'rr-departure':snap('source-departure-0'),
                 'gg-frozen':snap('other-frozen-2'),'gg-departure':snap('source-departure-1')}
            publish(2,raw,oam,lambda raw,_:owner.prepare_rr_after_three(raw),lambda raw,_,staged:owner.publish_rr_after_three(raw,staged))
            final=normal_save(2,owner.ordinary_rr_circuit_save)
            q=out/'cold-rr';q.mkdir()
            with (q/'native.log').open('w') as stream:
                subprocess.run([str(base/'r134-rr-cold'),str(base/'pair2/rr-selector.gba'),str(out/'saved-2.private.sav'),
                                digest((out/'saved-2.private.sav').read_bytes()),str(q/'cold.bin')],stdout=stream,stderr=subprocess.STDOUT,check=True)
            print('independent completed-circuit RR cold receipt',owner.verify_cold_circuit_rr((q/'cold.bin').read_bytes()),flush=True)
            require(owner.recover_joint()[2]==final,'final owner changed after cold witness')
            send('quit\n');p.stdin.close()
            for line in p.stdout:log.write(line);log.flush();print(line,end='',flush=True)
            require(p.wait()==0,'native three-world probe failed')
            require(prior.read_bytes()==original,'prior R132 owner changed')
        finally:
            if p.poll() is None:p.terminate();p.wait()
            log.close();control.close()
    finally:f.doCleanups()
if __name__=='__main__':run()
