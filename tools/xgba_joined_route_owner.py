"""Bounded multi-resident pilot for an existing reviewed common owner card.
No first-arrival fabrication, no unreviewed mutation, no primary authority.
Actual native source requests and independent destination staging are enforced
by the paired C host; this module authenticates state and durable publication.
"""
from pathlib import Path
import json,os,struct
from xgba_joined_guest_owner import flash,verify_owner,_exclusive
from xgba_shared_pc_ledger import digest,require,uid,View,Owned,Position,Binding,Revision
from xgba_tardis_hoenn_roster import Roster,project_ee,restore_johto_origins
from xgba_tardis_fr_roster import project_fr_mon,restore_fr_mon
from xgba_tardis_ub_shared import project_ub_mon
from xgba_tardis_odyssey_shared import project_mon as project_od,validate_pair_mutation
from xgba_general_fr_codec import read_fr
from xgba_general_ee_inventory import read_ee,rewrite_bag as ee_bag,rewrite_bound_pc
from xgba_general_ub_od_codec import read as read_other,capture,rewrite_bag as other_bag,rewrite_pc as other_pc
from xgba_guest_live_plan import guest_plan,_native
from xgba_paged_pc import stable,_unique,DurabilityUncertain
from regional_bag import RegionalLedger
from xgba_seven_world_admission import PROFILES,RAM,BASE
SCHEMA='xgba-joined-four-pilot-v1'
WORLDS=('firered','emerald','unbound','odyssey')
SOURCE_OWNER='2bf1d8d1b08bbef5519317a03dabe7ff9f60ef46438b4b0c0e2821a006a78708'
START={'firered':'ba92bbca429769da400d015fb8a4bb337a062d2e322bf2e55c9ebb7346052b68','emerald':'722ee2aa9dfe94f558f3ee5991e8384e49960fb10492b25927fbe080b589ea56','unbound':'1f921d0b94311525fe93b7817b8fbbadb6aa17f90a7b8a0af24e191221e3a7d2','odyssey':'aee3f43ca806b6cddc77b55311bb08f0eda6af4f8dcf613a2021995edcd5ac65'}
TRAINER='bbbbbbbbbbbbbbff000062c01e66'
def _wire(p):return stable(dict(payload=p,sha256=digest(stable(p))))+b'\n'
def _read(raw):
 d=json.loads(raw,object_pairs_hook=_unique);p=d['payload'];require(set(d)=={'payload','sha256'} and digest(stable(p))==d['sha256'] and p['schema']==SCHEMA,'invalid pilot owner')
 require(p['active']==p['visited'][-1] and p['generation']==2+len(p['visited']) and pos(p['active'])==p['position'] and p['uid']==uid(bytes.fromhex(p['canonical'])) and len(set(p['visited']))==len(p['visited']),'pilot owner lineage differs')
 return p
def pos(w):return 2 if w=='odyssey' else 0
def _project(w,card):
 if w=='firered':return project_fr_mon(card)
 if w=='emerald':return project_ee(Roster((card,),(bytes(80),)*420)).party[0]
 return project_ub_mon(card) if w=='unbound' else project_od(card)
def _bag(w,donor,f):
 if w=='firered':n=read_fr(donor,f);return n.shared,n.local
 if w=='emerald':n=read_ee(donor,f);return n.shared,n.local
 return capture(w,donor,f)
def _review_native(w,donor,f,card,local):
 require(digest(donor)==PROFILES[w].donor_sha,'wrong exact pilot donor')
 n=_native(w,donor,f);g,sec,party,storage,pockets,layout,width=n
 require(f[sec[0]:sec[0]+14].hex()==TRAINER and len(party)==pos(w)+1 and party[pos(w)]==_project(w,card),'canonical native view/trainer differs')
 require(tuple(x.hex() for x in party[:pos(w)])==tuple(local) and not any(storage[4:4+420*width]),'native local custody or occupied PC differs')
 require(_bag(w,donor,f)==((),()),'pilot regional/shared guest bags changed; requires explicit native semantics review')
 return n
def _aliases(w,donor,s,n):
 c=PROFILES[w];g,sec,party,storage,pockets,layout,width=n
 require(s[c.party_count_ram]==len(party) and s[c.party_ram:c.party_ram+100*len(party)]==b''.join(party),'native source party alias differs')
 at=struct.unpack_from('<I',s,RAM+c.pc_ptr)[0]-BASE
 require(0<=at<=RAM-len(storage) and s[at:at+len(storage)]==storage,'native source PC alias differs')
 # The no-op independent plan checks all save/native bag mirrors and
 # callbacks without modifying any state; source must be native field.
 require(guest_plan(w,donor,_runtime[w],s,flash(s),expected_before_sha=digest(s),expected_after_sha=digest(flash(s)))==s,'native complete alias mismatch')
_runtime={}
def configure(runtimes):
 global _runtime
 require(set(runtimes)==set(WORLDS) and all(digest(runtimes[w])==PROFILES[w].runtime_sha for w in WORLDS),'exact configured mounted runtime required')
 _runtime=dict(runtimes)
