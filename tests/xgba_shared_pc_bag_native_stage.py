#!/usr/bin/env python3
"""Owner-private exact R78 joint proof staging, invoked after native snapshots.

Usage: python tests/xgba_shared_pc_bag_native_stage.py receipts originals runtime
       [--reverse]
The runtime directory contains rr-before.bin, gg-before.bin and native run.log.
Outputs go to a fresh runtime/candidate directory, never overwrite original.
"""
import argparse,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_shared_pc_rr_ghost import profiles,bindings,RR,GG
from xgba_shared_pc_ledger import read,digest
from xgba_shared_pc_bag import seed,stage_joint,export_joint_candidate

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('receipts','originals','runtime'):p.add_argument(k,type=Path)
    p.add_argument('--reverse',action='store_true');a=p.parse_args();base=a.receipts;r76=base/'XGBA-R76-native-boxed-private';g71=base/'XGBA-R71-foreign-evolution-private'
    roms={RR:(a.originals/'rr.gba').read_bytes(),GG:(a.originals/'ghost.gba').read_bytes()};ps=profiles()
    prior=(base/'XGBA-R73-evolved-return-private/native/rr-normal-evolved.sav').read_bytes();settled=(r76/'settled-moved.sav').read_bytes();ghost=(g71/'guarded/evolved-normal.sav').read_bytes();final=(r76/'ghost-withdrawn-normal.sav').read_bytes();wid=(base/'XGBA-R74-native-pc-private/rr-withdraw/withdrawn-normal.sav').read_bytes();bs=bindings(prior,settled,ghost,roms[RR],roms[GG],wid,final)
    if a.reverse:src,dst=GG,RR;files={GG:(r76/'ghost-boxed-normal.sav').read_bytes(),RR:(r76/'r76-rr-depart.sav').read_bytes()}
    else:src,dst=RR,GG;files={RR:settled,GG:ghost}
    s,d=(read(ps[w],roms[w],files[w]) for w in (src,dst));state=seed(src,(s,d),bs,roms)
    m=re.search(r'RR PC=([0-9a-f]{8}) GG PC=([0-9a-f]{8})',(a.runtime/'run.log').read_text());ptr=dict(zip((RR,GG),(int(x,16) for x in m.groups()))) if m else {}
    if not ptr:raise ValueError('actual native snapshot pointers missing')
    tag={RR:'rr',GG:'gg'};snap={w:(a.runtime/f'{tag[w]}-before.bin').read_bytes() for w in (RR,GG)}
    plan=stage_joint(state,s,d,bs,roms,snap[src],snap[dst],ptr[src],ptr[dst],generation=0)
    out=a.runtime/'candidate';manifest=export_joint_candidate(out,plan,bs);print(json.dumps(manifest,indent=2))
    stem={src:'source',dst:'destination'};count={src:len(plan.transfer.source.changes),dst:len(plan.transfer.destination.changes)}
    # C proof expects RR then GG regardless of authoritative direction.
    print(' '.join([f'candidate/{stem[w]}.plan {tag[w]}-before.bin candidate/{stem[w]}.sav {count[w]}' for w in (RR,GG)]+['candidate/joint-ledger.json',digest((out/'joint-ledger.json').read_bytes())]))
if __name__=='__main__':main()
