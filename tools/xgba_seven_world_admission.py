"""Explicit native adapter admission; independently validated capabilities.

Mount readiness is not shared-owner readiness. Recover existing source-proven
cart/seed pairs without interpreting local starter/quest state as global
ownership. This stage is read-only for every native save and existing owner.
The registry is extensible by exact profile, not pairwise world permutations.
"""
from dataclasses import dataclass,asdict
from hashlib import sha256
from pathlib import Path
import struct,json
from xgba_shared_pc_ledger import read,uid,require
from xgba_shared_pc_hns_fr import profiles as hns_fr
from xgba_shared_pc_rr_ghost import profiles as gg_rr
from xgba_shared_pc_ee import profile as ee_profile,EE_STOCK
from xgba_shared_pc_odyssey import profile as od_profile,OD_STOCK
from xgba_tardis_unbound_bag_witness import exact_rom as ub_validate,banks as ub_banks,LAYOUT as UB_LAYOUT
from xgba_tardis_ub_shared import ub_roster,ub_storage,UB_BOX_STRIDE
from xgba_tardis_shared_transition import native as old_bag
from xgba_tardis_fr_roster import FR_KEY
from xgba_tardis_shared_transition import read_pocket
import xgba_tardis_hns_bag as hb
import xgba_tardis_rr_bag as rb
import xgba_tardis_ghost_bag as gb

BASE=0x02000000;RAM=0x40000;IWRAM=0x8000;FLASH=0x20000;SNAP=RAM+IWRAM+FLASH+240*160*3
def digest(x):return sha256(x).hexdigest()

@dataclass(frozen=True)
class Capability:
    world:str
    donor_sha:str
    runtime_sha:str
    seed_sha:str
    cold_sha:str|None
    party_count_ram:int
    party_ram:int
    pc_ptr:int
    boxed_width:int
    native_slots:int
    read_kind:str
    owner_scope:str
    note:str

# Profiles and seeds independently pinned by existing native runtime proofs.
# "dormant-mount" permits read-only admission, NOT new travel or a general
# projection. Never infer that one game revision supports another.
CAPABILITIES=(
 Capability('heart-soul','cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191','85d31bba501726e953a278b48c5d4902ab73ba3992c6270e510e79e75d88c15f','b8168fc8e7f6f705f653eae4c8d80239f590965de7b9e44b2916044d47363c42','54a618ea4570483f000bbd15249381d9e0014034324e5feafa5cd4f647dbf0af',0x342a4,0x34764,0x41dc,80,420,'hns','existing-scoped-owner','current exact three-world native authority'),
 Capability('ghost-grey','2acb9cfc6e31400a6fe254cb2f0f061e9e997849a647c39a77cd0e897b2e965c','0322c48dc6b29981edbe02f631194e4fcc194dc56ae426961888f82377157677','7cb590238181969eeb7034d3a5b120fac62d7ba39e99bd82c6dbaf13b462819d','0cc3300b696d4bee8550cd655a33d37466bab34e54b3f9d5126d36812f342233',0x24029,0x24284,0x5010,80,420,'gg','existing-scoped-owner','exact scoped native bag and PC'),
 Capability('radical-red','679d112cdfe699c2793d82c7e7999ac9dfca9e222ad5a85d4f8f1e457cd0283f','05155a60c4119d8b9705945d7235d47d736825d5426470212e233bd36ad6e232','ddb463e38512527f116013481acd16d4a5808a042e90d77276e0e1772b59ca6c','8a317168aab0cef65bbc6cd62bbcc1994b807231e01cef0930b5e9df68958d3b',0x24029,0x24284,0x5010,58,420,'rr','existing-scoped-owner','exact scoped native compressed box and bag'),
 Capability('firered','3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac','707a5e8695e59315f98ffc245e4edb8518e2d8cb96faa47b56db2e2f3dc5429b','4cdb8445ca1fed5639f5d7ad65795c5fff1867b5d69d35747f4e7a5b5e9fe116','308844e90daa1b2093c819996fb2ec4f78c7e5b79efc848c2800af02cd40297c',0x24029,0x24284,0x5010,80,420,'fr','dormant-mount','stock 1.0 only; reviewed native first arrival, not a current shared owner'),
 Capability('emerald','ba239f1349cc4ae662aefa5d4340ac2d6b3a32945b9f988a27ece4559486723c','84e1fc89b84c7b079ee7722352e4a517c7e005910c6470b450f71e3389c3f750','c93b15a5c0935fc32edc86c3cd6bb002755dbb4892964849ba78edea9803cb88','c450c11ccdead4e802e2e9b2ddaeeffc3a3b744396b3f1fe79884e95885e54af',0x31b54,0x31b64,0x51d8,80,420,'ee','dormant-mount','exact prepared Expansion and visual runtime recovered; no old clean profile alias'),
 Capability('unbound','7aa25bbf568f7cfcf6ee1cf2e9e6ff637350b3d0705c2375cabb6baa7d9739f7','0c5f0a5d4ba6124dd580fbae0011a944a7d692990c421da5e0679bf1b2f3bea6','6dcb8fd89a20019d8b0acd9663664902e219c4e380840c99a1fee29dc66d91e4','cb9cb5709fdcc591e832e68b00f58cb98c224ec18431683f9832c0e97fe28e0a',0x24029,0x24284,0x5010,58,420,'ub','dormant-mount','distinct native bank signature and extension; exact initial Shadow Base gate'),
 Capability('odyssey',OD_STOCK,'fab09cf4a20670294e9f02ebffc47bc731ce0909b38bd6f0792174d89727368b','6fc6a53a79759904ef66f2262f325f0abe3568fe5bad1c77946ba358a4915efb','8d5a3bfef6c6f1275f88f35ca1cdb30c6c2e46a54eea27d975255401744d30e5',0x24029,0x24284,0x5010,80,420,'od','dormant-mount','two native local starters protected; plaintext PC, local machine witness'),
)
PROFILES={c.world:c for c in CAPABILITIES}