def initialize(owner,prior,donors,runtimes,startup):
 configure(runtimes);require(digest(prior)==SOURCE_OWNER and set(startup)==set(WORLDS),'exact isolated R181 owner and startup set')
 p=verify_owner(prior);require(p['active']=='firered' and p['generation']==3 and p['bag']['shared']==[] and dict(p['bag']['buckets'])['heart-soul']==[['key',461,1],['key',874,1]],'prior shared bag or regional keys differ')
 card=bytes.fromhex(p['canonical']['record']);require(flash(startup['firered'])==bytes.fromhex(p['flashes']['firered']),'source FR native owner mirror differs')
 local={}
 for w in WORLDS:
  f=flash(startup[w]);require(digest(f)==START[w],'exact historical guest mirror required')
  n=_native(w,donors[w],f);local[w]=tuple(x.hex() for x in n[2][:pos(w)])
  n=_review_native(w,donors[w],f,card,local[w]);_aliases(w,donors[w],startup[w],n)
 require(tuple(digest(bytes.fromhex(x)) for x in local['odyssey'])==('4bd190639388dccaf71498a1b68467d827f6e9870b75d83d9203cda38e0e465f','992464d87fbc30208a53be58117cc23be400c7a178e10d4840d4b9ca4c4ae9de'),'Odyssey local prior native custody differs')
 q=dict(schema=SCHEMA,active='firered',generation=3,visited=['firered'],position=0,uid=uid(card),canonical=card.hex(),revision=1,prior_owner=digest(prior),heart_soul_flash=p['flashes']['heart-soul'],heart_soul_keys=dict(p['bag']['buckets'])['heart-soul'],shared=[],local=local,flashes={w:flash(startup[w]).hex() for w in WORLDS},frozen={w:digest(startup[w]) for w in WORLDS})
 out=_wire(q);_read(out);_exclusive(owner,out);return digest(out)
def prepare(owner,source,target,destination,donors):
 p=_read(Path(owner).read_bytes());s=p['active'];require(destination in WORLDS and destination not in p['visited'] and digest(target)==p['frozen'][destination] and flash(target)==bytes.fromhex(p['flashes'][destination]),'stale destination mirror or visited route')
 card=bytes.fromhex(p['canonical']);oldf=bytes.fromhex(p['flashes'][s]);sf=flash(source)
 old=_review_native(s,donors[s],oldf,card,p['local'][s]);new=_native(s,donors[s],sf)
 require(new[0]>=old[0] and (sf==oldf or new[0]>old[0]),'source mutation requires ordinary Save generation advance')
 current=new[2][pos(s)];require(uid(current)==uid(card),'source owner identity drift')
 if current!=_project(s,card):
  require(new[0]>old[0],'unsaved source canonical mutation')
  if s=='firered':card=restore_fr_mon(card,current)
  elif s=='emerald':card=restore_johto_origins(Roster((card,),(bytes(80),)*420),Roster((current,),(bytes(80),)*420)).party[0]
  else:raise ValueError('unreviewed UB/OD canonical mutation')
  p['revision']+=1
 n=_review_native(s,donors[s],sf,card,p['local'][s]);_aliases(s,donors[s],source,n)
 orig=bytes.fromhex(_read(Path(owner).read_bytes())['canonical']);d=destination;donor=donors[d];f=flash(target)
 n=_review_native(d,donor,f,orig,p['local'][d]);g=n[0]
 if d=='emerald':
  oldv=View(d,(_project(d,orig),),_project(d,orig)[:80]);newv=View(d,(_project(d,card),),_project(d,card)[:80])
  rev=(Revision(0,orig,(View('heart-soul',(orig,),orig[:80]),oldv)),) if orig==card else (Revision(0,orig,(View('heart-soul',(orig,),orig[:80]),oldv)),Revision(1,card,(View('heart-soul',(card,),card[:80]),newv)))
  binding=Binding(uid(card),'heart-soul','reviewed-common-cyndaquil',rev)
  f=ee_bag(donor,f,RegionalLedger((),((d,()),),d,p['generation']+1),expected_sha=digest(f),expected_generation=g)
  f=rewrite_bound_pc(donor,f,(Owned(uid(card),len(rev)-1,Position('party',0)),),(binding,),expected_sha=digest(f),expected_generation=g)
 else:
  n=read_other(d,donor,f);f=other_bag(d,donor,f,(),expected_sha=digest(f),expected_generation=g)
  planned=(*n.party[:pos(d)],_project(d,card));v=View(d,tuple(dict.fromkeys((_project(d,orig),_project(d,card)))),None)
  f=other_pc(d,donor,f,planned,n.boxes,approved_views=(v,),expected_sha=digest(f),expected_generation=g)
 _review_native(d,donor,f,card,p['local'][d])
 img=guest_plan(d,donor,_runtime[d],target,f,expected_before_sha=digest(target),expected_after_sha=digest(f))
 p['generation']+=1;p['active']=d;p['position']=pos(d);p['visited'].append(d);p['canonical']=card.hex();p['flashes'][s]=sf.hex();p['flashes'][d]=f.hex()
 out=_wire(p);_read(out);return out,img
def publish(owner,old,new,image,staged):
 owner=Path(owner);a,b=map(_read,(old,new));require(owner.read_bytes()==old and staged==image and b['generation']==a['generation']+1 and b['visited'][:-1]==a['visited'] and b['prior_owner']==a['prior_owner'] and b['heart_soul_flash']==a['heart_soul_flash'] and b['heart_soul_keys']==a['heart_soul_keys'] and b['local']==a['local'] and bytes.fromhex(b['flashes'][b['active']])==flash(staged),'atomic native owner receipt differs')
 pending=owner.with_suffix('.pending');_exclusive(pending,new);os.replace(pending,owner)
 try:
  fd=os.open(owner.parent,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
 except OSError as e:raise DurabilityUncertain('pilot owner durable publication uncertain') from e
 return digest(new)
