"""Saved-checkpoint coordinator bridge for exact reviewed H&S/clean EE/stock FR/Unbound.

Only the active world's checked native Flash and one native PC page may own
records. Dormant saves are read-only cache/story snapshots. This local
headless prototype requires an explicit checkpoint and cold boots each
destination; unsaved RAM is NOT migrated. Later resident-host callers can stage from authenticated native checkpoints.
Only explicitly reviewed species/item mappings are accepted; no generic held
item, release, Android, or unreviewed world support is claimed.
"""
from pathlib import Path
import json,struct,sys,copy
from dataclasses import asdict
from xgba_tardis_hoenn_roster import *
from xgba_tardis_hoenn_roster import read_roster as modern_read_roster,write_roster as modern_write_roster
from xgba_tardis_fr_roster import FR_ITEMS,FR_TM,FR_KEY,FR_TM_CASE,FR_KEY_OFFSET,FR_LAYOUT,FR_PARTY_COUNT,FR_PARTY,fr_roster,write_fr,fr_eligible
from xgba_tardis_hoenn_party import pocket,write_pocket,HNS_ITEMS,HNS_TM,EE_ITEMS,EE_TM,EE_FLAGS,EE_FLAG
from xgba_tardis_machine_bag import load_profiles as base_profiles,Profile,Rule,BALLS,BERRIES,ORDINARY,SHARED_ITEMS,_ledger,_ledger_rows
from xgba_tardis_party import FR_FLAGS
from xgba_tardis_ub_shared import ub_roster,write_ub,ub_eligible,ub_pockets,ub_write_pockets,UB_BOX_SLOTS,banks as ub_banks
from xgba_tardis_odyssey_machine import native_machines as od_machine_rows,write_machines as od_write_machines,REVIEWED as OD_MACHINE_RULES,LOCAL_REVIEWED as OD_LOCAL_MACHINE_RULES
from xgba_tardis_odyssey_shared import banks as od_banks,roster as od_roster,custody as od_custody,split_native as od_split,with_local as od_with_local,write as od_write,validate_custody as od_validate_custody,rawid as od_id
from xgba_tardis_fr_custody import split_native as fr_split,with_local as fr_with_local,validate_custody as fr_validate_custody
from xgba_tardis_ee_custody import split_native as ee_split,with_local as ee_with_local,validate_custody as ee_validate_custody
from xgba_tardis_fr_wild_custody import split as wild_split,project as wild_project,validate_wild
from xgba_tardis_odyssey_pidgey_projection import PIDGEY_ID, split_fr_condition as od_pidgey_split, with_fr as od_pidgey_project
from xgba_tardis_odyssey_pidgey_condition import update_wild_condition
from regional_bag import RegionalLedger,partition,project,depart
from sidecar_pc import PC,from_native,page,reconcile,validate,SLOTS,EMPTY
from xgba_tardis_shared_potion import durable_write

CAMPAIGN={'heart-soul':'hns','emerald':'ee','firered':'fr','unbound':'ub','odyssey':'od'}
# Pinned H&S combined Bag: confirmed native TM offset 0xaa0, 39 ball
# slots immediately before, then 160 TM and 66 berry slots followed by
# 92 medicine slots. Logical SaveBlock1 extends into the next Flash section.
HNS_MEDICINE=(0xe28,92);HNS_BALLS=(0xa04,39);HNS_ORDINARY=(0x564,236)
EE_BALLS=(0x650,16);FR_BALLS=(0x430,13)
HNS_BERRIES=(0xd20,66);EE_BERRIES=(0x790,46);FR_BERRIES=(0x54c,43)
FR_BERRY_POUCH=365;FR_GOT_BERRY_POUCH=0x847
FIELDS={'hns':{'items':HNS_MEDICINE,'balls':HNS_BALLS,'machines':HNS_TM,'berries':HNS_BERRIES,'ordinary':HNS_ORDINARY},
        'ee':{'items':EE_ITEMS,'balls':EE_BALLS,'machines':EE_TM,'berries':EE_BERRIES},
        'fr':{'items':FR_ITEMS,'balls':FR_BALLS,'machines':FR_TM,'berries':FR_BERRIES}}
PROFILE={'hns':'johto','ee':'hoenn','fr':'firered','ub':'borrius','od':'talrega'}
SCHEMAS={**SCHEMAS,'fr':(FR_LAYOUT,FR_PARTY_COUNT,FR_PARTY)}
def load_profiles():
    result=base_profiles();result['borrius']=Profile('borrius','7aa25bbf568f7cfcf6ee1cf2e9e6ff637350b3d0705c2375cabb6baa7d9739f7',(Rule(13,'item:POTION','single-use'),));result['talrega']=Profile('talrega','44c7e3eafab19c39df7c39d54bafb78a1d9caf7c371244b6f5efb12cfd98d0d0',tuple(Rule(i,semantic,'reusable') for i,semantic in OD_MACHINE_RULES.items())+tuple(Rule(i,semantic,'local',True) for i,semantic in OD_LOCAL_MACHINE_RULES.items()));return result
def require(ok,msg):
    if not ok:raise ValueError(msg)
