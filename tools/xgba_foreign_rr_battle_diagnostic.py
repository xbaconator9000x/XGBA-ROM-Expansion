"""Exact, private two-origin Radical Red battle diagnostic.

Build shared content-addressed resource pages once. The reviewed RR binding
uses vacant species252/253 and moves821/829 in a sealed volatile cartridge;
the exact native lab rival roster is a test fixture, not a TARDIS transfer.
No donor, native assets, or generated save is distributed.
"""
import argparse,json,struct,subprocess,tempfile
from pathlib import Path
from xgba_foreign_ghost_rowlet_pages import extract as ghost_pages, PREFIX, SOURCE, check,digest,lz_page
from xgba_foreign_ghost_fr_diagnostic import literal_lz,align
from xgba_shared_species_store import build as build_shared,load as load_shared
from xgba_resource_sidecar import iter_resource_chunks
from xgba_tardis_rr_party_witness import RR_SHA,RR_LAYOUT
from xgba_tardis_party import checked_sections,FR_LAYOUT,unpack_record,put16,checksum,u16,u32
from xgba_tardis_ghost_grey_rowlet_witness import SAVE as GHOST_SAVE,RECORD
from xgba_foreign_mount import sealed_memory

MONO_SHA='9001ae5e45e75c48582ed8c041d995e69685233a171abc1f2507715b68cd20ca'
RR_SEED='32c5ced6c151a2262f93d6b0e00a093edb1d0c12ed0ad919a0b89cc568d8c5d0'
MONO_PREFIX='monomyth.1.2.species.00cd.'
BASE=0x08000000
RR_STATS=0x17b98ec
RR_NAMES=0x14042cc
RR_MOVE=0x11521d0
RR_SLOTS=(252,253)
RR_MOVES=(821,829)
FREE=0x1fd0000

def enc(text):
    return bytes(0 if c==' ' else 0xbb+ord(c)-65 if c.isupper() else 0xd5+ord(c)-97 for c in text)+b'\xff'

def smol_stream(raw,ptr):
    off=ptr-BASE;check(0<=off<=len(raw)-8 and not off%4,'Smol pointer bounds')
    h,h2=struct.unpack_from('<II',raw,off);mode=h&15
    size=((h>>4)&0x3fff)*4;symbols=h>>18;bits=(h2>>6)&0x1fff;lo=h2>>19
    check(1<=mode<=6 and size in (2048,4096,6144,8192),'Unsupported Monomyth picture')
    sym=mode in (2,3,5,6);low=mode in (4,5,6)
    length=8+12*(sym+low)+4*(bits if sym or low else 0)+(((0 if sym else 2*symbols)+(0 if low else lo)+3)&~3)
    check(off+length<=len(raw),'Smol extent')
    return raw[off:off+length],size

def mono_pages(raw):
    check(len(raw)==1<<25 and digest(raw)==MONO_SHA,'exact Monomyth donor required')
    i=205; name=raw[0x4e8b98+i*11:0x4e8b98+(i+1)*11]
    stats=raw[0x4f6da0+i*24:0x4f6da0+(i+1)*24]
    check(name.startswith(enc('Pelagecko')) and tuple(stats[:8])==(65,74,78,38,40,55,5,12),'Monomyth species drift')
    pages={'name.raw':name,'base-stats.raw':stats}
    pictures={}
    for tag,table in (('front',0x49f6f4),('back',0x487408)):
        off=table+i*8;check(u16(raw,off+6)==i,'native pic tag')
        stream,size=smol_stream(raw,u32(raw,off))
        pages[tag+'.smol']=stream;pictures[tag]=size
    for tag,table,expected in (('normal',0x4880b0,i),('shiny',0x488d60,5000+i)):
        off=table+i*8;check(u16(raw,off+4)==expected,'native palette tag')
        pages[tag+'.palette']=lz_page(raw,u32(raw,off),32)
    ptr=u32(raw,0x506630+4*i)-BASE;learn=[]
    for n in range(128):
        move,level=struct.unpack_from('<HH',raw,ptr+4*n)
        if move==0xffff:break
        check(1<=move<1000 and level<=100,'native learnset')
        learn.append((move,level))
        pages[f'move.{move:04x}.name']=raw[0x4e9cff+13*move:0x4e9cff+13*(move+1)]
        pages[f'move.{move:04x}.raw']=raw[0x4f17c4+16*move:0x4f17c4+16*(move+1)]
    else:raise ValueError('unterminated Monomyth learnset')
    check(learn[:2]==[(22,1),(110,1)],'first moves drift')
    for a in stats[20:23]:pages[f'ability.{a:04x}.name']=raw[0x4ee5df+13*a:0x4ee5df+13*(a+1)]
    profile=dict(origin_sha=MONO_SHA,canonical=MONO_PREFIX[:-1],native_id=i,graphics_sizes=pictures,learnset=learn,resources={k:digest(v) for k,v in pages.items()})
    pages['profile.json']=json.dumps(profile,sort_keys=True).encode()
    return {MONO_PREFIX+k:v for k,v in pages.items()}

