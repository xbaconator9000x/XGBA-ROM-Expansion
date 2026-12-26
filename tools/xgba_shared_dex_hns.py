"""Origin-native Heart & Soul 2.0.6 catalogue. No ROM contents are bundled."""
import struct
from collections import Counter
from xgba_foreign_ghost_rowlet_pages import check, digest, lz_page

ORIGIN='heart-soul.2.0.6'
SHA='cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191'
BASE=0x08000000
SPECIES=0x7e6544
MOVE=0x7b5c68
ABILITY=0xd35734
LAST=1523

def u16(raw,off):return struct.unpack_from('<H',raw,off)[0]
def u32(raw,off):return struct.unpack_from('<I',raw,off)[0]
def offset(raw,ptr,size,align=1):
    off=ptr-BASE
    check(0<=off<=len(raw)-size and off%align==0,'invalid H&S pointer/span')
    return off
def text_at(raw,ptr):
    off=offset(raw,ptr,1)
    end=raw.find(b'\xff',off,min(off+64,len(raw)))
    check(end>off,'invalid H&S text')
    return raw[off:end+1].hex()
def cid(i):return f'{ORIGIN}.species.{i:04x}'
def move_ref(i):return f'{ORIGIN}.move.{i:04x}'
def ability_ref(i):return f'{ORIGIN}.ability.{i:04x}'

def picture(raw,ptr):
    off=offset(raw,ptr,8,4);h=u32(raw,off);mode=h&15
    if mode==0:
        size=h>>8;check(size in (2048,4096,8192),'H&S LZ picture geometry')
        return lz_page(raw,ptr,size),size,'raw-4bpp'
    check(1<=mode<=6,'unsupported H&S picture codec')
    size=((h>>4)&0x3fff)*4;symbols=h>>18
    check(size in (2048,4096,8192),'H&S Smol picture geometry')
    h2=u32(raw,off+4);bits=(h2>>6)&0x1fff;lo=h2>>19
    sym_encoded=mode in (2,3,5,6);lo_encoded=mode in (4,5,6)
    payload=(0 if sym_encoded else 2*symbols)+(0 if lo_encoded else lo)
    length=8+12*(sym_encoded+lo_encoded)+4*(bits if sym_encoded or lo_encoded else 0)+((payload+3)&~3)
    offset(raw,ptr,length,4)
    return raw[off:off+length],size,'hns-smol'

def move(raw,i):
    at=MOVE+i*68;b=raw[at:at+68]
    if not any(b) or (BASE<=u32(b,0)<BASE+len(raw) and raw[u32(b,0)-BASE]==255):return {'origin':ORIGIN,'native_id':i,'status':'empty-native-record'}
    typ=u16(b,10);a=u16(b,12)
    return {'origin':ORIGIN,'native_id':i,'record_raw':b.hex(),'name_raw':text_at(raw,u32(b,0)),
            'effect':u16(b,8),'type_id':typ&31,'category':(typ>>5)&3,'power':typ>>7,
            'accuracy':a&127,'pp':b[14],'execution':'origin-native-unmapped'}

def ability(raw,i):
    at=ABILITY+i*28;b=raw[at:at+28];end=b[:20].find(b'\xff')
    check(end>0,'bad H&S ability name')
    return {'origin':ORIGIN,'native_id':i,'name_raw':b[:end+1].hex(),'record_raw':b.hex(),
            'execution':'origin-native-unmapped'}

