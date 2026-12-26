"""Private three-world pilot: exact stock FR only, no Scrappy alias.
Ghost Rowlet remains explicitly in canonical custody throughout stock FR
visit. This deliberately limited diagnostic is not full sidecar execution.
"""
import struct,copy
from pathlib import Path
from xgba_tardis_pair_ledger import *
from xgba_tardis_stock_fr_installer import build as fr_build
from xgba_tardis_walk_entry import code,menu
from xgba_rr_resident_avatar import RUN_ORDER
from xgba_tardis_fr_roster import FR_FLAGS,FR_GET_POKEMON
from xgba_tardis_party import put32

FR='firered'
FR_ROM='4f18d158e2183eab71b81410f6526c6f45d72eebcc995c9acb03d9fc1ebfa7e7'
FR_SEED='4cdb8445ca1fed5639f5d7ad65795c5fff1867b5d69d35747f4e7a5b5e9fe116'
GG_PROGRESS='a745928422ca7a4d78029336c48e0d0490e2d2282714f4c9bd8f0ee2f0e5dff1'
RR_PROGRESS='295527ffc97a909db0a54aa9aebc2d754912d4261f921e0df3326cb45557650c'
MIXED='xgba-pair-plus-fr-custody-v1'
def build_fr(stock,hns,art,tc):
    require(digest(hns)=='cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191','wrong H&S avatar donor')
    b=fr_build(stock,art);require(digest(b)=='9c1fb82a8dd6fde8e1dbdd38833d851f43d33cc4332c4d7a5ba7c083cf491ad3','R51 candidate drift')
    o=bytearray(b);free=0xfff400;asm,syms=code(tc,0x020370d0,free)
    script=menu(0x08000000+free+len(asm),syms,1,0x08ff0001,20,14,static_id=65)
    require(b[free:free+len(asm+script)]==b'\xff'*len(asm+script),'boarding span occupied')
    ev=u32(b,0x35061c)-0x08000000;ob=u32(b,ev+4)-0x08000000;row=ob+3*24
    require(struct.unpack_from('<hh',b,row+4)==(20,13),'native box geometry')
    put32(o,row+16,0x08000000+free+len(asm));o[free:free+len(asm+script)]=asm+script
    gt=u32(b,0x5f2f4)-0x08000000;desc=u32(b,gt)-0x08000000;frames=u32(b,desc+28)-0x08000000
    require(desc==0x3a3bb0 and frames==0x3a00a0,'FR player descriptor')
    walk,run=0x35bb68,0x35c768
    require(all(u32(b,frames+8*i)==0x08000000+walk+256*i for i in range(9)) and all(u32(b,frames+8*(i+9))==0x08000000+run+256*i for i in range(11)),'FR frame geometry')
    o[walk:walk+9*256]=hns[0x51f954:0x51f954+9*256]
    o[run:run+11*256]=b''.join(hns[0x520254+256*i:0x520254+256*(i+1)] for i in RUN_ORDER)
    pal=0xfff040;palbase=u32(b,0x5f4d8)-0x08000000
    rows=bytearray(b[palbase:palbase+20*8]);end=b[palbase+20*8:palbase+21*8]
    require(end==bytes.fromhex('00000000ff110000') and all(u32(b,a)==0x08000000+palbase for a in (0x5f4d8,0x5f570,0x5f5c8)),'FR palette table')
    for i,(tag,src) in enumerate(((0x111d,0x51f934),(0x111f,0x51f914))):
        at=pal+24*8+i*32;require(b[at:at+32]==b'\xff'*32,'FR palette occupied')
        rows.extend(struct.pack('<IHxx',0x08000000+at,tag));o[at:at+32]=hns[src:src+32]
    rows.extend(end);require(b[pal:pal+len(rows)]==b'\xff'*len(rows),'FR palette rows occupied')
    o[pal:pal+len(rows)]=rows
    for a in (0x5f4d8,0x5f570,0x5f5c8):put32(o,a,0x08000000+pal)
    struct.pack_into('<HH',o,desc+2,0x111d,0x111f)
    require(digest(o)==FR_ROM,'FR mixed ROM fingerprint drift')
    return bytes(o)
def fr_card(rr):
    require(kind(rr,RR).startswith(RR) and rr[84]==6 and u16(rr,34)==0 and u32(rr,36)==186,'unreviewed FR compatible record')
    b=mon(rr,RR);g=bytearray(b['G']);a=bytearray(b['A']);m=bytearray(b['M']);head=bytearray(rr[:32])
    require(u16(g,0)==155 and u16(g,10)==3 and u32(m,4)>>30==0 and u32(rr,0)&1==0,'unreviewed ordinary Blaze selector')
    require(a[:8]==struct.pack('<4H',33,43,0,0),'unreviewed Tackle/Leer')
    g[10:12]=bytes(2);a[10:12]=bytes(2);head[28:32]=bytes(4)
    m[1]=197;put16(m,2,(u16(m,2)&0x87ff)|(4<<11))
    return pack_record(head,dict(G=bytes(g),A=bytes(a),E=b['E'],M=bytes(m)),rr[80:])
