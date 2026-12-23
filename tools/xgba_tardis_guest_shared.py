"""Restricted developer acceptance: genuine TARDIS request + native shared Potion.
Keep the original fixture inputs immutable. A single atomic CURRENT pointer is
published only after patched-mGBA guest-driven mount, real Bag Toss and Save,
independent cold FireRed and reconciled cold Heart & Soul native witnesses.
Return is still a diagnostic cold remount, not a native FireRed return object.
No party/box migration or production desktop/Android integration claimed.
"""
import argparse,json,os,subprocess,sys
from pathlib import Path
from xgba_tardis_shared_potion import (
    stage_forward,stage_return,fr_read,hns_read,digest,durable_write,flush_directory)
from xgba_tardis_shared_native import HNS_ART,CORE

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('hns_original','hns_art','firered','stock_core','patched_trip','hns_fixture','fr_fixture','output'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    src,dst=a.hns_fixture.read_bytes(),a.fr_fixture.read_bytes()
    if digest(a.hns_art.read_bytes())!=HNS_ART or digest(a.stock_core.read_bytes())!=CORE:
        raise ValueError('Unreviewed native source/core')
    h,f,who=stage_forward(a.hns_original,a.firered,src,dst)
    a.output.mkdir(exist_ok=False)
    pending=a.output/'generation-01';pending.mkdir()
    hcopy=pending/'hns-before.private.sav';fcopy=pending/'fr-credit-and-native-save.private.sav'
    durable_write(hcopy,src);durable_write(fcopy,f)
    def witness(mode,hfile,ffile):
        cmd=[sys.executable,str(Path(__file__).with_name('xgba_tardis_shared_native.py')),
            str(a.hns_original),str(a.hns_art),str(a.firered),str(a.stock_core),
            str(hfile),str(ffile),str(a.output),'--worker',mode]
        r=subprocess.run(cmd,check=True,capture_output=True,text=True,timeout=180)
        print(r.stdout.strip(),flush=True)
    witness('hns-before',hcopy,fcopy)
    trip=subprocess.run([str(a.patched_trip.resolve()),str(a.hns_art),str(hcopy),
        str(a.firered),str(fcopy),str(pending/'pallet.ppm'),str(pending/'hns-paused.ppm'),
        '--shared-potion',str(pending/'firered-bag.ppm')],capture_output=True,text=True,timeout=180)
    if trip.returncode or 'PASS_NATIVE_TARDIS_SHARED_MOUNT ' not in trip.stdout:
        raise ValueError('Guest native acceptance failed: '+trip.stderr[-1600:])
    print(trip.stdout.strip(),flush=True)
    actual=fcopy.read_bytes()
    gen,_,returned,qty,_=fr_read(a.firered,actual)
    if gen!=fr_read(a.firered,f)[0]+1 or returned!=who or qty!=0:
        raise ValueError('Native destination generation, trainer or Toss mismatch')
    if hcopy.read_bytes()!=src:
        raise ValueError('Paused source Flash changed')
    witness('fr-cold',hcopy,fcopy)
    hfinal,ffinal=stage_return(a.hns_original,a.firered,h,actual,who)
    hf=pending/'heart-soul.private.sav';ff=pending/'firered.private.sav'
    durable_write(hf,hfinal);durable_write(ff,ffinal)
    witness('hns-after',hf,ff)
    if hns_read(a.hns_original,hfinal)[2]!=0 or hf.read_bytes()!=hfinal or ff.read_bytes()!=ffinal or a.hns_fixture.read_bytes()!=src or a.fr_fixture.read_bytes()!=dst:
        raise ValueError('Reconciliation or immutable input check failed')
    receipt={'scope':'restricted fictional trainer identity and one Potion',
        'source_before':digest(src),'destination_before':digest(dst),'heart-soul':digest(hfinal),
        'firered':digest(ffinal),'guest_mount':True,'native_toss':True,'native_save':True,
        'cold_reconciled_return':True,'guest_return':False,'party_migration':False}
    durable_write(pending/'accepted.json',json.dumps(receipt,sort_keys=True).encode()+b'\n')
    flush_directory(pending)
    pointer=a.output/'.CURRENT-ready';durable_write(pointer,b'generation-01\n')
    os.replace(pointer,a.output/'CURRENT');flush_directory(a.output)
    print('PASS_GUEST_SHARED_TRANSACTION guest_mount=1 trainer_identity=1 native_toss=1 cold_return_qty=0 flash_atomic=1 guest_return=0 party_migration=0')

if __name__=='__main__':main()
