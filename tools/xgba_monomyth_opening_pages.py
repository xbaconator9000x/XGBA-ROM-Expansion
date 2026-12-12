"""Extract three original Monomyth opening maps for private native XGBA verification.
No ROM or donor content is embedded. Input must be approved/pinned.
"""
import argparse, hashlib, json, struct
from pathlib import Path
parser=argparse.ArgumentParser()
parser.add_argument('rom',type=Path)
parser.add_argument('out',type=Path)
parser.add_argument('--states',type=Path,help='Directory containing m10.state and real1F.state for independent native live-header/palette validation')
args=parser.parse_args()
rom=args.rom.read_bytes()
sha=lambda b: hashlib.sha256(b).hexdigest()
romhash='9001ae5e45e75c48582ed8c041d995e69685233a171abc1f2507715b68cd20ca'
if sha(rom)!=romhash: raise SystemExit('Unrecognized donor ROM')
base=0x08000000
def off(ptr):
    if not base<=ptr<base+len(rom):raise ValueError(hex(ptr))
    return ptr-base
def read(ptr,n):
    a=off(ptr)
    assert a+n<=len(rom)
    return rom[a:a+n]
def lz(ptr,n):
    a=off(ptr)
    assert rom[a]==0x10 and int.from_bytes(rom[a+1:a+4],'little')==n
    a+=4
    out=bytearray()
    while len(out)<n:
        flags=rom[a]; a+=1
        for j in range(8):
            if len(out)==n:break
            if flags&(128>>j):
                x,y=rom[a:a+2];a+=2
                size=(x>>4)+3
                dist=((x&15)<<8)+y+1
                assert dist<=len(out)
                for _ in range(size):
                    if len(out)<n:out.append(out[-dist])
            else:
                out.append(rom[a]);a+=1
    return bytes(out)
def tileset(ptr,expected):
    f,g,pal,layers,attrs,cb=struct.unpack('<6I',read(ptr,24))
    assert layers+expected*24==attrs
    gbytes=int.from_bytes(read(g,4)[1:],'little') if f&1 else 16384
    assert 32<=gbytes<=16384 and not gbytes%32
    graphics=(lz(g,gbytes) if f&1 else read(g,gbytes)).ljust(16384,b'\0')
    return graphics,pal,read(layers,expected*24),read(attrs,expected*2),dict(header=hex(ptr),graphics=hex(g),graphics_source_bytes=gbytes,palette=hex(pal),metatiles=hex(layers),attrs=hex(attrs),callback=hex(cb),flags=hex(f))
meta=dict(sha256=romhash,rooms={})
for group,num,header,sn in [(1,0,0x08869f74,'m10'),(1,1,0x08869f90,'real1F'),(0,0,0x08869564,'exterior')]:
    raw=read(header,28)
    layout,events,scripts,conn,music,lid,*_=struct.unpack('<4I2H8B',raw)
    w,h,border,grid,p,s=struct.unpack('<6I',read(layout,24))
    pr,pal0,ml0,a0,t0=tileset(p,512)
    sc,pal1,ml1,a1,t1=tileset(s,256 if group else 152)
    pal=read(pal0,6*32)+read(pal1+6*32,7*32)
    if args.states:
        st=(args.states/(sn+'.state')).read_bytes()
        assert st[0x59214:0x59214+28]==raw
        assert st[0x800:0x800+len(pal)]==pal
    size=w*h*2
    gridbytes=lz(grid,size) if read(grid,4)==bytes((0x10,*size.to_bytes(3,'little'))) else read(grid,size)
    borderbytes=read(border,8)
    ids=sorted({z[0]&0x3ff for z in struct.iter_unpack('<H',gridbytes+borderbytes)})
    # XGBA sparse tables often use the first 512 IDs; both these rooms are expected to use primary metatiles only.
    # Keep raw source layers and attrs intact as an audit reference. Any primary or secondary metatile ID present must be populated.
    assert max(ids)<512+len(ml1)//24
    nobj,nwarp,ncoord,nbg,obj,warps,coords,bg=struct.unpack('<4B4I',read(events,20))
    d=args.out/('%02x-%02x'%(group,num));d.mkdir(parents=True,exist_ok=True)
    data={'grid':gridbytes,'border':borderbytes,'layers':ml0,'secondary-layers':ml1,'primary':pr,'secondary':sc,'palette':pal,
          'primary-attributes':a0,'secondary-attributes':a1,'header':raw,'layout':read(layout,24),'event-header':read(events,20)}
    for name,count,sz,ptr in [('objects',nobj,24,obj),('warps',nwarp,8,warps),('coordinates',ncoord,16,coords),('signs',nbg,12,bg)]:
        if count:data[name]=read(ptr,count*sz)
    for name,value in data.items():(d/(name+'.bin')).write_bytes(value)
    meta['rooms'][d.name]=dict(header=hex(header),id=lid,width=w,height=h,map=hex(grid),border=hex(border),map_compressed=(read(grid,4)==bytes((0x10,*size.to_bytes(3,'little')))),layout=hex(layout),events=hex(events),scripts=hex(scripts),connections=hex(conn),metatiles=ids,tilesets=[t0,t1],
      warps=list(struct.iter_unpack('<hhBBBB',data['warps'])),signs=list(struct.iter_unpack('<HHBB2xI',data['signs'])),coordinates=list(struct.iter_unpack('<hhBBHH2xI',data.get('coordinates',b''))),files={name:dict(size=len(value),sha256=sha(value)) for name,value in data.items()})
(args.out/'manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
