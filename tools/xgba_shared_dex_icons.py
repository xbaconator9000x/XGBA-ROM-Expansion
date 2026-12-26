"""Read exact origin-native party icon pages, with no target palette substitution."""
import json,struct
from xgba_foreign_ghost_rowlet_pages import digest,check

BASE=0x08000000
# All profile hashes are checked again, even if this is called outside union().
PROFILES={
    'firered-stock.1.0':('3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac',0x3d37a0,0x3d3e80,0x3d4038,439),
    'ghost-grey.1.0.5':('2acb9cfc6e31400a6fe254cb2f0f061e9e997849a647c39a77cd0e897b2e965c',0x3d37a0,0x3d3e80,0x3d4038,411),
    'radical-red.4.1':('679d112cdfe699c2793d82c7e7999ac9dfca9e222ad5a85d4f8f1e457cd0283f',0x17fe6cc,0x17fe164,0x3d4038,1375),
}
HNS='heart-soul.2.0.6'
HNS_SHA='cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191'

def u32(r,off):return struct.unpack_from('<I',r,off)[0]

def pointer_span(rom,ptr,size,align=1):
    off=ptr-BASE
    check(0<=off<=len(rom)-size and off%align==0,'native icon pointer outside origin ROM')
    return rom[off:off+size]

def palette(rom,table,index,max_index):
    check(0<=index<=max_index,'invalid native icon palette index')
    ptr,tag,pad=struct.unpack_from('<IHH',rom,table+index*8)
    check(tag==56000+index and pad==0,'native icon palette tag mismatch')
    return ptr,pointer_span(rom,ptr,32,2)

def icon(rom,pages,d,prefix,ptr,index,pal_table,max_index):
    data=pointer_span(rom,ptr,1024,4)
    pptr,pal=palette(rom,pal_table,index,max_index)
    for key,blob,address,codec in (('icon.tiles',data,ptr,'raw-4bpp'),('icon.palette',pal,pptr,'raw-bgr555')):
        key=prefix+key
        check(key not in d['graphics'],'duplicate icon graphics key')
        pages[d['canonical_id']+'.'+key]=blob
        d['graphics'][key]=dict(address=address,bytes=len(blob),decoded_bytes=len(blob),
            codec=codec,palette_index=index,width=32,height=32,frames=2,sha256=digest(blob))

def attach_icons(rom,origin,pages,packed):
    """Append source-native icon resources and rewrite definition provenance."""
    if origin==HNS:
        check(digest(rom)==HNS_SHA,'exact H&S icon donor required')
        # Native GetMonIconPtr loads fields 108 and 128; palette lookup loads
        # the byte at species+0x8e, extracts low/high 3 bits respectively.
        check(u32(rom,0x1ce660)==0x087e6544 and u32(rom,0x1ce744)==0x087e65d0
              and u32(rom,0x140)==u32(rom,0x1ce71c)==0x08d39cc0
              and u32(rom,0x1ce55c)==0x08d39ca8,'H&S native icon accessor drift')
        table=0xd39cc0
    else:
        check(origin in PROFILES,'native icon origin unsupported')
        sha,ptrs,indices,table,limit=PROFILES[origin]
        check(digest(rom)==sha,'exact icon donor required')
        check(tuple(u32(rom,s)-BASE for s in (0x138,0x13c,0x140))==(ptrs,indices,table),
              'native icon registry pointer drift')
    n=female=0
    for key in list(pages):
        if not key.startswith(origin+'.species.') or not key.endswith('.definition.json'):continue
        d=json.loads(pages[key])
        check(d['origin']['id']==origin and d['origin']['sha256']==(HNS_SHA if origin==HNS else sha),
              'icon definition origin mismatch')
        if origin==HNS:
            i=d['native_species_id'];check(1<=i<=1523,'H&S icon species range')
            at=0x7e6544+i*268
            selector=rom[at+142]
            icon(rom,pages,d,'',u32(rom,at+108),selector&7,table,5)
            ptr=u32(rom,at+128)
            if ptr:
                icon(rom,pages,d,'female.',ptr,(selector>>3)&7,table,5);female+=1
        else:
            i=d.get('native_graphics_index',d['native_species_id'])
            check(1<=i<=limit,'native icon species range')
            icon(rom,pages,d,'',u32(rom,ptrs+4*i),rom[indices+i],table,5)
        pages[key]=packed(d);n+=1
    check(n>0,'no catalogue definitions for native icons')
    return dict(icon_species=n,female_icon_species=female,icon_pages=2*(n+female))

def attach_monomyth_icon_palettes(rom,pages,packed):
    """Native Monomyth palettes only; compressed icon stream geometry unresolved."""
    from xgba_foreign_rr_battle_diagnostic import MONO_SHA
    origin='monomyth.1.2'
    check(digest(rom)==MONO_SHA,'exact Monomyth icon donor required')
    # Native icon creation loads this pointer table and byte palette index,
    # and native palette loading uses six descriptors at 0x089dfd10.
    check(tuple(u32(rom,k) for k in (0xd25cc,0xd25dc,0xd2614))==
          (0x089df520,0x089dfb78,0x089dfd10),'Monomyth icon accessor drift')
    count=0
    for key in list(pages):
        if not key.startswith(origin+'.species.') or not key.endswith('.definition.json'):continue
        d=json.loads(pages[key])
        check(d['origin']['sha256']==MONO_SHA and d['origin']['id']==origin,'Monomyth icon origin mismatch')
        i=d['native_species_id'];check(1<=i<=404,'Monomyth icon species range')
        ptr=u32(rom,0x9df520+4*i)
        pointer_span(rom,ptr,4,4)
        index=rom[0x9dfb78+i]
        pptr,pal=palette(rom,0x9dfd10,index,5)
        pages[d['canonical_id']+'.icon.palette']=pal
        d['graphics']['icon.palette']=dict(address=pptr,bytes=32,decoded_bytes=32,
            codec='raw-bgr555',palette_index=index,sha256=digest(pal))
        d['native_icon_pointer']=ptr
        d['native_icon_pixels_status']='unresolved-native-compressed-format'
        pages[key]=packed(d);count+=1
    check(count==402,'Monomyth icon catalogue row count drift')
    return dict(icon_palette_species=count,unresolved_icon_pixels=count)
