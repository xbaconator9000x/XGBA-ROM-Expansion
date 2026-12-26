"""Opt-in shared saved-checkpoint bridge with reviewed monotonic native Dex.

Use as coordinator bridge.py instead of the legacy shared transition. No
new cartridge code, no story/dex unlock editing, no unsupported flag IDs.
The local canonical Dex ledger survives passthrough worlds; their native
Dex remains untouched until that exact profile is reviewed.
"""
from pathlib import Path
import json,sys
from xgba_tardis_shared_transition import stage as base_stage,CAMPAIGN,read_roster,native,global_ids
from xgba_tardis_native_dex import Dex,merge,read,project,LAYOUT
from xgba_tardis_shared_potion import durable_write
EMPTY=Dex(frozenset(),frozenset())

def ledger(doc,generation):
    if doc is None or 'dex' not in doc:return EMPTY
    d=doc['dex']
    if set(d)!=set(('generation','seen','caught')) or d['generation']!=generation or any(type(x) is not int for x in (*d['seen'],*d['caught'])) or sorted(set(d['seen']))!=d['seen'] or sorted(set(d['caught']))!=d['caught']:
        raise ValueError('Stale or malformed shared Dex ledger')
    result=Dex(frozenset(d['seen']),frozenset(d['caught']))
    return merge(result)

def stage(doc,source_name,target_name,generation,source,target):
    a,b=CAMPAIGN[source_name],CAMPAIGN[target_name]
    rows=[ledger(doc,generation)]
    if a in LAYOUT:rows.append(read(source,a))
    if b in LAYOUT:rows.append(read(target,b))
    d=merge(*rows)
    projected,updated=base_stage(doc,source_name,target_name,generation,source,target)
    if b in LAYOUT:
        prior=projected;projected=project(prior,b,d)
        if (read_roster(projected,b)!=read_roster(prior,b) or native(projected,b)!=native(prior,b)):raise ValueError('Dex changes altered native party/bag or save generation')
    updated['dex']=dict(generation=generation+1,seen=sorted(d.seen),caught=sorted(d.caught))
    global_ids(updated)
    return projected,updated

if __name__=='__main__':
    try:
        state,source_name,target_name,generation,source,target,out,candidate=sys.argv[1:]
        path=Path(state);doc=json.loads(path.read_text()) if path.exists() else None
        projected,updated=stage(doc,source_name,target_name,int(generation),Path(source).read_bytes(),Path(target).read_bytes())
        durable_write(Path(out),projected);durable_write(Path(candidate),(json.dumps(updated,separators=(',',':'))+'\n').encode())
        print('SHARED DEX verified seen='+str(len(updated['dex']['seen']))+' caught='+str(len(updated['dex']['caught'])),flush=True)
    except (ValueError,KeyError,TypeError,OSError,IndexError) as exc:
        print('SHARED DEX REFUSED:',exc,file=sys.stderr);sys.exit(2)
