"""Exact reviewed EE Route101 Treecko, native origin custody and lossless escrow.

EE pin 79dd4369; gen9 learnset has Leafage 633 before level5, absent in
stock FR. Never strip or replace that move just to make the projection fit.
Until another world's exact schema and native behavior is reviewed, the full
100-byte source record is held in canonical custody outside that world.
"""
from xgba_tardis_hoenn_roster import Roster,unpack_record,u16,u32,common_chars
import struct
EMPTY=bytes(80)
ROUTE101=16
MOVES=(1,43,633,0)
PP=(35,30,40,0)

def treecko_id(raw,who=None):
    if len(raw) not in (80,100):raise ValueError('Unreviewed Hoenn Treecko record size')
    pid,ot,bl=unpack_record(raw if len(raw)==100 else raw+bytes(20));g,a,e,m=(bl[k] for k in 'GAEM')
    common_chars(raw[8:18]);common_chars(raw[20:27])
    if (raw[18],raw[19],u16(raw,30)&0xc000,u16(g,0),u16(g,2),u16(g,10)&63,m[0],m[1],u16(m,2)&0x7fff,u32(m,4)>>30,u32(m,8))!=(2,2,0,252|13<<11,0,1,0,ROUTE101,5|3<<7,0,0):
        raise ValueError('Unreviewed Hoenn Treecko origin/ability/item/metadata')
    # Exact observed native short-name padding in nickname12 is 3;
    # preserve every bit (do not normalize it to an absent extension).
    if u16(g,10) not in (0x0001,0x00c1):raise ValueError('Unreviewed Hoenn Treecko nickname extension or ball metadata')
    if raw[27]&0xf0 or g[8] or u32(g,4)>>21 or struct.unpack_from('<4H',a)!=MOVES or any(v>lim for v,lim in zip(a[8:],PP)) or sum(e[:6])>510 or any(v>252 for v in e[:6]) or any(e[6:]):
        raise ValueError('Unreviewed Hoenn Treecko moves/PP/EV/metadata')
    if len(raw)==100:
        hp,mhp,*stats=struct.unpack_from('<7H',raw,86)
        if u32(raw,80) or not 5<=raw[84]<=100 or raw[85]!=255 or not mhp or hp>mhp or u16(raw,30)!=mhp-hp or any(not n for n in stats):raise ValueError('Unreviewed Hoenn Treecko condition')
    if who is not None and (ot!=int.from_bytes(who.trainer_id,'little') or raw[20:27]!=who.name[:7] or u16(m,2)>>15!=who.gender):raise ValueError('Hoenn Treecko OT does not match active human')
    return pid,ot

def validate_custody(c):
    if not isinstance(c,dict) or set(c) not in ({'origin','record','position'},{'origin','record','position','boxed'}) or c['origin']!='emerald:route101:treecko' or type(c['position']) is not int or ('boxed' in c and c['boxed'] is not True) or not 0<=c['position']<(420 if c.get('boxed',False) else 6):raise ValueError('Malformed Hoenn Treecko custody')
    raw=bytes.fromhex(c['record'])
    if len(raw)!=100:raise ValueError('Hoenn Treecko custody requires full native record')
    return treecko_id(raw),raw,c['position']

def split_native(roster,c,who):
    prior,original,_=validate_custody(c) if c is not None else (None,None,None)
    local=[];party=[];boxes=list(roster.boxes)
    def examine(i,raw,boxed):
        if u16(unpack_record(raw if len(raw)==100 else raw+bytes(20))[2]['G'],0)&2047!=252:return False
        mid=treecko_id(raw,who)
        if prior is not None and mid!=prior:raise ValueError('Changed Hoenn Treecko custody identity')
        if boxed:
            if original is None or raw!=original[:80]:raise ValueError('Unreviewed boxed Treecko change')
            raw=original
        elif original is not None:
            _,_,b=unpack_record(original);_,_,a=unpack_record(raw)
            if raw[:28]!=original[:28] or a['M']!=b['M'] or u32(a['G'],4)<u32(b['G'],4) or raw[84]<original[84] or any(x<y for x,y in zip(a['E'][:6],b['E'][:6])):raise ValueError('Unreviewed Hoenn Treecko ownership/origin mutation')
        row={'origin':'emerald:route101:treecko','record':raw.hex(),'position':i}
        if boxed:row['boxed']=True
        local.append(row);return True
    for i,m in enumerate(roster.party):
        if not examine(i,m,False):party.append(m)
    for i,m in enumerate(boxes):
        if m!=EMPTY and examine(i,m,True):boxes[i]=EMPTY
    if len(local)>1 or (prior is not None and not local):raise ValueError('Duplicate or missing native Hoenn Treecko custody')
    return Roster(tuple(party),tuple(boxes)),local[0] if local else None

def with_local(roster,c):
    if c is None:return roster
    ident,raw,pos=validate_custody(c)
    if ident in {struct.unpack_from('<II',m) for m in (*roster.party,*roster.boxes) if m!=EMPTY}:raise ValueError('Duplicate Hoenn Treecko custody')
    if c.get('boxed',False):
        boxes=list(roster.boxes)
        if boxes[pos]!=EMPTY:raise ValueError('Hoenn Treecko box slot occupied')
        boxes[pos]=raw[:80];return Roster(roster.party,tuple(boxes))
    if len(roster.party)>=6 or pos>len(roster.party):raise ValueError('Hoenn Treecko party slot unavailable')
    party=list(roster.party);party.insert(pos,raw);return Roster(tuple(party),roster.boxes)
