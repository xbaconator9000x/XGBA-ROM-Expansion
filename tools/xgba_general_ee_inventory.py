"""Exact historical 1.17.2 Emerald native visual/prepared inventory adapter.

This module stages native candidate bytes only. The caller authenticates the
canonical owner and generation; publication/atomic resident commit is separate.
Native keys/HMs and unknown local items are never created/deleted by projection.
"""
from dataclasses import dataclass
from hashlib import sha256
import struct,json
from xgba_tardis_hoenn_party import EE_LAYOUT
from xgba_tardis_hoenn_roster import STORAGE_SIZE,FUSION_START
from xgba_tardis_party import checked_sections,checksum,unpack_record
from xgba_shared_pc_ledger import Profile,read as pc_read,uid,Owned,Position
from xgba_tardis_machine_bag import load_profiles,Profile as BagProfile,SHARED_ITEMS,BALLS,BERRIES
from regional_bag import partition,project

WORLD='emerald'
SOURCE_PIN='79dd436920845ebc145577649de624f65298c209'
SOURCE_RULE_SHA='221a7a3e7313ed9b92def9f19173ef9c708e2680dc65dc1fe6be9212eebfe76d'
PREPARED='ba239f1349cc4ae662aefa5d4340ac2d6b3a32945b9f988a27ece4559486723c'
VISUAL='84e1fc89b84c7b079ee7722352e4a517c7e005910c6470b450f71e3389c3f750'
TABLE=0xc9ed28;ITEM_BASE=0x693770;ITEM_SIZE=48;ITEM_COUNT=874
ITEM_SHA='e08921683cd70c3b466938c0b5b09f88baf8d319a293cde3a320e6ea4defdafe'
MACHINE_BASE=0x693684;MACHINE_SHA='6d535a351164957366d0db9d967e77ffd86c37d5b198cca984a18fcee61582ef'
FIELDS=(('items',0x560,30,0),('keys',0x5d8,30,4),('balls',0x650,16,1),('machines',0x690,64,2),('berries',0x790,46,3))
COUNT=0x234;PARTY=0x238;KEY=0xac;BOX_START=4;BOX_END=33604;FLAGS=0x1270
LIVE_COUNT=0x02031b54;LIVE_PARTY=0x02031b64;SB1_PTR=0x030051d4;SB2_PTR=0x030051d0;PC_PTR=0x030051d8
FIRST='c93b15a5c0935fc32edc86c3cd6bb002755dbb4892964849ba78edea9803cb88'
MAX_STACK=999
# Source rules classify these six as regional. The actually compiled build
# stores them in Items, not Keys. Never remap them into the key pocket.
REGIONAL_ITEMS={165,166,167,168,169,461}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(x):return sha256(x).hexdigest()
def _source_profile():
    p=load_profiles()['hoenn'];require(p.pin==SOURCE_PIN,'Wrong source semantic profile')
    rows=[(r.item_id,r.semantic,r.policy,r.local) for r in p.rules]
    require(len(rows)==177 and digest(json.dumps(rows,separators=(',',':')).encode())==SOURCE_RULE_SHA,'Semantic machine/item source rows drift')
    return p
BAG_PROFILE=BagProfile(WORLD,PREPARED,_source_profile().rules)
def _profile():return BAG_PROFILE
def _native_item(rom,item):
    require(type(item) is int and 0<item<ITEM_COUNT,'Unknown native item ID')
    at=ITEM_BASE+item*ITEM_SIZE;flags=rom[at+30];name=struct.unpack_from('<I',rom,at+20)[0]
    require(0x08000000<=name<0x0a000000 and flags>>3<5,'Undefined native item row')
    return flags>>3,flags&3,bool(flags&4)
def _shared_pocket(rule):
    if rule.semantic.startswith('tm:'):return 'machines'
    require(rule.semantic in SHARED_ITEMS,'Unreviewed common item semantics')
    n=rule.semantic[5:]
    return 'balls' if n in BALLS else 'berries' if n in BERRIES else 'items'
