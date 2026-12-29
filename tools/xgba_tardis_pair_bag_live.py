"""Exact GG/RR shared bag snapshot, live write plan and composed party staging.

The planner is pure: no native writes, no Flash publication. The resident host
must apply the returned addresses and full Flash as one rollback-capable
transaction under its existing generation/request gate. A separate private
native probe exercises the byte plan and exact rollback on real mounted cores.
"""
from dataclasses import dataclass
from hashlib import sha256
import copy,struct
import xgba_tardis_ghost_bag as ghost
import xgba_tardis_rr_bag as radical
import xgba_tardis_pair_ledger as party
from regional_bag import RegionalLedger, project

GG,RR=party.GG,party.RR
ADAPTER={GG:ghost,RR:radical}
MEMORY=0x02000000
RAM_SIZE=0x40000
HEADER=84
MAX_PLAN=1600
CALLBACKS=(0x08056535,0x080565b5)
# R89 exact Rowlet-only native PC candidate; not a replacement for R80.
RR_ROWLET_ONLY_ROM='dbc70098167bf7eff8ee8d784fafa49a8a43ecca42c5691bedace4cca1d2a2cd'
RR_HELD_RESIDENT_ROM='d41dbaa48be498019eee1911aaafed804fbd31fd0694a5aae26e87dd64311f94'
GG_COMMON_RUNTIME='0322c48dc6b29981edbe02f631194e4fcc194dc56ae426961888f82377157677'
RR_COMMON_RUNTIME='05155a60c4119d8b9705945d7235d47d736825d5426470212e233bd36ad6e232'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(b):return sha256(b).hexdigest()
def region(world):
    require(world in ADAPTER,'unsupported pair bag region')
    return ADAPTER[world]

@dataclass(frozen=True)
class Snapshot:
    mounted_rom:str
    flash_sha:str
    sb1:int
    sb2:int
    callbacks:tuple
    ram:bytes
    sha:str

def parse_snapshot(raw):
    require(len(raw)==HEADER+RAM_SIZE and raw[:4]==b'XGBS','malformed native snapshot')
    sb1,sb2,cb1,cb2=struct.unpack_from('<4I',raw,68)
    require(MEMORY<=sb1<=MEMORY+RAM_SIZE-0x3d68 and MEMORY<=sb2<=MEMORY+RAM_SIZE-0xf24 and (sb1|sb2)&3==0,'native saveblock pointer outside EWRAM')
    require(sb1+0x3d68<=sb2 or sb2+0xf24<=sb1,'overlapping native saveblocks')
    require((cb1,cb2)==CALLBACKS,'native safe field callbacks required')
    return Snapshot(raw[4:36].hex(),raw[36:68].hex(),sb1,sb2,(cb1,cb2),bytes(raw[HEADER:]),digest(raw))

def from_ram(s,addr,length):
    require(MEMORY<=addr<=MEMORY+RAM_SIZE-length,'native RAM span outside EWRAM')
    return s.ram[addr-MEMORY:addr-MEMORY+length]

def portal_coords(world,native,saved):
    require(world in ADAPTER,'unknown native portal world')
    x=25 if world==GG else 20
    anchors=((x,14,3,0),) if world==GG else ((x,14,3,0),(x+1,14,3,0))
    require(native==(x,13,3,0) and saved in anchors,
            'native portal position/map differs: '+str((native,saved)))

