"""Unify immutable OTs for authored diagnostic cards without changing any player.

Real/legacy Pokémon and all old player/quest data are preserved. No owner
publication. Native serialized envelopes are checked before and after staging.
"""
from pathlib import Path
import argparse,json,struct
from xgba_shared_pc_ledger import digest,require,uid,checksum,put16
from xgba_seven_world_admission import PROFILES,native_read
from xgba_tardis_party import unpack_record,pack_record
from xgba_fr_mixed_fixture import PLAN,write_once
from xgba_shared_pc_hns_fr import profiles as classic_hf
from xgba_shared_pc_rr_ghost import profiles as classic_rg
from xgba_general_ee_inventory import EE_LAYOUT,COUNT as ECOUNT,PARTY as EPARTY
from xgba_tardis_unbound_bag_witness import LAYOUT as U_LAYOUT
from xgba_tardis_odyssey_machine import LAYOUT as O_LAYOUT
from xgba_seven_native_bag import capture as native_bag
from xgba_trainer_identity import from_native,ot_header
from xgba_cfru_compressed_box import decode_box

ENCRYPTED={"firered","heart-soul","emerald","ghost-grey"}

def geometry(w):
    p={**classic_hf(),**classic_rg()}
    p["firered"]=p["fire-red"]
    if w in p:
        q=p[w];return q.layout,q.count_offset,q.party_offset,q.count_width,q.width
    if w=="emerald":return EE_LAYOUT,ECOUNT,EPARTY,1,80
    if w=="unbound":return U_LAYOUT,0x34,0x38,4,58
    require(w=="odyssey","unknown native profile")
    return O_LAYOUT,0x34,0x38,4,80

def native_section_length(layout,i):
    row=layout[i];return row if isinstance(row,int) else row[1]

def convert(w,c,who):
    before=c
    h=bytearray(c[:32]);struct.pack_into("<I",h,4,who.ot_id)
    h[20:27]=who.name+b"\xff"*(7-len(who.name))
    if w in ENCRYPTED:
        require(len(c) in (80,100),"encrypted diagnostic width")
        _,_,raw=unpack_record(c+bytes(20) if len(c)==80 else c)
        # Tester profiles here deliberately share gender; no other capture
        # metadata is changed or normalized by this OT-only diagnostic.
        require(struct.unpack_from("<H",raw["M"],2)[0]>>15==who.gender,"fixture origin gender mismatch")
        c=pack_record(h,raw,c[80:])
        require(unpack_record(c+bytes(20) if len(c)==80 else c)[2]==raw,"encrypted OT re-key changed core")
    else:
        require(len(c) in (58,80,100),"plain diagnostic width")
        g=(53 if len(c)==58 else 71)
        require(c[g]>>7==who.gender,"plain fixture origin gender mismatch")
        c=bytes(h[:28])+c[28:]
    require(c[:4]==before[:4] and ot_header(c)==(who.ot_id,who.name),"immutable fixture origin OT not preserved")
    return c

def projection(w,d,r,f,specs,native_trainers):
    cap=PROFILES[w];g,sec,party,boxes,storage=native_read(cap,d,f)
    require(len(party)==6,"only the exact six-member test shape is supported")
    old_player=f[sec[0]:sec[0]+14];layout,co,po,cw,bw=geometry(w)
    base=sec[1]; out=bytearray(f); st=bytearray(storage);limit=4+len(storage)
    seen=set(); records={}
    def apply(card):
        pid=int.from_bytes(card[:4],"little")
        if pid not in specs:return card
        q=specs[pid];require(pid not in seen and (q["portable"] or q["origin"]==w),"ID duplicated or regional-only fixture escaped")
        seen.add(pid)
        a=convert(w,card,native_trainers[q["origin"]])
        if len(a)==58:require(decode_box(w,d,a).identity==uid(a),"exact native packed OT failed")
        records[pid]=uid(a)
        return a
    found=tuple(apply(c) for c in party)
    for i,c in boxes:
        at=4+bw*i;require(at+bw<=limit,"unsupported physical PC box slot")
        st[at:at+bw]=apply(c)
    require(seen=={p for p,q in specs.items() if q["portable"] or q["origin"]==w},"missing exact diagnostic origin record")
    changed=set();allowed=set()
    def put(at,data,section):
        before=out[at:at+len(data)]
        if before==data:return
        out[at:at+len(data)]=data;changed.add(section)
        allowed.update(at+i for i,(x,y) in enumerate(zip(before,data)) if x!=y)
    put(base+po,b"".join(found),1)
    i=0
    for k in range(5,14):
        size=native_section_length(layout,k);put(sec[k],st[i:i+size],k);i+=size
    require(i==len(storage),"native storage sections drift")
    for k in changed:
        at=sec[k];put16(out,at+0xff6,checksum(out[at:at+native_section_length(layout,k)]));allowed.update((at+0xff6,at+0xff7))
    result=bytes(out);q=native_read(cap,d,result)
    require(all(x==y or i in allowed for i,(x,y) in enumerate(zip(f,result))) and q[0]==g and q[1]==sec
            and q[2]==found and q[4]==st and result[sec[0]:sec[0]+14]==old_player
            and native_bag(w,d,r,f)[4:]==native_bag(w,d,r,result)[4:],"immutable unrelated player/map/Flash or native bag changed")
    require(set(records.values())=={uid(c) for c in (*q[2],*(v for _,v in q[3]))
             if int.from_bytes(c[:4],"little") in specs},"native diagnostic readback identity drift")
    return result,records

def build(known_manifest,plan):
    require(digest(plan)==PLAN,"wrong reviewed fixture roster plan")
    raw=json.loads(plan);caps={};trainers={}
    for w,o in known_manifest.items():
        d,r=(Path(x).read_bytes() for x in o["carts"]); 
        require((digest(d),digest(r))==(PROFILES[w].donor_sha,PROFILES[w].runtime_sha),"exact donor/runtime fixture mismatch")
        caps[w]=(d,r);s0=None
        for f,(sp,h) in o["saves"].items():
            src=Path(sp).read_bytes();require(digest(src)==h,"native prior fixture not exact known cold save")
            n=native_read(PROFILES[w],d,src);s=n[1][0];who=from_native(src[s:s+14])
            require(s0 in (None,who),"authored old local trainer differed across cases");s0=who
        trainers[w]=s0
    require(set(caps)==set(PROFILES),"all seven fixture adapters required")
    for f in raw["fixtures"]:
        label=f["id"]; specs={q["pid"]:{**q,"portable":t} for t,rows in ((True,f["portable_specs"]),(False,f["native_box_specs"])) for q in rows}
        portable={i for i,x in specs.items() if x["portable"]};shared_expected=None
        for w,(d,r) in caps.items():
            source=Path(known_manifest[w]["saves"][label][0]).read_bytes()
            result,identities=projection(w,d,r,source,specs,trainers)
            shared={p:u for p,u in identities.items() if p in portable}
            require(shared_expected is None or shared==shared_expected,"same portable design PID has differing full native UID")
            shared_expected=shared
            yield w,label,result,shared

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("inputs","plan","folder"):p.add_argument(k,type=Path)
    a=p.parse_args()
    for w,label,data,shared in build(json.loads(a.inputs.read_bytes()),a.plan.read_bytes()):
        write_once(a.folder/(w+"-"+label+".sav"),data)
        print(json.dumps(dict(world=w,fixture=label,sha=digest(data),common=shared),sort_keys=True))
