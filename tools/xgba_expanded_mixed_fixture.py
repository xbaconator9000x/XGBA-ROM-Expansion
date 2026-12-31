"""Exact H&S and Emerald Expansion test fixtures; isolated, no owner authority."""
from pathlib import Path
import argparse,json,struct
from xgba_seven_fixture_catalogue import TABLES,native_species,native_move,check
from xgba_fr_mixed_fixture import PLAN,XP_PIN,stock_stats,ascii_native,write_once
from xgba_shared_pc_hns_fr import profiles
from xgba_shared_pc_ledger import read,rewrite,Binding,Revision,View,Position,Owned,digest,require,uid
from xgba_general_ee_inventory import read_ee,rewrite_bound_pc
from xgba_tardis_party import pack_record,unpack_record

PIN={
 "heart-soul":("b712a6490f814c4b888b9d2ead9ca9f8f576eccaa44aea12dae47e0d9360a7fc",0x8b7b38,9,1),
 "emerald":("5bda95900372c438c3d2f5a2de02a03a7c79801fbbe445927b5f5f07166dc95f",0x77d0f0,3,3),
}

def construct(w,donor,keeper,spec,tgt,gender):
    t=TABLES[w]; i=tgt["species"]; a=native_species(t,donor,i)
    require(a is not None and a[0]==spec["name"],"exact expanded native species differs")
    sp=a[1]; mid,move_lv,pp,power,move_sha=tgt["move"]; lv=spec["level"];pid=spec["pid"]
    require(native_move(t,donor,mid)==(spec["move"],pp,power,move_sha) and move_lv<=lv,
            "native expanded move differs")
    if "species_row" in tgt:require(digest(sp)==tgt["species_row"],"exact expanded species row differs")
    header=bytearray(keeper[:32]);struct.pack_into("<I",header,0,pid)
    header[8:18]=ascii_native(spec["name"][:9],10);header[18:20]=b"\x02\x02";header[27:32]=bytes(5)
    old=unpack_record(keeper)[2]; off=PIN[w][1]; xp=donor[off:off+6*101*4]
    require(digest(xp)==XP_PIN and sp[21]<6 and 5<=lv<=100 and sp[6]<32 and sp[6]>0
            and int.from_bytes(old["G"][10:12],"little")&63==1,"unreviewed modern fixture geometry")
    ivs=tuple(18+(pid//25+j)%12 for j in range(6));hp,*rest=stock_stats(sp[:6],lv,pid,ivs)
    met=lv|(struct.unpack_from("<H",old["M"],2)[0]&0x0780)|(gender<<15)
    blocks={"G":struct.pack("<HHIBBH",i|(sp[6]<<11),0,struct.unpack_from("<I",xp,4*(sp[21]*101+lv))[0],0,min(sp[20],100),1),
            "A":struct.pack("<4H4B",mid,0,0,0,pp,0,0,0),"E":bytes(12),
            "M":struct.pack("<BBHII",0,old["M"][1],met,sum(v<<(5*j) for j,v in enumerate(ivs)),0)}
    card=pack_record(header,blocks,struct.pack("<IBB7H",0,lv,255,hp,hp,*rest))
    require(unpack_record(card)[2]==blocks,"expanded card encryption drift")
    return card

def read_native(w,donor,raw):
    if w=="emerald":return read_ee(donor,raw).pc
    return read(profiles()[w],donor,raw)

def fixture(w,donor,runtime,prior,plan):
    check(w,donor,runtime); pin,_,generation,keepers=PIN[w]
    require((digest(prior),digest(plan))==(pin,PLAN),"wrong baseline or roster manifest")
    n=read_native(w,donor,prior)
    require(n.generation==generation and len(n.party)==keepers and not n.boxed,
            "native regional keeper or source PC unknown")
    records=json.loads(plan); catalogue={r["name"]:r for r in records["candidates"]}
    out={};gender=prior[n.sections[0]+8];require(gender in (0,1),"wrong trainer gender")
    for f in records["fixtures"]:
        rows=[];bindings=[];party={};boxes={}
        def add(kind,pos,card,label):
            b=Binding(uid(card),w,label,(Revision(0,card,(View(w,(card,),card[:80]),)),))
            bindings.append(b);rows.append(Owned(b.identity,0,Position(kind,pos)))
            (party if kind=="party" else boxes)[pos]=card if kind=="party" else card[:80]
        for i,c in enumerate(n.party):add("box",50+i,c,"original-keeper")
        for spec in f["portable_specs"]:
            t=catalogue[spec["name"]]["native"][w];loc=spec["position"]
            add("party" if loc["area"]=="party" else "box",loc["index"],construct(w,donor,n.party[0],spec,t,gender),spec["name"])
        spec=next(s for s in f["native_box_specs"] if s["origin"]==w)
        t={"species":spec["species"],"move":(spec["native_move"],spec["level"],spec["pp"],
             native_move(TABLES[w],donor,spec["native_move"])[2],spec["move_row"])}
        add("box",spec["position"]["index"],construct(w,donor,n.party[0],spec,t,gender),spec["name"])
        if w=="emerald":
            result=rewrite_bound_pc(donor,prior,rows,bindings,expected_sha=digest(prior),expected_generation=n.generation)
        else:
            result=rewrite(n,rows,bindings)
        check_result=read_native(w,donor,result)
        require(check_result.generation==n.generation
                and check_result.party==tuple(c for _,c in sorted(party.items()))
                and check_result.boxed==tuple(sorted(boxes.items())),"native expanded fixture projection differs")
        out[f["id"]]=(result,check_result)
    require(len(out)==4 and len({digest(x[0]) for x in out.values()})==4,"fixture output collision")
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("world",choices=PIN)
    for a in ("donor","runtime","baseline","plan","output"):p.add_argument(a,type=Path)
    a=p.parse_args()
    for label,(data,n) in fixture(a.world,a.donor.read_bytes(),a.runtime.read_bytes(),a.baseline.read_bytes(),a.plan.read_bytes()).items():
        write_once(a.output/(a.world+"-"+label+".sav"),data)
        print(a.world,label,n.generation,len(n.party),tuple(i for i,c in n.boxed),digest(data))
