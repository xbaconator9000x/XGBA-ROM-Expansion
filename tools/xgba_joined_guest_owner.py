"""Isolated joined native guest owner transaction.
The first route is a real H&S -> FR fixture with explicit common bindings.
One authority, exact source and destination mirrors; no primary mutation.
Reusable target candidate uses the independent version-native guest guard.
"""
from dataclasses import asdict
from pathlib import Path
import json,os,tempfile,struct
from xgba_shared_pc_ledger import read,digest,uid,require,Owned,Position,Binding,Revision,View
from xgba_shared_pc_hns_fr import profiles
from xgba_tardis_hns_bag import capture as hns_capture
from xgba_tardis_fr_roster import project_fr_mon
from xgba_general_fr_codec import read_fr,rewrite_bag,rewrite_pc,WORLD
from xgba_resident_pc_coordinator import binding_pin
from xgba_guest_live_plan import guest_plan,RAM,IWRAM,FLASH,SNAP
from xgba_paged_pc import stable,DurabilityUncertain,_unique
from regional_bag import RegionalLedger
from xgba_tardis_party import u16
SCHEMA='xgba-joined-guest-diagnostic-v1'
SOURCE_HASHES=('e0073c0c6fe686d794ee8ccdb80e50491d45df5c0422278f62019097c01ac2a1','2652819d3a968516d487f4eb8a9e31bb5b8faf8a68dccadec228dc73ff5a268b','d1a0c367f8ff8aeb224a5e5c2cb6e592c42efc489c85a353b1f269f714636f0f','aab0fec8ff256403c740cc7e7cac52bb5771f24347a15e4dcb4646aae1cf0b74')
TARGET_HASH='3296837200bb26dd8228bbfca09ca30ed24f06e3a2fac0085b1e1f4911c0f113'
def flash(s):
    require(len(s)==SNAP,'complete native snapshot required');return s[RAM+IWRAM:RAM+IWRAM+FLASH]
def _doc(active,generation,card,registry,bag,flashes):
    p=dict(schema=SCHEMA,active=active,generation=generation,canonical={'uid':uid(card),'origin':'heart-soul','record':card.hex(),'revision':1},binding_sha=binding_pin(registry),bag=asdict(bag),flashes={w:v.hex() for w,v in flashes.items()},native_views={'heart-soul':'heart-soul','firered':'fire-red'})
    return stable(dict(payload=p,sha256=digest(stable(p))))+b'\n'
def prepare(hns_donor,fr_donor,fr_runtime,source_receipts,target):
    require(tuple(digest(s) for s in source_receipts)==SOURCE_HASHES and digest(target)==TARGET_HASH,'exact actual native source/target receipt set required')
    cold,heal,saved,request=source_receipts
    a,b=(read(profiles()['heart-soul'],hns_donor,flash(s)) for s in (cold,saved))
    require(a.generation==6 and b.generation==8 and flash(request)==b.flash and flash(heal)==a.flash and a.storage==b.storage and len(a.party)==len(b.party)==1,'source native Save lineage or storage changed')
    require(tuple((i,x,y) for i,(x,y) in enumerate(zip(a.party[0],b.party[0])) if x!=y)==((30,6,0),(86,14,20)) and u16(heal,0x34764+86)==20 and request[0x34764:0x34764+100]==b.party[0],'native source healing evidence differs')
    require(hns_capture(hns_donor,a.flash)==((('item:POTION','single-use',1),),(('key',461,1),('key',874,1))) and hns_capture(hns_donor,b.flash)==((),(('key',461,1),('key',874,1))),'native source Potion/key custody differs')
    x=read_fr(fr_donor,flash(target));before=project_fr_mon(a.party[0]);after=project_fr_mon(b.party[0])
    require(x.generation==1 and x.snapshot.party==(before,) and not x.snapshot.boxed and x.shared==(('item:POTION','single-use',1),) and not x.local,'exact target dormant native mirror differs')
    require(b.flash[b.sections[0]:b.sections[0]+14]==x.flash[x.snapshot.sections[0]:x.snapshot.sections[0]+14],'native trainer continuity differs')
    v=lambda h,f:(View('heart-soul',(h,),h[:80]),View('fire-red',(f,),f[:80]))
    registry=(Binding(uid(a.party[0]),'heart-soul','reviewed-common-cyndaquil',(Revision(0,a.party[0],v(a.party[0],before)),Revision(1,b.party[0],v(b.party[0],after)))),)
    buckets=(('firered',()),('heart-soul',(('key',461,1),('key',874,1))))
    oldbag=RegionalLedger((),buckets,'heart-soul',1);newbag=RegionalLedger((),buckets,WORLD,2)
    bag_only=rewrite_bag(fr_donor,x.flash,newbag,expected_sha=digest(x.flash),expected_save_generation=x.generation)
    out=rewrite_pc(fr_donor,bag_only,(Owned(uid(b.party[0]),1,Position('party',0)),),registry,expected_sha=digest(bag_only),expected_save_generation=x.generation,expected_binding_sha=binding_pin(registry))
    n=read_fr(fr_donor,out);require(n.snapshot.party==(after,) and n.snapshot.storage==x.snapshot.storage and n.shared==() and n.local==() and u16(after,86)==20,'native FR projected owner differs')
    image=guest_plan(WORLD,fr_donor,fr_runtime,target,out,expected_before_sha=digest(target),expected_after_sha=digest(out))
    old=_doc('heart-soul',1,b.party[0],registry,oldbag,{'heart-soul':b.flash,'firered':x.flash})
    candidate=_doc('firered',2,b.party[0],registry,newbag,{'heart-soul':b.flash,'firered':out})
    return old,candidate,image