def read_roster(raw,mode):
    return od_roster(raw) if mode=='od' else ub_roster(raw) if mode=='ub' else fr_roster(raw) if mode=='fr' else modern_read_roster(raw,mode)
def field_spans(slots,field,mode):
    """Map a SaveBlock1 logical item array across authenticated Flash sectors."""
    off,count=field;layout=SCHEMAS[mode][0];end=off+count*4;spans=[]
    for sid in range(1,5):
        begin,length=layout[sid];lo=max(begin,off);hi=min(begin+length,end)
        if lo<hi:spans.append((sid,slots[sid]+lo-begin,hi-lo))
    require(sum(n for _,_,n in spans)==count*4,'Unreviewed native pocket span')
    return spans

def read_pocket(raw,slots,field,mode):
    key=u16(raw,slots[0]+(FR_KEY_OFFSET if mode=='fr' else 0xac))
    data=b''.join(raw[at:at+n] for _,at,n in field_spans(slots,field,mode))
    rows=tuple((i,q^key) for i,q in struct.iter_unpack('<HH',data))
    require(all(bool(i)==bool(q) for i,q in rows),'Malformed native pocket')
    live=tuple((i,q) for i,q in rows if i)
    require(len(set(i for i,q in live))==len(live),'Duplicate native pocket ID')
    if field==FIELDS[mode]['berries']:require(all(q<=999 for i,q in live),'Native berry stack capacity')
    if mode=='hns' and field==HNS_ORDINARY:require(all(q<=999 for i,q in live),'Native ordinary stack capacity')
    return live

def put_pocket(out,slots,field,rows,mode):
    _,count=field;key=u16(out,slots[0]+(FR_KEY_OFFSET if mode=='fr' else 0xac))
    require(len(rows)<=count and len(set(i for i,q in rows))==len(rows) and all(0<i<65536 and 0<q<65536 for i,q in rows),'Native pocket capacity')
    if field==FIELDS[mode]['berries']:require(all(q<=999 for i,q in rows),'Native berry stack capacity')
    if mode=='hns' and field==HNS_ORDINARY:require(all(q<=999 for i,q in rows),'Native ordinary stack capacity')
    data=b''.join(struct.pack('<HH',i,q^key) for i,q in list(rows)+[(0,0)]*(count-len(rows)))
    allowed=set();cursor=0
    for _,at,n in field_spans(slots,field,mode):
        out[at:at+n]=data[cursor:cursor+n];allowed.update(range(at,at+n));cursor+=n
    return allowed

def shared_pocket(rule,mode):
    if rule.semantic.startswith('tm:'):return 'machines'
    require(rule.semantic in SHARED_ITEMS,'Unreviewed shared item pocket')
    if rule.semantic[5:] in ORDINARY and mode=='hns':return 'ordinary'
    return 'berries' if rule.semantic[5:] in BERRIES else 'balls' if rule.semantic[5:] in BALLS else 'items'

def native(raw,mode):
    if mode=="od":
        g,s=od_banks(raw);return g,s,od_machine_rows(raw)
    if mode=="ub":
        g,s=ub_banks(raw);return g,s,ub_pockets(raw)
    layout,count,party=SCHEMAS[mode]; gen,s=checked_sections(raw,layout)
    vals=tuple((k,i,q) for k,f in FIELDS[mode].items() for i,q in read_pocket(raw,s,f,mode))
    profile=load_profiles()[PROFILE[mode]]
    for k,i,q in vals:
        rule=profile.native.get(i)
        if rule is not None and not rule.local:
            require(k==shared_pocket(rule,mode),'Shared item is in the wrong native pocket')
            if rule.semantic[5:] in ORDINARY:require(q<=999,'Native ordinary stack capacity')
    return gen,s,vals
def blank(raw,mode):
    if mode=="fr":fr_roster(raw,blank=True);return
    if mode=="ub":ub_roster(raw,blank=True);return
    layout,count,party=SCHEMAS[mode];_,s=checked_sections(raw,layout);b=s[1]
    st=b''.join(raw[s[i]:s[i]+layout[i][1]] for i in range(5,14))
    require(mode=='ee' and raw[b+count]==0 and len(st)==STORAGE_SIZE and st[0]<BOX_COUNT and not any(st[BOX_START:BOX_END]) and not any(st[FUSION_START:]),'Unreviewed blank destination')
    require(all(raw[b+party+i*100:b+party+(i+1)*100] in (bytes(100),bytes(85)+b'\xff'+bytes(14)) for i in range(6)),'Unreviewed blank party')
def ee_initial_arrival(raw):
    """Reviewed unvisited Emerald native Littleroot phonebox arrival only."""
    blank(raw,'ee');g,s,_=native(raw,'ee');b=s[1]
    flag=EE_FLAGS+EE_FLAG//8;fo=s[1+flag//3968]+flag%3968
    require((g,*struct.unpack_from('<hhbb',raw,b))==(1,2,17,0,9) and not(raw[fo]&(1<<(EE_FLAG%8))), 'Unreviewed empty-party EE initial arrival or already-started story')

