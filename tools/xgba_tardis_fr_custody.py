"""Reviewed native Pallet starter custody with exact FR, H&S and EE projection.

Canonical source is the untouched native Kanto raw100 record, including
original actual met game/map/level. EE projection uses its exact Pallet map section 88 and native modern
Poké Ball / Grass tera fields. Other worlds remain unreviewed.
"""
from xgba_tardis_hoenn_roster import Roster,unpack_record,pack_record,u16,u32,put16,common_chars
from xgba_tardis_fr_roster import fr_id
import struct
EMPTY=bytes(80)
# Native observed Odyssey level10 Mega Drain. Full PP only: different engines
# use different maxima. Canonical original FR encoding remains FR-native PP.
MEGA_FULL={'fr':10,'hns':25,'ee':15,'ub':15,'od':15}
GIGA_FULL={'fr':5,'hns':25,'ee':10,'ub':10,'od':10}
BULLET_FULL={k:30 for k in MEGA_FULL}

def starter_moves(a,mode,lv):
    moves=struct.unpack_from('<4H',a)
    if moves not in ((33,45,0,0),(33,45,72,0),(33,45,72,77),(33,45,202,77),(33,45,331,77)) or a[8]>35 or a[9]>40 or (moves[3]==77 and (lv<15 or a[11]>35)) or (not moves[3] and a[11]) or (moves[2]==72 and (lv<10 or a[10]!=MEGA_FULL[mode])) or (moves[2]==202 and (lv<15 or a[10]!=GIGA_FULL[mode])) or (moves[2]==331 and (lv<15 or a[10]>BULLET_FULL[mode])) or (not moves[2] and a[10]):
        raise ValueError('Unreviewed starter moves or depleted cross-engine differing PP')
    return moves

def starter_pp(a,source,dest,lv):
    moves=starter_moves(a,source,lv)
    if moves[2] not in (72,202):return a
    q=bytearray(a);q[10]=(MEGA_FULL if moves[2]==72 else GIGA_FULL)[dest];return bytes(q)
HNS_PALLET_MET=20;HNS_GRASS_TERA=13;EE_PALLET_MET=88

def starter_id(raw,who=None):
    if len(raw) not in (80,100):raise ValueError('Unreviewed acquired starter record size')
    pid,ot,b=unpack_record(raw if len(raw)==100 else raw+bytes(20));g,a,e,m=(b[k] for k in 'GAEM')
    common_chars(raw[8:18]);common_chars(raw[20:27])
    if (raw[18],raw[19],u16(raw,30),u16(g,0),u16(g,2),u16(g,10),m[1],u16(m,2)&0x7fff,u32(m,4)>>30)!=(2,2,0,1,0,0,88,5|(4<<7)|(4<<11),0):
        raise ValueError('Unreviewed native Pallet starter metadata')
    starter_moves(a,'fr',raw[84] if len(raw)==100 else 0)
    if g[8] or u32(m,8) or raw[27]&0xf0:
        raise ValueError('Unreviewed acquired starter moves/metadata')
    if len(raw)==100 and (u32(raw,80) or not 5<=raw[84]<=100 or raw[85]!=255 or not u16(raw,88) or u16(raw,86)>u16(raw,88)):
        raise ValueError('Unreviewed acquired starter condition')
    if who is not None and (ot!=int.from_bytes(who.trainer_id,'little') or raw[20:27]!=who.name[:7] or u16(m,2)>>15!=who.gender):
        raise ValueError('Acquired starter OT does not match active human')
    return pid,ot

def expanded_project(raw,pallet_met):
    starter_id(raw)
    _,_,blocks=unpack_record(raw if len(raw)==100 else raw+bytes(20))
    g,m,header=bytearray(blocks['G']),bytearray(blocks['M']),bytearray(raw[:32])
    put16(g,0,1|(HNS_GRASS_TERA<<11));put16(g,10,1) # actual H&S Grass tera, native Poké Ball
    m[1]=pallet_met;put16(m,2,u16(m,2)&~0x7800)
    if len(raw)==100:put16(header,30,u16(raw,88)-u16(raw,86))
    return pack_record(header,dict(G=bytes(g),A=starter_pp(blocks['A'],'fr','hns' if pallet_met==HNS_PALLET_MET else 'ee',raw[84] if len(raw)==100 else 0),E=blocks['E'],M=bytes(m)),raw[80:])