def validate_rom(rom):
    require(len(rom)==32<<20 and digest(rom) in (PREPARED,VISUAL),'Wrong exact historical EE build')
    require(tuple(struct.iter_unpack('<HH',rom[TABLE:TABLE+56]))==EE_LAYOUT,'Native save layout drift')
    require(digest(rom[ITEM_BASE:ITEM_BASE+ITEM_SIZE*ITEM_COUNT])==ITEM_SHA and digest(rom[MACHINE_BASE:MACHINE_BASE+236])==MACHINE_SHA,'Native item/machine table drift')
    profile=_profile();machine_ids={i for i,m in struct.iter_unpack('<HH',rom[MACHINE_BASE:MACHINE_BASE+236]) if i}
    for rule in profile.rules:
        p,importance,never=_native_item(rom,rule.item_id)
        if rule.semantic.startswith(('tm:','hm:')):
            require(rule.item_id in machine_ids and p==2 and importance==int(rule.local) and not never,'Compiled machine policy drift')
        elif not rule.local:
            require(p==dict((n,i) for n,o,c,i in FIELDS)[_shared_pocket(rule)] and not importance and not never,'Compiled shared item pocket/policy drift')
        elif rule.semantic.startswith('key:'):
            require(p==(0 if rule.item_id in REGIONAL_ITEMS else 4),'Compiled local item pocket drift')
    return profile
def _validate_pc(rom,raw):
    validate_rom(rom);g,s=checked_sections(raw,EE_LAYOUT)
    storage=b''.join(raw[s[i]:s[i]+EE_LAYOUT[i][1]] for i in range(5,14))
    require(len(storage)==STORAGE_SIZE and not any(storage[FUSION_START:]),'Unreviewed occupied native fusion storage')
    b=s[1];count=raw[b+COUNT]
    require(count<=6 and all(not raw[b+PARTY+i*100+19]&7 for i in range(count,6)),'Occupied card outside native party count')
    require(count or not any(storage[BOX_START:BOX_END]),'Native empty party with occupied PC unsupported')
PC_PROFILE=Profile(WORLD,EE_LAYOUT,80,420,BOX_END,_validate_pc,COUNT,PARTY,1,STORAGE_SIZE,True)

@dataclass(frozen=True)
class EENative:
    pc:object
    pockets:tuple
    shared:tuple
    local:tuple
    @property
    def party(self):return self.pc.party
    @property
    def storage(self):return self.pc.storage
    @property
    def generation(self):return self.pc.generation
    @property
    def sha(self):return digest(self.pc.flash)

def _rows(rom,snap,profile):
    raw=snap.flash;s=snap.sections;key=struct.unpack_from('<H',raw,s[0]+KEY)[0]
    pockets=[];totals={};seen={}
    for name,off,count,pid in FIELDS:
        at=s[1]+off;rows=tuple((i,q^key) for i,q in struct.iter_unpack('<HH',raw[at:at+count*4]))
        for i,q in rows:
            if not i:
                require(q==0,'Invalid native bag vacancy')
                continue
            require(1<=q<=MAX_STACK,'Native bag stack limit')
            actual,importance,_=_native_item(rom,i)
            require(actual==pid,'Native item stored in wrong pocket')
            r=profile.native.get(i)
            if r and not r.local:require(name==_shared_pocket(r),'Shared item mapping drift')
            if name=='keys' or r and r.semantic.startswith('hm:'):
                require(q==1 and i not in seen,'Duplicate or stacked native progression key/HM')
            require(i not in seen or seen[i]==name,'Native item appears in multiple pockets')
            seen[i]=name;k=(name,i);totals[k]=totals.get(k,0)+q
            require(totals[k]<=65535,'Canonical item total exceeds supported ledger')
        pockets.append((name,rows))
    shared,local=partition(profile,tuple((p,i,q) for (p,i),q in totals.items()))
    return tuple(pockets),shared,local
def read_ee(rom,raw):
    p=validate_rom(rom);snap=pc_read(PC_PROFILE,rom,bytes(raw))
    for card in (*snap.party,*(c for _,c in snap.boxed)):
        require(card[19]&2 and not card[19]&1,'Unreviewed empty/bad native Pokémon card')
        unpack_record(card if len(card)==100 else card+bytes(20))
    pockets,shared,local=_rows(rom,snap,p)
    return EENative(snap,pockets,shared,local)
def capture(rom,raw):
    n=read_ee(rom,raw);return n.shared,n.local
def _fresh(rom,raw,sha,generation):
    n=read_ee(rom,raw)
    require(n.sha==sha and n.generation==generation,'Stale complete EE save')
    return n
