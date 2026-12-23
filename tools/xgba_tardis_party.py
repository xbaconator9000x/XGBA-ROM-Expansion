"""Restricted H&S -> vanilla FireRed native party record codec.

One reviewed common species/moveset only. H&S's packed expansion metadata is
retained in the original opaque native record, not truncated into FR fields.
This is a staged fictional witness, not a general migration or box writer.
"""
from dataclasses import dataclass
from hashlib import sha256
import itertools,struct
from pathlib import Path
from xgba_tardis_shared_potion import (HNS_SHA, FR_SHA, FR_LAYOUT, EXPECTED_TABLE,
    FR_FIXTURE, checked_sections, identity, checksum, digest, fr_read)

HNS_PARTY_FIXTURE='c043f1259866637f65d522505a28e0a64d4477af53c33538f605e4e1e59caa75'
# Pinned pret/pokefirered ce6406d8: SaveBlock1 fields and flag.
FR_PARTY_COUNT=0x34;FR_PARTY=0x38;FR_GET_POKEMON=0x828;FR_FLAGS=0xee0
HNS_PARTY_COUNT=0x238;HNS_PARTY=0x23c
SPECIES_CYNDAQUIL=155;MOVES=(33,43,0,0);BALL_HNS=1;BALL_FR=4

def u16(b,o):return struct.unpack_from('<H',b,o)[0]
def u32(b,o):return struct.unpack_from('<I',b,o)[0]
def put16(b,o,v):struct.pack_into('<H',b,o,v)
def put32(b,o,v):struct.pack_into('<I',b,o,v)
def xor_data(data,pid,ot):return b''.join(struct.pack('<I',v^pid^ot) for v, in struct.iter_unpack('<I',data))
def order(pid):return list(itertools.permutations('GAEM'))[pid%24]
def unpack_record(raw):
    if len(raw)!=100 or raw[19]&7!=2:raise ValueError('Expected valid occupied non-egg record')
    pid,ot=struct.unpack_from('<II',raw)
    plain=xor_data(raw[32:80],pid,ot)
    if sum(v for v, in struct.iter_unpack('<H',plain))&0xffff!=u16(raw,28):raise ValueError('Pokémon checksum mismatch')
    return pid,ot,{k:plain[i*12:(i+1)*12] for i,k in enumerate(order(pid))}
def pack_record(header,blocks,tail):
    header=bytearray(header);pid,ot=struct.unpack_from('<II',header)
    plain=b''.join(blocks[k] for k in order(pid));put16(header,28,sum(v for v, in struct.iter_unpack('<H',plain))&0xffff)
    return bytes(header)+xor_data(plain,pid,ot)+tail

def common_chars(raw):
    name=raw[:raw.index(255)] if 255 in raw else raw
    if not name or any(not (187<=v<=238 or v==0) for v in name):raise ValueError('Unsupported nickname or OT charset')

@dataclass(frozen=True)
class CommonMon:
    pid:int;ot:int;nickname:bytes;ot_name:bytes;markings:int;species:int
    held:int;xp:int;moves:tuple;pp:tuple;pp_bonuses:int;friendship:int
    evs:tuple;condition:tuple;ivs:tuple;ability:int;ribbons:int;ball:int
    met_game:int;met_location:int;met_level:int;ot_gender:int;pokerus:int
    status:int;level:int;mail:int;stats:tuple
    @property
    def nature(self):return self.pid%25

