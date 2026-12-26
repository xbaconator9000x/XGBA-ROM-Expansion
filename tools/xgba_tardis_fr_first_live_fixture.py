"""Private diagnostic first FireRed party/identity projection (not travel)."""
import argparse
from pathlib import Path
from xgba_tardis_shared_transition import digest, identity, native, read_roster, stage

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('native_hns',type=Path);p.add_argument('native_fresh_fr',type=Path)
    p.add_argument('private_output',type=Path);a=p.parse_args()
    h,old=a.native_hns.read_bytes(),a.native_fresh_fr.read_bytes()
    who=identity(h,native(h,'hns')[1][0]);prior=identity(old,native(old,'fr')[1][0])
    if who==prior or who.gender!=prior.gender or read_roster(old,'fr').party:
        raise ValueError('Expected fresh blank same-gender FireRed with distinct identity')
    result,_=stage(None,'heart-soul','firered',1,h,old)
    if identity(result,native(result,'fr')[1][0])!=who or len(read_roster(result,'fr').party)!=1:
        raise ValueError('Reviewed first projection mismatch')
    with a.private_output.open('xb') as f:f.write(result)
    print('native-old',digest(old),'diagnostic-projection',digest(result))

if __name__=='__main__':main()