def build_catalog(ghost,monomyth,output):
    return build_shared({**ghost_pages(ghost),**mono_pages(monomyth)},output)

def decode_smol(decoder,stream,size):
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp);a=p/'source.smol';b=p/'pixels.4bpp';a.write_bytes(stream)
        subprocess.run([str(decoder),'-d',str(a),str(b)],check=True,stdout=subprocess.DEVNULL)
        pixel=b.read_bytes();check(len(pixel)==size,'Smol decoded geometry mismatch')
        return pixel

def materialize(rr,manifest,decoder,*,include_monomyth=True):
    check(digest(rr)==RR_SHA,'exact RR donor required')
    m=load_shared(manifest)
    def read(prefix,k):return b''.join(iter_resource_chunks(m,prefix+k,256))
    gg=json.loads(read(PREFIX,'profile.json'))
    mm=json.loads(read(MONO_PREFIX,'profile.json')) if include_monomyth else None
    check(gg['origin']['sha256']==SOURCE and (not include_monomyth or mm['origin_sha']==MONO_SHA),'source identity mismatch')
    resources=[(PREFIX,gg['resource_sha256'])]+([(MONO_PREFIX,mm['resources'])] if include_monomyth else [])
    for prefix,profile in resources:
        for k,h in profile.items():check(digest(read(prefix,k))==h,'source resource drift')
    out=bytearray(rr);cursor=FREE;check(rr[FREE:]==b'\xff'*(len(rr)-FREE),'RR reserved tail occupied')
    def add(data):
        nonlocal cursor
        start=cursor;end=start+len(data);check(end<=len(rr),'RR private space exhausted');out[start:end]=data;cursor=align(end);return BASE+start
    def u32put(at,v):struct.pack_into('<I',out,at,v)
    def setname(at,n,width):
        check(len(n)<=width,'native name capacity');out[at:at+width]=n.ljust(width,b'\xff')
    for old,new in (((2,44),(13,11),(133,69)) if include_monomyth else ()):
        a=read(MONO_PREFIX,f'ability.{old:04x}.name').split(b'\xff')[0]
        check(a==rr[0x10e32c0+17*new:0x10e32c0+17*(new+1)].split(b'\xff')[0],'RR ability name mapping drift')
    for old in ((22,110) if include_monomyth else ()):
        name=read(MONO_PREFIX,f'move.{old:04x}.name').split(b'\xff')[0]
        rec=read(MONO_PREFIX,f'move.{old:04x}.raw')
        dst=rr[RR_MOVE+old*12:RR_MOVE+(old+1)*12]
        check(name==rr[0x10eeedc+old*17:0x10eeedc+(old+1)*17].split(b'\xff')[0] and rec[2:6]==dst[1:5],'RR native compatible moves drift')
    for s in (RR_SLOTS if include_monomyth else (252,)):
        check(rr[RR_STATS+s*28:RR_STATS+(s+1)*28]==bytes(28),'native slot occupied')
        check(rr[RR_NAMES+s*11:RR_NAMES+(s+1)*11]==b'\xac'+b'\xff'*10,'native name occupied')
    for s,prefix,profile in (((252,PREFIX,gg),(253,MONO_PREFIX,mm)) if include_monomyth else ((252,PREFIX,gg),)):
        stat=read(prefix,'base-stats.raw')
        native=bytearray(28);native[:20]=stat[:20]
        if s==252:
            # Native RR ordinary abilities 65 Overgrow and 83 Scrappy; no invented hidden ability.
            native[20:22]=stat[20:22];native[22:24]=bytes((65,83));native[24:28]=bytes((0,128,0,0))
        else:
            # Source Monomyth has 24-byte RHH record with ability IDs 2/13/133.
            # Map specifically verified Rain Dish/Water Absorb/Rock Head names.
            native[20:22]=b'\x01\x01';native[22:24]=bytes((44,11));native[24:28]=bytes((0,128,69,0))
            # Wild test is not an item transfer: source held-item identifiers are not RR IDs.
            native[12:16]=bytes(4)
        out[RR_STATS+s*28:RR_STATS+(s+1)*28]=native
        setname(RR_NAMES+s*11,read(prefix,'name.raw'),11)
        for kind,table in [('front',0x17fa1c4),('back',0x17b6dc4),('normal',0x1811208),('shiny',0x181edc8)]:
            at=table+s*8;tag=6 if kind in ('front','back') else 4
            expected=s+(1381 if kind=='shiny' else 0);check(u16(rr,at+tag)==expected,'RR registry tag')
            if kind in ('front','back'):
                page=read(prefix,kind+'.tiles') if s==252 else decode_smol(decoder,read(prefix,kind+'.smol'),profile['graphics_sizes'][kind])[:2048]
            else:page=read(prefix,kind+'.palette')
            check(len(page)==(2048 if kind in ('front','back') else 32),'RR resource size')
            u32put(at,add(literal_lz(page)))
    for dst,src,k in ((821,33,'0021'),(829,45,'002d')):
        at=RR_MOVE+dst*12;check(rr[at:at+12]==bytes(12),'native move slot occupied')
        native=bytearray(rr[RR_MOVE+src*12:RR_MOVE+(src+1)*12]);origin=read(PREFIX,'move.'+k+'.raw')
        native[1:5]=origin[1:5]
        out[at:at+12]=native
        for base,w in ((0x10eeedc,17),(0x10f3188,13)):
            setname(base+w*dst,read(PREFIX,'move.'+k+'.name').split(b'\xff')[0]+b'\xff',w)
        u32put(0x100baf0+dst*4,u32(rr,0x100baf0+src*4))
        desc=u32(rr,0x103df74+(src-1)*4);u32put(0x103df74+(dst-1)*4,desc)
    for slot,moves in (((252,((821,1),(829,1))),(253,((22,1),(110,1)))) if include_monomyth else ((252,((821,1),(829,1))),)):
        check(u32(rr,0x180175c+slot*4)==0x09811205,'RR learnset placeholder drift')
        data=b''.join(struct.pack('<HB',move,lv) for move,lv in moves)+b'\x00\x00\xff'
        u32put(0x180175c+slot*4,add(data))
    if include_monomyth:
        # The natural lab rival for the exact native Cyndaquil seed uses trainer326.
        # Only its one encounter record is changed in this volatile test, not stock Squirtle.
        tr=0x23eac8+326*40
        check(rr[tr]==0 and rr[tr+32]==1 and u32(rr,tr+36)==0x0823b7f0,'RR rival roster drift')
        check(rr[0x23b7f0:0x23b7f8]==bytes.fromhex('0000050007000000'),'RR rival native species/level drift')
        put16(out,0x23b7f4,253)
    return bytes(out)