def live_read(world,donor,raw,snapshot,*,portal=False,allow_rr_held=False,allow_pc_selector=False,allow_selector_portal=False,allow_common_ghost=False,allow_common_rr=False):
    adapter=region(world);s=parse_snapshot(snapshot)
    require(type(allow_common_rr)==bool and (not allow_common_rr or world==RR and allow_pc_selector),'explicit exact common RR runtime lane required')
    require(type(allow_common_ghost)==bool and (not allow_common_ghost or world==GG and allow_pc_selector),'explicit exact common Ghost runtime lane required')
    require(not allow_selector_portal or (portal and allow_pc_selector),'explicit paired selector portal required')
    # Original exact donor or the independently pinned resident pair builds.
    # Exact R71 guarded evolution cart shares this reviewed native pocket ABI.
    # Existing party bridge still independently requires its explicit R67 pins.
    pc_pins=('3b0acc493b636339a664fed478161e5af60a5009c83cc6bcc2a17e62c74540a4',) if world==GG else (RR_ROWLET_ONLY_ROM, *((RR_HELD_RESIDENT_ROM,) if allow_rr_held else ()))
    if allow_pc_selector:
        # Explicit R105/R106 exact numeric PC selector cartridges, never
        # origin-only Ghost or arbitrary derived builds. Scoped to Save /
        # cold PC-context verification, not the old native route adapter.
        from xgba_rr_shared_pc_numeric_request import NUM_CART
        from xgba_ghost_shared_pc_request import CART
        require((not portal or allow_selector_portal) and not allow_rr_held,'selector bag snapshot not a portal')
        require(s.mounted_rom==((RR_COMMON_RUNTIME if allow_common_rr else NUM_CART) if world==RR else GG_COMMON_RUNTIME if allow_common_ghost else CART),'wrong exact PC selector bag cartridge')
    else:
        require(s.mounted_rom in (adapter.PIN,*party.ROM[world],*pc_pins),'unreviewed mounted game')
    require(s.flash_sha==digest(raw),'native Flash differs from captured checkpoint')
    g,sections,_,arrays=adapter.slots(donor,raw)
    b,z=sections[1],sections[0]
    if portal:
        # Actual common host authenticates both boarded guest endpoints and
        # TARDIS OAM before staging. No arbitrary saved map or position.
        portal_coords(world,struct.unpack('<hhBB',from_ram(s,s.sb1,6)),struct.unpack_from('<hhBB',raw,b))
    else:require(from_ram(s,s.sb1,6)==raw[b:b+6],'native field position/map differs')
    actual=from_ram(s,s.sb2,14)
    require(actual[:9]==raw[z:z+9] and actual[10:14]==raw[z+10:z+14],'native trainer identity differs')
    # The key rotates on Ghost's native Continue; match semantic quantities,
    # not source encrypted halfwords. RR extended bag stores raw quantities.
    key=struct.unpack('<H',from_ram(s,s.sb2+ghost.KEY,2))[0] if world==GG else 0
    if world==GG:fields={name:(s.sb1+off,n) for name,(off,n,_) in ghost.FIELDS.items()}
    else:fields={name:(addr,n) for name,addr,n in radical.POCKETS}
    for name,(addr,n) in fields.items():
        rows=tuple((i,q^key) for i,q in struct.iter_unpack('<HH',from_ram(s,addr,n*4)))
        require(rows==arrays[name],'native RAM/Flash pocket mirror differs: '+name)
    return s,g,sections,key,fields,arrays

@dataclass(frozen=True)
class LivePlan:
    owner:str
    old_flash_sha:str
    new_flash_sha:str
    snapshot_sha:str
    changes:tuple # (address, before byte, after byte)
    def encode(self):
        require(len(self.changes)<=MAX_PLAN,'native plan exceeds cap')
        return b'XGBP'+bytes.fromhex(self.old_flash_sha)+bytes.fromhex(self.new_flash_sha)+bytes.fromhex(self.snapshot_sha)+struct.pack('<I',len(self.changes))+b''.join(struct.pack('<IBBxx',*row) for row in self.changes)

