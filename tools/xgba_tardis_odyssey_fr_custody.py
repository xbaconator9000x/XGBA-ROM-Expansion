"""Narrow exact native Odyssey plaintext projection of real FR Pallet Bulbasaur.

The original FR raw100 stays authoritative; Odyssey generic origin marker
is only a representational fallback, not a fabricated native encounter.
"""
import struct
from xgba_tardis_party import unpack_record,pack_record,u16,u32,put16
OD_FOREIGN_MET=255
FR_PALLET_MET=88

def require(c,msg):
    if not c:raise ValueError(msg)

def od_project_fr_starter(raw):
    from xgba_tardis_fr_custody import starter_id,starter_pp
    require(len(raw)==100,'Unreviewed Odyssey boxed Pallet starter');starter_id(raw)
    # Native slot0 is Chlorophyll here; slot1 is actual Overgrow as verified
    # cold in native Summary. Bit31 is the destination ability slot, never
    # one of IV low30. FR canonical source retains original slot0.
    _,_,p=unpack_record(raw);h=bytearray(raw[:32]);h[28:32]=bytes(4);m=bytearray(p['M']);m[1]=OD_FOREIGN_MET;m[7]|=0x80
    return bytes(h)+p['G']+starter_pp(p['A'],'fr','od',raw[84])+p['E']+bytes(m)+raw[80:]

def od_fr_starter_id(raw):
    from xgba_tardis_fr_custody import starter_id,starter_pp
    require(len(raw)==100 and raw[28:32]==bytes(4) and u16(raw,32)==1 and raw[69]==OD_FOREIGN_MET,'Unreviewed Odyssey Pallet party record')
    m=bytearray(raw[68:80]);m[1]=FR_PALLET_MET;m[7]&=0x7f
    canonical=pack_record(raw[:32],dict(G=raw[32:44],A=starter_pp(raw[44:56],'od','fr',raw[84]),E=raw[56:68],M=bytes(m)),raw[80:100]);ident=starter_id(canonical)
    require(od_project_fr_starter(canonical)==raw,'Unreviewed Odyssey Pallet native mutation');return ident

def od_restore_fr_starter(original,actual,who,*,native_tm=()):
    from xgba_tardis_fr_custody import starter_id,starter_pp,starter_moves
    require(od_fr_starter_id(actual)==starter_id(original,who),'Odyssey Pallet ownership mismatch')
    expected=od_project_fr_starter(original)
    if actual==expected:return original
    require(actual[:36]==expected[:36] and actual[40]==expected[40] and actual[42:44]==expected[42:44] and actual[62:80]==expected[62:80],'Unreviewed Odyssey Pallet identity/origin/ability/item/moves mutation')
    require(u32(actual,36)>=u32(expected,36) and actual[84]>=expected[84] and all(x<=y<=252 for x,y in zip(expected[56:62],actual[56:62])) and sum(actual[56:62])<=510,'Unreviewed Odyssey Pallet XP/EV mutation')
    before_moves=starter_moves(expected[44:56],'od',expected[84]);after_moves=starter_moves(actual[44:56],'od',actual[84])
    mega=(33,45,72,0);powder=(33,45,72,77)
    # Real Lv15 native Poison Powder acquisition; all five exact native
    # move rows have the same PP35 and semantic effect.
    # Actual native diagnostic teaching of reusable TM19/TM09 replaced
    # Mega Drain with Giga Drain202/Bullet Seed331 on imported Bulbasaur.
    # Only accept an authenticated matching native reusable machine row.
    tmrows={202:307,331:297};new_tm=after_moves[2] in tmrows and after_moves[2]!=before_moves[2] and tmrows[after_moves[2]] in native_tm and after_moves[3]==77 and actual[84]>=15
    tm_progress=(before_moves==(33,45,0,0) and expected[84]<10) or (before_moves==mega and expected[84]<15) or before_moves==powder
    require(before_moves==after_moves or (before_moves==(33,45,0,0) and expected[84]<10<=actual[84] and (after_moves==mega or (after_moves==powder and actual[84]>=15))) or (before_moves==mega and after_moves==powder and expected[84]<15<=actual[84]) or (new_tm and tm_progress),'Unreviewed Odyssey Pallet learned move transition or missing native TM entitlement')
    require(u32(actual,80)==0 and actual[85]==255,'Unreviewed Odyssey Pallet condition')
    # Exact OD species1 native base stats equal stock FR, verified 28-byte
    # row @0x254784+28. Preserve only stat tuples matching actual IV/EV/nature.
    lv=actual[84];iv=u32(actual,72);ev=actual[56:62];nature=u32(actual,0)%25;stats=[]
    for i,b in enumerate((45,49,49,45,65,65)):
        v=((2*b+((iv>>(5*i))&31)+ev[i]//4)*lv)//100
        if i==0:v+=lv+10
        else:
            v+=5
            if nature//5!=nature%5:
                if i-1==nature//5:v=v*110//100
                if i-1==nature%5:v=v*90//100
        stats.append(v)
    hp,mhp,*others=struct.unpack_from('<7H',actual,86)
    require(0<hp<=mhp and (mhp,*others)==tuple(stats),'Unreviewed Odyssey Pallet native stat tuple')
    _,_,before=unpack_record(original)
    canonical=pack_record(original[:32],dict(G=actual[32:44],A=starter_pp(actual[44:56],'od','fr',actual[84]),E=actual[56:68],M=before['M']),actual[80:100])
    starter_id(canonical,who);require(od_project_fr_starter(canonical)==actual,'Lossy Odyssey Pallet reverse projection');return canonical
