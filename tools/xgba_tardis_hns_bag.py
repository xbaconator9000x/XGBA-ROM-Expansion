"""Exact H&S 2.0.6 six-pocket bag projection (independent native adapter).

Native pointer table and six capacities were observed in the prepared H&S
diagnostic. Common balls and Potion are the only currently reviewed shared
pair semantics. Key items and TMs are always regional for this lane. No
flag or item-execution patch, no third active portal admission.
"""
import struct
from regional_bag import partition,project,depart,project_pocket
from xgba_tardis_machine_bag import Profile,Rule
from xgba_shared_pc_ledger import digest,require,read,checksum,put16,FLASH,RAM,BASE
from xgba_shared_pc_hns_fr import HNS,HNS_SHA,profiles
from xgba_hns_foreign_rowlet import PREPARED_CANDIDATE,CANDIDATE
from xgba_hns_prepared_portal import PORTAL_CANDIDATE
from xgba_tardis_shared_transition import field_spans,read_pocket
from xgba_shared_dex_hns import text_at
from xgba_shared_pc_live import Aliases,Change,apply_bytes
from xgba_tardis_party import EXPECTED_TABLE,checked_sections
PIN=HNS_SHA
ITEM_BASE=0x78efc0
KEY=0xac
# descriptor order and packed type index, capacities from actual live table
FIELDS={'ordinary':(0x564,236,0),'items':(0xe28,92,1),'balls':(0xa04,39,2),
        'machines':(0xaa0,160,3),'berries':(0xd20,66,4),'key':(0x914,60,5)}
DESCRIPTOR=0x02006dd0
REVIEWS={
 1:('POKE_BALL','balls','a0628e88b7e6d09209e1975d92758fc48f9124a0f6596817604c9e7754d6a16b'),
 2:('GREAT_BALL','balls','3e82e4e41a29423c298561834ea33bee8181c5d435ff74817802297638b0da92'),
 3:('ULTRA_BALL','balls','afd10ec29bd72791f5bedf867d51fa3592f2f54a23d440d69f5d44cc309bacfb'),
 4:('MASTER_BALL','balls','e04312bd0299d4e3c9ed1c6cbbd2d10395e019f91c3159ade5db37515c097951'),
 28:('POTION','items','da8059ca62d726e76659524bfd0db2f38ce3b4a9f64d55e54d0cfa83d510c446'),
}
PROFILE=Profile(HNS,PIN,tuple(Rule(i,'item:'+name,'single-use') for i,(name,_,_) in REVIEWS.items()))
IWRAM=0x8000
LCD=240*160*3
SIZE=RAM+IWRAM+FLASH+LCD
FIELD_CB=(0x081974ed,0x0819a0a1)
MAIN=0x5bd8

def require_field(snapshot):
    require(len(snapshot)==SIZE and struct.unpack_from('<II',snapshot,RAM+MAIN)==FIELD_CB
            and snapshot[RAM+MAIN+0x28:RAM+MAIN+0x32]==bytes(10),
            'H&S native field callbacks or released-input gate differs')

def validate_rom(rom):
    require(len(rom)==0x2000000 and digest(rom)==PIN,'exact original H&S bag donor required')
    require(tuple(struct.iter_unpack('<HH',rom[0xd5d9b0:0xd5d9b0+56]))==EXPECTED_TABLE,
            'H&S native save table differs')
    for i,(_,name,expected) in REVIEWS.items():
        row=rom[ITEM_BASE+i*44:ITEM_BASE+(i+1)*44]
        require(digest(row)==expected and row[30]>>3==FIELDS[name][2] and not row[30]&3,
                'H&S reviewed item rule drift')

def _arr(raw,sec,field):
    off,n,_=field
    key=struct.unpack_from('<H',raw,sec[0]+KEY)[0]
    data=b''.join(raw[a:a+w] for _,a,w in field_spans(sec,(off,n),'hns'))
    return tuple((i,q^key) for i,q in struct.iter_unpack('<HH',data))

