"""R127 exact third-world dormant admission, not H&S live route support.

The third checkpoint is a genuine pre-starter New Bark Save. It has no
party, boxed owner or tracked bag contents. Keep every byte, including
trainer identity, story flags, keys and unknown pockets, independently
pinned. A future reviewed destination adapter must explicitly migrate
this topology before H&S can become the active world.
"""
from dataclasses import dataclass, replace
from xgba_shared_pc_hns_fr import HNS, HNS_SHA, profiles
from xgba_shared_pc_ledger import digest, read, require
from xgba_tardis_shared_transition import load_profiles, native
from xgba_tardis_machine_bag import Profile
from xgba_paged_pc import Cache

SEED_SHA = 'a64d6810fbd647698a38a2b0b0242fb5aba53950ee089f95958fa77348821fd0'
GENERATION = 3
PROFILE = Profile(HNS, HNS_SHA, tuple(r for r in load_profiles()['johto'].rules
    if r.semantic in ('item:POKE_BALL','item:GREAT_BALL','item:ULTRA_BALL','item:MASTER_BALL','item:POTION')
    and not r.local))

@dataclass(frozen=True)
class DormantProfile:
    world: str = HNS
    cart_sha: str = HNS_SHA
    native: object = replace(profiles()[HNS], allow_empty_seed=True)

def reviewed(rom, selector):
    require(type(rom)==type(selector)==bytes and rom==selector and digest(rom)==HNS_SHA,
            'exact original H&S dormant cartridge required')
    return DormantProfile()

def verify_seed(rom, flash):
    require(digest(flash)==SEED_SHA,'H&S dormant seed fingerprint differs')
    s=read(DormantProfile().native,rom,flash)
    require(s.generation==GENERATION and not s.party and not s.boxed and
            not native(flash,'hns')[2],'H&S dormant seed is not an empty native checkpoint')
    return s

def cache(rom, flash, epoch):
    s=verify_seed(rom,flash)
    return Cache(HNS,0,s.profile.slots,s.generation,digest(flash),(),epoch)