def project_flash(ghost,rr):
    check(digest(ghost)==GHOST_SAVE and digest(rr)==RR_SEED,'exact native saves required')
    _,gs=checked_sections(ghost,FR_LAYOUT);src=ghost[gs[1]+0x38:gs[1]+0x9c]
    check(digest(src)==RECORD,'source card drift')
    _,_,b=unpack_record(src)
    _,ss=checked_sections(rr,RR_LAYOUT);at=ss[1]+0x38;check(u32(rr,ss[1]+0x34)==1,'RR party seed drift')
    card=bytearray(rr[at:at+100]);card[:28]=src[:28];card[28:32]=bytes(4)
    # EOS padding normalization for RR native name; canonical raw source preserved.
    end=card[8:18].index(255)+8;card[end:18]=b'\xff'*(18-end)
    struct.pack_into('<HHI',card,0x20,252,0,u32(b['G'],4))
    card[0x28:0x2a]=b['G'][8:10];card[0x2a]=3;card[0x2b]=0
    struct.pack_into('<4H',card,0x2c,821,829,0,0);card[0x34:0x38]=b['A'][8:12];card[0x38:0x44]=b['E']
    card[0x44]=b['M'][0];card[0x45]=b['M'][1];struct.pack_into('<H',card,0x46,u16(b['M'],2)&0x87ff)
    check(u32(b['M'],4)>>31==1 and u32(src,0)&1,'Ghost Scrappy selector cannot be represented by RR regular PID parity')
    # RR bit31 means hidden ability; ordinary second ability uses odd PID.
    # Source Ghost bit31 means second ordinary ability. Preserve all 30 IV bits.
    struct.pack_into('<I',card,0x48,u32(b['M'],4)&0x3fffffff)
    card[0x4c:0x50]=b['M'][8:12];card[0x50:]=src[80:]
    out=bytearray(rr);out[at:at+100]=card
    off=ss[1];put16(out,off+0xff6,checksum(out[off:off+RR_LAYOUT[1][1]]));checked_sections(out,RR_LAYOUT)
    return bytes(out)

def launch(exe,image,flash):
    a=sealed_memory('xgba-rr-diagnostic',image);b=sealed_memory('xgba-rr-diagnostic-flash',flash)
    import os
    try:
        print('RR DIAGNOSTIC MOUNT',digest(image),digest(flash),flush=True)
        return subprocess.run([str(exe),f'/proc/self/fd/{a}',f'/proc/self/fd/{b}',digest(image),digest(flash)],pass_fds=(a,b)).returncode
    finally:os.close(a);os.close(b)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('ghost','monomyth','rr','ghostsave','rrsave','decoder','catalog','probe'):p.add_argument(n,type=Path)
    a=p.parse_args()
    manifest=build_catalog(a.ghost.read_bytes(),a.monomyth.read_bytes(),a.catalog) if not a.catalog.exists() else a.catalog/'manifest.json'
    raise SystemExit(launch(a.probe,materialize(a.rr.read_bytes(),manifest,a.decoder),project_flash(a.ghostsave.read_bytes(),a.rrsave.read_bytes())))
