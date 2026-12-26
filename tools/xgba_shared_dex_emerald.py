"""Exact, source-built Emerald Expansion origin catalogue (no cross-engine mechanics)."""
import struct
from collections import Counter
from xgba_foreign_ghost_rowlet_pages import check, digest
from xgba_shared_dex_hns import offset, u16, u32, text_at, picture, ids_at

ORIGIN='emerald-expansion.79dd4369'
SOURCE_COMMIT='79dd436920845ebc145577649de624f65298c209'
SHA='3ffb4c299ee30996c2e7fac47310e3c01cea3e18c532ce5e193504a0bf4c60fd'
BASE=0x08000000
SPECIES=0x6dfe60
MOVES=0x6c4fb4
ABILITIES=0xc7e934
ICON_PALETTES=0x5ade04
LAST=1572

def extract(raw,packed):
    check(len(raw)==1<<25 and digest(raw)==SHA,'exact pinned Emerald Expansion build required')
    check(u32(raw,0x1bc)==BASE+SPECIES and u32(raw,0x1cc)==BASE+MOVES,'Emerald Expansion registry mismatch')
    pages,defs,excluded,moves,abilities,counts={},{},{},set(),set(),Counter()
    def cid(i):return f'{ORIGIN}.species.{i:04x}'
    def move_ref(i):return f'{ORIGIN}.move.{i:04x}'
    def ability_ref(i):return f'{ORIGIN}.ability.{i:04x}'
    for i in range(1,LAST+1):
        b=raw[SPECIES+i*264:SPECIES+(i+1)*264]
        if not any(b[:6]):
            check(i==1435,'unexpected empty Emerald Expansion record')
            excluded[str(i)]='empty native record'
            continue
        check(all(b[:6]),f'partial Emerald Expansion stats {i}')
        end=b[44:57].find(b'\xff')
        check(end>0,'missing Emerald Expansion name')
        native=list(struct.unpack_from('<3H',b,24))
        check(all(j<320 for j in native),'invalid Emerald Expansion ability')
        abilities.update(set(native)-{0})
        links, refs={},[]
        for kind,at,width in [('level_up',148,4),('teachable',152,2),('egg',156,2)]:
            rows,_=ids_at(raw,u32(b,at),width)
            counts[kind]+=len(rows)
            if width==4:
                check(all(0<=lv<=100 for _,lv in rows),'invalid Emerald Expansion level')
                links['learnset']=[dict(native_move_id=j,level=lv,move_ref=move_ref(j)) for j,lv in rows]
                refs.extend(j for j,_ in rows)
            else:
                links[kind+'_refs']=[move_ref(j) for j in rows]; refs.extend(rows)
        check(all(0<j<935 for j in refs),'invalid Emerald Expansion move reference')
        moves.update(refs)
        evo=[]; ptr=u32(b,160)
        if ptr:
            start=offset(raw,ptr,12,4)
            for off in range(start,min(start+12*256,len(raw)-11),12):
                method,param,target,pad,cond=struct.unpack_from('<4HI',raw,off)
                if method==0xffff:break
                check(0<target<=LAST and pad==0,f'invalid Emerald Expansion evolution {i}: {method} {param} {target} {pad} {cond}')
                if cond:offset(raw,cond,8,2)
                evo.append(dict(method=method,param=param,target_native_id=target,target_ref=cid(target),
                                conditions_pointer=cond,is_evolution=method!=0,raw=raw[off:off+12].hex()))
            else:raise ValueError('unterminated Emerald Expansion evolution')
        counts['evolution_edges']+=sum(e['is_evolution'] for e in evo)
        counts['offspring_only_edges']+=sum(not e['is_evolution'] for e in evo)
        forms,_=ids_at(raw,u32(b,164),2)
        check(all(0<j<=LAST for j in forms),'invalid Emerald Expansion form link')
        gfx={}
        for kind,at in [('front',88),('back',92),('normal.palette',96),('shiny.palette',100),
                        ('female.front',108),('female.back',112),('female.normal.palette',116),('female.shiny.palette',120)]:
            ptr=u32(b,at)
            if at>=108 and not ptr:continue
            if kind.endswith('.palette'):
                off=offset(raw,ptr,32,2); data=raw[off:off+32];size=32;codec='raw-bgr555';key=kind
            else:
                data,size,codec=picture(raw,ptr)
                key=kind+('.smol' if codec=='hns-smol' else '.tiles')
            gfx[key]=dict(address=ptr,bytes=len(data),decoded_bytes=size,codec=codec,sha256=digest(data))
            pages[cid(i)+'.'+key]=data
        for prefix,at,pal in [('',104,b[138]&7),('female.',124,(b[138]>>3)&7)]:
            ptr=u32(b,at)
            if at==124 and not ptr:continue
            check(pal<6,'Emerald Expansion icon palette index')
            off=offset(raw,ptr,1024,4)
            for key,data,address in [('icon.tiles',raw[off:off+1024],ptr),
                ('icon.palette',raw[ICON_PALETTES+32*pal:ICON_PALETTES+32*(pal+1)],BASE+ICON_PALETTES+32*pal)]:
                key=prefix+key
                pages[cid(i)+'.'+key]=data
                gfx[key]=dict(address=address,bytes=len(data),decoded_bytes=len(data),palette_index=pal,
                              codec='raw-bgr555' if key.endswith('.palette') else 'raw-4bpp',sha256=digest(data))
        defs[i]=dict(canonical_id=cid(i),origin=dict(id=ORIGIN,sha256=SHA,source_commit=SOURCE_COMMIT),
                     native_species_id=i,form='native-record',name_raw=b[44:44+end+1].hex(),
                     national_dex_native=u16(b,60),base_stats_raw=b[:31].hex(),types_native=list(b[6:8]),
                     abilities_native=native,ability_refs=[ability_ref(j) for j in native if j],
                     evolutions=evo,form_refs=[cid(j) for j in forms],graphics=gfx,
                     mechanics='origin-native-unmapped',**links)
    unresolved=0
    for i,d in defs.items():
        for e in d['evolutions']:
            e['target_catalogued']=e['target_native_id'] in defs
            unresolved+=not e['target_catalogued']
        d['uncatalogued_form_refs']=[ref for ref in d['form_refs'] if int(ref.rsplit('.',1)[1],16) not in defs]
        pages[cid(i)+'.definition.json']=packed(d)
    for i in sorted(moves):
        at=MOVES+i*64;b=raw[at:at+64];name=text_at(raw,u32(b,0))
        pages[move_ref(i)]=packed(dict(origin=ORIGIN,native_id=i,name_raw=name,record_raw=b.hex(),
                                      execution='origin-native-unmapped'))
    for i in sorted(abilities):
        at=ABILITIES+i*28;b=raw[at:at+28];end=b[:20].find(b'\xff')
        check(end>0,'bad Emerald Expansion ability name')
        pages[ability_ref(i)]=packed(dict(origin=ORIGIN,native_id=i,name_raw=b[:end+1].hex(),
                                         record_raw=b.hex(),execution='origin-native-unmapped'))
    return pages,dict(origin=ORIGIN,sha256=SHA,source_commit=SOURCE_COMMIT,species=len(defs),forms=0,
        excluded=excluded,move_refs=len(moves),ability_refs=len(abilities),
        levelup_entries=counts['level_up'],teachable_entries=counts['teachable'],egg_entries=counts['egg'],
        evolution_edges=counts['evolution_edges'],offspring_only_edges=counts['offspring_only_edges'],
        form_edges=sum(len(d['form_refs']) for d in defs.values()),
        unresolved_form_refs=sum(len(d['uncatalogued_form_refs']) for d in defs.values()),
        unresolved_evolution_targets=unresolved,runtime_bindings=0)