def hns_project(raw):return expanded_project(raw,HNS_PALLET_MET)
def ee_project(raw):return expanded_project(raw,EE_PALLET_MET)

def ee_restore(original,actual,who):
    """Invert the exact modern fields, preserving source-native ownership.

    Allow explicit native HP/stat/PP/XP/EV/friendship changes only if the
    result still fits the reviewed vanilla starter schema and roundtrips
    byte-for-byte back to this EE record. No item, move, nature, ability,
    evolution, origin or new metadata changes are silently discarded.
    """
    starter_id(original,who)
    expected=ee_project(original)
    if len(actual)==80:
        if expected[:80]!=actual:raise ValueError('Unreviewed EE boxed starter mutation')
        return original
    if len(actual)!=100:raise ValueError('Unreviewed EE custody record size')
    if actual==expected:return original
    if actual[:28]!=expected[:28]:raise ValueError('Unreviewed EE trainer/nickname/identity mutation')
    from xgba_tardis_hoenn_roster import validate_mon
    validate_mon(actual,allow_ee_pallet=True)
    _,_,before=unpack_record(original);_,_,after=unpack_record(actual)
    g=bytearray(before['G']);xp=u32(after['G'],4)
    if xp>>21 or xp<u32(before['G'],4):raise ValueError('Unsupported EE starter XP or extended nickname mutation')
    struct.pack_into('<I',g,4,xp);g[9]=after['G'][9]
    if after['A'][:8]!=before['A'][:8] or after['E'][6:]!=before['E'][6:] or any(x<y for x,y in zip(after['E'][:6],before['E'][:6])) or sum(after['E'][:6])>510:
        raise ValueError('Unreviewed EE starter moves/condition/EV mutation')
    if actual[84]<original[84] or any(not n for n in struct.unpack_from('<6H',actual,88)):
        raise ValueError('Unreviewed EE starter stat mutation')
    canonical=pack_record(original[:32],dict(G=bytes(g),A=starter_pp(after['A'],'ee','fr',actual[84]),E=after['E'],M=before['M']),actual[80:])
    starter_id(canonical,who)
    if ee_project(canonical)!=actual:raise ValueError('Unreviewed EE starter provenance or expanded metadata mutation')
    return canonical

def hns_restore(original,actual,who):
    # Walking in native Johto can increase friendship even without battle.
    # Preserve that one semantic byte; re-encode canonical FR provenance and
    # compare the complete exact H&S projection to reject any other mutation.
    starter_id(original,who)
    expected=hns_project(original)
    if len(actual)==80:
        if expected[:80]!=actual:raise ValueError('Unreviewed H&S boxed starter mutation')
        return original
    if len(actual)!=100:raise ValueError('Unreviewed H&S starter record size')
    if expected==actual:return original
    _,_,before=unpack_record(original);_,_,after=unpack_record(actual)
    g=bytearray(before['G']);friendship=after['G'][9]
    if friendship<g[9]:raise ValueError('Unreviewed H&S friendship decrease')
    g[9]=friendship
    canonical=pack_record(original[:32],dict(G=bytes(g),A=before['A'],E=before['E'],M=before['M']),original[80:])
    starter_id(canonical,who)
    if hns_project(canonical)!=actual:raise ValueError('Unreviewed H&S starter mutation')
    return canonical

def owned_id(raw):
    try:return fr_id(raw)
    except ValueError:
        try:return starter_id(raw)
        except ValueError:
            from xgba_tardis_fr_wild_custody import wild_id
            try:return wild_id(raw)
            except ValueError:
                from xgba_tardis_odyssey_pidgey_projection import fr_id as od_pidgey_id
                return od_pidgey_id(raw)