@dataclass(frozen=True)
class Admission:
    world:str
    runtime_sha:str
    native_generation:int
    flash_sha:str
    cold_sha:str
    trainer_sha:str
    party_ids:tuple
    boxed_ids:tuple
    party_sha:str
    storage_sha:str
    bag_sha:str
    owner_scope:str

def native_read(c,donor,flash):
    from dataclasses import replace
    if c.read_kind=='ee':
        from xgba_general_ee_inventory import read_ee
        n=read_ee(donor,flash).pc;return n.generation,n.sections,n.party,n.boxed,n.storage
    if c.read_kind=='ub':
        # The prior Cyndaquil-only witness is not the native ABI contract.
        # Read the same independently validated full native packed profile
        # as the generic guest planner; this does not grant a View/binding.
        from xgba_general_ub_od_codec import read as read_other
        n=read_other('unbound',donor,flash);sec=dict(n.banks);st=ub_storage(flash,sec)
        return n.generation,sec,n.party,tuple((i,x) for i,x in enumerate(n.boxes) if any(x)),st
    p=(hns_fr()['heart-soul'] if c.read_kind=='hns' else hns_fr()['fire-red'] if c.read_kind=='fr' else
       gg_rr()[c.world] if c.read_kind in ('gg','rr') else ee_profile() if c.read_kind=='ee' else od_profile())
    if c.read_kind in ('fr','ee'):p=replace(p,allow_empty_seed=True)
    n=read(p,donor,flash);return n.generation,n.sections,n.party,n.boxed,n.storage

def captured_bag(c,donor,flash):
    if c.read_kind in ('hns','gg','rr'):
        return {'reviewed':{'hns':hb,'gg':gb,'rr':rb}[c.read_kind].capture(donor,flash)}
    if c.read_kind=='ee':
        from xgba_general_ee_inventory import capture
        return {'reviewed':capture(donor,flash)}
    g,s,rows=old_bag(flash,c.read_kind)
    # Old FR bridge uses an explicit separate key pocket. Preserve the actual
    # rows; don't promote their names/IDs to shared item semantics.
    keys=read_pocket(flash,s,FR_KEY,'fr') if c.read_kind=='fr' else ()
    return {'reviewed_rows':rows,'fr_keys':keys,'full_flash_sha':digest(flash)}

def admit(world,donor,runtime,seed,cold):
    c=PROFILES[world]
    require(c.cold_sha is not None and c.owner_scope!='blocked','exact cold admission not available')
    require((digest(donor),digest(runtime),digest(seed),digest(cold))==(c.donor_sha,c.runtime_sha,c.seed_sha,c.cold_sha),'exact native profile/seed/receipt differs')
    require(len(cold)==SNAP and len(seed)==FLASH and cold[RAM+IWRAM:RAM+IWRAM+FLASH]==seed,'cold native Flash differs')
    g,sections,party,boxed,storage=native_read(c,donor,seed)
    require(cold[c.party_count_ram]==len(party) and cold[c.party_ram:c.party_ram+100*len(party)]==b''.join(party),'actual cold party aliases differ')
    pc=struct.unpack_from('<I',cold,RAM+c.pc_ptr)[0]-BASE
    require(0<=pc<=RAM-len(storage) and cold[pc:pc+len(storage)]==storage,'actual cold PC aliases differ')
    ids=tuple(uid(x) for x in party);bs=tuple((i,uid(x)) for i,x in boxed)
    require(len(set(ids+tuple(x for _,x in bs)))==len(ids)+len(bs),'duplicate native owner identity')
    so=sections[0];trainer=seed[so:so+9]+seed[so+10:so+14]
    bag=captured_bag(c,donor,seed)
    return Admission(world,c.runtime_sha,g,digest(seed),digest(cold),digest(trainer),ids,bs,digest(b''.join(party)),digest(storage),digest(json.dumps(bag,sort_keys=True).encode()),c.owner_scope)

def dormant_escrow(admissions,canonical_ids):
    """Plan read-only new-world local custody, never write/activate an owner.
    A local starter is not silently merged, discarded, or duplicated.
    """
    a=tuple(admissions);require(len({x.world for x in a})==len(a),'duplicate world admission')
    result={};seen=set(canonical_ids)
    for x in a:
        require(x.owner_scope=='dormant-mount','only newly admitted dormant carts')
        ids=tuple(x.party_ids)+tuple(v for _,v in x.boxed_ids)
        require(not seen.intersection(ids),'local custody collides with canonical/other regional identity')
        seen.update(ids)
        result[x.world]={'local_ids':ids,'native_flash_sha':x.flash_sha,'trainer_sha':x.trainer_sha,'status':'origin-local-escrow; no shared activation'}
    return result

def audit_registry(inputs):
    result={}
    for c in CAPABILITIES:
        if c.world not in inputs:
            result[c.world]={'status':'blocked','reason':c.note if c.cold_sha is None else 'exact review inputs absent'}
            continue
        result[c.world]={'status':'native-cold-verified',**asdict(admit(c.world,*inputs[c.world]))}
    require(not set(inputs)-set(PROFILES),'unknown world admission input')
    return result