def prepare_fr(raw,rr):
    require(digest(raw)==FR_SEED and digest(rr)==RR_PROGRESS,'exact normal FR and projected RR witnesses required')
    g,s=checked_sections(raw,FR_LAYOUT);_,r=checked_sections(rr,RR_LAYOUT);q=s[1];z=s[0]
    require(raw[q:q+6]==bytes.fromhex('14000e000300') and u32(raw,q+0x34)==0 and raw[q+0x928:q+0x940]==bytes.fromhex('0498000014000d0003080000000000005400ff0800000000'),'native FR Pallet seed drift')
    require(rr[r[0]+8]==0 and raw[z+8]==0,'unreviewed trainer gender')
    c=fr_card(rr[r[1]+0x38:r[1]+0x9c])
    o=bytearray(raw);o[z:z+9]=rr[r[0]:r[0]+9];o[z+10:z+14]=rr[r[0]+10:r[0]+14]
    put32(o,q+0x34,1);o[q+0x38:q+0x9c]=c
    put32(o,q+0x928+16,0x08fff438)
    flag=FR_FLAGS+FR_GET_POKEMON//8;sid=1+flag//3968;at=s[sid]+flag%3968
    o[at]|=1<<(FR_GET_POKEMON%8)
    for i in {0,1,sid}:put16(o,s[i]+0xff6,checksum(o[s[i]:s[i]+FR_LAYOUT[i][1]]))
    checked_sections(o,FR_LAYOUT);require(partida(o,FR_LAYOUT)[1]==[c],'FR projected native party readback')
    return bytes(o)
def initialize_mixed(g,r,fr,active_progress,generation):
    require(digest(active_progress)==GG_PROGRESS,'exact native progressed seed')
    pair=initialize(g,r,GG,generation)
    projected,_=stage(pair,GG,RR,generation,active_progress,r)
    require(digest(projected)==RR_PROGRESS,'mixed private RR anchor drift')
    expected=prepare_fr(fr,projected)
    _,cards=partida(expected,FR_LAYOUT)
    return expected,{'schema':MIXED,'active':GG,'generation':generation,'pair':pair,
                     'fr':{'sha256':digest(expected),'generation':checked_sections(expected,FR_LAYOUT)[0],'card':cards[0].hex()},
                     'custody':None}
def mixed_stage(doc,s,t,generation,source,target):
    require(doc and doc['schema']==MIXED and doc['generation']==generation and doc['active']==s,'stale mixed owner/generation')
    out=copy.deepcopy(doc);pair=out['pair'];fr=out['fr']
    if {s,t}=={GG,RR}:
        require(out['custody'] is None,'mixed custody still active')
        result,newpair=stage(pair,s,t,generation,source,target);out['pair']=newpair
    elif (s,t)==(RR,FR):
        require(pair['active']==RR and pair['generation']==generation and out['custody'] is None,'invalid pair ownership')
        sg,src,_=records(source,RR)
        require(set(src)==set(pair['entries']) and all(src[k].hex()==e['views'][RR] for k,e in pair['entries'].items()),'RR changed since reviewed pair; return via reviewed Ghost bridge first')
        require(sg>=pair['flash'][RR]['generation'] and (sg>pair['flash'][RR]['generation'] or digest(source)==pair['flash'][RR]['sha256']),'stale RR owner')
        require(digest(target)==fr['sha256'] and partida(target,FR_LAYOUT)[1]==[bytes.fromhex(fr['card'])],'FR dormant native drift')
        held=[(k,e) for k,e in pair['entries'].items() if e['origin']==GG];compatible=[(k,e) for k,e in pair['entries'].items() if e['origin']==RR]
        require(len(held)==len(compatible)==1 and fr_card(src[compatible[0][0]]).hex()==fr['card'],'FR prepared representation mismatch')
        # Explicit non-playable custody: original exact canonical bytes retained
        # in the ledger; no substitute ability, no duplication, no native slot.
        out['custody']={'origin_id':held[0][1]['kind'],'identity':held[0][0],
                        'record_sha256':digest(bytes.fromhex(held[0][1]['canonical'])),
                        'reason':'stock FireRed lacks native Scrappy'}
        pair['flash'][RR]={'sha256':digest(source),'generation':sg}
        result=target
    elif (s,t)==(FR,RR):
        require(pair['active']==RR and out['custody'] is not None,'no pending FR custody')
        g,cards=partida(source,FR_LAYOUT)
        require(g>=fr['generation'] and (g>fr['generation'] or digest(source)==fr['sha256']) and cards==[bytes.fromhex(fr['card'])],'FR native party delta not yet reviewed')
        require(digest(target)==pair['flash'][RR]['sha256'],'RR dormant changed')
        held=out['custody'];e=pair['entries'][held['identity']]
        require(e['kind']==held['origin_id'] and digest(bytes.fromhex(e['canonical']))==held['record_sha256'],'custody changed')
        out['fr']={**fr,'sha256':digest(source),'generation':g};out['custody']=None
        pair['generation']=generation+1
        result=target
    else:raise ValueError('mixed route not reviewed; use RR↔FR and RR↔Ghost')
    out.update(active=t,generation=generation+1);return result,out

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='operation',required=True)
    b=sub.add_parser('build')
    for name in ('stock','hns','art','toolchain','output'):b.add_argument(name,type=Path)
    f=sub.add_parser('prepare')
    for name in ('normal_fr','projected_rr','output'):f.add_argument(name,type=Path)
    a=p.parse_args()
    if a.operation=='build':
        payload=build_fr(a.stock.read_bytes(),a.hns.read_bytes(),a.art,a.toolchain)
    else:payload=prepare_fr(a.normal_fr.read_bytes(),a.projected_rr.read_bytes())
    with a.output.open('xb') as out:out.write(payload)
    print(digest(payload))
