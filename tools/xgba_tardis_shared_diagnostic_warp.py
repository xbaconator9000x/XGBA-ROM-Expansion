"""Reproducible local witness only: copy the actual deposited nine-record
Johto roster onto a clean native New Bark arrival for the phonebox witness.
The deposited Violet story is NOT claimed to transfer during this preparation.
Exact private inputs required; no private records embedded."""
from pathlib import Path
import argparse,struct
from xgba_tardis_hoenn_roster import *
from xgba_tardis_shared_transition import native
from xgba_tardis_shared_potion import durable_write
DEPOSITS={'1f8b40b4dac3df10239cb9946abf55102c3d541e08a53ab6c9ac11527aa97945','e12399202b842de4ed987f11d0acff4d5295272f6f8ab92cfc1faf6b169c572a'}
ARRIVAL='ed9c651aa19139495d3f629177f7f1077df2541bb539354f8cf8db59c23fdc83'
def warp(raw,arrival,machine_test=False):
    if digest(raw) not in DEPOSITS or digest(arrival)!=ARRIVAL:raise ValueError('Exact native witness inputs required')
    g,s,_=native(raw,'hns');_,a,_=native(arrival,'hns')
    prior=read_roster(raw,'hns')
    if (len(prior.party),validate_roster(prior))!=(5,9):raise ValueError('Expected native PC deposit')
    # The earlier attempt to rewrite only map coordinates left stale native
    # map-layout and object templates. Use the exact native New Bark arrival
    # as the diagnostic map/story baseline, not a fake Violet continuation.
    if identity(raw,s[0])!=identity(arrival,a[0]):raise ValueError('Different native trainer')
    b=a[1];out=bytearray(arrival);count=HNS_PARTY_COUNT;offset=HNS_PARTY
    st=b''.join(arrival[a[i]:a[i]+EXPECTED_TABLE[i][1]] for i in range(5,14))
    if arrival[b+count] or any(st[BOX_START:BOX_END]) or any(st[FUSION_START:]):raise ValueError('Arrival not blank')
    out[b+count]=len(prior.party);out[b+offset:b+offset+600]=b''.join(prior.party)+bytes(100*(6-len(prior.party)))
    allow={b+count,*range(b+offset,b+offset+600)};changed={1};data=b''.join(prior.boxes)
    for i in range(5,14):
        start,length=EXPECTED_TABLE[i];lo=max(start,BOX_START);hi=min(start+length,BOX_END)
        if lo<hi:
            q=a[i]+lo-start;out[q:q+hi-lo]=data[lo-BOX_START:hi-BOX_START];allow.update(range(q,q+hi-lo));changed.add(i)
    # Exact known Pokemon start-menu flag from the prior H&S native proof.
    flag_no=0x0890;rel=0x198c+flag_no//8-EXPECTED_TABLE[2][0];fo=a[2]+rel
    out[fo]|=1<<(flag_no%8);allow.add(fo);changed.add(2)
    from xgba_tardis_hoenn_party import write_pocket,pocket,HNS_ITEMS,HNS_TM
    for field in (HNS_ITEMS,HNS_TM):allow|=write_pocket(out,a,field,pocket(raw,s,field))
    check_crc(out,a,EXPECTED_TABLE,changed);check_changes(arrival,out,allow,a,changed)
    if native(out,'hns')[0]!=native(arrival,'hns')[0] or native(out,'hns')[2]!=native(raw,'hns')[2] or read_roster(out,'hns')!=prior:raise ValueError('Witness changed ownership or bag')
    if machine_test:
        # Explicit fictional machine seeds; the previous Potion and roster
        # came from actual native Save. These are not claimed acquired ingame.
        if pocket(out,a,HNS_TM):raise ValueError('Diagnostic machine seed requires empty native machine pouch')
        old=bytes(out);allowed=write_pocket(out,a,HNS_TM,((605,1),(632,1),(689,1)));check_crc(out,a,EXPECTED_TABLE,[1]);check_changes(old,out,allowed,a,[1])
        if read_roster(out,'hns')!=prior:raise ValueError('Machine seed changed ownership')
    return bytes(out)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('deposited','arrival','output'):p.add_argument(k,type=Path)
    p.add_argument('--seed-machine-test',action='store_true');a=p.parse_args();result=warp(a.deposited.read_bytes(),a.arrival.read_bytes(),a.seed_machine_test);durable_write(a.output,result);print(digest(result))
