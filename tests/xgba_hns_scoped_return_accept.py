"""Exact private native reverse route. No protected media, public ROM, or GG activation."""
import os,subprocess,shutil,ctypes
from pathlib import Path
from xgba_hns_scoped_return import *
from xgba_paged_pc import DurabilityUncertain
from xgba_resident_pc_frozen_plan import _CEvent,SIZE
from test_xgba_three_resident_prepared import PreparedThree

def run():
    base=Path(os.environ['XGBA_R130_ROOT']);out=Path(os.environ.get('XGBA_R132_OUT',str(base/'r132-live')));out.mkdir(mode=0o700,exist_ok=False)
    f=PreparedThree();f.setUp()
    try:
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        trainer=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        prior=base/'XGBA-R131-scoped-native-owner-private.json';path=out/'owner.json';original=prior.read_bytes()
        path.write_bytes(original);path.chmod(0o600)
        old=ScopedOwner(path,f.extended,tuple(f.owner.carts.values()),trainer)
        owner=ReturnOwner(path,f.extended,tuple(f.owner.carts.values()),trainer)
        initial=owner.register_return(old);print('registered return owner',initial,flush=True)
        def backup(name):
            target=out/name;shutil.copyfile(path,target);target.chmod(0o600)
        backup('before-owner.private.json')
        p=subprocess.Popen([str(base/'r132-return-probe'),str(base/'pair2/rr-selector.gba'),str(base/'pair2/gg-selector.gba'),str(base/'r130-hns-save/radical-red.sav'),str(base/'r130-hns-save/ghost-grey.sav'),str(base/'r129-prepared-portal.private.gba'),str(base/'r131-live/saved.private.sav'),str(path),initial],cwd=out,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
        log=(out/'native.log').open('w');controls=(out/'controls.txt').open('w')
        def send(cmd):controls.write(cmd);controls.flush();p.stdin.write(cmd);p.stdin.flush()
        def until(want):
            while True:
                line=p.stdout.readline()
                if not line:raise RuntimeError('native process ended before '+want)
                log.write(line);log.flush();print(line,end='',flush=True)
                if want in line:return
        try:
            until('RR exact cold lineage')
            send('step Up 1\nstep - 20\nstep A 8\nstep - 100\ntap A 3\nstep - 100\nstep A 8\nstep - 100\nstep A 8\nstep - 100\ntap Down 5\nstep - 30\nstep A 8\nstep - 100\nstep A 8\nstep - 120\nrequest\n')
            until('frozen awaiting owner plan')
            raw={k:(out/(k+'.bin')).read_bytes() for k in ('hns-request','rr-boarded','rr-frozen','gg-before','gg-frozen')}
            oam={'hns-request':tuple((out/('hns-boarded.'+ext)).read_bytes() for ext in ('oam','vram'))}
            sha,s,fl,bag,candidate=owner.prepare_return(raw,oam);print('actual RR candidate',digest(candidate),digest(fl[RR]),flush=True)
            (out/'candidate.bin').write_bytes(candidate);send('stage candidate.bin\n');until('awaiting durable owner publication')
            require(owner.recover_joint()[2]==sha,'owner changed before actual native stage')
            try:receipt=owner.publish_return(raw,oam,(out/'rr-staged.bin').read_bytes())
            except DurabilityUncertain:raise
            except Exception:send('abort\n');until('ROLLBACK');raise
            print('durable return arrival owner',receipt,flush=True);backup('arrival-owner.private.json')
            send('commit owner.json '+receipt+'\n');until('native walkout and actual departure lineage')
            send('snap arrival-field.bin\nstep Start 8\nstep - 60\nstep Down 8\nstep - 30\nstep Down 8\nstep - 30\nstep Down 8\nstep - 30\nstep A 8\nstep - 100\nstep A 8\nstep - 120\nstep A 8\nstep - 1200\nstep A 8\nstep - 120\nsnap saved.bin\nstep - 240\nsnap stable.bin\nshot\n')
            # The probe produces the final screenshot only after actual native Save inputs.
            import time
            for _ in range(300):
                if (out/'active-shot.ppm').exists():break
                if p.poll() is not None:raise RuntimeError('probe exited before Save')
                time.sleep(.1)
            saved=(out/'saved.bin').read_bytes();stable=(out/'stable.bin').read_bytes()
            receipt=owner.ordinary_rr_save(saved,stable);print('durable ordinary RR Save owner',receipt,flush=True)
            (out/'saved.private.sav').write_bytes(flash(saved));backup('final-owner.private.json')
            send('saveack owner.json '+receipt+'\n');until('owner lineage advanced to 20')
            # Re-admit earlier frozen H&S on another actual native RR request
            # in same host, not another activation or owner write.
            send('armreturn\nstep Up 8\nstep - 30\nstep A 8\nstep - 120\nstep A 8\nstep - 80\nstep A 8\nstep - 80\ntap Down 5\nstep - 30\nstep A 8\nstep - 80\nstep A 8\nstep - 120\nreadmit\n')
            until('re-admits prior exact frozen H&S')
            p.stdin.close()
            for line in p.stdout:log.write(line);log.flush();print(line,end='',flush=True)
            require(p.wait()==0,'native return probe failed')
        finally:
            if p.poll() is None:p.terminate();p.wait()
            log.close();controls.close()
        st,fl,receipt,_=owner.recover_joint()
        # Cold independent native pair mount only, no recovery ack/route arm.
        lib=ctypes.CDLL(str(base/'build/libxgba_resident_pc.so'))
        op=lib.xgba_resident_pc_open_portal;op.argtypes=[ctypes.c_char_p,ctypes.c_size_t]*4+[ctypes.c_uint,ctypes.c_char_p,ctypes.c_size_t];op.restype=ctypes.c_void_p
        err=ctypes.create_string_buffer(256);r,g=owner.carts[RR].selector,owner.carts[GG].selector
        sess=op(r,len(r),g,len(g),fl[RR],len(fl[RR]),fl[GG],len(fl[GG]),6,err,len(err))
        require(sess,'independent cold native mount refused: '+err.value.decode(errors='replace'))
        try:
            ev=lib.xgba_visual_pc_event;ev.argtypes=[ctypes.c_void_p,ctypes.POINTER(_CEvent)];ev.restype=ctypes.c_bool
            ce=_CEvent();require(ev(sess,ctypes.byref(ce)) and ce.state==7 and ce.route==6,'cold RR native event differs')
            grab=lib.xgba_resident_pc_recovery_snapshot;grab.argtypes=[ctypes.c_void_p,ctypes.POINTER(_CEvent),ctypes.c_uint,ctypes.POINTER(ctypes.c_uint8),ctypes.c_size_t];grab.restype=ctypes.c_bool
            buf=(ctypes.c_uint8*SIZE)();require(grab(sess,ctypes.byref(ce),6,buf,SIZE),'cold native RR snapshot refused')
            cold=bytes(buf);(out/'cold.bin').write_bytes(cold)
            print('independent native cold receipt',owner.verify_cold_rr(cold),flush=True)
        finally:
            lib.xgba_visual_close.argtypes=[ctypes.c_void_p];lib.xgba_visual_close(sess)
        require(prior.read_bytes()==original and owner.recover_joint()[2]==receipt,'prior owner or final receipt changed')
    finally:f.doCleanups()
if __name__=='__main__':run()
