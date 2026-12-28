"""R130 exact prepared H&S third-peer registration, not activation.

A native ordinary Save and cold boarding are validated before atomic
replacement of a private copy of the R127 owner. The third peer remains
dormant. The native RR request proves mounted routing readiness, not a
committed transfer. Do not run this diagnostic on a production owner.
"""
from dataclasses import asdict, replace
import struct
from xgba_shared_pc_ledger import digest,require,read,observe
from xgba_paged_pc import Cache,make,stable
from xgba_resident_pc_multi_owner import MultiOwner,Cart
from xgba_resident_pc_coordinator import binding_pin,check_snapshot,RR,GG
from xgba_rr_shared_pc_named import NAME_OFFSET,NAME_BYTES,box_name
from xgba_resident_hns_dormant import HNS,HNS_SHA,DormantProfile
from xgba_hns_prepared_portal import PORTAL_CANDIDATE
from xgba_tardis_hns_bag import capture,live_aliases,require_field,SIZE,RAM,IWRAM,FLASH,PROFILE
from xgba_tardis_pair_bag_live import region
from regional_bag import project as bag_project
from xgba_tardis_machine_bag import _ledger,_ledger_rows

R127='af70d36c0ddc117ebbfcfa6f5e71c0755b6cb7ac45ca0637c4b7cc7f3dd8c5be'
SAVE='3e0d45d056232c1714a930b2b33b3113eabd4a87c67bccd8813dda17210221bd'
SCHEMA='xgba-resident-multi-owner-bag-v4-hns-prepared-dormant'
LOCAL=(('key',461,1),('key',874,1))
SNAP_PINS={
 'rr-before':'75591f0438c5144d7f459b78bf1ceed3788bb9e2cd243bd07185c113630fb016',
 'rr-request':'3a02143c975b388d75ad958332145637c3fbd9bb0e1ead6ef4d944ecc8f1405a',
 'gg-before':'973f9bedaaa7d003bbd795d6cb1979163a46f47e49d83c1160bd155eb172a5a1',
 'hns-cold':'848b9b3b54b4f94595f14a5cf8eb99404efaa627a0583afb529c3d8d9de9cbc2',
 'hns-boarded':'b10724e25806cb968cf405ecde9178452ddf4114d8e1c355ac4be77a577ed244',
}
def flash(s):return s[RAM+IWRAM:RAM+IWRAM+FLASH]

def verify_oam(rom,oam,vram):
    require(digest(rom)==PORTAL_CANDIDATE and len(oam)==1024 and len(vram)==32768,'exact short-art OAM witness required')
    d=0x50416c;require(struct.unpack_from('<HHH',rom,d+6)==(512,32,32),'short sprite descriptor differs')
    t=struct.unpack_from('<I',rom,d+28)[0]-0x08000000
    require(t==0x508e2c,'short sprite table differs')
    a=struct.unpack_from('<I',rom,t)[0]-0x08000000
    require(0<=a<=len(rom)-512,'short sprite art outside ROM')
    want=rom[a:a+512];found=[]
    for i in range(128):
        at,b,v=struct.unpack_from('<HHH',oam,8*i);tile=v&1023
        if not at&0x2300 and not at>>14 and b>>14==2 and tile<=1008 and vram[tile*32:tile*32+512]==want:found.append(i)
    require(len(found)==1,'short native phonebox OAM/VRAM not uniquely anchored')
    return found[0]

def verified_save(original,rom,old,saved,stable_save,cold,boarded):
    require(digest(original)==HNS_SHA and digest(rom)==PORTAL_CANDIDATE and
            flash(saved)==flash(stable_save)==flash(cold)==flash(boarded) and digest(flash(saved))==SAVE,
            'native ordinary Save/cold/boarded Flash custody differs')
    a,b=(read(DormantProfile().native,original,f) for f in (old,flash(saved)))
    require((a.generation,b.generation)==(3,4) and not a.party and not b.party and not a.boxed and not b.boxed
            and a.storage==b.storage and a.flash[a.sections[0]:a.sections[0]+14]==b.flash[b.sections[0]:b.sections[0]+14]
            and capture(original,old)==capture(original,b.flash)==((),LOCAL),'native seed ownership, trainer or regional key changed')
    require(struct.unpack_from('<hhBB',a.flash,a.sections[1]+4)==(20,12,0,0)
            and struct.unpack_from('<hhBB',b.flash,b.sections[1]+4)==(23,14,0,0),'native ordinary Save position differs')
    for s in (saved,stable_save,cold):live_aliases(original,rom,b.flash,s)
    require_field(boarded)
    sb1=struct.unpack_from('<I',boarded,RAM+0x41d8)[0]-0x02000000
    require(0<=sb1<=RAM-0x3d00 and struct.unpack_from('<hhBB',boarded,sb1+4)==(23,13,0,0)
            and struct.unpack_from('<HH',boarded,0x1780)==(14,23),'native dormant boarding differs')
    return b

