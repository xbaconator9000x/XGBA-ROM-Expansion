"""Exact local H&S/Hoenn native TARDIS, Potion and TM teaching acceptance."""
import argparse,json,os,subprocess,sys
from pathlib import Path
from xgba_tardis_hoenn_party import stage_hoenn,reconcile_hoenn,digest,EE_ROM
from xgba_tardis_hoenn_cold import HNS,CORE
from xgba_tardis_party_transaction import split_native_save
from xgba_tardis_shared_potion import durable_write,flush_directory

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('hns_original','hns_art','ee_rom','stock_core','native_probe','hns_seeded','ee_fixture','output'):p.add_argument(k,type=Path)
    a=p.parse_args();inputs=(a.hns_seeded,a.ee_fixture);originals=tuple(x.read_bytes() for x in inputs)
    if digest(a.hns_art.read_bytes())!=HNS or digest(a.ee_rom.read_bytes())!=EE_ROM or digest(a.stock_core.read_bytes())!=CORE:raise ValueError('Unreviewed local cartridge or core')
    hs,es,proj=stage_hoenn(a.hns_original,a.ee_rom,*originals)
    a.output.mkdir(exist_ok=False);pending=a.output/'generation-01';pending.mkdir()
    hf=pending/'hns-seeded.private.sav';ef=pending/'ee-native-session.private.sav'
    durable_write(hf,hs);durable_write(ef,es)
    r=subprocess.run([str(a.native_probe.resolve()),str(a.hns_art),str(hf),str(a.ee_rom),str(ef),str(pending),'--shared-potion-tm'],check=True,capture_output=True,text=True,timeout=180)
    print(r.stdout,flush=True)
    if 'PASS_NATIVE_TARDIS_HOENN_SHARED_STAGED outbound=1 return=1 source_unchanged=1 native_mutation_candidate=1' not in r.stdout or hf.read_bytes()!=hs:raise ValueError('Native outward/return or paused source mismatch')
    container=ef.read_bytes();flash,rtc=split_native_save(container)
    reconciled=reconcile_hoenn(a.hns_original,a.ee_rom,hs,es,flash)
    hr=pending/'heart-soul.private.sav';er=pending/'emerald.private.sav'
    durable_write(hr,reconciled);durable_write(er,flash)
    if rtc:durable_write(pending/'emerald.rtc.private.bin',rtc)
    for mode,rom,save in [('hns',a.hns_art,hr),('ee',a.ee_rom,er)]:
        subprocess.run([sys.executable,str(Path(__file__).with_name('xgba_tardis_hoenn_cold.py')),mode,str(rom),str(a.stock_core),str(save),str(pending/(mode+'-cold'))],check=True,timeout=180)
    if tuple(x.read_bytes() for x in inputs)!=originals or hf.read_bytes()!=hs or hr.read_bytes()!=reconciled or er.read_bytes()!=flash or ef.read_bytes()!=container:raise ValueError('Immutable fixture or cold native Flash changed')
    receipt={'scope':'exact fictional one common Cyndaquil, Potion, Flamethrower TM and escrowed Roost TM, two reviewed source builds','active_campaign':'heart-soul','outbound_guest':True,'home_guest':True,'native_potion_used':True,'native_tm35_taught':True,'native_save':True,'before_hp':16,'after_hp':24,'learned_move':'FLAMETHROWER','both_cold_moves_and_bags':True,'roost_tm_returned':1,'potion_remaining':0,'flamethrower_tm_remaining':0,'hns_flash':digest(reconciled),'ee_flash':digest(flash),'ee_native_container':digest(container),'rtc_bytes':len(rtc),'originals_unchanged':True,'production_ownership_ledger_verified':False}
    durable_write(pending/'accepted.json',(json.dumps(receipt,sort_keys=True)+'\n').encode());flush_directory(pending)
    ready=a.output/'.CURRENT-ready';durable_write(ready,b'generation-01\n');os.replace(ready,a.output/'CURRENT');flush_directory(a.output)
    print('PASS_JOINED_TARDIS_HOENN_TRANSACTION outbound=1 native_heal=1 native_tm35=1 native_save=1 guest_return=1 both_cold=1 roost_escrow_restored=1 flash_atomic=1',flush=True)
if __name__=='__main__':main()