def _finish(rom,raw,out,n,allow,sections):
    s=n.pc.sections
    for i in sections:
        at=s[i]+0xff6;struct.pack_into('<H',out,at,checksum(out[s[i]:s[i]+EE_LAYOUT[i][1]]));allow.update((at,at+1))
    require(all(a==b or i in allow for i,(a,b) in enumerate(zip(raw,out))),'EE candidate escaped reviewed native bytes')
    check=read_ee(rom,out)
    require(check.generation==n.generation and check.pc.sections==s,'Native EE bank changed')
    return bytes(out),check

def _project_slots(before,reviewed,wanted,compact):
    """Preserve exact local stacks and native index unless opt-in compaction.

    A real EE stack can hold 999 and repeat IDs across physical slots.
    Aggregate semantics are distinct from exact local native slot custody.
    """
    require(type(compact) is bool,'Explicit compaction policy required')
    left={i:q for i,q in wanted}
    require(len(left)==len(wanted) and all(i in reviewed and type(q)is int and 0<q<=65535 for i,q in wanted),'Invalid shared native projection')
    rows=list(before)
    for j,(i,q) in enumerate(before):
        if i in reviewed:
            v=min(q,left.get(i,0));left[i]=left.get(i,0)-v;rows[j]=(i,v) if v else (0,0)
    # Fill existing reviewed stacks before allocating more slots; retain local
    # exact quantities/relative order and never use a local item as free space.
    for j,(i,q) in enumerate(rows):
        if i in reviewed and left.get(i,0):
            v=min(MAX_STACK-q,left[i]);rows[j]=(i,q+v);left[i]-=v
    for i,q in sorted(left.items()):
        while q:
            require((0,0) in rows,'Native EE pocket capacity exceeded')
            j=rows.index((0,0));v=min(MAX_STACK,q);rows[j]=(i,v);q-=v
    nonzero=[j for j,(i,q) in enumerate(rows) if i]
    if nonzero and any(not rows[j][0] for j in range(max(nonzero)+1)):
        # Native engine may legitimately have pre-existing holes. Preserve an
        # untouched sparse pocket; only new holes require explicit compaction.
        before_holes={j for j,(i,q) in enumerate(before) if not i and any(x for x,_ in before[j+1:])}
        holes={j for j in range(max(nonzero)+1) if not rows[j][0]}
        if holes-before_holes:
            require(compact,'Native projection would create a new pocket hole')
            filled=[r for r in rows if r[0]];rows=filled+[(0,0)]*(len(rows)-len(filled))
    require([r for r in rows if r[0] and r[0] not in reviewed]==[r for r in before if r[0] and r[0] not in reviewed],'Native regional custody changed')
    return tuple(rows)

def rewrite_bag(rom,raw,ledger,*,expected_sha,expected_generation,compact_shared=False):
    n=_fresh(rom,raw,expected_sha,expected_generation);p=_profile()
    require(ledger.active==WORLD,'Canonical EE destination owner is not active')
    projection,local=project(ledger,p)
    require(local==n.local,'Regional native custody differs from authenticated ledger')
    wanted={name:[] for name,_,_,_ in FIELDS};reviewed={k:set() for k in wanted}
    for r in p.rules:
        if not r.local:reviewed[_shared_pocket(r)].add(r.item_id)
    for i,q in projection.native:wanted[_shared_pocket(p.native[i])].append((i,q))
    out=bytearray(raw);allow=set();sections=set();base=n.pc.sections[1];key=struct.unpack_from('<H',raw,n.pc.sections[0]+KEY)[0]
    exact={}
    for name,off,count,pid in FIELDS:
        before=dict(n.pockets)[name]
        after=_project_slots(before,reviewed[name],tuple(wanted[name]),compact_shared)
        exact[name]=after
        data=b''.join(struct.pack('<HH',i,q^key) for i,q in after)
        for at,v in enumerate(data,base+off):
            if out[at]!=v:out[at]=v;allow.add(at);sections.add(1)
    result,check=_finish(rom,raw,out,n,allow,sections)
    require(check.local==n.local and dict(check.pockets)==exact and check.party==n.party and check.storage==n.storage,'Native EE bag candidate readback')
    require(check.shared==tuple(r for r in projection.ledger if r not in projection.escrow),'Canonical visible EE projection differs')
    return result
rewrite_shared=rewrite_bag

