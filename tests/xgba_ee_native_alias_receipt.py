"""Paired native C/Python admission regressions on exact independently cold EE."""
from pathlib import Path
import argparse, subprocess
from xgba_guest_live_plan import _ee_live_party_alias, guest_plan, PROFILES, BASE, RAM
from xgba_general_ee_inventory import read_ee, rewrite_bag, PARTY
from xgba_joined_guest_owner import flash
from xgba_shared_pc_ledger import digest, require
from regional_bag import RegionalLedger
import struct

SERIOUS={
    "before_rescue":"39e08ba70ef1d6d46e09d22e24707bc026c32bb939f850bc99164fa648d4c5b0",
    "after_withdrawal":"2e2b8d0b33d3fa859003c202910785dcc2f6a7c9d32bc791715b6d14b699414f",
}
BASELINE=PROFILES["emerald"].party_ram

def manual_count_checks():
    blank=bytes(100)
    stale=bytes(30)+b"\x0a"+bytes(54)+b"\xff"+bytes(14)
    normalized=stale[:30]+bytes(1)+stale[31:]
    new_active=bytes(range(100))
    old=blank+stale*5
    current=blank+normalized*5
    incoming=blank+new_active+stale*4
    require(_ee_live_party_alias(old,incoming,current,1,2)==(current,blank+new_active+normalized*4),
            "previously inactive slot must carry exact incoming active record")
    require(_ee_live_party_alias(incoming,old,blank+new_active+normalized*4,2,1)[1]
            ==blank+stale+normalized*4,"formerly active slot must carry exact native staged bytes")
    require(_ee_live_party_alias(old,old,old,1,1)==(old,old),"do not force normalization")

def run(donor,runtime,samples,guard,scratch):
    manual_count_checks()
    def write(label,rv):
        p=scratch/(label+".bin");p.write_bytes(rv);return p
    def c(a,b,expect):
        p=subprocess.run([guard,a,b],stdout=subprocess.PIPE,text=True)
        require(p.returncode==(0 if expect else 1) and p.stdout.strip()==("ACCEPT" if expect else "REJECT"),
                "independent guard disagreed: "+str(b))
    def python(s,fa,expect):
        try:result=guest_plan("emerald",donor,runtime,s,fa,expected_before_sha=digest(s),expected_after_sha=digest(fa))
        except ValueError:
            if expect:raise
            return
        require(expect,"Python guard unexpectedly accepted")
        return result
    for label,src in samples.items():
        before=src.read_bytes();f=flash(before);n=read_ee(donor,f)
        require(digest(before)==SERIOUS[label],"wrong genuine native cold checkpoint")
        require(python(before,f,True)==before,"no-op changes independent native runtime")
        c(src,src,True)
        ledger=RegionalLedger((("item:POTION","single-use",2),),(("emerald",n.local),),"emerald",n.generation)
        proposed=rewrite_bag(donor,f,ledger,expected_sha=digest(f),expected_generation=n.generation)
        staged=python(before,proposed,True)
        require(staged!=before and flash(staged)==proposed and
                staged[BASELINE:BASELINE+600]==before[BASELINE:BASELINE+600] and
                read_ee(donor,proposed).shared==(("item:POTION","single-use",2),),"wrong non-noop patch")
        c(src,write(label+"-candidate",staged),True)
        # This proves exact checks are retained in both implementations, not
        # that mutated inputs represent native gameplay or another valid owner.
        reserve=(BASELINE+300 if label=="after_withdrawal" else BASELINE+100)
        pc=struct.unpack_from("<I",before,RAM+0x51d8)[0]-BASE
        for reason,off in (("active_hplost",BASELINE+30),("inactive_other",reserve+31),("inactive_unknown_cache",reserve+30),
                           ("pc",pc+4),("bag_descriptor",0x6b84),("flash",0x48000+n.pc.sections[0]+0xff6)):
            bad=bytearray(before);bad[off]^=1;bad=bytes(bad);badfile=write(label+"-bad-"+reason,bad)
            python(bad,f,False)
            c(badfile,badfile,False)
        bad=bytearray(staged);bad[reserve+30]^=1
        c(src,write(label+"-reintroduced-stale",bad),False)
        print(label, "native C/Python exact noop and authenticated Potion candidate; negatives reject")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("donor","runtime","before_rescue","after_withdrawal","guard","output"):p.add_argument(key,type=Path)
    a=p.parse_args()
    run(a.donor.read_bytes(),a.runtime.read_bytes(),{"before_rescue":a.before_rescue,"after_withdrawal":a.after_withdrawal},a.guard,a.output)