def plan(world,donor,old,ledger,snapshot,*,expected_sha,expected_save_generation,portal=False,allow_rr_held=False,allow_pc_selector=False,allow_selector_portal=False,compact_shared=False,allow_common_ghost=False,allow_common_rr=False):
    """Return the staged bag-only Flash and reviewed live bytes.

    The whole native pocket arrays must match both saved checkpoint and the
    destination's current live quantities. Only the paused joint owner opts
    into compacting a shared pocket after removing an exhausted stack.
    """
    adapter=region(world)
    s,g,_,key,fields,before=live_read(world,donor,old,snapshot,portal=portal,allow_rr_held=allow_rr_held,allow_pc_selector=allow_pc_selector,allow_selector_portal=allow_selector_portal,allow_common_ghost=allow_common_ghost,allow_common_rr=allow_common_rr)
    new=adapter.rewrite(donor,old,ledger,expected_sha=expected_sha,expected_save_generation=expected_save_generation,compact_shared=compact_shared)
    _,_,_,after=adapter.slots(donor,new)
    changes=[]
    for name,(addr,n) in fields.items():
        for j,(x,y) in enumerate(zip(before[name],after[name])):
            if x==y:continue
            a=struct.pack('<HH',x[0],x[1]^key);b=struct.pack('<HH',y[0],y[1]^key)
            for k,(v,w) in enumerate(zip(a,b)):
                if v!=w:changes.append((addr+4*j+k,v,w))
    require(len(changes)<=MAX_PLAN and len({a for a,_,_ in changes})==len(changes),'native plan capacity or overlapping write')
    return new,LivePlan(world,digest(old),digest(new),s.sha,tuple(changes))

def merge_live_bytes(bag_plan,party_changes):
    """Combine with an independently authenticated native party/PC plan.

    No duplicate address (even identical write) or cap overflow is allowed.
    The resident host remains responsible for verifying the party plan, both
    snapshots and new whole Flash digest immediately before applying.
    """
    rows=tuple(party_changes)+bag_plan.changes
    require(len(rows)<=MAX_PLAN and len(set(a for a,_,_ in rows))==len(rows),'combined live plan capacity or alias collision')
    require(all(MEMORY<=a<MEMORY+RAM_SIZE and 0<=b<=255 and 0<=c<=255 and b!=c for a,b,c in rows),'malformed combined live plan')
    return rows

def party_mirror(world,raw,s):
    _,secs=party.checked_sections(raw,party.LAYOUT[world])
    base=secs[1];a=raw[base+0x38:base+0x38+600]
    require(struct.unpack_from('<I',raw,base+0x34)[0]==2 and from_ram(s,s.sb1+0x34,4)==raw[base+0x34:base+0x38],'native party count mismatch')
    for addr in (s.sb1+0x38,0x02024284):
        require(from_ram(s,addr,600)==a,'native pair record alias mismatch')
    return base,a

def pair_stage(doc,ledger,source_world,target_world,generation,source,target,source_donor,target_donor,source_snapshot,target_snapshot,*,portal=False):
    """Stage a single combined native party + reusable regional bag checkpoint.

    This invokes the existing strict party bridge; no arbitrary new species,
    box migration, or held-item acquisition is enabled by the bag feature.
    Both exact saved checkpoints must match their live safe-field snapshots.
    The caller publishes neither candidate until the resident transaction
    applies/readbacks both RAM plans and the single combined Flash.
    """
    require(ledger.active==source_world and ledger.generation==generation,'bag/party generation differs')
    src,_,_,_,_,_=live_read(source_world,source_donor,source,source_snapshot,portal=portal)
    dst,tg,_,_,_,_=live_read(target_world,target_donor,target,target_snapshot,portal=portal)
    require(src.mounted_rom in party.ROM[source_world] and dst.mounted_rom in party.ROM[target_world],'combined party staging needs exact supported resident builds')
    # Both active and dormant party aliases must match their native checkpoint.
    party_mirror(source_world,source,src)
    party_mirror(target_world,target,dst)
    # Native party projection must use saved full Flash and exact old pair doc.
    party_flash,updated=party.stage(doc,source_world,target_world,generation,source,target)
    require(updated['generation']==generation+1,'party generation mismatch')
    new_ledger=region(source_world).stage_depart(source_donor,source,ledger,generation,region(target_world).PROFILE)
    require(new_ledger.active==target_world and new_ledger.generation==updated['generation'],'combined owner mismatch')
    bag_only,bag_plan=plan(target_world,target_donor,target,new_ledger,target_snapshot,expected_sha=digest(target),expected_save_generation=tg,portal=portal)
    combined=region(target_world).rewrite(target_donor,party_flash,new_ledger,expected_sha=digest(party_flash),expected_save_generation=tg)
    # Independent verification: party projection unchanged by bag rewrite and
    # bag reconstruction preserves exactly its native projection. No overlapping
    # Flash byte except the Ghost active section checksum may be co-written.
    require(party.records(combined,target_world)==party.records(party_flash,target_world),'bag overlay changed party')
    require(region(target_world).capture(target_donor,combined)==region(target_world).capture(target_donor,bag_only),'party overlay changed bag')
    # Authenticate the same native party aliases as the existing resident
    # pair adapter, then compose disjoint byte deltas. All six 100-byte cards
    # (including four empty templates) must match the dormant checkpoint.
    ss=dst;base,a=party_mirror(target_world,target,ss);b=combined[base+0x38:base+0x38+600]
    changes=[]
    for addr in (ss.sb1+0x38,0x02024284):
        require(from_ram(ss,addr,600)==a,'native pair record alias mismatch')
        changes.extend((addr+i,x,y) for i,(x,y) in enumerate(zip(a,b)) if x!=y)
    composed=LivePlan(target_world,digest(target),digest(combined),ss.sha,merge_live_bytes(bag_plan,changes))
    # Combined candidate becomes the one authoritative pair ledger Flash hash.
    updated=copy.deepcopy(updated);updated['flash'][target_world]['sha256']=digest(combined)
    return combined,updated,new_ledger,composed

