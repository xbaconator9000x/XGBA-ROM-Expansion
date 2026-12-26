"""Reviewed native Route1 Lv3 Pidgey catch, exact boxed raw80 proof.

No arbitrary newly captured species or party withdrawal is inferred. A
boxed catch can travel between the two verified native PC layouts; the
original ciphered Kanto record remains authoritative.
"""
import struct
from xgba_tardis_hoenn_roster import Roster,unpack_record,pack_record,u16,u32,put16,common_chars
EMPTY=bytes(80);HNS_ROUTE1_MET=31

def wild_id(raw,who=None):
    if len(raw)!=80:raise ValueError('Route1 catch currently requires native boxed raw80')
    pid,ot,blocks=unpack_record(raw+bytes(20));g,a,m=blocks['G'],blocks['A'],blocks['M']
    common_chars(raw[8:18]);common_chars(raw[20:27])
    if (raw[18],raw[19],u16(raw,30),u16(g,0),u16(g,2),u16(g,10),m[1],u16(m,2)&0x7fff,u32(m,4)>>30)!=(2,2,0,16,0,0,101,3|(4<<7)|(4<<11),0):
        raise ValueError('Unreviewed native Route1 catch')
    if struct.unpack_from('<4H',a)!=(33,0,0,0) or g[8] or a[8]>35 or any(a[9:]) or u32(m,8) or raw[27]&0xf0:
        raise ValueError('Unreviewed native Route1 catch moves/flags')
    if who is not None and (ot!=int.from_bytes(who.trainer_id,'little') or raw[20:27]!=who.name[:7] or u16(m,2)>>15!=who.gender):
        raise ValueError('Route1 catch OT mismatch')
    return pid,ot

def hns_project(raw):
    wild_id(raw);_,_,b=unpack_record(raw+bytes(20));g,m=bytearray(b['G']),bytearray(b['M'])
    put16(g,0,16|(1<<11));put16(g,10,1);m[1]=HNS_ROUTE1_MET;put16(m,2,u16(m,2)&~0x7800)
    return pack_record(raw[:32],dict(G=bytes(g),A=b['A'],E=b['E'],M=bytes(m)),b'')

def validate_wild(c):
    if not isinstance(c,dict) or set(c)!=set(('origin','record','slot')) or c['origin']!='firered:route1:pidgey' or type(c['slot']) is not int or not 0<=c['slot']<420:
        raise ValueError('Malformed native Route1 custody')
    raw=bytes.fromhex(c['record']);return wild_id(raw),raw,c['slot']

def split(r,c,who,mode):
    prior,record,_=validate_wild(c) if c is not None else (None,None,None)
    if prior is not None and any(struct.unpack_from('<II',m)==prior for m in r.party):raise ValueError('Unreviewed wild-catch withdrawal; leave current native save intact')
    boxes=list(r.boxes);found=[]
    for i,m in enumerate(boxes):
        if m==EMPTY:continue
        if mode=='fr':
            try:ident=wild_id(m,who)
            except ValueError:continue
            if prior is not None and (prior!=ident or record!=m):raise ValueError('Unreviewed wild-catch mutation')
            native=m
        elif mode=='hns' and prior is not None and struct.unpack_from('<II',m)==prior:
            if hns_project(record)!=m:raise ValueError('Unreviewed H&S wild-catch mutation')
            native=record
        else:continue
        found.append(dict(origin='firered:route1:pidgey',record=native.hex(),slot=i));boxes[i]=EMPTY
    if len(found)>1 or (prior is not None and not found):raise ValueError('Ambiguous or missing native Route1 custody')
    return Roster(r.party,tuple(boxes)),found[0] if found else None

def project(r,c,mode):
    if c is None:return r
    ident,raw,slot=validate_wild(c)
    if ident in {struct.unpack_from('<II',m) for m in (*r.party,*r.boxes) if m!=EMPTY}:raise ValueError('Duplicate native Route1 custody')
    if mode=='hns':raw=hns_project(raw)
    elif mode!='fr':raise ValueError('Unreviewed wild destination')
    boxes=list(r.boxes)
    if boxes[slot]!=EMPTY:raise ValueError('Native Route1 custody slot occupied')
    boxes[slot]=raw
    return Roster(r.party,tuple(boxes))
