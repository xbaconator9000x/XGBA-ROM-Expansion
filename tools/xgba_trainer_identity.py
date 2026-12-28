"""One campaign trainer, never one new OT per world.

Only reviewed native layouts are admitted. First-visit bootstrap is a separate
operation on an exact empty native save, before a region is resident or grants
a starter. Existing campaign worlds must already agree; no late OT rewriting,
badge bypass, or blanket obedience override.
"""
from dataclasses import dataclass
from hashlib import sha256
import struct
from xgba_tardis_shared_potion import FR_LAYOUT, EXPECTED_TABLE, FR_SHA, FR_TABLE, HNS_SHA, checked_sections, checksum
from xgba_tardis_rr_party_witness import RR_LAYOUT, RR_SHA, RR_SECTOR_TABLE
from xgba_whole_hns_profile import TABLE as HNS_TABLE
from xgba_tardis_ghost_bag import PIN as GG_SHA

HNS,FR,GG,RR='heart-soul','firered','ghost-grey','radical-red'
SCHEMA='xgba-campaign-trainer-v1'

def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(raw):return sha256(raw).hexdigest()
def name(raw):
    require(isinstance(raw,bytes) and 1<=len(raw)<=8,'invalid native trainer name')
    text=raw.split(b'\xff',1)[0]
    require(1<=len(text)<=7 and all(x==0 or 0xbb<=x<=0xee for x in text),'unreviewed native trainer name charset')
    return text
@dataclass(frozen=True)
class Trainer:
    name:bytes
    gender:int
    ot_id:int                 # complete 32-bit TID | SID<<16, not displayed TID
    def __post_init__(self):
        require(name(self.name)==self.name and type(self.gender)is int and self.gender in (0,1)
                and type(self.ot_id)is int and 0<=self.ot_id<=0xffffffff,'invalid canonical campaign trainer')
    @property
    def tid(self):return self.ot_id&0xffff
    @property
    def sid(self):return self.ot_id>>16
    def native(self):return self.name+b'\xff'*(8-len(self.name))+bytes([self.gender])
    def doc(self):return {'schema':SCHEMA,'name':self.name.hex(),'gender':self.gender,'ot_id':self.ot_id}
    @classmethod
    def from_doc(cls,data):
        require(isinstance(data,dict) and set(data)=={'schema','name','gender','ot_id'} and data['schema']==SCHEMA
                and isinstance(data['name'],str),'malformed campaign trainer document')
        try:n=bytes.fromhex(data['name'])
        except ValueError:raise ValueError('malformed trainer name encoding') from None
        require(n.hex()==data['name'],'non-canonical trainer name encoding')
        return cls(n,data['gender'],data['ot_id'])

@dataclass(frozen=True)
class Layout:
    donor:str
    size:int
    table:int
    sections:tuple
    count:int
    party:int
    count_bytes:int
    box_width:int
    box_count:int
    # RR's reviewed native PC window is only 30 slots; the entire larger
    # record area must be blank for *first-visit* provisioning.
    box_record_end:int
    fusion_start:int|None=None

LAYOUTS={
    HNS:Layout(HNS_SHA,32<<20,HNS_TABLE,EXPECTED_TABLE,0x238,0x23c,1,80,420,33604,33744),
    FR:Layout(FR_SHA,16<<20,FR_TABLE,FR_LAYOUT,0x34,0x38,4,80,420,33604),
    GG:Layout(GG_SHA,32<<20,FR_TABLE,FR_LAYOUT,0x34,0x38,4,80,420,33604),
    RR:Layout(RR_SHA,32<<20,RR_SECTOR_TABLE,RR_LAYOUT,0x34,0x38,4,58,30,33064),
}
# Exact reviewed native starts only. R92 RR normal pre-starter Pallet save
# independently reviewed. Arbitrary empty progressed saves remain refused.
FIRST_VISITS={HNS:frozenset(('a64d6810fbd647698a38a2b0b0242fb5aba53950ee089f95958fa77348821fd0',
                                '3e0d45d056232c1714a930b2b33b3113eabd4a87c67bccd8813dda17210221bd')),
              RR:frozenset(('3af60c72969e7de448a4cccae2c5360ce73a3759b45c419c00f9036c5eb2787a',)),
              GG:frozenset(('0eb8e50081a6b04b3ce2ca5d2b404dc51c259b8f2106a5f0c83e58fc5aec5a5f',
                           '660c854ba796a45f7e31ed4abcf776879bdf1de9080910d937274b5406b34e89'))}

def from_native(raw):
    require(len(raw)>=14 and 255 in raw[:8],'invalid native trainer field')
    return Trainer(name(raw[:8]),raw[8],int.from_bytes(raw[10:14],'little'))

@dataclass(frozen=True)
class Snapshot:
    world:str
    generation:int
    sections:dict
    player:Trainer
    flash:bytes
    party:tuple
    storage:bytes
    boxes:tuple

def _read(world,raw):
    require(world in LAYOUTS,'unreviewed trainer layout')
    p=LAYOUTS[world];g,s=checked_sections(raw,p.sections);b=s[1];z=s[0]
    n=int.from_bytes(raw[b+p.count:b+p.count+p.count_bytes],'little')
    require(0<=n<=6,'invalid native party count')
    party=tuple(raw[b+p.party+100*i:b+p.party+100*(i+1)] for i in range(n))
    # This parser reads ownership headers out of active native records only.
    # Each actual codec remains responsible for full species and move safety.
    st=b''.join(raw[s[i]:s[i]+p.sections[i][1]] for i in range(5,14))
    end=4+p.box_width*p.box_count
    require(not any(st[end:p.box_record_end]),'unreviewed PC record region occupied')
    if p.fusion_start is not None:require(not any(st[p.fusion_start:]),'unsupported native fusion storage')
    boxes=tuple((i,c) for i in range(p.box_count) if any(c:=st[4+i*p.box_width:4+(i+1)*p.box_width]))
    return Snapshot(world,g,s,from_native(raw[z:z+14]),raw,party,st,boxes)

