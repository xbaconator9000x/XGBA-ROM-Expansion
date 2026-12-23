"""Separate cold mGBA native H&S proof after the live mixed roster return."""
import argparse
from pathlib import Path
import xgba_tardis_hoenn_roster_cold as native
from xgba_tardis_hoenn_roster import digest,read_roster,met_location

NEW_ROM="d200cc8f9bb25b9872a8af789d913673a6b909178a8ab2c8bd770d961731514c"
RETURN="248269ec3c1a0f673ac0d1e8b66779d09e2d84290b36858b5effd8a4cd72bb31"
ORACLES={"party":"5ceb140a2235b798083bed54309ead15bea8a9a175652a2bbd12a52c09b91fe3",
         "second-summary":"41c4a85a4baaf5b65963f989e063cbf367033a8f13476b711cce6d230e814255",
         "second-moves":"3b86f3d0e0cb9eb62d72bc72f32b05bed02b5f1de8cf08578e538dbc8b919fc4",
         "third-moves":"6193016df5282b48123cc967c49470a87463dfd3562a88481a7cdbec8868e958"}

def run(rom,core,save,out):
    raw=save.read_bytes()
    if digest(raw)!=RETURN or digest(rom.read_bytes())!=NEW_ROM:raise ValueError("Wrong exact reconciled cold witness")
    r=read_roster(raw,"hns")
    if len(r.party)!=3 or {met_location(m) for m in r.party}!={63}:raise ValueError("Wrong native source provenance")
    native.HNS=NEW_ROM
    native.ORACLES["mixed-hns"]=ORACLES
    native.run(rom,core,save,out,"mixed-hns")
    if save.read_bytes()!=raw:raise ValueError("Cold witness modified Flash")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("rom","core","save","out"):p.add_argument(n,type=Path)
    a=p.parse_args();run(a.rom,a.core,a.save,a.out)
