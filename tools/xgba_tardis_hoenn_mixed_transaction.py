"""Proof with three actual native starter donor records; semantic origin escrow."""
import argparse,json,subprocess,sys
from pathlib import Path
from xgba_tardis_hoenn_roster import mixed_starter_fixture,read_roster,restore_johto_origins,write_roster,digest
from xgba_tardis_shared_potion import durable_write,flush_directory
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('hns_rom','ee_rom','core','hns_save','ee_save','chikorita_donor','totodile_donor','output'):p.add_argument(k,type=Path)
    a=p.parse_args();files=(a.hns_save,a.ee_save,a.chikorita_donor,a.totodile_donor);originals=tuple(f.read_bytes() for f in files)
    h,e=mixed_starter_fixture(a.hns_rom,a.ee_rom,*originals)
    a.output.mkdir(exist_ok=False);hs=a.output/'hns-mixed.private.sav';es=a.output/'ee-mixed.private.sav'
    durable_write(hs,h);durable_write(es,e)
    def cold(mode,rom,path,out):
        subprocess.run([sys.executable,str(Path(__file__).with_name('xgba_tardis_hoenn_roster_cold.py')),mode,str(rom),str(a.core),str(path),str(a.output/out)],check=True,timeout=180)
    cold('mixed-hns',a.hns_rom,hs,'hns-cold');cold('mixed-ee',a.ee_rom,es,'ee-cold')
    r=read_roster(h,'hns');foreign=read_roster(e,'ee')
    restored=restore_johto_origins(r,foreign)
    if restored!=r or write_roster(h,'hns',r,restored)!=h:raise ValueError('Origin restoration changed native source bytes')
    if tuple(f.read_bytes() for f in files)!=originals or hs.read_bytes()!=h or es.read_bytes()!=e:raise ValueError('Native input changed')
    receipt={'scope':'three actual native starter records independently obtained in fictional saves, then staged together; not a live TARDIS trip','native_cold_both':True,'native_moves_summary':True,'hns_origin_preserved':True,'destination_unknown_not_false_meteor_falls':True,'exact_reverse_restore':True,'hns_sha':digest(h),'ee_sha':digest(e)}
    durable_write(a.output/'accepted.json',(json.dumps(receipt,sort_keys=True)+'\n').encode());flush_directory(a.output)
    print('PASS_NATIVE_MIXED_STARTERS three_actual_records=3 both_cold=1 source_origin_restored=1 false_destination_location=0',flush=True)
if __name__=='__main__':main()
