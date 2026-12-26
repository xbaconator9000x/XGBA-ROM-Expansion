"""Exact owner-patched Odyssey origin resources; no destination behavior inferred."""
import struct
from xgba_tardis_odyssey_machine import OD_ROM_SHA
from xgba_foreign_ghost_rowlet_pages import check,digest,lz_page
from xgba_shared_dex_extract import graphics,learnset,Profile,id_for,name_ok,u16,u32,BASE

ORIGIN='odyssey.44c7e3ea'
PROFILE=Profile(ORIGIN,OD_ROM_SHA,1<<25,0x1109b00,0x1377cc0,0x10b7e00,511,255)
LAST=411
REGISTRIES={0x128:0x2350ac,0x12c:0x23654c,0x130:0x23730c,0x134:0x2380cc,
    0x138:0x3d37a0,0x13c:0x3d3e80,0x140:0x3d4038,0x144:0x245ee0,
    0x148:0x1109b00,0x1bc:0x254784,0x1c0:0x10b7e00,0x1cc:0x1377cc0,
    0x3ea7c:0x25d7b4,0x42f6c:0x259754}

def extract(rom,packed):
    check(len(rom)==PROFILE.size and digest(rom)==OD_ROM_SHA,'exact Odyssey donor required')
    for site,off in REGISTRIES.items():
        check(u32(rom,site)==BASE+off,'Odyssey native table pointer mismatch')
    pages,moveids,abilityids={},set(),set()
    count=total=edges=0
    for i in range(1,LAST+1):
        name=rom[REGISTRIES[0x144]+i*11:REGISTRIES[0x144]+(i+1)*11]
        stats=rom[REGISTRIES[0x1bc]+i*28:REGISTRIES[0x1bc]+(i+1)*28]
        check(name_ok(name) and name[0]!=0xac and all(stats[:6]),f'invalid Odyssey species {i}')
        cid=id_for(PROFILE,i)
        gfx,provenance=graphics(rom,i)
        for key,data in gfx.items():pages[cid+'.'+key]=data
        iconptr=u32(rom,REGISTRIES[0x138]+i*4);off=iconptr-BASE
        check(0<=off<=len(rom)-1024 and off%4==0,'invalid Odyssey icon pointer')
        pal=rom[REGISTRIES[0x13c]+i]
        check(pal<=2,'invalid Odyssey icon palette index')
        pptr,tag,pad=struct.unpack_from('<IHH',rom,REGISTRIES[0x140]+pal*8)
        check(tag==56000+pal and pad==0 and BASE<=pptr<=BASE+len(rom)-32,'Odyssey icon palette descriptor mismatch')
        for key,address,size in [('icon.tiles',iconptr,1024),('icon.palette',pptr,32)]:
            data=rom[address-BASE:address-BASE+size]
            pages[cid+'.'+key]=data
            provenance[key]=dict(address=address,bytes=size,palette_index=pal,sha256=digest(data))
        levels,ptr=learnset(rom,i,PROFILE)
        moveids.update(m['native_move_id'] for m in levels)
        native=[stats[k] for k in (22,23,26)]
        abilities=sorted(set(native)-{0});abilityids.update(abilities)
        evo=[]
        for j in range(5):
            at=REGISTRIES[0x42f6c]+i*40+j*8
            row=rom[at:at+8];method,param,target,pad=struct.unpack('<4H',row)
            if not method:
                check(not any(row),'nonempty unused Odyssey evolution row');continue
            check(1<=target<=LAST and pad==0,'invalid Odyssey evolution target/padding')
            evo.append(dict(method=method,param=param,target_native_id=target,
                            target_ref=id_for(PROFILE,target),target_catalogued=True,raw=row.hex()))
        pages[cid+'.definition.json']=packed(dict(canonical_id=cid,origin=dict(id=ORIGIN,sha256=OD_ROM_SHA),
            native_species_id=i,form='native-record',name_raw=name.hex(),base_stats_raw=stats.hex(),
            types_native=list(stats[6:8]),abilities_native=native,ability_refs=[f'{ORIGIN}.ability.{a:04x}' for a in abilities],
            learnset_pointer=ptr,learnset=levels,graphics=provenance,evolutions=evo,
            teachable_moves=None,egg_moves=None,national_dex_native=None,mechanics='origin-native-unmapped'))
        count+=1;total+=len(levels);edges+=len(evo)
    for i in sorted(moveids):
        name=rom[PROFILE.names+i*13:PROFILE.names+(i+1)*13]
        raw=rom[PROFILE.moves+i*12:PROFILE.moves+(i+1)*12]
        check(name_ok(name),f'invalid Odyssey move {i}')
        pages[f'{ORIGIN}.move.{i:04x}']=packed(dict(origin=ORIGIN,native_id=i,name_raw=name.hex(),
            record_raw=raw.hex(),execution='origin-native-unmapped'))
    for i in sorted(abilityids):
        name=rom[PROFILE.abilities+i*13:PROFILE.abilities+(i+1)*13]
        check(name_ok(name),f'invalid Odyssey ability {i}')
        pages[f'{ORIGIN}.ability.{i:04x}']=packed(dict(origin=ORIGIN,native_id=i,name_raw=name.hex(),
            execution='origin-native-unmapped'))
    return pages,dict(origin=ORIGIN,sha256=OD_ROM_SHA,species=count,forms=0,excluded={},
        move_refs=len(moveids),ability_refs=len(abilityids),levelup_entries=total,evolution_edges=edges,
        unresolved_evolution_targets=0,runtime_bindings=0,
        unresolved=['teachable','egg','national-index','form-links'])

# Restore only from the exact owner-supplied UPS and exact owner-supplied base.
def apply_owner_ups(base,patch):
    import zlib
    from xgba_shared_dex_extract import FR
    check(len(base)==FR.size and digest(base)==FR.sha,'exact owner FireRed base required')
    check(digest(patch)=='c1f670850b199c49e4b620897b7bfa7c2cfff08a23a9dcf7be2dd022ddc6211f',
          'exact owner Odyssey UPS required')
    check(patch[:4]==b'UPS1','not a UPS patch')
    source_crc,target_crc,patch_crc=struct.unpack('<III',patch[-12:])
    check(zlib.crc32(base)==source_crc and zlib.crc32(patch[:-4])==patch_crc,'UPS source/patch CRC mismatch')
    end=len(patch)-12
    def dec(i):
        n=0;shift=1
        for _ in range(8):
            check(i<end,'truncated UPS')
            b=patch[i];i+=1;n+=(b&127)*shift
            if b&128:return n,i
            shift<<=7;n+=shift
        raise ValueError('UPS offset overflow')
    source_size,i=dec(4);target_size,i=dec(i)
    check(source_size==len(base) and target_size==PROFILE.size,'UPS source/output size mismatch')
    out=bytearray(base)+bytearray(target_size-source_size);off=0
    while i<end:
        delta,i=dec(i);off+=delta
        while i<end and patch[i]:
            check(off<len(out),'UPS write outside target')
            out[off]^=patch[i];off+=1;i+=1
        check(i<end,'unterminated UPS block')
        i+=1;off+=1
    check(zlib.crc32(out)==target_crc and digest(out)==OD_ROM_SHA,'UPS output identity mismatch')
    return bytes(out)
