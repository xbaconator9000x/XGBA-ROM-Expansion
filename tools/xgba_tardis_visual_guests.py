"""Reconstruct exact local visual-only resident guests; no ROM or pixels bundled."""
import argparse,hashlib,struct
from pathlib import Path
from xgba_tardis_direct_ee import text
from xgba_tardis_ghost_grey_direct_mono import build as ghost_direct
from xgba_rr_resident_avatar import avatar
from xgba_rr_resident_town import walk
from xgba_tardis_unbound_return import build as ub_ret,request as ub_req
from xgba_tardis_unbound_direct import build as ub_direct,request as ub_direct_req
from xgba_tardis_ub_johto_avatar import build as ub_avatar
from xgba_tardis_ub_story_gate import build as gate
from xgba_tardis_warp_quiet_script import build as quiet
from xgba_tardis_walk_entry import build as walk_entry
from xgba_tardis_ups import decode
from xgba_tardis_odyssey_fixture import build as od_box
from xgba_tardis_odyssey_return import build as od_ret,request as od_req
from xgba_tardis_binary_guest_direct import build as od_direct,request as direct_req
from xgba_tardis_odyssey_johto_avatar import build as od_avatar
from xgba_tardis_odyssey_walk_entry import build as od_walk
# Exact donor, reviewed operative label references, output SHA.
PINS={
 'gg':('63776bdabd5d83af4a7789886cb39ade7b2439ac9def6b374d8ccef1fdecc313',((0x1fd0210,0x1fd0244),),'fd06bbca66a803e350d63bca96b08158b57b04c9c58f1b8628f3ded3b033da8b'),
 'ub':('1cfc98a9e2afc1912ca4786b821176f64fba4bd79e2ffdbb5cae44200a024275',((0x1ffc20b,0x1ffc240),),'0c5f0a5d4ba6124dd580fbae0011a944a7d692990c421da5e0679bf1b2f3bea6'),
 'od':('7e7ac97dec9dd0743ee52c396b2bd2be0fdbd8af15c4370ce2a273925fff65f6',((0x1ffc20b,0x1ffc240),),'fab09cf4a20670294e9f02ebffc47bc731ce0909b38bd6f0792174d89727368b'),
 'fr':('63b0722746ad847c175c241dbb37d10d85c01e29019a655c765e628f11a26b47',((0xff0212,0xff0248),),'707a5e8695e59315f98ffc245e4edb8518e2d8cb96faa47b56db2e2f3dc5429b'),
 'ee':('dd9b627a56fc05e48dc7e64026242917f2b6547b88596b1ee46a6f686957e0de',((0x289ff8,0x289e48),(0x1fff261,0x1fff099)),'84e1fc89b84c7b079ee7722352e4a517c7e005910c6470b450f71e3389c3f750'),
}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def relabel(name,b):
    pin,refs,target=PINS[name]
    require(sha(b)==pin,'exact reviewed visual source required')
    o=bytearray(b);space=len(b)-0x800
    old=text('Home: Johto')+b'\xff';new=text('Present: Johto')+b'\xff'
    require(b[space:space+len(new)]==b'\xff'*len(new),'visual label free span occupied')
    o[space:space+len(new)]=new
    for at,ref in refs:
        require(b[at:at+len(old)]==old and b[ref:ref+4]==struct.pack('<I',0x08000000+at),'native operative label pointer drift')
        o[ref:ref+4]=struct.pack('<I',0x08000000+space)
    if name=='gg':
        # R52 native save caches the genuine original direct script pointer.
        # Redirect the old script, not the Save, to the reviewed walk entry.
        off=0x1fd0054
        require(b[off:off+2] in (bytes.fromhex('6a0f'),bytes.fromhex('6a68')),'old Ghost entry drift')
        o[off:off+5]=b'\x05'+struct.pack('<I',0x09fff038)
    require(sha(o)==target,'visual variant output drift')
    return bytes(o)
def build(a):
    h=a.hns.read_bytes();g=avatar(h,walk(ghost_direct(a.ghost.read_bytes(),a.art),3,25,14,0x09fd0001,69,a.arm_bin),'ghost')
    u=ub_ret(a.unbound.read_bytes(),a.art,ub_req(a.arm_bin))
    u=ub_direct(u,ub_direct_req(a.arm_bin));u=ub_avatar(h,u);u=gate(u);u=quiet(u,a.arm_bin)
    u=walk_entry(u,'unbound',a.arm_bin)
    o=decode(a.firered.read_bytes(),a.odyssey_ups.read_bytes());o=od_box(o,a.art);o=od_ret(o,od_req(a.arm_bin))
    o=od_direct(o,'odyssey',direct_req(a.arm_bin,5));o=od_avatar(h,o);o=od_walk(o,a.arm_bin)
    a.out.mkdir()
    for name,data in (('gg',g),('ub',u),('od',o),('fr',a.fr_walk.read_bytes()),('ee',a.ee_walk.read_bytes())):
        variant=relabel(name,data)
        (a.out/(name+'-present.gba')).write_bytes(variant);print(name,sha(variant))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('hns','ghost','unbound','firered','odyssey_ups','art','arm_bin','fr_walk','ee_walk','out'):p.add_argument(k,type=Path)
    build(p.parse_args())