def decode(raw,hns):
    pid,ot,b=unpack_record(raw);g,a,e,m=(b[k] for k in 'GAEM')
    if raw[18]&7!=2 or (not hns and raw[18]!=2):raise ValueError('Unsupported language or nature')
    common_chars(raw[8:18]);common_chars(raw[20:27])
    met=u16(m,2);v=u32(m,4);r=u32(m,8)
    if v>>30&1:raise ValueError('Egg unsupported')
    if hns:
        # Only no hidden nature, no extended nickname, no shadow, no
        # hypertraining, no evolution trackers, no Gigantamax or Dynamax.
        if raw[18]>>3 or raw[19]&0xf8 or raw[27]>>4 or raw[30+1]&0xc0 or u32(g,4)>>29 or u16(g,10)>>14 or u16(g,2)>>10 or met>>11&15 or v>>31 or r&0x18000000 or any(u16(a,i)&0xf800 for i in (0,2,4,6)) or any(x&128 for x in a[8:]):raise ValueError('Expanded field cannot be projected safely by this limited codec')
        # Require an EOS within ten bytes; bytes after EOS are padding and
        # retained exactly in the source escrow together with tera/provenance.
        if 255 not in raw[8:18]:raise ValueError('Extended nickname unsupported')
    else:
        if raw[19]&0xf8 or raw[27]&0xf0 or u16(raw,30) or u16(g,10) or r&0x78000000:raise ValueError('Unexpected vanilla mon reserved field')
    q=CommonMon(pid,ot,raw[8:18],raw[20:27],raw[27]&15,u16(g,0)&2047 if hns else u16(g,0),u16(g,2)&1023 if hns else u16(g,2),u32(g,4)&0x1fffff if hns else u32(g,4),tuple(x&2047 if hns else x for x in struct.unpack_from('<4H',a)),tuple(x&127 if hns else x for x in a[8:]),g[8],g[9],tuple(e[:6]),tuple(e[6:]),tuple((v>>(5*i))&31 for i in range(6)),(r>>29)&3 if hns else v>>31,r&0x87ffffff if hns else r, u16(g,10)&63 if hns else (met>>11)&15,(met>>7)&15,m[1],met&127,met>>15,m[0],u32(raw,80),raw[84],raw[85],struct.unpack_from('<7H',raw,86))
    if (q.species,q.moves,q.held,q.ability,q.ball,q.mail)!=(SPECIES_CYNDAQUIL,MOVES,0,0,BALL_HNS if hns else BALL_FR,255):raise ValueError('Unreviewed species/moves/held item/ability/ball/mail')
    if q.status or q.stats[0]>q.stats[1] or not 1<=q.level<=100 or any(p>35 for p in q.pp) or q.pp[2:]!=(0,0):raise ValueError('Unsupported battle condition or PP')
    if hns and u16(raw,30)&0x3fff!=q.stats[1]-q.stats[0]:raise ValueError('H&S HP cache mismatch')
    return q

def common_equal(a,b):
    return {k:v for k,v in vars(a).items() if k!='ball'}=={k:v for k,v in vars(b).items() if k!='ball'}

def to_fr(raw):
    q=decode(raw,True)
    # The exact source provenance is retained separately. Native FR displays
    # an out-of-region caught location as a trade; no actual trade is claimed.
    header=bytearray(raw[:32]);header[18]=2;header[19]=2;header[27]&=15;put16(header,30,0)
    g=struct.pack('<HHIBBH',q.species,0,q.xp,q.pp_bonuses,q.friendship,0)
    a=struct.pack('<4H4B',*q.moves,*q.pp); e=bytes(q.evs+q.condition)
    met=q.met_level|(q.met_game<<7)|(BALL_FR<<11)|(q.ot_gender<<15)
    iv=sum(v<<(5*i) for i,v in enumerate(q.ivs))|(q.ability<<31)
    m=struct.pack('<BBHII',q.pokerus,q.met_location,met,iv,q.ribbons)
    result=pack_record(header,dict(G=g,A=a,E=e,M=m),raw[80:100])
    if not common_equal(q,decode(result,False)):raise ValueError('Common data round-trip failed')
    return result