def verify_owner(raw):
    d=json.loads(raw,object_pairs_hook=_unique);p=d['payload'];require(set(d)=={'payload','sha256'} and digest(stable(p))==d['sha256'] and p['schema']==SCHEMA,'invalid joined guest owner')
    require(p['active']==p['bag']['active'] and p['generation']==p['bag']['generation'] and p['canonical']['uid']==uid(bytes.fromhex(p['canonical']['record'])),'joined owner continuity differs')
    return p

def _exclusive(path,raw):
    path=Path(path);fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
def stage_files(owner,old,candidate):
    owner=Path(owner);_exclusive(owner,old);_exclusive(owner.with_suffix('.pending'),candidate)
    return digest(old)
def publish(owner,expected_old,expected_candidate,expected_image,native_staged):
    owner=Path(owner);pending=owner.with_suffix('.pending')
    require(native_staged==expected_image and owner.read_bytes()==expected_old and pending.read_bytes()==expected_candidate,'stale joined owner or actual native stage differs')
    old,new=verify_owner(expected_old),verify_owner(expected_candidate)
    require(old['active']=='heart-soul' and new['active']=='firered' and new['generation']==old['generation']+1 and old['canonical']==new['canonical'] and old['binding_sha']==new['binding_sha'] and old['flashes']['heart-soul']==new['flashes']['heart-soul'] and bytes.fromhex(new['flashes']['firered'])==flash(native_staged),'joined guest atomic owner candidate differs')
    os.replace(pending,owner)
    try:
        fd=os.open(owner.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
    except OSError as e:raise DurabilityUncertain('joined owner publication uncertain') from e
    return digest(expected_candidate)

FINAL_HASHES=('10b180ef7c6f33a479bcc708d64f5833e96a5bf89c5849fa39eb5b6afa188064','91a94fccc4352dce344a1c1026e37f1867d52ad9942d4849b269fbde83174de2','7b29c266b5ea52e71ccc9815b414d3d2e1cc61786ba1c2c9bb88ae850efdc0f6','cb78aad3a0bbfd8858196095336d7d9e4497a9a73506e56d7c1a4ce379515497')
def finish_native_save(owner,expected_joined,arrival,saved,cold,source_after,fr_donor):
    """Advance only after ordinary destination Save and independent cold proof."""
    from xgba_projected_world_cold import bag_aliases,ram_slice
    owner=Path(owner);p=verify_owner(expected_joined)
    require(owner.read_bytes()==expected_joined and p['active']=='firered' and p['generation']==2,'stale joined native save authority')
    require(tuple(digest(x) for x in (arrival,saved,cold,source_after))==FINAL_HASHES,'exact native final receipts required')
    require(flash(arrival)==bytes.fromhex(p['flashes']['firered']) and flash(source_after)==bytes.fromhex(p['flashes']['heart-soul']) and flash(saved)==flash(cold),'native mirror or cold Flash differs')
    a,b=(read_fr(fr_donor,flash(x)) for x in (arrival,saved))
    require(a.generation==1 and b.generation==2 and a.snapshot.party==b.snapshot.party and a.snapshot.storage==b.snapshot.storage and a.pockets==b.pockets and not b.shared and not b.local,'native Save canonical state differed')
    trainer=lambda n:n.flash[n.snapshot.sections[0]:n.snapshot.sections[0]+14]
    money=lambda n:struct.unpack_from('<I',n.flash,n.snapshot.sections[1]+0x290)[0]^struct.unpack_from('<I',n.flash,n.snapshot.sections[0]+0xf20)[0]
    require(trainer(a)==trainer(b) and money(a)==money(b)==3000,'native trainer/money differs')
    for s,n in ((arrival,a),(saved,b),(cold,b)):
        require(s[0x24029]==len(n.snapshot.party) and s[0x24284:0x24284+100]==n.snapshot.party[0],'native destination party alias differs')
        pc=struct.unpack_from('<I',s,RAM+0x5010)[0]
        require(ram_slice(s,pc,len(n.snapshot.storage))==n.snapshot.storage,'native destination PC alias differs')
        bag_aliases('firered',fr_donor,n.flash,s)
    require(struct.unpack_from('<II',cold,RAM+0x30f0)==(0x08056535,0x080565b5),'cold destination not native free field')
    p['generation']=p['bag']['generation']=3;p['flashes']['firered']=b.flash.hex()
    result=stable(dict(payload=p,sha256=digest(stable(p))))+b'\n';verify_owner(result)
    pending=owner.with_suffix('.saved');_exclusive(pending,result)
    os.replace(pending,owner)
    try:
        fd=os.open(owner.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
    except OSError as e:raise DurabilityUncertain('joined save publication uncertain') from e
    return digest(result)