def slots(rom,raw):
    validate_rom(rom)
    g,sec=checked_sections(raw,EXPECTED_TABLE)
    require(struct.unpack_from('<I',raw,sec[1])[0]==5,'H&S native save version differs')
    key=struct.unpack_from('<H',raw,sec[0]+KEY)[0];arrays={};seen=set()
    for name,field in FIELDS.items():
        rows=_arr(raw,sec,field);empty=False
        for i,q in rows:
            if not i:
                require(q==0,'H&S encrypted vacancy malformed');empty=True;continue
            require(not empty and i not in seen and 1<=i<=900 and 1<=q<=999,'H&S invalid/duplicate/gapped native item')
            row=rom[ITEM_BASE+i*44:ITEM_BASE+(i+1)*44]
            require(row[30]>>3==field[2] and text_at(rom,struct.unpack_from('<I',row,20)[0])!='ac'*8+'ff',
                    'H&S item belongs to another pocket or is unused')
            require(name!='key' or q==1,'H&S key quantities must be one')
            seen.add(i)
        arrays[name]=rows
    return g,sec,key,arrays

def native(rom,raw):
    g,s,_,a=slots(rom,raw)
    return g,s,tuple((k,i,q) for k,r in a.items() for i,q in r if i)

def capture(rom,raw):
    return partition(PROFILE,native(rom,raw)[2])

def stage_depart(rom,raw,ledger,generation,next_profile):
    return depart(ledger,PROFILE,native(rom,raw)[2],generation,next_profile)

def rewrite(rom,raw,ledger,*,expected_sha,expected_save_generation,compact_shared=False):
    require(ledger.active==HNS and digest(raw)==expected_sha,'stale/invalid H&S destination')
    g,s,key,a=slots(rom,raw)
    require(g==expected_save_generation,'H&S native Save generation differs')
    shared,local=project(ledger,PROFILE)
    require(capture(rom,raw)[1]==local,'H&S local custody differs')
    out=bytearray(raw);allowed=set();changed=set()
    for name in ('balls','items'):
        ids={i for i,(_,p,_) in REVIEWS.items() if p==name}
        rows=project_pocket(a[name],ids,tuple((i,q) for i,q in shared.native if i in ids),compact_shared=compact_shared)
        off,n,_=FIELDS[name]
        data=b''.join(struct.pack('<HH',i,q^key) for i,q in rows);cursor=0
        for sid,start,width in field_spans(s,(off,n),'hns'):
            part=data[cursor:cursor+width];cursor+=width
            if out[start:start+width]!=part:
                out[start:start+width]=part;allowed.update(range(start,start+width));changed.add(sid)
    for sid in changed:
        start=s[sid];put16(out,start+0xff6,checksum(out[start:start+EXPECTED_TABLE[sid][1]]));allowed.update((start+0xff6,start+0xff7))
    require(checked_sections(out,EXPECTED_TABLE)==(g,s),'H&S native bank drift')
    require(capture(rom,out)==(tuple(x for x in shared.ledger if x not in shared.escrow),local),'H&S bag readback differs')
    require(all(x==y or j in allowed for j,(x,y) in enumerate(zip(raw,out))),'H&S unrelated Flash modified')
    return bytes(out)

def _ram(raw,addr,n):
    require(BASE<=addr<=BASE+RAM-n,'H&S live RAM span outside EWRAM')
    return raw[addr-BASE:addr-BASE+n]

