"""Restricted native H&S/EE/return transaction, three real starter donors.

Staged copies only; a successful native probe and separate cold verification
are required before an atomic CURRENT receipt appears. Never distribute saves.
"""
import argparse, json, os, subprocess, sys
from pathlib import Path
from xgba_tardis_hoenn_roster import (
    Roster, read_roster, write_roster, project_ee, restore_johto_origins,
    checked_sections, EXPECTED_TABLE, EE_LAYOUT, EE_ACCEPTED, digest, identity,
)
from xgba_tardis_hoenn_party import (
    pocket, HNS_ITEMS, HNS_TM, EE_ITEMS, EE_TM,
)
from xgba_tardis_machine_bag import (
    load_profiles, decode as bag_decode, stage as bag_stage, reconcile as bag_reconcile,
)
from xgba_tardis_shared_potion import durable_write, flush_directory

HNS_ROM="d200cc8f9bb25b9872a8af789d913673a6b909178a8ab2c8bd770d961731514c"
EE_ROM="4353e1a9795d4dd871386ae6131c11178232d1a45da9569865c0cbc4a7bd2e39"
HNS_NATIVE_INTRO="729d8868fad52b3346d741e74c7cadd4c5a9eef8071a562dd2ff4c4e7b1d2424"
EE_PROJECTED="71e79a6ad09146fffaa20de52b1c2eebfa111c848ecbc9f886a0e273909c91c6"
ESCROW=(("tm:ROOST","single-use",1),)

def assert_digest(raw,expected,label):
    if digest(raw)!=expected:raise ValueError("Wrong reviewed "+label)

def stage(source,prior):
    assert_digest(source,HNS_NATIVE_INTRO,"native introduction Save")
    assert_digest(prior,EE_ACCEPTED,"original Hoenn Flash")
    hg,hs=checked_sections(source,EXPECTED_TABLE);eg,es=checked_sections(prior,EE_LAYOUT)
    if identity(source,hs[0])!=identity(prior,es[0]):raise ValueError("Trainer mismatch")
    roster=read_roster(source,"hns");old=read_roster(prior,"ee")
    if len(roster.party)!=3 or old.party!=(roster.party[0],) or old.boxes!=roster.boxes:raise ValueError("Destination distinct ownership; abort")
    projected=write_roster(prior,"ee",old,project_ee(roster))
    assert_digest(projected,EE_PROJECTED,"native semantic projection")
    if hg!=3 or eg!=3:raise ValueError("Wrong staged save generations")
    profiles=load_profiles()
    ledger,local=bag_decode(profiles["johto"],pocket(source,hs,HNS_ITEMS)+pocket(source,hs,HNS_TM))
    projection=bag_stage(profiles["hoenn"],ledger)
    if local or projection.native or projection.escrow!=ESCROW:raise ValueError("Wrong escrow fixture")
    if pocket(projected,es,EE_ITEMS) or pocket(projected,es,EE_TM):raise ValueError("Destination shared bag not clear")
    return projected