def rewrite_bound_pc(rom,raw,rows,bindings,*,expected_sha,expected_generation,initialize_first_party=False):
    """Explicit owned binding rows only; preserve every unbound native local card.

    No inferred species/move/held conversion; native regional-only bindings
    cannot be removed. No trainer identity mutation. First-pokemon menu flag
    requires exact native first arrival and explicitly requested initialization.
    """
    n=_fresh(rom,raw,expected_sha,expected_generation);snap=n.pc
    bindings=tuple(bindings);reg={x.identity:x for x in bindings};require(len(reg)==len(bindings),'Duplicate binding identity')
    desired=tuple(rows);require(all(isinstance(x,Owned) for x in desired),'Explicit owned rows required')
    require(len({x.identity for x in desired})==len(desired) and len({x.position for x in desired})==len(desired),'Duplicate owner/position')
    old={uid(c):(Position('party',i),c) for i,c in enumerate(snap.party)}
    old.update({uid(c):(Position('box',i),c) for i,c in snap.boxed})
    next_cards={}
    wanted_ids={x.identity for x in desired}
    for k,(pos,card) in old.items():
        if k not in reg:
            require(k not in wanted_ids,'Unregistered local identity cannot be projected')
            next_cards[pos]=card
            continue
        b=reg[k]
        matches=[r for r in b.revisions if any(v.world==WORLD and (card in v.parties if pos.kind=='party' else card==v.boxed) for v in r.views)]
        require(matches,'Unreviewed prior native card')
        if k in wanted_ids:
            target=next(x for x in desired if x.identity==k)
            require(b.rank(target.revision)>=min(b.rank(r.number) for r in matches),'Native binding revision regression')
        if k not in wanted_ids and b.origin==WORLD:
            require(any(v.world!=WORLD for r in matches for v in r.views),'Regional-only native Pokémon cannot be removed')
    for member in desired:
        require(member.identity in reg and member.position not in next_cards,'Unreviewed binding or occupied native local slot')
        v=reg[member.identity].revision(member.revision).view(WORLD)
        card=v.parties[0] if member.position.kind=='party' else v.boxed
        require(card is not None and len(card)==(100 if member.position.kind=='party' else 80) and uid(card)==member.identity,'Unreviewed native projection width/identity')
        previous=old.get(member.identity)
        if previous and previous[0]==member.position and (previous[1] in v.parties if member.position.kind=='party' else previous[1]==v.boxed):card=previous[1]
        next_cards[member.position]=card
    ps=sorted((p.index,c) for p,c in next_cards.items() if p.kind=='party')
    require(1<=len(ps)<=6 and [i for i,c in ps]==list(range(len(ps))),'Native party must remain contiguous and nonempty')
    require(all(p.index<420 for p in next_cards if p.kind=='box'),'Unsupported native box page')
    s=snap.sections;out=bytearray(raw);allow=set();changed=set()
    def put(at,data,i):
        for a,v in enumerate(data,at):
            if out[a]!=v:out[a]=v;allow.add(a);changed.add(i)
    # Birch rescue must retain a free party slot. This is the exact existing
    # source flag, not a grant of the rescue or starter event.
    def flag_loc(f):
        pos=FLAGS+f//8;sid=1+pos//3968;return sid,s[sid]+pos%3968
    sid,at=flag_loc(0x52);require(raw[at]&(1<<(0x52%8)) or len(ps)<6,'Native Birch rescue needs one free party slot')
    if not snap.party:
        require(initialize_first_party and n.sha==FIRST,'Exact reviewed first native arrival required')
        sid,at=flag_loc(0x860);require(not raw[at]&1,'First native party flag already present')
        put(at,bytes((raw[at]|1,)),sid)
    else:require(not initialize_first_party,'Cannot re-initialize native party')
    put(s[1]+COUNT,bytes((len(ps),)),1)
    put(s[1]+PARTY,b''.join(c for _,c in ps),1)
    if len(ps)<len(snap.party):put(s[1]+PARTY+len(ps)*100,bytes((len(snap.party)-len(ps))*100),1)
    st=bytearray(snap.storage);st[BOX_START:BOX_END]=bytes(BOX_END-BOX_START)
    for p,c in next_cards.items():
        if p.kind=='box':st[4+p.index*80:4+(p.index+1)*80]=c
    off=0
    for i in range(5,14):
        length=EE_LAYOUT[i][1];put(s[i],st[off:off+length],i);off+=length
    result,check=_finish(rom,raw,out,n,allow,changed)
    require(check.party==tuple(c for _,c in ps) and check.storage==bytes(st) and check.pockets==n.pockets,'Native EE PC candidate readback')
    return result
rewrite_pc=rewrite_bound_pc
