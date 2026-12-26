"""Exact private first evolution binding: RR Cyndaquil -> Quilava inside Ghost Grey.
No ROMs, assets, or records are embedded. Unsupported later routes stay blocked.
"""
import argparse
from xgba_ghost_foreign_battle import *
from xgba_ghost_foreign_cyndaquil import row,references,gray,enc,literal_lz,align
from xgba_shared_dex_rr import learnset
from xgba_tardis_party import pack_record

QUILAVA=441
ORIGIN_EVOS=0x17cd9b0
PREFIX_Q=ORIGIN+'.species.009c.'
CANDY=68
FREE_EV=0x1fa0000
END_EV=0x1fc0000

def origin_evolution(rr):
    check(digest(rr)==RR_SHA,'exact RR donor')
    check(references(rr,ORIGIN_EVOS)==[0x42f6c,0x42fbc,0x43138,0x4599c,0xce8c4],'RR actual evolution references drift')
    def evol(i):
        q=row(rr,ORIGIN_EVOS,i,128)
        return [list(struct.unpack_from('<HHHH',q,j)) for j in range(0,128,8) if any(q[j:j+8])]
    a,b=evol(155),evol(156)
    check(a==[[4,16,156,0]] and b==[[22,36,1299,0],[23,36,157,0]],'origin evolution drift')
    # Native runtime expanded record differs from legacy stock level14 table.
    check(struct.unpack_from('<HHHH',rr,0x259754+155*40)==(4,14,156,0),'legacy comparison drift')
    levels1,_=learnset(rr,155);levels2,_=learnset(rr,156)
    check(not any(x['level']==16 for x in levels1+levels2),'unmapped evolution move at witness level')
    return packed(dict(origin_sha=RR_SHA,table=ORIGIN_EVOS,record_stride=128,
                       source=155,source_edges=a,evolved=156,evolved_edges=b,
                       levelup_source=levels1,levelup_evolved=levels2))

def evolution_pages(rr):
    ev=origin_evolution(rr)
    pages,_=extract(rr,packed)
    p={k:v for k,v in pages.items() if k.startswith(PREFIX_Q)}
    p[PREFIX+'evolution-profile.json']=ev
    ptr=u32(rr,0x17fe6cc+156*4)-BASE
    check(ptr==0x16e1c10 and rr[0x17fe164+156]==1,'Quilava icon drift')
    p[PREFIX_Q+'icon.tiles']=rr[ptr:ptr+1024]
    p[PREFIX_Q+'icon.palette']=rr[0x3d3760:0x3d3780]
    for key,site,table in [('front',0x11f4c,0x17f8c30),('back',0x74634,0x17b5830)]:
        check(u32(rr,site)==BASE+table,'origin coordinate registry drift')
        p[PREFIX_Q+key+'.coords']=row(rr,table,156,4)
    return p

