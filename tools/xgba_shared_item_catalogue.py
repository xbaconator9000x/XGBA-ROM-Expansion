"""Private origin item metadata/graphics; identity evidence is not a bag writer."""
import struct
from xgba_foreign_ghost_rowlet_pages import check,digest,lz_page
from xgba_shared_dex_extract import FR,GG
from xgba_shared_dex_rr import RR_SHA
from xgba_shared_dex_hns import SHA as HNS_SHA
from xgba_shared_dex_emerald import SHA as EE_SHA, ORIGIN as EE_ID
from xgba_shared_dex_unbound import SHA as UB_SHA, ORIGIN as UB_ID
from xgba_shared_dex_odyssey import OD_ROM_SHA, ORIGIN as OD_ID
from xgba_tardis_odyssey_machine import validate_rom as validate_odyssey
from xgba_tardis_machine_bag import load_profiles
from xgba_native_held_effects import review_firered_lucky_egg, FR_LUCKY_DESC, review_hns_lucky_egg, HNS_LUCKY_DESC, review_firered_oran_berry, FR_ORAN_DESC, review_hns_oran_berry, HNS_ORAN_DESC, review_hns_leftovers

BASE=0x08000000
FR_ID='firered-stock.1.0'; GG_ID='ghost-grey.1.0.5'; RR_ID='radical-red.4.1'; HNS_ID='heart-soul.2.0.6'
PROFILES={
    FR_ID:(FR.sha,0x3db028,374,0x3d4294,'firered'),
    GG_ID:(GG.sha,0x3db028,374,0x3d4294,None),
    RR_ID:(RR_SHA,0x13c0000,749,0x13c8100,None),
    HNS_ID:(HNS_SHA,0x78efc0,900,None,'johto'),
    EE_ID:(EE_SHA,0x6969b8,873,None,'hoenn'),
    UB_ID:(UB_SHA,0x876200,728,0x25a554,None),
    OD_ID:(OD_ROM_SHA,0x3db028,374,0x3d4294,None),
}
# Explicit item identity reviews, never inferred from equal IDs/names. Each
# tuple is (native slot, native hold effect, native hold parameter).
HELD_IDENTITIES={
    FR_ID:{139:('ORAN_BERRY',1,10),186:('CHOICE_BAND',29,0),197:('LUCKY_EGG',40,0),200:('LEFTOVERS',43,10),219:('SHELL_BELL',62,8)},
    GG_ID:{186:('CHOICE_BAND',29,0)},
    RR_ID:{186:('CHOICE_BAND',29,0),200:('LEFTOVERS',43,10),219:('SHELL_BELL',62,8)},
    HNS_ID:{442:('CHOICE_BAND',29,0),470:('LUCKY_EGG',39,0),472:('LEFTOVERS',41,10),473:('SHELL_BELL',44,8),520:('ORAN_BERRY',1,10)},
    EE_ID:{442:('CHOICE_BAND',25,0),472:('LEFTOVERS',37,10),473:('SHELL_BELL',40,8)},
    UB_ID:{200:('LEFTOVERS',43,10),219:('SHELL_BELL',62,8)},
    OD_ID:{186:('CHOICE_BAND',29,0),200:('LEFTOVERS',43,10),219:('SHELL_BELL',62,8)},
}
REVIEWED_DESC={
    FR_ID:{139: FR_ORAN_DESC, 186: 'b870145f960a51e2543034217c874c1ee7e7b183f18367984553abeb1bded997', 197: FR_LUCKY_DESC, 200: '144185a0cc2143134bff8514bcff0f0d3a6615f9a224f9f21008da7798015874', 219: '2e82bcc85cd478cbd6f5a25471fdcc65e333585c0a4fa5c5b13d87f11d4598e0'},
    GG_ID:{186: 'e99d5a1dd226cee683e6843972e1bd87cb94a9bcc3535c0a1c4b76a9c082dc17'},
    RR_ID:{186: 'a05de5aa9fb6b8534b57e13f2c74b35500ed4ae0cf4cd8539030e37bb61eca8e', 200: 'ca75d6c9ed0d9eec245bc7f9344d329999b22dc3b25e12707ec2f056ee713d29', 219: '38f0cea9a28fade63054fa0779991f6f2915a71490d67bcd083d2ad726b86f33'},
    HNS_ID:{442: '636ee72f334beae0ea5d4c6b970f7ebd201915834b18a75479905ba0c8fffca0', 470: HNS_LUCKY_DESC, 472: 'bbf70f79aadd2933fb765e2e709823f2c18139a4b368248ac5c790a6389a7de8', 473: '9a9ae485902c737e07d9f32a24dd7e38dead57a144f60dba2acf29ebb616ac64', 520:HNS_ORAN_DESC},
    EE_ID:{442:'8a5dc965b98887026c090196ace99c91f8edde1bfbd21c87bd88550e04a242fd',472:'f46ae52893e943f3e564b36726bf77f4c23102f2f838f462bc40b1caa1a4825a',473:'1661476df3d9f0816b0ef0240dc41397e19ff41e7b2109a3565f389648f3caa7'},
    UB_ID:{200:'ca75d6c9ed0d9eec245bc7f9344d329999b22dc3b25e12707ec2f056ee713d29',219:'38f0cea9a28fade63054fa0779991f6f2915a71490d67bcd083d2ad726b86f33'},
    OD_ID:{186:'17bf86e6b7281223e944a99c038acc65b18ae09b687984546c2b6704a21efc75',200:'ca75d6c9ed0d9eec245bc7f9344d329999b22dc3b25e12707ec2f056ee713d29',219:'38f0cea9a28fade63054fa0779991f6f2915a71490d67bcd083d2ad726b86f33'},
}
# Ghost Grey renames/reworks item slots; even equivalent functions do not
# authorize converting e.g. Rotten Food into Leftovers. They remain local.
def u32(r,o):return struct.unpack_from('<I',r,o)[0]
def u16(r,o):return struct.unpack_from('<H',r,o)[0]
def span(rom,ptr,size,align=1):
    off=ptr-BASE;check(0<=off<=len(rom)-size and off%align==0,'item pointer outside origin')
    return rom[off:off+size]
