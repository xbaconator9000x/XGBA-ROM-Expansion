"""Exact-donor cross-origin species catalogue extraction (no gameplay adapter)."""
import argparse,json,struct
from dataclasses import dataclass
from pathlib import Path
from xgba_foreign_ghost_rowlet_pages import SOURCE,TARGETS,extract as rowlet_extract,lz_page,check,digest
from xgba_shared_species_store import build,load
from xgba_resource_sidecar import iter_resource_chunks
@dataclass(frozen=True)
class Profile:
    origin:str
    sha:str
    size:int
    names:int
    moves:int
    abilities:int
    max_move:int
    max_ability:int
FR=Profile('firered-stock.1.0',TARGETS['firered-stock'],1<<24,0x247094,0x250c04,0x24fc40,354,77)
GG=Profile('ghost-grey.1.0.5',SOURCE,1<<25,0x901800,0x900000,0x950000,511,255)
BASE=0x08000000
GRAPHICS=(('front.tiles',0x2350ac),('back.tiles',0x23654c),('normal.palette',0x23730c),('shiny.palette',0x2380cc))
def u16(r,i):return struct.unpack_from('<H',r,i)[0]
def u32(r,i):return struct.unpack_from('<I',r,i)[0]
def packed(obj):return (json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n').encode()
def id_for(p,i):return f'{p.origin}.species.{i:04x}'
def name_ok(name):return b'\xff' in name and name[0] not in (0,0xff)
def graphics(rom,native):
    pages={};provenance={}
    for kind,table in GRAPHICS:
        row=table+native*8;ptr=u32(rom,row);off=ptr-BASE
        check(0<=off<=len(rom)-4,'graphics pointer outside cartridge')
        length=int.from_bytes(rom[off+1:off+4],'little')
        check(length in ((2048,4096,8192) if 'tiles' in kind else (32,64,128)),'unsupported graphics geometry')
        tag=u16(rom,row+(6 if 'tiles' in kind else 4))
        check(tag==native+(500 if kind=='shiny.palette' else 0),'graphics tag mismatch')
        pages[kind]=lz_page(rom,ptr,length);provenance[kind]={'address':ptr,'bytes':length,'tag':tag,'sha256':digest(pages[kind])}
    return pages,provenance
def learnset(rom,native,p):
    ptr=u32(rom,0x25d7b4+native*4);off=ptr-BASE
    check(0<=off<=len(rom)-2 and off%2==0,'bad learnset pointer');levels=[]
    for j in range(256):
        check(off+2*j<=len(rom)-2,'truncated learnset');v=u16(rom,off+2*j)
        if v==0xffff:return levels,ptr
        move=v&511;lv=v>>9;check(1<=move<=p.max_move and 1<=lv<=100,'unsupported learnset row')
        levels.append({'level':lv,'native_move_id':move,'move_ref':f'{p.origin}.move.{move:04x}'})
    raise ValueError('unterminated learnset')
def moves(rom,p,ids):
    pages={}
    for i in ids:
        name=rom[p.names+i*13:p.names+(i+1)*13];row=rom[p.moves+i*12:p.moves+(i+1)*12]
        check(len(row)==12 and name_ok(name),f'bad move {i}')
        pages[f'{p.origin}.move.{i:04x}']=packed({'origin':p.origin,'native_id':i,'name_raw':name.hex(),'record_raw':row.hex(),'effect':row[0],'power':row[1],'type_id':row[2],'accuracy':row[3],'pp':row[4]})
    return pages
def abilities(rom,p,ids):
    pages={}
    for i in ids:
        check(i<=p.max_ability,f'bad ability id {i}')
        name=rom[p.abilities+i*13:p.abilities+(i+1)*13];check(name_ok(name),f'bad ability {i}')
        pages[f'{p.origin}.ability.{i:04x}']=packed({'origin':p.origin,'native_id':i,'name_raw':name.hex(),'execution':'origin-native-unmapped'})
    return pages
def extract(rom,p):
    check(len(rom)==p.size and digest(rom)==p.sha,'exact pinned donor required')
    for site,address in [(0x128,BASE+GRAPHICS[0][1]),(0x12c,BASE+GRAPHICS[1][1]),(0x130,BASE+GRAPHICS[2][1]),(0x134,BASE+GRAPHICS[3][1]),(0x148,BASE+p.names),(0x1cc,BASE+p.moves),(0x42f6c,BASE+0x259754),(0x3ea7c,BASE+0x25d7b4)]:check(u32(rom,site)==address,'pinned registry pointer mismatch')
    pages={};definitions={};excluded={};moveids=set();abilityids=set();edges=0
    for i in range(1,412):
        name=rom[0x245ee0+i*11:0x245ee0+(i+1)*11];stats=rom[0x254784+i*28:0x254784+(i+1)*28]
        if p==FR and 252<=i<=276:excluded[i]='stock old-Unown reserved slot';continue
        if not all(stats[:6]):excluded[i]='zero base stat placeholder';continue
        if p==GG and stats[:6]==bytes([1])*6:excluded[i]='all-one base-stat placeholder';continue
        try:
            check(name_ok(name),'bad species name');gfx,provenance=graphics(rom,i);levels,ptr=learnset(rom,i,p)
            species_ability=set(stats[22:24])-{0};species_moves={m['native_move_id'] for m in levels}
            localmoves=moves(rom,p,species_moves);localabilities=abilities(rom,p,species_ability);evolutions=[]
            for j in range(5):
                row=rom[0x259754+i*40+j*8:0x259754+i*40+(j+1)*8];method,param,target,pad=struct.unpack('<4H',row)
                if not method:check(not any(row),'nonempty unused evolution row');continue
                check(1<=target<=411 and pad==0,'unsupported evolution target/padding')
                evolutions.append({'method':method,'param':param,'target_native_id':target,'target_ref':id_for(p,target),'raw':row.hex()})
            cid=id_for(p,i)
            definition={'canonical_id':cid,'origin':{'id':p.origin,'sha256':p.sha},'native_species_id':i,'form':'native-base','name_raw':name.hex(),'national_dex_native':u16(rom,0x251fee+2*(i-1)),'base_stats_raw':stats.hex(),'types_native':list(stats[6:8]),'abilities_native':list(stats[22:24]),'ability_refs':[f'{p.origin}.ability.{x:04x}' for x in sorted(species_ability)],'learnset_pointer':ptr,'learnset':levels,'evolutions':evolutions,'graphics':provenance,'mechanics':'origin-native-unmapped'}
            for k,v in gfx.items():pages[cid+'.'+k]=v
            definitions[i]=definition;pages.update(localmoves);pages.update(localabilities);moveids.update(species_moves);abilityids.update(species_ability);edges+=len(evolutions)
        except (ValueError,struct.error) as e:excluded[i]=str(e)
    unresolved=0
    for i,d in definitions.items():
        for edge in d['evolutions']:
            edge['target_catalogued']=edge['target_native_id'] in definitions;unresolved+=not edge['target_catalogued']
        pages[id_for(p,i)+'.definition.json']=packed(d)
    forms=[]
    if p==FR and 201 in definitions:
        for slot in range(413,440):
            label=chr(ord('B')+slot-413) if slot<=437 else ('exclamation' if slot==438 else 'question')
            try:
                gfx,prov=graphics(rom,slot);cid=id_for(p,201)+'.form.'+label.lower()
                for k,v in gfx.items():pages[cid+'.'+k]=v
                pages[cid+'.definition.json']=packed({'canonical_id':cid,'origin':{'id':p.origin,'sha256':p.sha},'native_species_id':201,'native_graphics_index':slot,'form':label,'base_definition':id_for(p,201),'graphics':prov,'mechanics':'inherit-origin-native-unmapped'})
                forms.append(cid)
            except ValueError as e:excluded[f'form-{slot}']=str(e)
    audit={'origin':p.origin,'sha256':p.sha,'species':len(definitions),'forms':len(forms),'excluded':{str(k):v for k,v in excluded.items()},'move_refs':len(moveids),'ability_refs':len(abilityids),'evolution_edges':edges,'unresolved_evolution_targets':unresolved,'multi_page_graphics_species':[i for i,d in definitions.items() if any(v['bytes']>2048 for k,v in d['graphics'].items() if 'tiles' in k)],'runtime_bindings':0}
    from xgba_shared_dex_icons import attach_icons
    audit.update(attach_icons(rom,p.origin,pages,packed))
    return pages,audit
def union(fr,gg,output,*,heart_soul=None,monomyth=None,radical_red=None,unbound=None,emerald_expansion=None,odyssey=None,include_items=False):
    a,aa=extract(fr,FR);b,bb=extract(gg,GG);check(not a.keys()&b.keys(),'origin namespace collision');a.update(b)
    for k,v in rowlet_extract(gg).items():
        check(k not in a or a[k]==v,'legacy alias content mismatch');a[k]=v
    audit={'schema':'xgba-shared-dex-audit-v1','origins':[aa,bb],'definitions':aa['species']+bb['species']+aa['forms']+bb['forms'],'cross_origin_definition_dedup':0,'runtime_bindings':['ghost-grey:rowlet -> firered-stock (diagnostic)']}
    if heart_soul is not None:
        from xgba_shared_dex_hns import extract as extract_hns
        pages,profile=extract_hns(heart_soul,packed)
        check(not a.keys()&pages.keys(),'origin namespace collision')
        a.update(pages);audit['origins'].append(profile);audit['definitions']+=profile['species']
    if monomyth is not None:
        from xgba_shared_dex_monomyth import extract as extract_monomyth
        pages,profile=extract_monomyth(monomyth,packed)
        check(not a.keys()&pages.keys(),'origin namespace collision')
        a.update(pages);audit['origins'].append(profile);audit['definitions']+=profile['species']
    if radical_red is not None:
        from xgba_shared_dex_rr import extract as extract_rr
        pages,profile=extract_rr(radical_red,packed)
        check(not a.keys()&pages.keys(),'origin namespace collision')
        a.update(pages);audit['origins'].append(profile);audit['definitions']+=profile['species']
    if unbound is not None:
        from xgba_shared_dex_unbound import extract as extract_unbound
        pages,profile=extract_unbound(unbound,packed)
        check(not a.keys()&pages.keys(),'origin namespace collision')
        a.update(pages);audit['origins'].append(profile);audit['definitions']+=profile['species']
    if emerald_expansion is not None:
        from xgba_shared_dex_emerald import extract as extract_emerald
        pages,profile=extract_emerald(emerald_expansion,packed)
        check(not a.keys()&pages.keys(),'origin namespace collision')
        a.update(pages);audit['origins'].append(profile);audit['definitions']+=profile['species']
    if odyssey is not None:
        from xgba_shared_dex_odyssey import extract as extract_odyssey
        pages,profile=extract_odyssey(odyssey,packed)
        check(not a.keys()&pages.keys(),'origin namespace collision')
        a.update(pages);audit['origins'].append(profile);audit['definitions']+=profile['species']
    if include_items:
        from xgba_shared_item_catalogue import extract as extract_items,FR_ID,GG_ID,RR_ID,HNS_ID,EE_ID,UB_ID,OD_ID
        audit['item_origins']=[];audit['item_definitions']=0
        for donor,origin in ((fr,FR_ID),(gg,GG_ID),(heart_soul,HNS_ID),(radical_red,RR_ID),(unbound,UB_ID),(emerald_expansion,EE_ID),(odyssey,OD_ID)):
            if donor is None:continue
            pages,profile=extract_items(donor,origin,packed)
            check(not a.keys()&pages.keys(),'item origin namespace collision')
            a.update(pages);audit['item_origins'].append(profile);audit['item_definitions']+=profile['items']
    a['xgba.shared-dex.audit.json']=packed(audit);return build(a,output),audit
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for a in ('firered','ghost','output'):p.add_argument(a,type=Path)
    p.add_argument('--heart-soul',type=Path)
    p.add_argument('--monomyth',type=Path)
    p.add_argument('--radical-red',type=Path)
    p.add_argument('--unbound',type=Path)
    p.add_argument('--emerald-expansion',type=Path)
    p.add_argument('--odyssey',type=Path)
    p.add_argument('--include-items',action='store_true')
    args=p.parse_args();manifest,audit=union(args.firered.read_bytes(),args.ghost.read_bytes(),args.output,heart_soul=args.heart_soul.read_bytes() if args.heart_soul else None,monomyth=args.monomyth.read_bytes() if args.monomyth else None,radical_red=args.radical_red.read_bytes() if args.radical_red else None,unbound=args.unbound.read_bytes() if args.unbound else None,emerald_expansion=args.emerald_expansion.read_bytes() if args.emerald_expansion else None,odyssey=args.odyssey.read_bytes() if args.odyssey else None,include_items=args.include_items);print(manifest);print(json.dumps(audit,sort_keys=True))