def ids_at(raw,ptr,width):
    if ptr==0:return [],None
    off=offset(raw,ptr,width,2)
    result=[]
    for j in range(min(1024,(len(raw)-off)//width)):
        i=u16(raw,off+j*width)
        if i==0xffff:return result,ptr
        result.append((i,u16(raw,off+j*width+2)) if width==4 else i)
    raise ValueError('unterminated H&S ID list')

def extract(raw,packed):
    check(len(raw)==1<<25 and digest(raw)==SHA,'exact pinned H&S donor required')
    check(u32(raw,0x1bc)==BASE+SPECIES and u32(raw,0x1cc)==BASE+MOVE,'H&S header registry mismatch')
    pages={};defs={};excluded={};moves=set();abilities=set();counts=Counter()
    for i in range(1,LAST+1):
        b=raw[SPECIES+i*268:SPECIES+(i+1)*268]
        if not any(b[:6]):excluded[str(i)]='empty native row';continue
        check(all(b[:6]),f'partial H&S stats at {i}')
        end=b[44:57].find(b"\xff")
        if end<=0:excluded[str(i)]="missing native species name";continue
        a=list(struct.unpack_from('<3H',b,24));abilities.update(set(a)-{0})
        refs=[];links={}
        for kind,at,width in (('level_up',0x98,4),('teachable',0x9c,2),('egg',0xa0,2)):
            rows,ptr=ids_at(raw,u32(b,at),width);counts[kind]+=len(rows)
            if width==4:
                check(all(0<=lv<=100 for _,lv in rows),f'bad level-up for {i}')
                links['learnset']=[{'native_move_id':j,'level':lv,'move_ref':move_ref(j)} for j,lv in rows]
                refs.extend(j for j,_ in rows)
            else:
                links[kind+'_refs']=[move_ref(j) for j in rows]
                refs.extend(rows)
        check(all(1<=j<1000 for j in refs),f'invalid H&S move ID for {i}');moves.update(refs)
        evo=[];ptr=u32(b,0xa4)
        if ptr:
            start=offset(raw,ptr,12,4)
            for off in range(start,min(start+12*256,len(raw)-11),12):
                method,param,target,pad,conditions=struct.unpack_from('<4HI',raw,off)
                if method==0xffff:break
                check(method and 1<=target<=LAST and pad==0,f'invalid H&S evolution for {i}')
                if conditions:offset(raw,conditions,8,2)
                evo.append({'method':method,'param':param,'target_native_id':target,
                            'target_ref':cid(target),'conditions_pointer':conditions,'raw':raw[off:off+12].hex()})
            else:raise ValueError(f'unterminated H&S evolutions for {i}')
        counts['evolution_edges']+=len(evo)
        gfx={}
        for kind,at in [('front.tiles',0x58),('back.tiles',0x5c),('normal.palette',0x60),('shiny.palette',0x64),
                        ('female.front.tiles',0x70),('female.back.tiles',0x74),('female.normal.palette',0x78),('female.shiny.palette',0x7c)]:
            ptr=u32(b,at)
            if at>=0x6c and not ptr:continue
            if 'tiles' in kind: data,size,codec=picture(raw,ptr)
            else:
                off=offset(raw,ptr,32,2);data,size,codec=raw[off:off+32],32,'raw-bgr555'
            gfx[kind]={'address':ptr,'bytes':len(data),'decoded_bytes':size,'codec':codec,'sha256':digest(data)}
            pages[cid(i)+'.'+kind]=data
        forms,ptr=ids_at(raw,u32(b,0xa8),2)
        check(all(1<=j<=LAST for j in forms),f'invalid H&S form ID for {i}')
        defs[i]={'canonical_id':cid(i),'origin':{'id':ORIGIN,'sha256':SHA},'native_species_id':i,
                 'form':'native-record','name_raw':b[44:44+end+1].hex(),'national_dex_native':u16(b,60),
                 'base_stats_raw':b[:31].hex(),'types_native':list(b[6:8]),'abilities_native':a,
                 'ability_refs':[ability_ref(j) for j in a if j],'evolutions':evo,'form_refs':[cid(j) for j in forms],
                 'graphics':gfx,'mechanics':'origin-native-unmapped',**links}
    for i,d in defs.items():
        missing=[ref for ref in d['form_refs'] if int(ref.rsplit('.',1)[1],16) not in defs]
        d['unavailable_form_refs']=missing;counts['unavailable_form_links']+=len(missing)
        for edge in d['evolutions']:
            edge['target_catalogued']=edge['target_native_id'] in defs;counts['unresolved_evolution_targets']+=not edge['target_catalogued']
        pages[cid(i)+'.definition.json']=packed(d)
    for i in sorted(moves):
        data=move(raw,i);counts['empty_move_records']+=data.get('status')=='empty-native-record';pages[move_ref(i)]=packed(data)
    for i in sorted(abilities):pages[ability_ref(i)]=packed(ability(raw,i))
    from xgba_shared_dex_icons import attach_icons
    counts.update(attach_icons(raw,ORIGIN,pages,packed))
    return pages,{'origin':ORIGIN,'sha256':SHA,'species':len(defs),'forms':0,
                  'native_records_with_form_links':sum(bool(x['form_refs']) for x in defs.values()),
                  'excluded':excluded,'move_refs':len(moves),'ability_refs':len(abilities),
                  'runtime_bindings':0,**dict(counts)}