def live_aliases(rom,mounted,raw,snapshot,*,prepared_boarded=False,selected_route=0,allow_common_ghost=False):
    """Validate exact full frozen native geometry, complete six pockets and
    trainer/position. This is a read-only safe-field ABI, not a portal guard.
    """
    require(digest(mounted) in (PREPARED_CANDIDATE,CANDIDATE,PORTAL_CANDIDATE) and len(snapshot)==SIZE,
            'reviewed H&S diagnostic candidate/full snapshot required')
    require_field(snapshot)
    require(snapshot[RAM+IWRAM:RAM+IWRAM+FLASH]==raw,'H&S native Flash snapshot differs')
    g,s,sk,a=slots(rom,raw)
    sb2,sb1,pc=struct.unpack_from('<III',snapshot,RAM+0x41d4)
    require(all(x%4==0 for x in (sb1,sb2,pc)),'H&S native pointer alignment differs')
    spans=sorted((addr,addr+n) for addr,n in ((sb1,0x3d00),(sb2,0xb0),(pc,34144)))
    require(all(BASE<=x<y<=BASE+RAM for x,y in spans) and all(x[1]<=y[0] for x,y in zip(spans,spans[1:])),
            'H&S SaveBlock pointer geometry differs')
    saved=raw[s[0]:s[0]+14];live=_ram(snapshot,sb2,14)
    require(type(prepared_boarded)==bool and type(selected_route)==int and type(allow_common_ghost)==bool and selected_route in ((0,3,6) if allow_common_ghost else (0,6)) and (not selected_route or prepared_boarded) and live==saved,'H&S native trainer differs')
    livepos=_ram(snapshot,sb1,10);savedpos=raw[s[1]:s[1]+10]
    if prepared_boarded:
        # Separate exact prepared diagnostic lane, never the production gate.
        require(digest(mounted)==PORTAL_CANDIDATE and livepos[:4]==savedpos[:4]
                and struct.unpack_from('<hhBB',livepos,4)==(23,13,0,0)
                and struct.unpack_from('<hhBB',savedpos,4)==(23,14,0,0)
                and struct.unpack_from('<HH',snapshot,0x1780)==(14,selected_route or 23),
                'H&S prepared native boarding position differs')
    else:require(livepos==savedpos,'H&S native position differs')
    lk=struct.unpack('<H',_ram(snapshot,sb2+KEY,2))[0]
    for name,(off,n,idx) in FIELDS.items():
        ptr,cap,tag,res=struct.unpack('<IBBH',_ram(snapshot,DESCRIPTOR+idx*8,8))
        require((ptr,cap,tag,res)==(sb1+off,n,idx*4,0),'H&S native pocket descriptor differs')
        observed=tuple((i,q^lk) for i,q in struct.iter_unpack('<HH',_ram(snapshot,ptr,n*4)))
        require(observed==a[name],'H&S complete live pocket alias differs')
    return sb1,sb2,pc,lk

def live_plan(rom,mounted,raw,snapshot,ledger,*,prepared_boarded=False,selected_route=0):
    sb1,_,_,lk=live_aliases(rom,mounted,raw,snapshot,prepared_boarded=prepared_boarded,selected_route=selected_route)
    g,s,_,a=slots(rom,raw)
    after=rewrite(rom,raw,ledger,expected_sha=digest(raw),expected_save_generation=g,compact_shared=True)
    _,_,_,b=slots(rom,after);changes=[]
    for name in FIELDS:
        off,n,_=FIELDS[name]
        for j,((i,q),(ni,nq)) in enumerate(zip(a[name],b[name])):
            before=struct.pack('<HH',i,q^lk);want=struct.pack('<HH',ni,nq^lk)
            changes.extend(Change(sb1+off+j*4+k,x,y) for k,(x,y) in enumerate(zip(before,want)) if x!=y)
    require(len(changes)<=1600,'H&S native bag delta too large')
    return after,tuple(changes)

def verify_native_potion(rom,mounted,before,saved,stable,cold):
    """Native UI consumption/ordinary Save witness, not cross-world travel."""
    from regional_bag import RegionalLedger,reconcile
    from xgba_shared_pc_hns_fr import profiles
    def flash(s):return s[RAM+IWRAM:RAM+IWRAM+FLASH]
    a,b=flash(before),flash(saved)
    require(digest(a)=='26a96d77084c92073db1d5e2f6a35a21bcee8f73bf9a18c68553255084b2f23f'
            and digest(b)=='ab9067852ca9ff4e7da878fb9a8493fd7cbc848820845f53c7975f4240d88336'
            and b==flash(stable)==flash(cold),'exact native H&S ordinary Save/cold witness differs')
    for snap in (before,saved,stable,cold):live_aliases(rom,mounted,flash(snap),snap)
    p,q=(read(profiles()[HNS],mounted,r) for r in (a,b))
    require((p.generation,q.generation)==(8,9) and len(p.party)==len(q.party)==3
            and p.party[0]==q.party[0] and p.party[2]==q.party[2] and p.storage==q.storage
            and tuple((i,x,y) for i,(x,y) in enumerate(zip(p.party[1],q.party[1])) if x!=y)==((30,6,0),(86,14,20)),
            'native Potion changed unrelated Pokémon or PC')
    shared,local=capture(rom,a)
    require(shared==(('item:POTION','single-use',1),) and local==(('key',461,1),('key',874,1))
            and capture(rom,b)==((),local),'native shared Potion or regional key custody differs')
    ledger=RegionalLedger(shared,((HNS,local),),HNS,16)
    out=reconcile(ledger,PROFILE,native(rom,b)[2],16)
    require(out.shared==() and out.buckets==ledger.buckets and out.generation==17,
            'canonical native consumption reconciliation differs')
    return out