def restore_hns(original,fr):
    """Reconcile reviewed mutable fields against the escrowed original.\n
    No change to identity, species, held item, provenance, ability, nickname
    or moves is supported in this first proof. No H&S extension is discarded.
    """
    before=decode(original,True);after=decode(fr,False)
    mutable={'xp','pp','pp_bonuses','friendship','evs','condition','ivs','level','stats'}
    for k in vars(before):
        if k not in mutable|{'ball'} and getattr(before,k)!=getattr(after,k):raise ValueError('Unreviewed destination mutation: '+k)
    if after.xp>0x1fffff or any(x>127 for x in after.pp):raise ValueError('Expanded field overflow')
    # Preserve all source substructure upper bits and nickname extension bytes.
    _,_,blocks=unpack_record(original);g=bytearray(blocks['G']);a=bytearray(blocks['A']);put32(g,4,(u32(g,4)&~0x1fffff)|after.xp);g[8]=after.pp_bonuses;g[9]=after.friendship
    for i,v in enumerate(after.pp):a[8+i]=(a[8+i]&128)|v
    header=bytearray(original[:32]);put16(header,30,(u16(header,30)&0xc000)|(after.stats[1]-after.stats[0]));m=bytearray(blocks['M']);put32(m,4,(u32(m,4)&0xc0000000)|sum(v<<(5*i) for i,v in enumerate(after.ivs)));blocks.update(G=bytes(g),A=bytes(a),E=bytes(after.evs+after.condition),M=bytes(m))
    result=pack_record(header,blocks,fr[80:100])
    if not common_equal(decode(result,True),after):raise ValueError('Reconciled H&S fields differ')
    return result

def fr_party(raw):
    gen,slots=checked_sections(raw,FR_LAYOUT);b=slots[1]
    if raw[b+FR_PARTY_COUNT]!=1:raise ValueError('Expected one native party Pokémon')
    return gen,slots,raw[b+FR_PARTY:b+FR_PARTY+100]

def stage(hns_rom,fr_rom,source,dest):
    if digest(Path(hns_rom).read_bytes())!=HNS_SHA or digest(Path(fr_rom).read_bytes())!=FR_SHA:raise ValueError('Exact ROM profiles required')
    if digest(source)!=HNS_PARTY_FIXTURE or digest(dest)!=FR_FIXTURE:raise ValueError('Exact fictional fixtures only')
    _,hs=checked_sections(source,EXPECTED_TABLE);b=hs[1]
    if source[b+HNS_PARTY_COUNT]!=1:raise ValueError('Expected one H&S party member')
    origin=source[b+HNS_PARTY:b+HNS_PARTY+100];q=decode(origin,True)
    gen,fs,_,qty,_=fr_read(fr_rom,dest)
    if qty!=0:raise ValueError('Destination inventory not empty')
    z,b=fs[0],fs[1];who=identity(source,hs[0]);out=bytearray(dest)
    out[z:z+8]=who.name;out[z+8]=who.gender;out[z+10:z+14]=who.trainer_id
    out[b+FR_PARTY_COUNT]=1;out[b+FR_PARTY:b+FR_PARTY+100]=to_fr(origin)
    # Native start menu requires the obtained-Pokémon flag; only this known
    # flag is set. Do not invent starter ownership/story or dex flags.
    flag=FR_FLAGS+FR_GET_POKEMON//8;sid=1+flag//3968;fo=fs[sid]+flag%3968
    out[fo]|=1<<(FR_GET_POKEMON%8)
    allowed=set(range(z,z+9))|set(range(z+10,z+14))|{b+FR_PARTY_COUNT,fo}|set(range(b+FR_PARTY,b+FR_PARTY+100))
    for i in {0,1,sid}:
        off=fs[i];put16(out,off+0xff6,checksum(out[off:off+FR_LAYOUT[i][1]]));allowed.update((off+0xff6,off+0xff7))
    if any(a!=b and i not in allowed for i,(a,b) in enumerate(zip(dest,out))):raise ValueError('Unexpected save mutation')
    g,ss,r=fr_party(out)
    if g!=gen or identity(out,ss[0])!=who or not common_equal(q,decode(r,False)):raise ValueError('Native save write mismatch')
    if restore_hns(origin,r)!=origin:raise ValueError('Lossless reverse projection failed')
    return bytes(out),origin
