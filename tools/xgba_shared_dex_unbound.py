"""Exact Unbound 2.1.1.1 origin resources; no destination mechanics assumed."""
import struct
from xgba_foreign_ghost_rowlet_pages import check, digest, lz_page
from xgba_tardis_unbound_return import SHA

ORIGIN = 'unbound.2.1.1.1'
BASE = 0x08000000
LIMIT = 1293
REGISTRIES = {0x128:0x1a1d5b4, 0x12c:0x19de42c, 0x130:0x1a32bdc,
              0x134:0x1a3f77c, 0x138:0x1a217fc, 0x13c:0x1a212ec,
              0x140:0x3d4038, 0x144:0x166a98c, 0x148:0xa40a10,
              0x1bc:0x19e0c9c, 0x1c0:0xa36398, 0x1cc:0xa769af}
TABLES = (('front',REGISTRIES[0x128]),('back',REGISTRIES[0x12c]),
          ('normal',REGISTRIES[0x130]),('shiny',REGISTRIES[0x134]))
LEARNSETS = 0x1a2457c

def row(rom, base, i, size):
    off = base + i * size
    check(0 <= off <= len(rom)-size, 'Unbound row outside donor')
    return rom[off:off+size]

def u32(r, off):
    return struct.unpack_from('<I',r,off)[0]

def name_ok(b):
    return b[0] not in (0,0xac,0xae,255) and 255 in b

def extract(rom, packed):
    check(len(rom)==1<<25 and digest(rom)==SHA,'exact Unbound 2.1.1.1 donor required')
    check(u32(rom,0x3ea7c)==BASE+LEARNSETS,"Unbound learnset registry pointer mismatch")
    for site, off in REGISTRIES.items():
        check(u32(rom,site)==BASE+off,'Unbound registry pointer mismatch')
    pages, excluded, moveids, abilityids = {}, {}, set(), set()
    count = total = 0
    for i in range(1,LIMIT+1):
        name = row(rom,REGISTRIES[0x144],i,11)
        stats = row(rom,REGISTRIES[0x1bc],i,28)
        if 252<=i<=276 or i==412:
            check(not any(stats[:6]) or (i==253 and stats[:6]==b'\xff'*6),
                  'unexpected populated reserved Unbound slot')
            excluded[str(i)]='native reserved/egg/Missingno slot'
            continue
        check(all(stats[:6]) and name_ok(name),f'invalid Unbound species {i}')
        cid=f'{ORIGIN}.species.{i:04x}'
        graphics={}
        for kind, table in TABLES:
            ptr,a,b=struct.unpack('<IHH',row(rom,table,i,8))
            sprite=kind in ('front','back')
            tag=b if sprite else a
            expected=(201 if not sprite and 413<=i<=439 else i)+(LIMIT+1 if kind=='shiny' else 0)
            check(tag==expected and (a==2048 if sprite else b==0),'Unbound graphics registry mismatch')
            off=ptr-BASE
            check(0<=off<=len(rom)-4,'Unbound graphics pointer')
            size=int.from_bytes(rom[off+1:off+4],'little')
            check(size in ((2048,8192) if sprite else (32,128)),'Unbound graphics geometry')
            page=lz_page(rom,ptr,size); key=kind+('.tiles' if sprite else '.palette')
            pages[cid+'.'+key]=page
            graphics[key]=dict(address=ptr,bytes=size,tag=tag,sha256=digest(page))
        # Native icon pointers are raw two-frame 32x32 4bpp records.
        ptr=u32(rom,REGISTRIES[0x138]+4*i)
        off=ptr-BASE
        check(0<=off<=len(rom)-1024 and off%4==0,'Unbound icon pointer')
        icon=rom[off:off+1024]
        palette_idx=rom[REGISTRIES[0x13c]+i]
        check(palette_idx<=2,'Unbound icon palette index')
        pptr,tag,pad=struct.unpack('<IHH',row(rom,REGISTRIES[0x140],palette_idx,8))
        check(tag==56000+palette_idx and pad==0 and BASE<=pptr<=BASE+len(rom)-32,'Unbound icon palette record')
        palette=rom[pptr-BASE:pptr-BASE+32]
        for key,data,address in (('icon.tiles',icon,ptr),('icon.palette',palette,pptr)):
            pages[cid+'.'+key]=data
            graphics[key]=dict(address=address,bytes=len(data),palette_index=palette_idx,sha256=digest(data))
        ptr=u32(rom,LEARNSETS+i*4)
        off=ptr-BASE
        levels=[]
        for j in range(256):
            move,level=struct.unpack('<HB',row(rom,off,j,3))
            if (move,level)==(0,255):break
            check(0<move<767 and level<=100,'Unbound level-up entry')
            levels.append(dict(level=level,native_move_id=move,move_ref=f'{ORIGIN}.move.{move:04x}'))
        else:raise ValueError('unterminated Unbound learnset')
        native=[stats[k] for k in (22,23,26)]
        abilities=sorted(set(native)-{0})
        abilityids.update(abilities);moveids.update(m['native_move_id'] for m in levels)
        pages[cid+'.definition.json']=packed(dict(canonical_id=cid,origin=dict(id=ORIGIN,sha256=SHA),
            native_species_id=i,form='native-record',name_raw=name.hex(),base_stats_raw=stats.hex(),
            types_native=list(stats[6:8]),abilities_native=native,
            ability_refs=[f'{ORIGIN}.ability.{a:04x}' for a in abilities],
            learnset_pointer=ptr,learnset=levels,graphics=graphics,
            evolutions=None,teachable_moves=None,egg_moves=None,national_dex_native=None,
            mechanics='origin-native-unmapped'))
        count+=1; total+=len(levels)
    for i in sorted(moveids):
        name=row(rom,REGISTRIES[0x148],i,13); raw=row(rom,REGISTRIES[0x1cc],i,12)
        check(name_ok(name),f'Unbound move name {i}')
        pages[f'{ORIGIN}.move.{i:04x}']=packed(dict(origin=ORIGIN,native_id=i,
            name_raw=name.hex(),record_raw=raw.hex(),execution='origin-native-unmapped'))
    for i in sorted(abilityids):
        name=row(rom,REGISTRIES[0x1c0],i,17)
        check(name_ok(name),f'Unbound ability name {i}')
        pages[f'{ORIGIN}.ability.{i:04x}']=packed(dict(origin=ORIGIN,native_id=i,
            name_raw=name.hex(),execution='origin-native-unmapped'))
    return pages,dict(origin=ORIGIN,sha256=SHA,species=count,forms=0,excluded=excluded,
        move_refs=len(moveids),ability_refs=len(abilityids),levelup_entries=total,
        evolution_edges=None,unresolved_evolution_targets=None,runtime_bindings=0,
        unresolved=['evolution','teachable','egg','national-index','form-links'])