def validate_custody(c):
    if not isinstance(c,dict) or set(c) not in (set(('origin','record','position')),set(('origin','record','position','boxed'))) or c['origin']!='firered:pallet:starter' or type(c['position']) is not int or ('boxed' in c and c['boxed'] is not True) or not 0<=c['position']<(420 if c.get('boxed',False) else 6):
        raise ValueError('Malformed FireRed custody')
    raw=bytes.fromhex(c['record'])
    if len(raw)!=100:raise ValueError('Custody requires full original record')
    return starter_id(raw),raw,c['position']

def split_native(r,c,who,mode='fr',*,native_tm=()):
    local=[];common=[];boxes=list(r.boxes)
    prior,original,_=validate_custody(c) if c is not None else (None,None,None)
    def examine(i,m,boxed):
        if mode=='fr':
            try:fr_id(m);return False
            except ValueError:
                mid=starter_id(m,who)
                if boxed:
                    if original is None or original[:80]!=m:raise ValueError('Unreviewed native FireRed boxed acquisition or mutation')
                    raw=original
                else:raw=m
        elif mode in ('hns','ee','ub','od'):
            mid=struct.unpack_from('<II',m)
            if prior is None or mid!=prior:return False
            if mode=='ub':
                from xgba_tardis_ub_fr_custody import ub_restore_fr_starter
                raw=ub_restore_fr_starter(original,m,who)
            elif mode=='od':
                from xgba_tardis_odyssey_fr_custody import od_restore_fr_starter
                raw=od_restore_fr_starter(original,m,who,native_tm=native_tm)
            else:raw=(hns_restore if mode=='hns' else ee_restore)(original,m,who)
        else:raise ValueError('Unsupported custody projection')
        if prior is not None and mid!=prior:raise ValueError('Changed native custody identity')
        row=dict(origin='firered:pallet:starter',record=raw.hex(),position=i)
        if boxed:row['boxed']=True
        local.append(row);return True
    for i,m in enumerate(r.party):
        if not examine(i,m,False):common.append(m)
    for i,m in enumerate(boxes):
        if m!=EMPTY and examine(i,m,True):boxes[i]=EMPTY
    if len(local)>1:raise ValueError('Duplicate native Pallet starter')
    if not local:
        if c is not None:raise ValueError('Missing canonical native Pallet starter')
        return r,None
    if not common and any(x!=EMPTY for x in boxes):raise ValueError('No reviewed common party; retain native acquisition')
    return Roster(tuple(common),tuple(boxes)),local[0]

def with_local(r,c,mode='fr'):
    if c is None:return r
    ident,raw,pos=validate_custody(c)
    if ident in {struct.unpack_from('<II',x) for x in (*r.party,*r.boxes) if x!=EMPTY}:raise ValueError('Duplicate FireRed custody')
    if mode=='hns':raw=hns_project(raw)
    elif mode=='ee':raw=ee_project(raw)
    elif mode=='ub':
        from xgba_tardis_ub_fr_custody import ub_project_fr_starter
        if c.get('boxed',False):raise ValueError('Unreviewed Unbound boxed Pallet starter')
        raw=ub_project_fr_starter(raw)
    elif mode=='od':
        from xgba_tardis_odyssey_fr_custody import od_project_fr_starter
        if c.get('boxed',False):raise ValueError('Unreviewed Odyssey boxed Pallet starter')
        raw=od_project_fr_starter(raw)
    elif mode!='fr':raise ValueError('Unsupported custody projection')
    if c.get('boxed',False):
        boxes=list(r.boxes)
        if boxes[pos]!=EMPTY:raise ValueError('Native custody slot occupied; no implicit replacement')
        boxes[pos]=raw[:80]
        return Roster(r.party,tuple(boxes))
    if len(r.party)>=6 or pos>len(r.party):raise ValueError('Native party capacity for custody; no implicit deletion')
    party=list(r.party);party.insert(pos,raw)
    return Roster(tuple(party),r.boxes)
