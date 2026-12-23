"""Local nine-Pokémon multi-slot native PC projection/reconciliation proof."""
import argparse,json,os,subprocess,sys
from pathlib import Path
from xgba_tardis_hoenn_roster import (stage_violet,project_fixture,fictional_roster,read_roster,
    reconcile_native_box_move,ee_pc_witness_fixture,digest,validate_roster,restore_johto_origins)
from xgba_tardis_shared_potion import durable_write,flush_directory

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('hns_rom','ee_rom','core','hns_accepted','hns_violet','ee_accepted','output'):p.add_argument(k,type=Path)
    a=p.parse_args();inputs=(a.hns_accepted,a.hns_violet,a.ee_accepted);original=(h,v,e)=tuple(f.read_bytes() for f in inputs)
    a.output.mkdir(exist_ok=False);pending=a.output/'generation-01';pending.mkdir()
    def write(name,raw):
        f=pending/name;durable_write(f,raw);return f
    def run(scenario,rom,save):
        out=pending/scenario
        subprocess.run([sys.executable,str(Path(__file__).with_name('xgba_tardis_hoenn_roster_cold.py')),scenario,str(rom),str(a.core),str(save),str(out)],check=True,timeout=180);return out
    h6,e6=project_fixture(a.hns_rom,a.ee_rom,h,e,fictional_roster(read_roster(h,'hns')))
    run('party-hns',a.hns_rom,write('hns-party.private.sav',h6));run('party-ee',a.ee_rom,write('ee-party.private.sav',e6))
    vh,ve=stage_violet(a.hns_rom,a.ee_rom,v,e)
    hs=write('hns-violet-stage.private.sav',vh);es=write('ee-stage.private.sav',ve)
    run_dir=run('hns-pc-move',a.hns_rom,hs)
    native=(run_dir/'native-saved.sav').read_bytes()
    reconciled=reconcile_native_box_move(vh,ve,native)
    hr=write('hns-native-return.private.sav',native);er=write('ee-reconciled.private.sav',reconciled)
    run('hns-pc-cold',a.hns_rom,hr)
    diagnostic=ee_pc_witness_fixture(reconciled,a.ee_rom)
    run('ee-pc-cold',a.ee_rom,write('ee-diagnostic-warp.private.sav',diagnostic))
    if tuple(f.read_bytes() for f in inputs)!=original or hs.read_bytes()!=vh or es.read_bytes()!=ve or hr.read_bytes()!=native or er.read_bytes()!=reconciled:raise ValueError('Native input/projection changed')
    r=read_roster(native,'hns')
    if restore_johto_origins(r,read_roster(reconciled,'ee'))!=r or validate_roster(r)!=9:raise ValueError('Ownership conservation failure')
    receipt={'scope':'fictional exact same-species roster with six party, three boxed Pokémon','originals_unchanged':True,'native_hns_box_move':{'from':0,'to':1},'owned_identities':9,'both_native_party':True,'both_native_cold_pc':True,'ee_pc_diagnostic_continue_warp':True,'joined_live_TARDIS_roster_trip':False,'production_ownership_ledger_verified':False,'hns_native_sha':digest(native),'ee_reconciled_sha':digest(reconciled)}
    durable_write(pending/'accepted.json',(json.dumps(receipt,sort_keys=True)+'\n').encode());flush_directory(pending)
    ready=a.output/'.CURRENT-ready';durable_write(ready,b'generation-01\n');os.replace(ready,a.output/'CURRENT');flush_directory(a.output)
    print('PASS_NATIVE_ROSTER_BOX_RECONCILIATION party=6 boxes=3 owned=9 hns_native_save=1 both_cold_pc=1 original_saves_unchanged=1',flush=True)
if __name__=='__main__':main()