def ensure_ee_rescue_capacity(raw,roster):
    # Exact EE source pin FLAG_RESCUED_BIRCH=0x52. Before Birch's rescue,
    # reserve one actual native party slot for the native starter event.
    flag=EE_FLAGS+0x52//8;_,sec=checked_sections(raw,EE_LAYOUT)
    rescued=bool(raw[sec[1+flag//3968]+flag%3968]&(1<<(0x52%8)))
    require(rescued or len(roster.party)<6,'Hoenn Birch rescue needs one free party slot; move a Pokemon to PC before travel')

def initial_blank(raw,replacement,who,mode="ee"):
    if mode=="fr":return write_fr(raw,replacement,who=who)
    if mode=="ub":return write_ub(raw,replacement,who=who)
    blank(raw,'ee');g,s=checked_sections(raw,EE_LAYOUT);z=s[0];b=s[1]
    out=bytearray(raw);out[z:z+8]=who.name;out[z+8]=who.gender;out[z+10:z+14]=who.trainer_id
    if replacement.party:
        out[b+EE_PARTY_COUNT]=len(replacement.party);out[b+EE_PARTY:b+EE_PARTY+600]=b''.join(replacement.party)+bytes(100*(6-len(replacement.party)))
    allow={*range(z,z+9),*range(z+10,z+14),b+EE_PARTY_COUNT,*range(b+EE_PARTY,b+EE_PARTY+600)};changed={0,1}
    data=b''.join(replacement.boxes)
    for i in range(5,14):
        start,length=EE_LAYOUT[i];lo=max(start,BOX_START);hi=min(start+length,BOX_END)
        if lo<hi:
            off=s[i]+lo-start;out[off:off+hi-lo]=data[lo-BOX_START:hi-BOX_START];allow.update(range(off,off+hi-lo));changed.add(i)
    flag=EE_FLAGS+EE_FLAG//8;sid=1+flag//3968;fo=s[sid]+flag%3968
    if replacement.party:
        out[fo]|=1<<(EE_FLAG%8);allow.add(fo);changed.add(sid)
    check_crc(out,s,EE_LAYOUT,changed);check_changes(raw,out,allow,s,changed)
    require(read_roster(out,'ee')==replacement and identity(out,z)==who,'Initial projection readback')
    return bytes(out)
def rewrite_bag(raw,mode,ledger,profiles):
    profile=profiles[PROFILE[mode]];shared,local=project(ledger,profile)
    if mode=="od":
        require(all(k=='machines' and i in OD_LOCAL_MACHINE_RULES and q==1 for k,i,q in local),'Unreviewed Odyssey explicitly local machine rows');return od_write_machines(raw,tuple(shared.native)+tuple((i,q) for k,i,q in local))
    if mode=="ub":
        rows=tuple(local)+tuple(("items",i,q) for i,q in shared.native);return ub_write_pockets(raw,rows)
    rows={k:[] for k in FIELDS[mode]}
    for k,i,q in local:
        require(k in rows,'Unreviewed regional pocket');rows[k].append((i,q))
    for i,q in shared.native:
        r=profile.native[i]; k=shared_pocket(r,mode)
        if r.semantic[5:] in ORDINARY:require(q<=999,'Native ordinary stack capacity')
        rows[k].append((i,q))
    g,s,_=native(raw,mode);out=bytearray(raw);allow=set()
    for k,f in FIELDS[mode].items():allow|=put_pocket(out,s,f,tuple(rows[k]),mode)
    # Native FR tool containers remain local, like ordinary first acquisition.
    # Read once, add only reviewed missing keys, and write once (two containers
    # may be provisioned in the same transaction).
    layout=SCHEMAS[mode][0];changed={sid for field in FIELDS[mode].values() for sid,_,_ in field_spans(s,field,mode)}
    if mode=='fr':
        containers=[]
        if any(profile.native[i].semantic.startswith('tm:') for i,q in shared.native):
            containers.append((FR_TM_CASE,'key:TM_CASE'))
        has_berries=any(profile.native[i].semantic[5:] in BERRIES for i,q in shared.native)
        if has_berries:containers.append((FR_BERRY_POUCH,'key:BERRY_POUCH'))
        if containers:
            keys=read_pocket(raw,s,FR_KEY,mode);new=list(keys)
            for item,semantic in containers:
                owned=[q for i,q in keys if i==item]
                require(not owned or owned==[1],'Unreviewed FR container quantity')
                require(profile.native[item].local and profile.native[item].semantic==semantic,'FR container profile mismatch')
                if not owned:new.append((item,1))
            if tuple(new)!=keys:
                allow|=put_pocket(out,s,FR_KEY,tuple(new),mode)
                changed.update(sid for sid,_,_ in field_spans(s,FR_KEY,mode))
            require(read_pocket(out,s,FR_KEY,mode)==tuple(new),'FR tool container projection readback')
        if has_berries:
            flag=FR_FLAGS+FR_GOT_BERRY_POUCH//8;sid=1+flag//3968;at=s[sid]+flag%3968
            out[at]|=1<<(FR_GOT_BERRY_POUCH%8);allow.add(at);changed.add(sid)
    changed=sorted(changed)
    check_crc(out,s,layout,changed);check_changes(raw,out,allow,s,changed)
    require(native(out,mode)[2]==tuple((k,i,q) for k in rows for i,q in rows[k]),'Bag projection readback')
    return bytes(out)
def encode(pc,bag,dormant,generations):
    return dict(schema=1,pc=dict(party=[x.hex() for x in pc.party],slots=[x.hex() for x in pc.slots],active=pc.active,generation=pc.generation),bag=asdict(bag),dormant=dormant,generations=generations)
def decode_state(doc):
    require(doc['schema']==1,'Unknown sidecar schema')
    p=doc['pc'];b=doc['bag'];pc=PC(tuple(bytes.fromhex(x) for x in p['party']),tuple(bytes.fromhex(x) for x in p['slots']),p['active'],p['generation'])
    bag=RegionalLedger(tuple(tuple(x) for x in b['shared']),tuple((k,tuple(tuple(x) for x in v)) for k,v in b['buckets']),b['active'],b['generation'])
    validate(pc);require(pc.generation==bag.generation and PROFILE[pc.active]==bag.active,'Inconsistent shared owner');return pc,bag
def global_ids(doc):
    pc,_=decode_state(doc);ids=set(validate(pc))
    if 'firered_custody' in doc:
        fid,_,_=fr_validate_custody(doc['firered_custody'])
        require(fid not in ids,'Duplicate canonical FireRed custody')
        ids.add(fid)
    if 'emerald_custody' in doc:
        eid,_,_=ee_validate_custody(doc['emerald_custody']);require(eid not in ids,'Duplicate canonical Hoenn Treecko custody');ids.add(eid)
    if 'firered_wild_custody' in doc:
        wildid,_,_=validate_wild(doc['firered_wild_custody']);require(wildid not in ids,'Duplicate canonical Route1 custody');ids.add(wildid)
    if 'odyssey_custody' in doc:
        records,_=od_validate_custody(doc['odyssey_custody'])
        if 'wild' in doc['odyssey_custody']:
            records=(*records,bytes.fromhex(doc['odyssey_custody']['wild']['record']))
        for rec in records:
            ident=od_id(rec)
            require(ident not in ids,'Duplicate canonical Odyssey custody')
            ids.add(ident)
    return frozenset(ids)
def strip_od_pidgey(roster,original,marked):
    if marked:
        require(original is not None,'Missing authoritative Odyssey Pidgey custody')
        stripped,pos,condition,boxed=od_pidgey_split(roster,original)
        return stripped,condition,pos if boxed else None
    require(not any(struct.unpack_from('<II',m)==PIDGEY_ID
                    for m in (*roster.party,*roster.boxes) if m!=EMPTY),
            'Unmarked native FR Odyssey Pidgey projection')
    return roster,None,None

def upgrade_ordinary_buckets(bag, profiles):
    """Lift previously local FR/EE ordinary items without duplicating active stock.

    Active stock is counted from its authenticated native pocket by depart().
    Dormant stock was independently owned, so add it only *after* departure.
    """
    buckets=[]; extra={}
    require(len(dict(bag.buckets))==len(bag.buckets),'Duplicate legacy regional bucket')
    for name,rows in bag.buckets:
        require(name in profiles,'Unknown legacy region')
        profile=profiles[name]; retained=[]
        old=Profile(profile.name,profile.pin,tuple(r for r in profile.rules if r.semantic[5:] not in ORDINARY))
        shared,validated=partition(old,rows)
        require(not shared and validated==rows,'Invalid legacy local inventory')
        for k,i,q in rows:
            rule=profile.native.get(i)
            if rule is not None and rule.semantic[5:] in ORDINARY and not rule.local:
                require(name in ('firered','hoenn') and k=='items' and 0<q<=999,
                        'Invalid legacy ordinary item custody')
                if name!=bag.active:
                    extra[rule.key]=extra.get(rule.key,0)+q
            else:retained.append((k,i,q))
        buckets.append((name,tuple(retained)))
    return RegionalLedger(bag.shared,tuple(buckets),bag.active,bag.generation),extra

def merge_ordinary(ledger, extra):
    rows=_ledger(ledger.shared)
    for key,q in extra.items():rows[key]=rows.get(key,0)+q
    result=_ledger_rows(rows);_ledger(result)
    return RegionalLedger(result,ledger.buckets,ledger.active,ledger.generation)

def stage(doc,source_name,target_name,generation,source,target,*,ub_story_gate=False):
    """Returns new destination Flash and new sidecar; mutates no inputs."""
    a,b=CAMPAIGN[source_name],CAMPAIGN[target_name];require(a!=b,'Same world')
    if ub_story_gate:
        from xgba_tardis_ub_story_gate import escape_checkpoint
        for mode,raw in ((a,source),(b,target)):
            if mode=='ub':escape_checkpoint(raw)
    g,ss,slots=native(source,a);t,ts,target_slots=native(target,b);actual=read_roster(source,a)
    new_ordinary=doc is None or doc.get('ordinary_catalog')==23
    ordinary_extra={}
    if doc is not None:
        require(doc.get('ordinary_catalog') in (None,23),'Unknown ordinary item catalog')
        marker=doc.get('ordinary_pockets',[])
        require(isinstance(marker,list) and marker in ([],['hns']),'Invalid ordinary pocket coverage marker')
        marker=doc.get('berry_pockets',[])
        require(isinstance(marker,list) and all(type(x) is str and x in FIELDS for x in marker) and len(set(marker))==len(marker),'Invalid berry pocket coverage marker')
        global_ids(doc)
    local_odyssey=copy.deepcopy(doc.get('odyssey_custody')) if doc else None
    fr_pidgey_marked=doc is not None and 'odyssey_pidgey_fr_projection' in doc
    if fr_pidgey_marked:
        require(doc['odyssey_pidgey_fr_projection'] is True and 'fr' in doc['generations']
                and local_odyssey is not None and 'wild' in local_odyssey,
                'Malformed Odyssey Pidgey FR projection marker')
    if local_odyssey is not None and 'fr_box_slot' in local_odyssey.get('wild',{}):
        require(fr_pidgey_marked and a!='od','Unmarked or impossible FireRed PC custody')
    if a=='od':
        require(local_odyssey is not None,'Missing native Odyssey custody');actual=od_split(actual,local_odyssey)
        if 'wild' in local_odyssey:
            require(('machines',328,1) in slots,'Odyssey Coastal Road Aerial Ace entitlement absent')
    od_pidgey_original=(bytes.fromhex(local_odyssey['wild']['record'])
                        if local_odyssey is not None and 'wild' in local_odyssey else None)
    if a=='fr':
        actual,condition,box_slot=strip_od_pidgey(actual,od_pidgey_original,fr_pidgey_marked)
        if condition is not None:
            # A fainted projected member is retained, never revived or dropped.
            # Refuse impossible travel if it leaves no battle-ready companion.
            require((box_slot is None and condition['hp']>0) or any(u16(m,86)>0 for m in actual.party),
                    'Fainted or boxed Odyssey Pidgey requires a conscious companion')
            update_wild_condition(local_odyssey['wild'],condition)
            if box_slot is None:local_odyssey['wild'].pop('fr_box_slot',None)
            else:local_odyssey['wild']['fr_box_slot']=box_slot
    profiles=load_profiles();pa,pb=profiles[PROFILE[a]],profiles[PROFILE[b]]
    who=identity(source,ss[0])
    local_fr=doc.get('firered_custody') if doc else None
    local_wild=doc.get('firered_wild_custody') if doc else None
    local_ee=doc.get('emerald_custody') if doc else None
    if a=='ee':actual,local_ee=ee_split(actual,local_ee,who)
    if a=='fr' or (a=='hns' and local_wild is not None):actual,local_wild=wild_split(actual,local_wild,who,a)
    if a=='fr':actual,local_fr=fr_split(actual,local_fr,who)
    if a in ('hns','ee','ub','od') and local_fr is not None:actual,local_fr=fr_split(actual,local_fr,who,mode=a,native_tm=tuple(i for k,i,q in slots if k=='machines' and q==1) if a=='od' else ())
    if doc is None:
        require(a=='hns' and generation==1,'First authoritative owner must be Johto')
        pc=from_native(actual);shared,local=partition(pa,slots)
        target_shared,target_local=partition(pb,target_slots);require(not target_shared,'First destination already owns shared items')
        bag=RegionalLedger(shared,tuple(sorted(((pa.name,local),(pb.name,target_local)))),pa.name,1)
        (None if b=='od' else blank(target,b));dormant={};gens={a:g,b:t}
    else:
        pc,bag=decode_state(doc);dormant=dict(doc['dormant']);gens=dict(doc['generations'])
        if not new_ordinary:
            require(not any(semantic[5:] in ORDINARY for semantic,_,_ in bag.shared),'Legacy catalog already contains shared ordinary items')
            bag,ordinary_extra=upgrade_ordinary_buckets(bag,profiles)
        require(pc.active==a and pc.generation==generation,'Stale route generation or owner')
        require(g>=gens[a],'Stale active Flash')
        if od_pidgey_original is not None and a!='od':
            require(('machines',328,1) in dict(bag.buckets).get('talrega',()),
                    'Missing escrowed Odyssey Aerial Ace entitlement')
        if b in gens:
            require(t==gens[b] and digest(target)==dormant.get(b),'Stale or modified dormant Flash')
            require(b in doc.get('berry_pockets',()) or not any(k=='berries' for k,_,_ in target_slots),'Legacy dormant berry pocket needs migration; refusing to overwrite')
            require(identity(target,ts[0])==who,'Trainer identity mismatch')
            # Old H&S ordinary pocket was never captured. The dormant Flash
            # digest above authenticates it; admit its exact stock once.
            if b=='hns' and 'hns' not in doc.get('ordinary_pockets',()):
                new_shared,new_local=partition(pb,tuple(row for row in target_slots if row[0]=='ordinary'))
                for semantic,policy,q in new_shared:
                    require(semantic[5:] in ORDINARY,'Invalid legacy ordinary pocket semantic')
                    ordinary_extra[(semantic,policy)]=ordinary_extra.get((semantic,policy),0)+q
                buckets=dict(bag.buckets)
                require(not any(k=='ordinary' for k,_,_ in buckets.get(pb.name,())), 'Duplicate legacy ordinary pocket custody')
                buckets[pb.name]=tuple(sorted((*buckets.get(pb.name,()),*new_local)))
                bag=RegionalLedger(bag.shared,tuple(sorted(buckets.items())),bag.active,bag.generation)
        else:
            if b!='od':blank(target,b)
            target_shared,target_local=partition(pb,target_slots);require(not target_shared,'Unvisited region already owns shared items')
            buckets=dict(bag.buckets);buckets[pb.name]=target_local
            bag=RegionalLedger(bag.shared,tuple(sorted(buckets.items())),bag.active,bag.generation)
    if not pc.party and b=='ee' and (doc is None or b not in doc['generations']):ee_initial_arrival(target)
    safe_empty=a in ('hns','fr','ub','ee') and b in ('hns','fr','ub','ee') and (b in ('hns','fr') or (local_fr is None and local_wild is None and local_odyssey is None))
    sole_fr=local_fr is not None and not local_fr.get('boxed',False) and a in ('hns','fr','ee','ub','od') and b in ('hns','fr','ee','ub','od') and local_wild is None
    sole_ee=local_ee is not None and not local_ee.get('boxed',False) and b=='ee'
    require(pc.party or safe_empty or sole_fr or sole_ee,"Initial empty-party travel requires reviewed arrivals and no hidden sole local custody")
    nextpc=reconcile(pc,page(pc,0),actual,next_campaign=b);nextbag=depart(bag,pa,slots,generation,pb)
    if ordinary_extra:nextbag=merge_ordinary(nextbag,ordinary_extra)
    dest_roster=page(nextpc,0).native
    if local_fr is not None:
        fid,_,_=fr_validate_custody(local_fr)
        require(fid not in validate(nextpc),'Duplicate canonical FireRed custody')
    if b=='fr':
        prior,_,prior_box=strip_od_pidgey(read_roster(target,b),od_pidgey_original,fr_pidgey_marked)
        if fr_pidgey_marked:
            require(prior_box==local_odyssey['wild'].get('fr_box_slot'),'Dormant FireRed Pidgey PC placement differs')
    if b=='fr' and local_fr is not None:
        if doc and doc.get('firered_wild_custody') is not None:
            prior,_=wild_split(prior,doc['firered_wild_custody'],who,'fr')
        _,stored=fr_split(prior,local_fr,who)
        require(fr_validate_custody(stored)[0]==fr_validate_custody(local_fr)[0],'Stale native FireRed custody identity')
        dest_roster=fr_with_local(dest_roster,local_fr)
    if b in ('hns','ee','ub','od') and local_fr is not None:dest_roster=fr_with_local(dest_roster,local_fr,mode=b)
    if b in ('fr','hns') and local_wild is not None:dest_roster=wild_project(dest_roster,local_wild,b)
    if local_ee is not None:
        eid,_,_=ee_validate_custody(local_ee);require(eid not in validate(nextpc),'Duplicate canonical Hoenn Treecko custody')
        if b=='ee':dest_roster=ee_with_local(dest_roster,local_ee)
        else:require(dest_roster.party,'Hoenn Treecko held in lossless source escrow; no compatible party member')
    if b=='fr' and od_pidgey_original is not None:
        dest_roster=od_pidgey_project(dest_roster,od_pidgey_original,condition=local_odyssey['wild'].get('condition'),box_slot=local_odyssey['wild'].get('fr_box_slot'))
        require(any(u16(m,86)>0 for m in dest_roster.party),'No conscious FireRed party for travel')
        fr_pidgey_marked=True
    if b=='ee':ensure_ee_rescue_capacity(target,dest_roster)
    if b=='od':
        require(local_odyssey is None or 'fr_box_slot' not in local_odyssey.get('wild',{}),
                'Withdraw Pidgey from the FireRed PC before returning to Odyssey')
        require(dest_roster.party,'No compatible Odyssey party; travel refused without exposing local custody')
        if local_odyssey is None:local_odyssey=od_custody(target,dest_roster)
        else:
            prior_local=copy.deepcopy(local_odyssey);od_split(read_roster(target,b),prior_local)
            # The dormant Flash was digest-checked above. Its older Pidgey
            # condition is permitted to differ from the current active owner;
            # anchoring/identity, native local pair and placement must match.
            compare_current=copy.deepcopy(local_odyssey)
            for snapshot in (prior_local,compare_current):
                if 'wild' in snapshot:snapshot['wild'].pop('condition',None)
            require(prior_local==compare_current,'Dormant Odyssey local native custody differs')
        dest_roster=od_with_local(dest_roster,local_odyssey)
        projected=od_write(target,dest_roster,who=who if doc is None or b not in gens else None)
    elif doc is None or b not in gens:
        projected=initial_blank(target,dest_roster,who,b)
    else:
        projected=write_fr(target,dest_roster) if b=="fr" else write_ub(target,dest_roster) if b=="ub" else modern_write_roster(target,b,read_roster(target,b),dest_roster)
    if b=='fr':
        from xgba_tardis_fr_avatar_save import retarget,first_phonebox,FR_ARRIVAL
        projected=retarget(target,projected)
        if (doc is None or b not in gens) and digest(target)==FR_ARRIVAL:projected=first_phonebox(target,projected)
    if b=='hns' and local_fr is not None and not read_roster(target,b).party and dest_roster.party:
        # Original H&S embedded SB1 flag table and exact native first-starter
        # menu unlock. Only activate the party UI when a real foreign owned
        # party first arrives; do not advance local Elm/story event flags.
        _,ss=checked_sections(projected,EXPECTED_TABLE)
        flag=ss[2]+0x198c+0x0890//8-EXPECTED_TABLE[2][0]
        prior=projected;buf=bytearray(prior);buf[flag]|=1
        check_crc(buf,ss,EXPECTED_TABLE,[2]);check_changes(prior,buf,{flag},ss,[2]);projected=bytes(buf)
    projected=rewrite_bag(projected,b,nextbag,profiles)
    if ub_story_gate and b=='ub':require(escape_checkpoint(projected)==escape_checkpoint(target),'Unbound local escape progression changed')
    require(read_roster(projected,b)==dest_roster and identity(projected,ts[0])==who and native(projected,b)[0]==t,'Destination readback failed')
    dormant[a]=digest(source);dormant.pop(b,None);gens[a]=g;gens[b]=t
    updated=encode(nextpc,nextbag,dormant,gens)
    updated['ordinary_catalog']=23
    updated['ordinary_pockets']=sorted(set((doc or {}).get('ordinary_pockets',()))|({a,b}&{'hns'}))
    updated['berry_pockets']=sorted(set((doc or {}).get('berry_pockets',()))|({a,b}&set(FIELDS)))
    if local_odyssey is not None:updated['odyssey_custody']=local_odyssey
    if fr_pidgey_marked:updated['odyssey_pidgey_fr_projection']=True
    if local_fr is not None:updated['firered_custody']=local_fr
    if local_ee is not None:updated['emerald_custody']=local_ee
    if local_wild is not None:updated['firered_wild_custody']=local_wild
    global_ids(updated)
    return projected,updated

if __name__=='__main__':
    try:
        args=sys.argv[1:]
        if len(args)==8 and args[0]=='--pair-bag-initialize':
            from xgba_tardis_pair_bag_live import initialize_combined
            _,g,r,active,gd,rd,generation,state=args
            ledger=initialize_combined(*(Path(p).read_bytes() for p in (g,r,active,gd,rd)),int(generation))
            durable_write(Path(state),(json.dumps(ledger,separators=(',',':'))+'\n').encode())
            sys.exit(0)
        if len(args)==14 and args[0]=='--pair-bag-stage':
            from xgba_tardis_pair_bag_live import decode_state,pair_stage,encode_state,project,region
            _,s,t,generation,state,source,target,sd,td,ss,ts,out,candidate,plan=args
            doc,bag=decode_state(json.loads(Path(state).read_text()))
            result,party,regional,live=pair_stage(doc,bag,s,t,int(generation),*(Path(p).read_bytes() for p in (source,target,sd,td,ss,ts)),portal=True)
            durable_write(Path(out),result)
            durable_write(Path(candidate),(json.dumps(encode_state(party,regional),separators=(',',':'))+'\n').encode())
            durable_write(Path(plan),live.encode())
            projected=project(regional,region(t).PROFILE)[0]
            print('SHARED PAIR BAG verified generation='+str(regional.generation)+' shared='+repr(regional.shared)+' escrow='+repr(projected.escrow),flush=True)
            sys.exit(0)
        if len(args)==16 and args[0]=='--mixed-od-initialize':
            from xgba_tardis_mixed_od import initialize_od
            _,g,r,f,h,e,u,o,progress,projected,projected_hns,projected_ee,projected_ub,projected_od,generation,state=args
            ef,eh,ee,eu,eo,ledger=initialize_od(*(Path(p).read_bytes() for p in (g,r,f,h,e,u,o,progress)),int(generation))
            if any(v!=Path(p).read_bytes() for v,p in ((ef,projected),(eh,projected_hns),(ee,projected_ee),(eu,projected_ub),(eo,projected_od))):raise ValueError('mixed native Odyssey prewarm projection drift')
            durable_write(Path(state),(json.dumps(ledger,separators=(',',':'))+'\n').encode())
            sys.exit(0)
        if len(args)==14 and args[0]=='--mixed-ub-initialize':
            from xgba_tardis_mixed_ub import initialize_ub
            _,g,r,f,h,e,u,progress,projected,projected_hns,projected_ee,projected_ub,generation,state=args
            ef,eh,ee,eu,ledger=initialize_ub(*(Path(p).read_bytes() for p in (g,r,f,h,e,u,progress)),int(generation))
            if any(v!=Path(p).read_bytes() for v,p in ((ef,projected),(eh,projected_hns),(ee,projected_ee),(eu,projected_ub))):raise ValueError('mixed native Unbound prewarm projection drift')
            durable_write(Path(state),(json.dumps(ledger,separators=(',',':'))+'\n').encode())
            sys.exit(0)
        if len(args)==12 and args[0]=='--mixed-ee-initialize':
            from xgba_tardis_mixed_ee import initialize_ee
            _,g,r,f,h,e,progress,projected,projected_hns,projected_ee,generation,state=args
            expected_fr,expected_hns,expected_ee,ledger=initialize_ee(*(Path(p).read_bytes() for p in (g,r,f,h,e,progress)),int(generation))
            if any(v!=Path(p).read_bytes() for v,p in ((expected_fr,projected),(expected_hns,projected_hns),(expected_ee,projected_ee))):raise ValueError('mixed native Hoenn prewarm projection drift')
            durable_write(Path(state),(json.dumps(ledger,separators=(',',':'))+'\n').encode())
            sys.exit(0)
        if len(args)==10 and args[0]=='--mixed-hns-initialize':
            from xgba_tardis_mixed_hns import initialize_hns
            _,g,r,f,h,progress,projected,projected_hns,generation,state=args
            expected_fr,expected_hns,ledger=initialize_hns(*(Path(p).read_bytes() for p in (g,r,f,h,progress)),int(generation))
            if expected_fr!=Path(projected).read_bytes() or expected_hns!=Path(projected_hns).read_bytes():raise ValueError('mixed native prewarm projection drift')
            durable_write(Path(state),(json.dumps(ledger,separators=(',',':'))+'\n').encode())
            sys.exit(0)
        if len(args)==8 and args[0]=='--mixed-initialize':
            from xgba_tardis_mixed_fr import initialize_mixed
            _,g,r,f,progress,projected,generation,state=args
            expected,ledger=initialize_mixed(*(Path(p).read_bytes() for p in (g,r,f,progress)),int(generation))
            if expected!=Path(projected).read_bytes():raise ValueError('mixed native FR prewarm projection drift')
            durable_write(Path(state),(json.dumps(ledger,separators=(',',':'))+'\n').encode())
            sys.exit(0)
        if len(args)==6 and args[0]=='--pair-initialize':
            from xgba_tardis_pair_ledger import initialize
            _,g,r,active,generation,state=args
            ledger=initialize(Path(g).read_bytes(),Path(r).read_bytes(),active,int(generation))
            durable_write(Path(state),(json.dumps(ledger,separators=(',',':'))+'\n').encode())
            sys.exit(0)
        ub_story_gate=len(args)==9 and args[-1]=='--ub-story-gate'
        state,source_name,target_name,generation,source,target,out,candidate=args[:8] if ub_story_gate else args
        path=Path(state);doc=json.loads(path.read_text()) if path.exists() else None
        if doc and doc.get('schema')=='xgba-pair-plus-fr-custody-v1':
            from xgba_tardis_mixed_fr import mixed_stage
            if ub_story_gate!=('unbound' in (source_name,target_name)):raise ValueError('invalid mixed Unbound gate request')
            if doc.get('od'):
                from xgba_tardis_mixed_od import od_stage
                mixed_stage=od_stage
            elif doc.get('ub'):
                from xgba_tardis_mixed_ub import ub_stage
                mixed_stage=ub_stage
            elif ub_story_gate:raise ValueError('unsupported mixed Unbound flag')
            elif doc.get('ee'):
                from xgba_tardis_mixed_ee import ee_stage
                mixed_stage=ee_stage
            elif doc.get('hns'):
                from xgba_tardis_mixed_hns import hns_stage
                mixed_stage=hns_stage
            projected,updated=mixed_stage(doc,source_name,target_name,int(generation),Path(source).read_bytes(),Path(target).read_bytes())
            durable_write(Path(out),projected)
            durable_write(Path(candidate),(json.dumps(updated,separators=(',',':'))+'\n').encode())
            print('SHARED MIXED verified generation='+str(updated['generation'])+
                  ('; Ghost Rowlet held in explicit non-playable custody' if updated['custody'] else '; no withheld record'),flush=True)
            sys.exit(0)
        if {source_name,target_name}=={'ghost-grey','radical-red'}:
            if ub_story_gate:raise ValueError('Unsupported Unbound flag for reviewed pair bridge')
            from xgba_tardis_pair_ledger import cli as pair_cli
            pair_cli(args)
            sys.exit(0)
        projected,updated=stage(doc,source_name,target_name,int(generation),Path(source).read_bytes(),Path(target).read_bytes(),ub_story_gate=ub_story_gate)
        durable_write(Path(out),projected);durable_write(Path(candidate),(json.dumps(updated,separators=(',',':'))+'\n').encode())
        if target_name=="firered":
            pc,_=decode_state(updated);escrow=sum(not fr_eligible(m) for m in (*pc.party,*pc.slots[:420]) if m!=EMPTY);print("SHARED FR escrowed incompatible records="+str(escrow),flush=True)
        if target_name=='odyssey':print('SHARED OD unsupported Potion/other items stay in canonical escrow; local Medica is not equivalent.',flush=True)
        if target_name!='emerald' and 'emerald_custody' in updated:
            print('SHARED EE Treecko is in lossless Hoenn custody: destination move/record compatibility unreviewed; Leafage is preserved.',flush=True)
        if target_name=="unbound":
            pc,bag=decode_state(updated);escrow=sum(not ub_eligible(m) for m in pc.party)+sum(m!=EMPTY and (i>=UB_BOX_SLOTS or not ub_eligible(m)) for i,m in enumerate(pc.slots));print("SHARED UB canonical escrowed records="+str(escrow)+" and incompatible machine policies remain shared escrow",flush=True)
    except (ValueError,KeyError,TypeError,OSError,IndexError) as exc:
        print('SHARED REFUSED:',exc,file=sys.stderr);sys.exit(2)