def reverse(source,staged,native,suspended,returned):
    assert_digest(source,HNS_NATIVE_INTRO,"source")
    assert_digest(staged,EE_PROJECTED,"staged")
    if suspended!=source or returned!=native:raise ValueError("Changed source or post-Save native Flash")
    hg,hs=checked_sections(source,EXPECTED_TABLE);eg,es=checked_sections(staged,EE_LAYOUT);ng,ns=checked_sections(native,EE_LAYOUT)
    if ng!=eg+1 or identity(native,ns[0])!=identity(source,hs[0]):raise ValueError("Stale/invalid return generation or trainer")
    old=read_roster(source,"hns");before=read_roster(staged,"ee");after=read_roster(native,"ee")
    if before!=project_ee(old):raise ValueError("Destination projection drift")
    if after!=Roster((before.party[1],before.party[0],before.party[2]),before.boxes):raise ValueError("Return was not the exact native party reorder")
    restored=restore_johto_origins(old,after)
    if restored!=Roster((old.party[1],old.party[0],old.party[2]),old.boxes):raise ValueError("Canonical original identities/provenance changed")
    profiles=load_profiles();ledger,local=bag_decode(profiles["johto"],pocket(source,hs,HNS_ITEMS)+pocket(source,hs,HNS_TM))
    projection=bag_stage(profiles["hoenn"],ledger);result,local_after=bag_reconcile(projection,pocket(native,ns,EE_ITEMS)+pocket(native,ns,EE_TM))
    if local or local_after or result!=ESCROW:raise ValueError("Semantic item escrow changed")
    dest=write_roster(source,"hns",old,restored);dg,ds=checked_sections(dest,EXPECTED_TABLE)
    if dg!=hg or read_roster(dest,"hns")!=restored or pocket(dest,ds,HNS_ITEMS)!=pocket(source,hs,HNS_ITEMS) or pocket(dest,ds,HNS_TM)!=pocket(source,hs,HNS_TM):raise ValueError("Reverse native verification failed")
    return dest

def publish(a):
    originals=(a.hns_save.read_bytes(),a.ee_save.read_bytes())
    for p,h,label in ((a.hns_rom,HNS_ROM,"HNS ROM"),(a.ee_rom,EE_ROM,"EE ROM")):assert_digest(p.read_bytes(),h,label)
    staged=stage(*originals)
    a.output.mkdir(exist_ok=False);pending=a.output/"generation-01";pending.mkdir()
    def write(name,data):p=pending/name;durable_write(p,data);return p
    h=write("hns-before.private.sav",originals[0]);e=write("ee-projected.private.sav",staged)
    # The C witness mounts EE only after the authenticated outbound guest request.
    # It closes stale H&S after the native return request without resuming it.
    out=subprocess.run([str(a.probe),str(a.hns_rom),str(h),str(a.ee_rom),str(e),str(pending)],check=True,timeout=180,capture_output=True,text=True)
    if "PASS_NATIVE_MIXED_LIVE_TRIP outbound=2 return=7 native_party_switch=1 source_suspended_exact=1 no_stale_resume=1" not in out.stdout:raise ValueError("Missing native request receipt")
    native=(pending/"ee-native.sav").read_bytes();suspended=(pending/"hns-suspended.sav").read_bytes();returned=(pending/"ee-return.sav").read_bytes()
    recovered=reverse(originals[0],staged,native,suspended,returned)
    restored=write("hns-reconciled.private.sav",recovered)
    subprocess.run([sys.executable,str(Path(__file__).with_name("xgba_tardis_mixed_live_cold.py")),str(a.hns_rom),str(a.core),str(restored),str(pending/"cold-hns")],check=True,timeout=180)
    if (a.hns_save.read_bytes(),a.ee_save.read_bytes())!=originals or restored.read_bytes()!=recovered:raise ValueError("Authoritative input or return save changed")
    receipt={"scope":"actual native H&S↔EE guest menu trip with three starter records and native EE party order change",
      "outbound":2,"return":7,"mGBA_same_process":True,"source_state_unchanged":True,
      "native_ee_generation":[3,4],"native_party_order":["Chikorita","Cyndaquil","Totodile"],
      "canonical_johto_origin_restored":True,"roost_escrow_retained":True,"source_inputs_unchanged":True,
      "native_hns_cold_continue":True,"native_ee_sha":digest(native),"reconciled_hns_sha":digest(recovered)}
    write("accepted.json",(json.dumps(receipt,sort_keys=True)+"\n").encode());flush_directory(pending)
    candidate=a.output/".CURRENT-ready";durable_write(candidate,b"generation-01\n");os.replace(candidate,a.output/"CURRENT");flush_directory(a.output)
    print("PASS_ATOMIC_NATIVE_MIXED_RETURN party=3 canonical_origin=1 native_order=1 escrow=1 cold=1")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("hns_rom","ee_rom","probe","core","hns_save","ee_save","output"):p.add_argument(name,type=Path)
    publish(p.parse_args())