def verify_three(raw,rom,oam):
    require(set(raw)==set(SNAP_PINS)|{'gg-frozen','hns-frozen'} and
            all(len(raw[k])==SIZE and digest(raw[k])==v for k,v in SNAP_PINS.items()),'exact native three-core observation differs')
    require(raw['gg-before']==raw['gg-frozen'] and raw['hns-boarded']==raw['hns-frozen'],
            'dormant peer advanced or changed during active request')
    require(flash(raw['rr-before'])==flash(raw['rr-request']),'native RR request changed Flash')
    for name,expected,scratch in (('rr-before',(20,14,3,0),(0,0)),('rr-request',(20,13,3,0),(7,14)),('gg-before',(25,13,3,0),(25,14))):
        a=raw[name];sb=struct.unpack_from('<I',a,RAM+0x5008)[0]-0x02000000
        require(0<=sb<=RAM-0x3d68 and struct.unpack_from('<hhBB',a,sb)==expected
                and struct.unpack_from('<HH',a,0x370b8)==scratch and a[RAM+0x3118:RAM+0x3122]==bytes(10),'paired native position, scratch or input changed')
    require(verify_oam(rom,*oam['hns-cold'])==4 and verify_oam(rom,*oam['hns-boarded'])==1,'native short-art anchor differs')
    return {'source':6,'target':7,'generation':1,'frozen':{k:digest(raw[k]) for k in ('rr-request','gg-frozen','hns-frozen')}}

class PreparedDormantOwner(MultiOwner):
    """Explicit successor schema; neither legacy nor active H&S readers accept."""
    def __init__(self,path,bindings,carts):
        by={c.world:c for c in carts};h=by[HNS]
        require(digest(h.original)==HNS_SHA and digest(h.selector)==PORTAL_CANDIDATE,'exact prepared selector required')
        super().__init__(path,bindings,tuple(c if c.world!=HNS else Cart(HNS,h.original,h.original) for c in carts),
                         shared_bag=True,allow_dormant_hns=True)
        self.carts[HNS]=h
        self.profiles[HNS]=replace(DormantProfile(),cart_sha=PORTAL_CANDIDATE)
        self.identity['carts'][HNS]=[HNS_SHA,PORTAL_CANDIDATE]
        self.identity['hns_dormant_seed']=SAVE
        self.identity['bag_registry']=digest(stable({w:asdict(PROFILE if w==HNS else region(w).PROFILE) for w in sorted(self.carts)}))
    def _schema(self):return SCHEMA
    def _validate(self,s,flashes):
        require(set(flashes)==set(self.carts)=={c.world for c in s.caches} and s.active in (RR,GG),'third peer remains dormant')
        for w,p in self.profiles.items():
            c=self.carts[w];raw=flashes[w];cached=s.cache(w)
            if w==HNS:
                require(digest(raw)==SAVE and cached==Cache(HNS,0,420,4,SAVE,(),cached.epoch),'prepared H&S dormant cache differs')
                continue
            require(type(raw)==bytes and len(raw)==FLASH and cached.capacity==p.native.slots and cached.flash_sha==digest(raw),'native mirror differs')
            snap=read(p.native,c.original,raw)
            require(snap.generation==cached.native_generation and snap.storage[NAME_OFFSET:NAME_OFFSET+NAME_BYTES]==box_name(cached.page)
                    and observe(snap,self.bindings,cached.observed)==cached.observed,'native mirror identity or page differs')
        w=s.active;c=self.carts[w];check_snapshot(s,self.bindings,self.profiles[w],c.original,c.selector,flashes[w])
    def _validate_bag(self,s,flashes,bag):
        require(bag.active==s.active and bag.generation==s.generation and bag.shared==_ledger_rows(_ledger(bag.shared))
                and tuple(w for w,_ in bag.buckets)==tuple(sorted(self.carts)),'prepared owner bag differs')
        for w,c in self.carts.items():
            if w==HNS:
                require(capture(c.original,flashes[w])==((),LOCAL) and dict(bag.buckets)[w]==LOCAL,'H&S native regional key custody differs')
                continue
            adapter=region(w);projection,local=bag_project(bag,adapter.PROFILE)
            visible,observed=adapter.capture(c.original,flashes[w])
            require(observed==local and (w!=s.active or visible==tuple(x for x in projection.ledger if x not in projection.escrow)),'paired native bag custody differs')
    def migrate(self,legacy,expected_sha,saved,stable_save,raw,oam):
        require(type(legacy)==MultiOwner and legacy.dormant_hns and legacy.path==self.path
                and legacy.bindings==self.bindings and all(legacy.carts[w]==self.carts[w] for w in (RR,GG)),'same exact legacy owner path and registry required')
        with legacy._lock():
            s,fl,sha,bag=legacy._read_joint()
            require(sha==expected_sha==R127 and s.active==RR and s.generation==16,'stale or non-R127 migration')
            c=self.carts[HNS]
            verify_three(raw,c.selector,oam)
            native=verified_save(c.original,c.selector,fl[HNS],saved,stable_save,raw['hns-cold'],raw['hns-boarded'])
            require(flash(raw['rr-before'])==fl[RR] and flash(raw['gg-before'])==fl[GG],'mounted native peer mismatch')
            out=make(s.active,s.generation,s.boxes,s.entries,self.bindings,
                     tuple(replace(x,native_generation=4,flash_sha=SAVE) if x.world==HNS else x for x in s.caches))
            b=replace(bag,buckets=tuple((w,LOCAL if w==HNS else rows) for w,rows in bag.buckets))
            return self._write_locked(out,{**fl,HNS:native.flash},b)