def bind_evolution(ghost,raw,cat):
    check(digest(ghost)==SOURCE and digest(raw)==BIND,'exact Ghost original and R67 bound cartridge required')
    m=load(cat)
    def read(k):return b''.join(iter_resource_chunks(m,k,256))
    ev=json.loads(read(PREFIX+'evolution-profile.json'))
    check(ev['origin_sha']==RR_SHA and ev['source_edges']==[[4,16,156,0]] and ev['evolved_edges']==[[22,36,1299,0],[23,36,157,0]],'source evolution not mapped')
    check(not any(x['level']==16 for x in ev['levelup_source']+ev['levelup_evolved']),'unmapped native evolution move')
    q=json.loads(read(PREFIX_Q+'definition.json'))
    check(q['origin']['sha256']==RR_SHA and q['native_species_id']==156 and q['canonical_id']==PREFIX_Q[:-1],'Quilava identity drift')
    out=bytearray(raw);cursor=FREE_EV
    def add(data):
        nonlocal cursor
        start=cursor;end=start+len(data)
        check(end<=END_EV and raw[start:end]==b'\xff'*len(data),'new table tail occupied')
        out[start:end]=data;cursor=align(end);return BASE+start
    def ext(original,width,record,replace440=None):
        check(len(record)==width,'table row geometry')
        refs=references(ghost,original);check(refs,'original table reference absent')
        ptr=u32(raw,refs[0]);check(all(u32(raw,i)==ptr for i in refs) and 0x09fc0000<=ptr<0x09fd0000,'prior relocated table drift')
        base=ptr-BASE;rows=raw[base:base+width*441]
        check(len(rows)==width*441,'prior row count')
        if replace440 is not None:
            check(len(replace440)==width,'source replacement width')
            rows=rows[:width*440]+replace440
        dest=add(rows+record)
        for i in refs:struct.pack_into('<I',out,i,dest)
    name=bytes.fromhex(q['name_raw']);stats=bytearray.fromhex(q['base_stats_raw'])
    check(name.startswith(enc('Quilava')) and stats[:8]==bytes([58,64,58,80,80,65,10,10]) and stats[22:24]==b'\x42\x00' and stats[26:28]==bytes([18,0]),'origin Quilava profile drift')
    stats[26:28]=bytes(2) # ordinary Blaze only.
    ext(0x245ee0,11,name);ext(0x254784,28,bytes(stats))
    for kind,t in [('front',0x2350ac),('back',0x23654c)]:
        px=read(PREFIX_Q+kind+'.tiles');check(len(px)==2048,'Quilava pic size')
        ext(t,8,struct.pack('<IHH',add(literal_lz(px)),2048,QUILAVA))
    for kind,t,tag in [('normal',0x23730c,QUILAVA),('shiny',0x2380cc,QUILAVA+500)]:
        ext(t,8,struct.pack('<IHH',add(literal_lz(gray(read(PREFIX_Q+kind+'.palette')))),tag,0))
    ext(0x2349cc,4,read(PREFIX_Q+'front.coords'));ext(0x235e6c,4,read(PREFIX_Q+'back.coords'))
    tile=read(PREFIX_Q+'icon.tiles');pal=struct.unpack('<16H',read(PREFIX_Q+'icon.palette'))
    dst=struct.unpack_from('<16H',ghost,0x3d3740)
    shades=[i for i,v in enumerate(dst) if i and v&31==((v>>5)&31)==((v>>10)&31)]
    mapping={0:0}
    for i in set(v for b in tile for v in (b&15,b>>4))-{0}:
        y=gray(struct.pack('<16H',*[pal[i]]*16))[0]&31
        mapping[i]=min(shades,key=lambda k:abs(y-(dst[k]&31)))
    ext(0x3d37a0,4,struct.pack('<I',add(bytes(mapping[b&15]|mapping[b>>4]<<4 for b in tile))))
    ext(0x3d3e80,1,b'\x00')
    # First edge only; later RR conditional methods and destination sprites
    # are deliberately not installed. No target alias for either Typhlosion.
    ext(0x259754,40,bytes(40),struct.pack('<HHHH',4,16,QUILAVA,0)+bytes(32))
    # Only known current two moves; native origin has no level16 learned move.
    # Do not offer this private fixture for other level-up paths.
    ext(0x25d7b4,4,struct.pack('<I',add(struct.pack('<HHH',(1<<9)|MOVE,(1<<9)|43,0xffff))))
    for at in (0x96e72,0x96f86,0x9700a,0x970a6,0x9713e,0x971d2,0x971fe,0x40fda,0xec94,0xed6c,0xf0e4,0xf1b0,0x440fe):
        check(raw[at:at+2]==bytes.fromhex('dc20'),'prior species bound drift')
        out[at]=221
    # Native evolution success normally marks destination national Dex seen and
    # caught. No reviewed foreign Dex allocation exists: the original mapper
    # aliases Quilava to native national296. Guard only the actual ordinary
    # evolution callsite for slots440/441; existing native species keep both
    # original flag operations. Trade and other pathways remain unverified.
    at=0xced7e
    check(raw[at:at+32]==bytes.fromhex('a08974f78afa0004000c0221baf773f8a08974f782fa0004000c0321baf76bf8'),
          'native ordinary evolution Dex callsite drift')
    def bl(off,target):
        n=target-(off+4);check(not n%2 and -0x400000<=n<0x400000,'Thumb branch distance')
        return struct.pack('<HH',0xf000|((n>>12)&0x7ff),0xf800|((n>>1)&0x7ff))
    patch=struct.pack('<4H',0x89a0,0x0841,0x29dc,0xd00b)
    patch+=bl(at+8,0x43298)+struct.pack('<4H',0x0400,0x0c00,0xb401,0x2102)
    patch+=bl(at+20,0x88e74)+struct.pack('<2H',0xbc01,0x2103)+bl(at+28,0x88e74)
    check(len(patch)==32,'native Dex guard geometry')
    out[at:at+32]=patch
    return bytes(out)

