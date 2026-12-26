"""Source-only bridge acceptance; exact authorized native inputs passed locally."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_shared_transition import stage,global_ids,native,identity,read_roster
from xgba_tardis_ub_fr_custody import ub_project_fr_starter,ub_restore_fr_starter,ub_fr_starter_id
from xgba_tardis_ub_shared import ub_pockets,ub_roster,banks,UB_PARTY,UB_PARTY_COUNT,UB_FLAG_OFFSET
from xgba_tardis_ub_story_gate import escape_checkpoint
from xgba_tardis_fr_roster import fr_roster
from xgba_tardis_fr_custody import starter_id,with_local,validate_custody
from xgba_tardis_hoenn_roster import Roster
def require(ok,msg):
    if not ok:raise ValueError(msg)
def refused(f):
    try:f()
    except ValueError:return
    raise ValueError('Mutation should fail closed')
def run(h,fr,acq,ub,actual=None):
    old=fr_roster(acq);require(len(old.party)==1,'Exact native FR acquired party')
    starter=old.party[0];g,ss,_=native(acq,'fr');who=identity(acq,ss[0])
    ident=starter_id(starter,who)
    _,doc=stage(None,'heart-soul','firered',1,h,fr)
    p,doc2=stage(doc,'firered','unbound',2,acq,ub,ub_story_gate=True)
    want=ub_project_fr_starter(starter)
    require(read_roster(p,'ub').party==(want,) and ub_fr_starter_id(want)==ident,'Native UB projection')
    require(ub_pockets(p)==(('items',13,1),),'Existing shared Potion preserved')
    require(global_ids(doc2)==frozenset((ident,)) and validate_custody(doc2['firered_custody'])[1]==starter,'Single exact canonical owner')
    require(escape_checkpoint(p)==escape_checkpoint(ub),'No new escape/story state')
    for at in (8,34,52,56,70,72,86):
        altered=bytearray(want);altered[at]^=1
        refused(lambda:ub_restore_fr_starter(starter,bytes(altered),who))
    refused(lambda:ub_fr_starter_id(want[:58]))
    boxed=dict(doc2['firered_custody'],boxed=True,position=0)
    refused(lambda:with_local(Roster((),(bytes(80),)*420),boxed,'ub'))
    r,d=stage(doc2,'unbound','firered',3,p,acq,ub_story_gate=True)
    require(r==acq and global_ids(d)==global_ids(doc2),'Exact FR roundtrip')
    if actual is not None:
        require(ub_roster(actual)==ub_roster(p) and ub_pockets(actual)==ub_pockets(p),'Actual native Save keeps roster and inventory')
        require(escape_checkpoint(actual)[0:2]==escape_checkpoint(p)[0:2] and banks(actual)[0]==banks(p)[0]+1,'Actual native Save generation and story unchanged')
        r,d=stage(doc2,'unbound','firered',3,actual,acq,ub_story_gate=True)
        require(r==acq and global_ids(d)==global_ids(doc2),'Actual native Save exact FR return')
    print('PASS UB Pallet starter exact source custody, native party, shared Potion, unknown fields/box refusal, unchanged escape, FR exact byte return; native_save='+str(actual is not None))
    return p
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('johto','fr_empty','fr_acquired','ub_empty'):p.add_argument(n,type=Path)
    p.add_argument('--native-after',type=Path);a=p.parse_args()
    run(*(getattr(a,n).read_bytes() for n in ('johto','fr_empty','fr_acquired','ub_empty')),a.native_after.read_bytes() if a.native_after else None)
