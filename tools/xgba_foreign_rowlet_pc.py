"""Exact RR 4.1 native PC custody and Ghost Grey origin box projection.
Narrow two-card witness, not a generic RR BoxPokemon format or a shared host.
"""
from xgba_rr_foreign_evolved_return import *

R73_RR='8f1e89ed75e39b638dae2e9d55391e38c62ee2a76a359d4009e1c771f5501b04'
R74_DEPOSIT='81130b1b05e9da685c214bc4ff412e25643ee78edbe36ea6b643ad4b4547325e'
R74_MOVE='c118d11a579322ca2e8b499b35aa9704cb3ac298ad7926edff4bab7815549b5c'
R75_DEPOSIT='4d7255f63069035c03e42e1d49e3c457d0b6372b08307715e8e7f8a2a29ed611'
R75_MOVE='2299b993497878734f3ff295be0fbbf446ddc27504116227a032bd3b2845d45f'
R74_WITHDRAW='2580aad9bbbfd13b6989846cd96f39f3ed88ed8375ba8ad2b6ab09d5096a572e'
CANON='ghost-grey.1.0.5.species.0001'
RR_BOX_WIDTH=58
GHOST_BOX_WIDTH=80
BOX_START=4
STORAGE=33744

def storage(raw,layout):
    gen,s=checked_sections(raw,layout)
    out=b''.join(raw[s[k]:s[k]+layout[k][1]] for k in range(5,14))
    check(len(out)==STORAGE and out[:4]==bytes(4),'private reviewed box geometry')
    return gen,s,out

def encode_reviewed_rr_box(card):
    """Origin-validated exact Rowlet's observed native 58-byte box encoding.
    Unknown data, held item, changed condition, extra species and ribbons are
    outside this narrowly reviewed path. This is not a universal box codec.
    """
    check(len(card)==100 and card[18:20]==bytes((2,2)) and u16(card,32)==252 and u16(card,34)==0 and u32(card,36)==168 and card[41]==70,'unreviewed RR Rowlet card')
    check(card[44:52]==struct.pack('<4H',821,829,0,0) and card[52:56] in (bytes([35,40,0,0]),bytes([35,40,35,35])),'unreviewed empty move normalization')
    check(card[56:68]==bytes(12) and card[72:76]==bytes(4) and card[76:80] in (bytes(4),bytes([0,0,0,128])),'unreviewed EV/IV/condition')
    check(card[80:]==bytes.fromhex('0000000005ff130013000800090009000c000b00'),'unreviewed native party condition')
    moves=struct.unpack_from('<4H',card,44)
    bits=sum(n<<(10*i) for i,n in enumerate(moves))
    b=card[:28]+card[32:43]+bits.to_bytes(5,'little')+card[56:62]+card[68:76]
    check(len(b)==RR_BOX_WIDTH,'native box geometry')
    return b

def capture_custody(prior,boxsave,ghostsave,ghost,rr):
    check(digest(prior)==R73_RR and digest(boxsave) in (R74_DEPOSIT,R74_MOVE,R75_DEPOSIT,R75_MOVE) and digest(ghostsave)==R71_GHOST,'unreviewed native saves')
    check(digest(ghost)==SOURCE and digest(rr)==RR_SHA,'unreviewed donor')
    from xgba_tardis_rr_party_witness import RR_SECTOR_TABLE
    check(tuple(struct.iter_unpack('<HH',rr[RR_SECTOR_TABLE:RR_SECTOR_TABLE+56]))==RR_LAYOUT,'native RR save sector layout drift')
    _,before=partida(prior,RR_LAYOUT);_,after=partida(boxsave,RR_LAYOUT);_,origin=partida(ghostsave,FR_LAYOUT)
    check(len(before)==len(origin)==2 and after==[before[0]],'native party ownership drift')
    r=before[1];o=origin[1];pid,ot,p=unpack_record(o)
    check((pid,ot)==(u32(r,0),u32(r,4)) and o[:8]==r[:8] and o[8:14]==r[8:14],'origin trainer identity drift')
    check(u16(p['G'],0)==1 and u32(p['G'],4)==169 and u16(p['G'],2)==0 and p['G'][9]==r[41],
          'native origin species, held item, XP, friendship mismatch')
    check(p['A'][:8]==struct.pack('<4H',33,45,0,0) and p['A'][8:10]==r[52:54] and p['E']==r[56:68] and p['M'][4:8]==struct.pack('<I',0x80000000) and u32(r,72)==0 and pid&1,
          'native origin moves, IVs or regular Scrappy selector drift')
    # Canonical origin record remains exact. The destination maps level
    # offsets on the reviewed native curve, not raw XP across games.
    q=encode_reviewed_rr_box(r)
    n,_,a=storage(prior,RR_LAYOUT);b,_,z=storage(boxsave,RR_LAYOUT)
    slot=0 if digest(boxsave)in (R74_DEPOSIT,R75_DEPOSIT) else 1
    check((n,b)==(5,6+slot),'native save generations')
    off=BOX_START+RR_BOX_WIDTH*slot
    check(a[off:off+RR_BOX_WIDTH]==bytes(RR_BOX_WIDTH) and z==a[:off]+q+a[off+RR_BOX_WIDTH:],'unexpected native storage mutation')
    return dict(canonical_id=CANON,origin='ghost-grey.1.0.5',origin_sha=SOURCE,origin_pid=pid,origin_ot=ot,
                custody='boxed',box=0,slot=slot,native_source='radical-red.4.1',native_width=RR_BOX_WIDTH,
                origin_record=o.hex(),rr_box_record=q.hex(),origin_xp=169,destination_xp=168)

def project_origin_box(prior,boxsave,ghostsave,ghost,rr):
    """Stage exact boxed origin record into the matching empty Ghost box slot.
    No native campaign state is moved other than this one party/PC custody.
    """
    custody=capture_custody(prior,boxsave,ghostsave,ghost,rr)
    gen,s,st=storage(ghostsave,FR_LAYOUT);off=s[1]
    check(gen==4 and not any(st[4:4+420*80]) and u32(ghostsave,off+0x34)==2,'unreviewed occupied Ghost storage')
    o=bytes.fromhex(custody['origin_record']);check(o==ghostsave[off+0x9c:off+0x100],'canonical Rowlet drift')
    # Ghost native uses the ordinary encrypted 80-byte boxed prefix. All
    # gameplay fields remain origin-native; no destination packed bits copied.
    k=s[5]+BOX_START+GHOST_BOX_WIDTH*custody['slot']
    check(ghostsave[k:k+80]==bytes(80),'Ghost target box slot occupied')
    out=bytearray(ghostsave);struct.pack_into('<I',out,off+0x34,1)
    out[off+0x9c:off+0x100]=bytes(100);out[k:k+80]=o[:80]
    for j in (1,5):
        at=s[j];put16(out,at+0xff6,checksum(out[at:at+FR_LAYOUT[j][1]]))
    checked_sections(out,FR_LAYOUT)
    return bytes(out),custody

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('prior','boxsave','ghostsave','ghost','rr','output'):p.add_argument(k,type=Path)
    a=p.parse_args()
    data,custody=project_origin_box(*(getattr(a,k).read_bytes() for k in ('prior','boxsave','ghostsave','ghost','rr')))
    with private_create(a.output) as f:f.write(data)
    print(digest(data))
