"""Exact R71 native Quilava -> origin Radical Red resident projection.
Only the reviewed two-card continuation; source and prior RR saves untouched.
"""
from xgba_ghost_foreign_evolution import *

R69_RR='0e121971745166a0460625eb88cd748ea2dddf39c2edd0e2e90a013072261237'
R71_GHOST='135effa77fb0a76c6490e62f520439961b5dca8715252c743087e4cc6c596543'
R71_BIND='3b0acc493b636339a664fed478161e5af60a5009c83cc6bcc2a17e62c74540a4'
RR_BOUND='26f4427e209f754ff235b6918b0e99177549374c254954594f796169ed4d8140'

def project_evolved(rrsave,ghostsave,ghost,rr):
    check(digest(rrsave)==R69_RR and digest(ghostsave)==R71_GHOST,'exact private normal source/destination Saves required')
    check(digest(ghost)==SOURCE and digest(rr)==RR_SHA,'exact origin and foreign profile required')
    e=json.loads(origin_evolution(rr))
    check(e['source_edges']==[[4,16,156,0]],'origin edge not reviewed')
    rg,r=partida(rrsave,RR_LAYOUT);gg,g=partida(ghostsave,FR_LAYOUT)
    check((rg,gg,len(r),len(g))==(4,4,2,2),'exact native parties')
    old=r[0];now=g[0];pid,ot,p=unpack_record(now)
    check(old[:28]==now[:28] and (u32(old,0),u32(old,4))==(pid,ot),'origin ID mismatch')
    check(u16(old,32)==155 and u16(old,34)==0 and u32(old,36)==186 and old[84]==6,'origin old battle witness drift')
    grow,ab,ev,m=(p[k] for k in 'GAEM')
    xp=u32(grow,4)
    check((u16(grow,0),u16(grow,2),xp,now[84])==(441,0,2535,16),'actual evolved card drift')
    check(grow[9]==59 and old[41]==54 and ab[:8]==struct.pack('<4H',355,43,0,0),'native evolution friendship or moves drift')
    check(ev==old[56:68] and m[4:]==old[72:80] and old[44:52]==struct.pack('<4H',33,43,0,0),'origin move/IV/EV provenance drift')
    # Both native growth curves agree from the actual level16 threshold.
    src=struct.unpack_from('<2I',rr,0x1155d4c+16*4)
    dst=struct.unpack_from('<2I',ghost,0x253ae4+3*404+16*4)
    check(src==dst and src[0]==xp and xp<src[1],'native evolved XP threshold drift')
    # No imported stat approximation: both actual origin/destination Quilava
    # base stats and ordinary Blaze selector agree. Existing canonical metadata
    # (ball, origin catch level/location, EVs, IVs, OT) is retained from RR.
    profile=row(rr,0x17b98ec,156,28)
    check(profile[:8]==bytes([58,64,58,80,80,65,10,10]) and profile[22:24]==bytes([66,0]) and not(pid&1),'origin evolution ability/stats drift')
    q=bytearray(old);put16(q,32,156);struct.pack_into('<I',q,36,xp)
    q[41]=grow[9];q[52:54]=ab[8:10];q[80:]=now[80:]
    # Exact existing Rowlet remains unchanged, including its canonical origin
    # Ghost XP169 and already projected RR XP168.
    rp,ro,parts=unpack_record(g[1])
    check((rp,ro)==(u32(r[1],0),u32(r[1],4)) and u16(parts['G'],0)==1 and u32(parts['G'],4)==169 and u16(r[1],32)==252 and u32(r[1],36)==168 and g[1][80:]==r[1][80:],'Rowlet origin drift')
    check(parts['E']==r[1][56:68] and parts['M'][4:8]==struct.pack('<I',0x80000000),'Rowlet IV/ability drift')
    _,s=checked_sections(rrsave,RR_LAYOUT);off=s[1];out=bytearray(rrsave)
    out[off+0x38:off+0x9c]=q
    put16(out,off+0xff6,checksum(out[off:off+RR_LAYOUT[1][1]]));checked_sections(out,RR_LAYOUT)
    return bytes(out)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('rrsave','ghostsave','ghost','rr','output'):p.add_argument(k,type=Path)
    a=p.parse_args()
    data=project_evolved(*(getattr(a,k).read_bytes() for k in ('rrsave','ghostsave','ghost','rr')))
    with private_create(a.output) as f:f.write(data)
    print(digest(data))