def stage_threshold(native,ghost):
    """Explicit disposable near-level fixture; not earned campaign XP."""
    check(digest(native)==RIVAL_SAVE and digest(ghost)==SOURCE,'exact ordinary R68 source required')
    gen,s=checked_sections(native,FR_LAYOUT);off=s[1];check(gen==3 and u32(native,off+0x34)==2,'native roster drift')
    a=native[off+0x38:off+0x9c];pid,ot,b=unpack_record(a)
    check((u16(b['G'],0),u32(b['G'],4),a[84],u16(b['G'],2))==(SLOT,186,6,0),'native Cyndaquil source drift')
    check(b['E']==bytes(12) and pid%25==20,'native IV EV nature fixture drift')
    xp15,xp16=struct.unpack_from('<2I',ghost,0x253ae4+3*404+15*4)
    check((xp15,xp16)==(2035,2535),'native level threshold')
    grow=bytearray(b['G']);struct.pack_into('<I',grow,4,xp16-1)
    iv=u32(b['M'],4);base=(39,52,43,65,60,50)
    stats=[(2*n+(iv>>(5*i)&31))*15//100+(25 if i==0 else 5) for i,n in enumerate(base)]
    # Calm: Attack down, Special Defense up.
    stats[1]=stats[1]*90//100;stats[5]=stats[5]*110//100
    tail=bytearray(a[80:]);tail[4]=15
    struct.pack_into('<7H',tail,6,stats[0],*stats)
    new=pack_record(a[:32],{**b,'G':bytes(grow)},bytes(tail))
    out=bytearray(native);out[off+0x38:off+0x9c]=new
    # Native Rare Candie key-items pocket; one item only, exact encrypted quantity.
    item=row(ghost,0x3db028,CANDY,44)
    check(item.startswith(enc('Rare Candie')) and item[26:28]==bytes([2,1]),'native candy identity/pocket drift')
    key=u16(native,s[0]+0xf20);bag=off+0x3b8
    check(native[bag:bag+4]==struct.pack('<HH',0,key),'private key bag slot occupied')
    struct.pack_into('<HH',out,bag,CANDY,key^1)
    put16(out,off+0xff6,checksum(out[off:off+FR_LAYOUT[1][1]]));checked_sections(out,FR_LAYOUT)
    return bytes(out)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('ghost','bound','rr','native','catalog','romout','saveout'):p.add_argument(k,type=Path)
    a=p.parse_args();g=a.ghost.read_bytes();r=a.rr.read_bytes()
    if not a.catalog.exists():shared_build(evolution_pages(r),a.catalog)
    for path,data in ((a.romout,bind_evolution(g,a.bound.read_bytes(),a.catalog/'manifest.json')),(a.saveout,stage_threshold(a.native.read_bytes(),g))):
        with private_create(path) as f:f.write(data)
        print(path,digest(data))