SCHEMA='xgba-pair-party-bag-v1'
def encode_state(pair_doc,bag):
    from dataclasses import asdict
    require(pair_doc['active']==bag.active and pair_doc['generation']==bag.generation,'combined ledger owner mismatch')
    return {'schema':SCHEMA,'party':pair_doc,'bag':asdict(bag)}
def decode_state(doc):
    require(doc.get('schema')==SCHEMA,'unsupported combined ledger schema')
    p=doc['party'];b=doc['bag']
    bag=RegionalLedger(tuple(tuple(x) for x in b['shared']),tuple((k,tuple(tuple(x) for x in v)) for k,v in b['buckets']),b['active'],b['generation'])
    require(p['active']==bag.active and p['generation']==bag.generation,'combined ledger owner mismatch')
    project(bag,region(bag.active).PROFILE)
    return p,bag

def initialize_combined(ghost_boot,rr_boot,active,ghost_donor,rr_donor,generation):
    require(digest(active)=='a745928422ca7a4d78029336c48e0d0490e2d2282714f4c9bd8f0ee2f0e5dff1','exact active paired native bootstrap required')
    native=party.initialize(ghost_boot,rr_boot,GG,generation)
    shared,local_gg=ghost.capture(ghost_donor,active)
    _,local_rr=radical.capture(rr_donor,rr_boot)
    bag=RegionalLedger(shared,tuple(sorted(((GG,local_gg),(RR,local_rr)))),GG,generation)
    return encode_state(native,bag)

def main():
    import argparse,json
    from pathlib import Path
    from xgba_tardis_shared_potion import durable_write
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source_world',choices=(GG,RR));p.add_argument('target_world',choices=(GG,RR));p.add_argument('generation',type=int)
    for name in ('state','source','target','source_donor','target_donor','source_snapshot','target_snapshot','candidate_flash','candidate_state','candidate_plan'):
        p.add_argument(name,type=Path)
    a=p.parse_args();doc,bag=decode_state(json.loads(a.state.read_text()))
    flash,native,regional,live=pair_stage(doc,bag,a.source_world,a.target_world,a.generation,a.source.read_bytes(),a.target.read_bytes(),a.source_donor.read_bytes(),a.target_donor.read_bytes(),a.source_snapshot.read_bytes(),a.target_snapshot.read_bytes())
    # Explicitly staged outputs only: no CURRENT or input mutation.
    require(len({x.resolve() for x in (a.candidate_flash,a.candidate_state,a.candidate_plan)})==3 and not any(x.exists() for x in (a.candidate_flash,a.candidate_state,a.candidate_plan)),'candidate output already exists')
    durable_write(a.candidate_flash,flash);durable_write(a.candidate_state,(json.dumps(encode_state(native,regional),sort_keys=True,separators=(',',':'))+'\n').encode());durable_write(a.candidate_plan,live.encode())
    print('COMBINED PAIR BAG STAGED generation='+str(regional.generation)+' live_bytes='+str(len(live.changes)))

if __name__=='__main__':main()
