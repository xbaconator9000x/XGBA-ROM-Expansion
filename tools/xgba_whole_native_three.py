"""Actual native Emerald Fly → full Rocket native Fly → full H&S New Bark."""
import argparse
from pathlib import Path
import subprocess
import struct
import sys
from xgba_native_three_receipt import Ledger
from xgba_whole_rocket_transfer import digest, edit, flash_bytes, generation, section, TRE_SHA, SAFFRON
from xgba_whole_hns_profile import hns_potion, hns_slot
from xgba_tre_return_patch import patch


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("root","emerald-rom","emerald-save","rocket-rom","rocket-save",
                "hns-rom","hns-save","libretro","toolchain"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("source_command",nargs=argparse.REMAINDER)
    a=p.parse_args()
    cmd=a.source_command[1:] if a.source_command[:1]==["--"] else a.source_command
    if not cmd: p.error("supply the real native Emerald Fly runner")
    if digest(a.rocket_rom.read_bytes())!=TRE_SHA:raise ValueError("Wrong full Rocket cartridge")
    hns=flash_bytes(a.hns_save)
    room=hns_slot(a.hns_rom,hns)
    if (room.x,room.y,room.group,room.map,room.potion_qty)!=(20,12,0,0,0):
        raise ValueError("Exact H&S outdoor New Bark with empty Medicine required")
    rocket=flash_bytes(a.rocket_save)
    sector=section(rocket,True)
    if rocket[sector[0]+4:sector[0]+6]!=SAFFRON or sector[3]!=0:
        raise ValueError("Native Saffron checkpoint must be available and empty")
    a.root.mkdir(exist_ok=False,parents=True)
    fixture=a.root/"probe"
    fixture.mkdir()
    companion=fixture/"rocket-hns-companion.private.gba"
    companion_hash=patch(a.rocket_rom,companion,a.toolchain,three=True)
    source_digest=digest(a.emerald_rom.read_bytes())
    request=subprocess.run(cmd,text=True,capture_output=True,check=True,timeout=300).stdout
    if "target_ready=1 request=1 item=28 no_local_warp=1" not in request:
        raise ValueError("Missing physical Emerald Fly request")
    emerald=flash_bytes(a.emerald_save)
    em_section=section(emerald,False)
    if em_section[3]!=1 or struct.unpack_from("<H",emerald,em_section[0]+0x32)[0]!=10:
        raise ValueError("Missing Potion at native Emerald Littleroot checkpoint")

    def hold(key,raw):
        if key=="hns":return hns_slot(a.hns_rom,raw).potion_qty
        return section(raw,key=="rocket")[3]

    def worker(rom,save,directory,mode,identity=None):
        directory.mkdir()
        path=Path(__file__).with_name("xgba_whole_rocket_native_worker.py")
        args=[sys.executable,str(path),str(a.libretro),str(rom),str(save),str(directory),mode]
        if identity: args.append(identity)
        out=subprocess.run(args,text=True,capture_output=True,check=True,timeout=160).stdout.strip()
        print(out,flush=True)
        return out

    ledger=Ledger(a.root/"three-flash",hold)
    start={"emerald":emerald,"rocket":rocket,"hns":hns}
    init=ledger.publish(None,"initial","emerald",start,lambda path:None)
    inbound=fixture/"rocket-credited.private.sav"
    inbound.write_bytes(edit(rocket,True,+1))
    saved_to=fixture/"original-rocket-save"
    worker(a.rocket_rom,inbound,saved_to,"save")
    native_resaved=saved_to/"uncommitted-native-save.private.sav"
    rs=flash_bytes(native_resaved)
    if generation(rs,True)!=generation(rocket,True)+1 or rs[section(rs,True)[0]+4:section(rs,True)[0]+6]!=SAFFRON:
        raise ValueError("Native Rocket save did not advance exactly at Saffron")
    in_rocket=dict(start,emerald=edit(emerald,False,-1),rocket=rs)
    in_tag=ledger.publish(init,"forward","rocket",in_rocket,lambda directory:
            worker(a.rocket_rom,directory/"rocket.private.sav",fixture/"original-rocket-cold","cold"))
    denied=worker(companion,native_resaved,fixture/"hns-not-mounted","nojohto",companion_hash)
    if "mode=nojohto request=0 flash_unchanged=1" not in denied:raise ValueError("H&S refusal didn't pass")
    onward=worker(companion,native_resaved,fixture/"rocket-native-johto-fly","johto",companion_hash)
    if "mode=johto request=1 flash_unchanged=1" not in onward:raise ValueError("Missing native Rocket→H&S request")
    new=dict(in_rocket,rocket=edit(rs,True,-1),hns=hns_potion(a.hns_rom,hns,1))
    def witness(path):
        for suffix in ("first","second"):
            proof=fixture/("hns-native-"+suffix)
            h=worker(a.hns_rom,path/"hns.private.sav",proof,"hns-cold")
            if "cold_continue=1 saved_quantity=1 flash_unchanged=1" not in h:
                raise ValueError("H&S cold native Medicine proof did not complete")
    end=ledger.publish(in_tag,"onward","hns",new,witness)
    accepted=ledger.current()
    if accepted[0]!=end or accepted[2]["owner"]!="hns":
        raise ValueError("H&S ownership receipt did not publish")
    _,saves,_=accepted
    if {g:hold(g,r) for g,r in saves.items()}!={"emerald":0,"rocket":0,"hns":1}:
        raise ValueError("One Potion was not conserved across the three campaigns")
    print("PASS_XGBA_WHOLE_THREE_NATIVE_FLY owners=emerald,rocket,hns "
          "hns_independent_continue=2 global_potion=1 return_from_hns=0",flush=True)


if __name__=="__main__":main()
