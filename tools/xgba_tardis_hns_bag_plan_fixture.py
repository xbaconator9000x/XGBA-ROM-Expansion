"""Generate private diagnostic H&S bag projections from the reviewed native save.
No native action, gameplay or journey is fabricated. Never distribute outputs.
"""
import argparse, struct
from pathlib import Path
from xgba_tardis_shared_transition import (
    digest, load_profiles, partition, native, RegionalLedger, rewrite_bag,
    read_roster, modern_write_roster, Roster, unpack_record, pack_record,
)
from xgba_tardis_fr_roster import project_fr_mon,restore_fr_mon
BASE='bfe458abb9ea12a05bd264e3af4a94de8b1ff322458ac928a50c55a71ea813e1'
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('native_save',type=Path);p.add_argument('private_new_directory',type=Path)
    a=p.parse_args();h=a.native_save.read_bytes()
    if digest(h)!=BASE:raise ValueError('wrong reviewed H&S fixture')
    profiles=load_profiles();hs,hl=partition(profiles['johto'],native(h,'hns')[2])
    def projection(r,o,t):
        vals=(*hs,('item:REPEL','single-use',r),('item:LEAF_STONE','single-use',1),('item:ORAN_BERRY','single-use',o))
        if t:vals=(*vals,('tm:FLAMETHROWER','single-use',t))
        l=RegionalLedger(tuple(sorted(vals)),(('johto',hl),),'johto',1)
        return rewrite_bag(h,'hns',l,profiles)
    a.private_new_directory.mkdir(exist_ok=False,parents=True)
    seeded,projected=projection(2,2,1),projection(1,1,0)
    # Diagnostic model of the already independently observed R25 FireRed
    # result, for native live-memory reconciliation only, not native learning.
    roster=read_roster(projected,'hns')
    fr=project_fr_mon(roster.party[0]);_,_,sub=unpack_record(fr)
    sub['A']=struct.pack('<4H4B',33,43,53,0,32,30,15,0)
    tail=bytearray(fr[80:]);struct.pack_into('<H',tail,6,20)
    candidate=restore_fr_mon(roster.party[0],pack_record(fr[:32],sub,tail))
    combined=modern_write_roster(projected,'hns',roster,Roster((candidate,),roster.boxes))
    for name,data in [('seeded.sav',seeded),('projected.sav',projected),('combined.sav',combined)]:
        (a.private_new_directory/name).write_bytes(data)
        print(name,digest(data))
    if digest(a.native_save.read_bytes())!=BASE:raise ValueError('input changed')
if __name__=='__main__':main()