NATIVE_OWNERSHIP_ABI=(
    (0x4425c,0x442d8,'b23915caeb62d51e58b7c3772073331c61dd4f565dbe9707615a95d099ee3121'),
    (0x1d438,0x1d744,'376181832a3cb8c650aa2e2ea94bd8c16d54403c546beaf5792634e6e50d040a'),
    (0x1d3c0,0x1d438,'9c8e1fa220be5fee07ab4f2633d4a1d17b034e8aec42375c4e097b0fa87bb147'),
    (0x6e6d0,0x6e6fc,'e76fe63ce7357e14ade8b78ccefc0493f95123f0f5daf4ecaa13ed0ea85edafb'),
    (0x44ec8,0x44ee8,'f10e7a78587678ce2cbc6a38910800693bd35d88b14aa7a8babcb3964b55ea07'),
)

def verify_native_abi(world,rom):
    require(world in (GG,RR) and len(rom)==LAYOUTS[world].size and digest(rom)==LAYOUTS[world].donor,
            'unreviewed original native obedience cartridge')
    require(all(digest(rom[a:b])==sha for a,b,sha in NATIVE_OWNERSHIP_ABI),'native ownership/obedience ABI drift')

def capture(world,rom,flash):
    require(world in LAYOUTS,'unreviewed trainer layout')
    p=LAYOUTS[world]
    require(len(rom)==p.size and digest(rom)==p.donor,'wrong exact trainer donor')
    require(tuple(struct.iter_unpack('<HH',rom[p.table:p.table+56]))==p.sections,'native trainer save layout drift')
    if world in (GG,RR):verify_native_abi(world,rom)
    if world==RR:
        from xgba_rr_boxed_save_guard import require_boxed_departure
        require_boxed_departure(rom,flash)
    if world==HNS:
        require(struct.unpack_from('<I',flash,checked_sections(flash,p.sections)[1][1])[0]==5,'unreviewed H&S save revision')
    return _read(world,flash)

def ot_header(card):
    require(len(card) in (58,80,100) and card[19]&7 in (2,6),'unreviewed native OT record header')
    return int.from_bytes(card[4:8],'little'),name(card[20:27])

def same_owner(trainer,card):
    """Strict identity match, not a claim about a title's obedience rules."""
    return ot_header(card)==(trainer.ot_id,trainer.name)

def verify_binding_ots(bindings):
    """No projected species/card or boxed representation may change the OT."""
    for bind in bindings:
        owner=ot_header(bind.revisions[0].canonical)
        for rev in bind.revisions:
            require(ot_header(rev.canonical)==owner,'canonical original trainer changed across progression')
            for view in rev.views:
                require(all(ot_header(card)==owner for card in view.parties)
                        and (view.boxed is None or ot_header(view.boxed)==owner),
                        'native projection changes original trainer')

def verify_same(trainer,*snapshots):
    require(isinstance(trainer,Trainer) and snapshots,'missing canonical campaign trainer')
    for s in snapshots:
        require(s.player==trainer,'native player identity differs; do not rewrite a progressed world or its Pokémon')
    return trainer

def verify_live(trainer,world,flash,ewram,sb2):
    """Require the actual frozen live SB2 identity, no guessed pointer."""
    s=_read(world,flash);verify_same(trainer,s)
    require(len(ewram)==0x40000 and type(sb2)is int and sb2%4==0
            and 0x02000000<=sb2<=0x0203fff2,'invalid native SaveBlock2 pointer')
    z=s.sections[0];off=sb2-0x02000000
    require(ewram[off:off+14]==flash[z:z+14],'native live/save trainer fields differ')
    return trainer

def _rewrite_known_blank(world,flash,trainer):
    require(digest(flash) in FIRST_VISITS.get(world,()),'unreviewed first-visit empty native save')
    s=_read(world,flash);p=LAYOUTS[world];z=s.sections[0]
    require(not s.party and not s.boxes,'first visit already has Pokémon')
    # No inactive occupied records may be concealed behind a zero party count.
    b=s.sections[1];blank=(bytes(100),bytes(85)+b'\xff'+bytes(14))
    require(all(flash[b+p.party+i*100:b+p.party+(i+1)*100] in blank for i in range(6)),'nonempty inactive party record')
    out=bytearray(flash);out[z:z+9]=trainer.native();out[z+10:z+14]=trainer.ot_id.to_bytes(4,'little')
    struct.pack_into('<H',out,z+0xff6,checksum(out[z:z+p.sections[0][1]]))
    after=_read(world,bytes(out));verify_same(trainer,after)
    require(after.generation==s.generation and after.sections==s.sections and after.party==s.party and after.storage==s.storage,'first visit changed progression/roster')
    allowed={*range(z,z+9),*range(z+10,z+14),z+0xff6,z+0xff7}
    require(all(a==b or i in allowed for i,(a,b) in enumerate(zip(flash,out))),'first visit altered nonidentity bytes')
    return bytes(out)

def seal_initial(rom,flash):
    """Read canonical player identity from the original Johto campaign."""
    return capture(HNS,rom,flash).player

def first_visit(trainer,source_world,source_rom,source_flash,world,rom,flash):
    """Project the already sealed player onto a reviewed empty seed before prewarm."""
    origin=capture(source_world,source_rom,source_flash)
    verify_same(trainer,origin);capture(world,rom,flash)
    return _rewrite_known_blank(world,flash,trainer)
