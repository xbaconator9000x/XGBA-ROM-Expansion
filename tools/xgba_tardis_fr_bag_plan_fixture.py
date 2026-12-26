"""Generate a private reviewed FireRed Bag projection; not a TARDIS trip."""
import argparse
from pathlib import Path
from xgba_tardis_shared_transition import (
    FR_KEY, FIELDS, RegionalLedger, digest, load_profiles, native, read_pocket, rewrite_bag,
)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('native_fresh_save',type=Path);p.add_argument('private_output',type=Path)
    a=p.parse_args();old=a.native_fresh_save.read_bytes();_,s,rows=native(old,'fr')
    if rows or read_pocket(old,s,FR_KEY,'fr'):raise ValueError('Expected native empty FireRed bag')
    items=(('item:POTION','single-use',1),('item:REPEL','single-use',2),
           ('item:LEAF_STONE','single-use',1),('tm:FLAMETHROWER','single-use',1),
           ('item:ORAN_BERRY','single-use',2))
    result=rewrite_bag(old,'fr',RegionalLedger(tuple(sorted(items)),(('firered',()),),'firered',1),load_profiles())
    expected={('items',13,1),('items',86,2),('items',98,1),('machines',323,1),('berries',139,2)}
    _,s,rows=native(result,'fr')
    if set(rows)!=expected or read_pocket(result,s,FR_KEY,'fr')!=((364,1),(365,1)):raise ValueError('Projection mismatch')
    with a.private_output.open('xb') as f:f.write(result)
    print('native-old',digest(old),'diagnostic-projection',digest(result))
if __name__=='__main__':main()
