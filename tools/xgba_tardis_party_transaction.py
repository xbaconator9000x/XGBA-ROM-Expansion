"""Exact fixture acceptance: native two-way TARDIS and shared party/item mutation.

The fictional New Bark fixture seeds the genuine common Cyndaquil from the
same trainer's separate native H&S checkpoint. Only authored code shipped;
private ROMs/saves remain local. No generalized party/box migration claimed.
"""
import argparse,json,os,subprocess,sys
from pathlib import Path
from xgba_tardis_party_shared_stage import stage_joined,reconcile
from xgba_tardis_party import fr_party,decode,digest,common_equal
from xgba_tardis_shared_potion import durable_write,flush_directory
from xgba_tardis_party_cold import FR_RETURN,FR_REVIEWED_RETURN,HNS_ART,HNS_REVIEWED_ART,CORE

def split_native_save(native_container):
    """Keep exact Flash and optional pinned mGBA 16-byte RTC as separate bytes."""
    if len(native_container) not in (131072,131088):raise ValueError('Unexpected native save container length')
    return native_container[:131072],native_container[131072:]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('hns_original','hns_art','fr_original','fr_return','stock_core','native_probe','new_bark','rival','fr_pallet','output'):p.add_argument(k,type=Path)
    a=p.parse_args();inputs=[a.new_bark,a.rival,a.fr_pallet];originals=[x.read_bytes() for x in inputs]
    if digest(a.hns_art.read_bytes()) not in HNS_REVIEWED_ART or digest(a.fr_return.read_bytes()) not in FR_REVIEWED_RETURN or digest(a.stock_core.read_bytes())!=CORE:raise ValueError('Unreviewed local cartridge/core')
    hs,fs=stage_joined(a.hns_original,a.fr_original,*originals);a.output.mkdir(exist_ok=False);pending=a.output/'generation-01';pending.mkdir()
    hf=pending/'hns-seeded.private.sav';ff=pending/'fr-native-session.private.sav';durable_write(hf,hs);durable_write(ff,fs)
    cmd=[str(a.native_probe.resolve()),str(a.hns_art),str(hf),str(a.fr_return),str(ff),digest(a.fr_return.read_bytes()),str(16<<20)]+[str(pending/(k+'.ppm')) for k in ('pallet','phonebox','prompt','paused')]+['--party-potion',str(pending/'bag.ppm'),str(pending/'healed.ppm')]
    r=subprocess.run(cmd,check=True,capture_output=True,text=True,timeout=180);print(r.stdout,flush=True)
    if 'PASS_NATIVE_TARDIS_PARTY_HEAL_RETURN' not in r.stdout or hf.read_bytes()!=hs:raise ValueError('Native guest request or suspended source mismatch')
    native_container=ff.read_bytes()
    # Pinned mGBA GBASavedataRTCWrite appends a 16-byte hardware RTC buffer
    # to 128 KiB Flash when HW_RTC is detected. Preserve it as well as the
    # exact native container; don't feed RTC bytes into a Flash checksum.
    native_flash,rtc=split_native_save(native_container)
    g,_,after=fr_party(native_flash);g0,_,before=fr_party(fs)
    q0=decode(before,False);q1=decode(after,False)
    if g!=g0+1 or q1.stats[0:2]!=(24,24) or q0.stats[0:2]!=(16,24):raise ValueError('Wrong native Save generation or HP')
    if any(getattr(q0,k)!=getattr(q1,k) for k in vars(q0) if k!='stats') or q0.stats[1:]!=q1.stats[1:]:raise ValueError('Native healing changed another Pokémon field')
    reconciled=reconcile(a.hns_original,a.fr_original,hs,native_flash)
    hr=pending/'heart-soul.private.sav';fr=pending/'firered.private.sav';durable_write(hr,reconciled);durable_write(fr,native_flash)
    if rtc:durable_write(pending/'firered.rtc.private.bin',rtc)
    def cold(mode,rom,save):
        cmd=[sys.executable,str(Path(__file__).with_name('xgba_tardis_party_cold.py')),mode,str(rom),str(a.stock_core),str(save),str(pending/(mode+'-cold'))];subprocess.run(cmd,check=True,timeout=180)
    cold('fr',a.fr_return,fr);cold('hns',a.hns_art,hr)
    if any(x.read_bytes()!=y for x,y in zip(inputs,originals)) or hf.read_bytes()!=hs or fr.read_bytes()!=native_flash or hr.read_bytes()!=reconciled:raise ValueError('Immutable fixture or cold native Flash changed')
    receipt={'scope':'one fictional common Cyndaquil and one Potion, exact local two-way source builds','outbound_guest':True,'home_guest':True,'native_heal':True,'fire_red_save':True,'before_hp':16,'after_hp':24,'potion_remaining':0,'both_cold_party_and_bag':True,'hns_flash':digest(reconciled),'fr_flash':digest(native_flash),'fr_native_container':digest(native_container),'rtc_bytes':len(rtc),'originals_unchanged':True,'party_ownership_scope':'one reviewed common mon in two native snapshots; production ownership ledger not verified'}
    durable_write(pending/'accepted.json',(json.dumps(receipt,sort_keys=True)+'\n').encode());flush_directory(pending)
    ready=a.output/'.CURRENT-ready';durable_write(ready,b'generation-01\n');os.replace(ready,a.output/'CURRENT');flush_directory(a.output)
    print('PASS_JOINED_TARDIS_COMMON_PARTY_TRANSACTION outbound=1 native_heal=1 native_save=1 guest_return=1 reconciled_hp=24 potion=0 both_cold=1 flash_atomic=1',flush=True)
if __name__=='__main__':main()