def text(rom,ptr,bound):
    off=ptr-BASE;check(0<=off<len(rom),'item text pointer outside origin')
    end=rom.find(b'\xff',off,min(off+bound,len(rom)))
    check(end>=off,'item string unterminated')
    return rom[off:end+1]
def normalized_name(raw):
    # Only the literal ASCII-compatible glyphs used by the explicit held review.
    result=[]
    for b in raw:
        if b==255:break
        if b==0:continue
        if 0xbb<=b<=0xd4:result.append(chr(65+b-0xbb))
        elif 0xd5<=b<=0xee:result.append(chr(65+b-0xd5))
        else:return None
    return ''.join(result)

def smol_icon(rom,ptr):
    h,h2=struct.unpack('<II',span(rom,ptr,8,4));mode=h&15
    size=((h>>4)&0x3fff)*4;symbols=h>>18;bits=(h2>>6)&0x1fff;lo=h2>>19
    check(1<=mode<=6 and size==288,'unexpected modern item icon geometry')
    sym=mode in (2,3,5,6);low=mode in (4,5,6)
    length=8+12*(sym+low)+4*(bits if sym or low else 0)+(((0 if sym else 2*symbols)+(0 if low else lo)+3)&~3)
    return span(rom,ptr,length,4)

def extract(rom,origin,packed):
    check(origin in PROFILES,'unknown item origin')
    sha,base,limit,icon_table,source_profile=PROFILES[origin]
    check(digest(rom)==sha,'exact item donor required')
    check(u32(rom,0x1c8)==BASE+base,'native item registry drift')
    if icon_table is not None:
        check(u32(rom,0x9899c)==BASE+icon_table,'native item icon registry drift')
    modern=origin in (HNS_ID,EE_ID)
    stride=48 if origin==EE_ID else 44
    # Exact EE source-linked 60-row item/move table (row0 sentinel).
    machine_moves={}
    if origin==EE_ID:
        native=tuple(struct.iter_unpack('<HH',rom[0x6968c8:0x6968c8+240]))
        check(native[0]==(0,0) and len(native)==60,'EE machine registry drift')
        machine_moves=dict(native[1:]);check(len(machine_moves)==59 and all(0<m<935 for m in machine_moves.values()),'EE machine row drift')
    elif origin==OD_ID:
        validate_odyssey(rom)
        machine_moves={297:331,307:202,328:332}
    # Existing FR/H&S bag rules are referenced, not redefined or broadened.
    reviewed=load_profiles()[source_profile] if source_profile else None
    if origin in (UB_ID,OD_ID):
        from xgba_tardis_shared_transition import load_profiles as campaign_profiles
        reviewed=campaign_profiles()['borrius' if origin==UB_ID else 'talrega']
    pages={};excluded={};n=held_count=identities=rule_count=dynamic=palette_pending=id_mismatch=pointer_names=0
    for i in range(1,limit+1):
        at=base+i*stride;b=rom[at:at+stride]
        nameptr=None;shop_ptr=None
        if modern:
            nameptr=u32(b,20);name=text(rom,nameptr,64);descptr=u32(b,12)
            if name==b'\xac'*8+b'\xff':
                excluded[str(i)]='native question-mark placeholder';continue
            price=u32(b,0);secondary=u16(b,4);hold,param=b[28:30]
            flags=b[30];pocket=flags>>3;importance=flags&3
            field=u32(b,8);effect=u32(b,16);battle_func=None;battle_usage=b[33]
            iconptr,palptr=u32(b,36),u32(b,40)
            native_id=None
            if origin==EE_ID:shop_ptr=u32(b,44)
        else:
            native_id=u16(b,14)
            if origin in (UB_ID,OD_ID):
                # Native slot indexing is explicit. Some records have different
                # declared item IDs (including zero); never substitute those IDs.
                if origin==UB_ID and b[3] in (8,9):
                    check(u32(rom,0x9f3284)==0x080001c8,'UB name accessor drift')
                    nameptr=u32(b,0);name=text(rom,nameptr,64);pointer_names+=1
                else:
                    end=b[:14].find(b'\xff')
                    check(end>=0,'native item name unterminated')
                    name=b[:end+1]
                if name[0] in (0,255,0xac):
                    excluded[str(i)]='native blank/question-mark item record';continue
                id_mismatch+=native_id!=i
            else:
                if native_id==0:
                    check((name:=b[:14]).startswith(b'\xac'*8) or (origin==RR_ID and i==375),
                        'unexpected empty native item row')
                    excluded[str(i)]='native unused item record';continue
                check(native_id==i or (origin in (GG_ID,RR_ID) and i in (192,193) and native_id==255),
                    'unexpected native declared item ID mismatch')
                end=b[:14].find(b'\xff')
                if end<0 and i in (192,193) and native_id==255:end=14
                check(end>0,'native item name unterminated')
                name=b[:end+1]
                id_mismatch+=native_id!=i
            descptr=u32(b,20);price=u16(b,16)
            hold,param=b[18:20];importance=b[24];pocket=b[26]
            field=u32(b,28);effect=None;battle_func=u32(b,36);battle_usage=b[32]
            secondary=b[40];flags=None
            iconptr,palptr=struct.unpack_from('<II',rom,icon_table+8*i)
        check(name[-1]==255 and name[0] not in (0,255),'invalid native item name')
        desc=text(rom,descptr,512)
        for ptr in (field,battle_func,shop_ptr):
            if ptr:span(rom,ptr&~1,2,2)
        if effect:span(rom,effect,1)
        cid=f'{origin}.item.{i:04x}';gfx={}
        unresolved_palette_pointer=None
        if iconptr or palptr:
            check(iconptr and palptr,'incomplete native icon pointers')
            if modern:
                data=smol_icon(rom,iconptr);pal=span(rom,palptr,32,2)
                key='icon.smol';codec='smol'
            else:
                data=lz_page(rom,iconptr,288)
                if origin==UB_ID and i==503:
                    check(span(rom,palptr,4)==bytes.fromhex('0a200000'),'UB unresolved palette header drift')
                    pal=None;unresolved_palette_pointer=palptr;palette_pending+=1
                else:pal=lz_page(rom,palptr,32)
                key='icon.tiles';codec='raw-4bpp'
            for k,blob,ptr,co,size in ((key,data,iconptr,codec,288),('icon.palette',pal,palptr,'raw-bgr555',32)):
                if blob is None:continue
                pages[cid+'.'+k]=blob
                gfx[k]=dict(address=ptr,bytes=len(blob),decoded_bytes=size,codec=co,sha256=digest(blob))
        else:
            check(modern and 582<=i<=689,'unexpected missing item icon')
            dynamic+=1
        identity=None
        if i in HELD_IDENTITIES[origin]:
            semantic,h,p=HELD_IDENTITIES[origin][i]
            check((hold,param)==(h,p) and normalized_name(name)==semantic.replace('_','')
                  and digest(desc)==REVIEWED_DESC[origin][i],
                  'reviewed held item record drift')
            identity=dict(key='held:'+semantic,evidence='reviewed-origin-name-description-held-effect',destination_behavior='native-unmapped',description_sha256=digest(desc))
            identities+=1
        existing=None
        if reviewed and i in reviewed.native:
            rule=reviewed.native[i]
            existing=dict(source_pin=reviewed.pin,semantic=rule.semantic,policy=rule.policy,regional_local=rule.local)
            rule_count+=1
        d=dict(canonical_id=cid,origin=dict(id=origin,sha256=sha),native_slot=i,
            native_declared_item_id=native_id,name_raw=name.hex(),native_name_pointer=nameptr,description_raw=desc.hex(),description_pointer=descptr,
            native_record_raw=b.hex(),price_native=price,hold_effect_native=hold,hold_parameter_native=param,
            importance_native=importance,pocket_native=pocket,secondary_native=secondary,
            field_handler_pointer=field,battle_handler_pointer=battle_func,native_effect_pointer=effect,
            battle_usage_native=battle_usage,flags_native=flags,graphics=gfx,
            native_machine_move_id=machine_moves.get(i),shop_criteria_pointer=shop_ptr,
            unresolved_icon_palette_pointer=unresolved_palette_pointer,
            graphics_status='native-static-palette-unresolved' if unresolved_palette_pointer else ('native-static' if gfx else 'native-dynamic-unresolved'),
            reviewed_held_identity=identity,existing_bag_rule=existing,
            transfer_policy='existing-reviewed-bag-rule-only' if existing and not existing['regional_local'] else 'origin-local',mechanics='origin-native-unmapped')
        if origin==FR_ID and i==139:
            d['native_behavior_review']=review_firered_oran_berry(rom)
        elif origin==FR_ID and i==197:
            d['native_behavior_review']=review_firered_lucky_egg(rom)
        elif origin==HNS_ID and i==472:
            d['native_behavior_review']=review_hns_leftovers(rom)
        elif origin==HNS_ID and i==520:
            d['native_behavior_review']=review_hns_oran_berry(rom)
        elif origin==HNS_ID and i==470:
            d['native_behavior_review']=review_hns_lucky_egg(rom)
        pages[cid+'.definition.json']=packed(d)
        n+=1;held_count+=bool(hold)
    return pages,dict(origin=origin,sha256=sha,items=n,excluded=excluded,held_effect_records=held_count,
        reviewed_held_identities=identities,existing_bag_rules=rule_count,dynamic_icons_unresolved=dynamic,unresolved_static_palettes=palette_pending,
        native_declared_id_mismatches=id_mismatch,pointer_names=pointer_names,native_machine_move_records=len(machine_moves),runtime_bindings=0)