def preflight(owner,bindings,raw,oam,*,return_candidate=False):
    """Prepare complete actual frozen H&S alias projection without writes.

    The exact R128 extended representations must already have passed their
    native UI/Save proof. No active owner is published; the original and
    destination trainer IDs are deliberately reported, not rewritten.
    """
    from xgba_shared_pc_hns_fr import hns_aliases
    from xgba_shared_pc_live import plan,compose,apply_bytes
    from xgba_paged_pc import stage_native,commit_page
    from xgba_tardis_hns_bag import live_plan
    from xgba_hns_owner_bindings import ROWLET,QUILAVA
    s,fl,sha,bag=owner.recover_joint();c=owner.carts[HNS];r=owner.carts[RR]
    verify_three(raw,c.selector,oam)
    require(flash(raw['rr-request'])==fl[RR] and flash(raw['hns-frozen'])==fl[HNS] and flash(raw['gg-frozen'])==fl[GG],'native third-peer owner mirrors differ')
    require(len(bindings)==len(owner.bindings)==2 and {x.identity for x in bindings}=={ROWLET,QUILAVA},'exact reviewed extended registry required')
    for b,old in zip(bindings,owner.bindings):
        require((b.identity,b.origin,b.species,b.progression)==(old.identity,old.origin,old.species,old.progression)
                and b.revisions[1:]==old.revisions[1:] and b.revision(0).canonical==old.revision(0).canonical
                and b.revision(0).views[:-1]==old.revision(0).views,'extended native registry lost canonical data')
    p=owner.profiles[HNS].native;before=read(p,c.original,fl[HNS])
    provisional=make(HNS,s.generation,s.boxes,s.entries,bindings,s.caches)
    prepared=stage_native(provisional,p,0,bindings,c.original,before)
    after=read(p,c.original,prepared.staged)
    out=commit_page(provisional,p,prepared,bindings,c.original,before,after)
    require(out.entries==s.entries and out.generation==s.generation+1 and len(after.party)==1
            and len(after.boxed)==1 and after.boxed[0][0]==1,'projected H&S owner differs')
    snap=raw['hns-frozen'];sb,_,pc,_=live_aliases(c.original,c.selector,before.flash,snap,prepared_boarded=True)
    bag_next=region(RR).stage_depart(r.original,fl[RR],bag,s.generation,PROFILE)
    bag_after,bag_delta=live_plan(c.original,c.selector,before.flash,snap,bag_next,prepared_boarded=True)
    # Exact R127 ledger currently has no shared items. Any future inventory
    # change needs a separately reviewed combined native byte allowlist.
    require(bag_after==before.flash and not bag_delta and capture(c.original,after.flash)==((),LOCAL),
            'unexpected nonempty shared bag projection; no write authorized')
    d=compose(plan(before,after,hns_aliases(sb,pc),snap[:RAM]),bag_delta)
    ew=apply_bytes(d,snap[:RAM])
    require(apply_bytes(d,ew,reverse=True)==snap[:RAM],'prepared live rollback differs')
    candidate=ew+snap[RAM:RAM+IWRAM]+after.flash+snap[-240*160*3:]
    live_aliases(c.original,c.selector,after.flash,candidate,prepared_boarded=True)
    rr=read(owner.profiles[RR].native,r.original,fl[RR])
    source_trainer=fl[RR][rr.sections[0]+10:rr.sections[0]+14]
    target_trainer=before.flash[before.sections[0]+10:before.sections[0]+14]
    require(source_trainer!=target_trainer,'unexpected trainer synchronization; review new identity fixture')
    require(owner.recover_joint()==(s,fl,sha,bag),'preflight unexpectedly published')
    receipt={'canonical_generation':out.generation,'target_snapshot_sha':digest(candidate),
            'target_flash_sha':digest(after.flash),'target_delta_bytes':len(d.changes),
            'registry_sha':binding_pin(bindings),'source_trainer':source_trainer.hex(),
            'target_trainer':target_trainer.hex(),'active_unchanged':True}

    return (receipt,candidate) if return_candidate else receipt
