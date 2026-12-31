"""Private authored CFRU/OD native fixtures; never persist as shared owner."""
from pathlib import Path
import argparse,json,struct
from xgba_seven_fixture_catalogue import TABLES,native_species,native_move,check
from xgba_fr_mixed_fixture import PLAN,stock_experience,stock_stats,ascii_native,write_once
from xgba_shared_pc_ledger import read,Binding,Revision,View,Position,Owned,digest,require,uid,checksum,put16
from xgba_resident_pc_coordinator import binding_pin
from xgba_general_ub_od_codec import read as native_other,rewrite_bound_pc
from xgba_cfru_compressed_box import encode_box,decode_box
from xgba_shared_pc_rr_ghost import profiles

PIN={
 "odyssey":("a17938a3e3a3861b60ec83fcb4f902af22c9bb1ab4cabeb7419d8343ae5427f1",2,3,80),
 "unbound":("9917a87cf4bb59ddcd28c4ebd4a4c253a5d358b8cd56d3bf652cf0427a23c058",1,1,58),
 "radical-red":("b9caab14aa89a388aa6b8b393f51906674cd7127880bf4d0ece11d1199aa2048",21,3,58),
}

def construct(w,donor,keeper,spec,tgt,gender):
    t=TABLES[w];i=tgt["species"];s=native_species(t,donor,i);lv=spec["level"];pid=spec["pid"]
    require(s is not None and s[0]==spec["name"],"unknown diagnostic species")
    _,d=s; mid,mlv,pp,power,sha=tgt["move"]
    require(native_move(t,donor,mid)==(spec["move"],pp,power,sha) and mlv<=lv,"wrong native legal move")
    if "species_row" in tgt:require(digest(d)==tgt["species_row"],"exact species row differs")
    h=bytearray(keeper[:32]);struct.pack_into("<I",h,0,pid)
    h[8:18]=ascii_native(spec["name"][:9],10);h[18:20]=b"\x02\x02";h[27:32]=bytes(5)
    ivs=tuple(18+(pid//25+j)%12 for j in range(6));xp=stock_experience(donor,d[19],lv)
    met=lv|(struct.unpack_from("<H",keeper,70)[0]&0x0780)|(gender<<15)
    hp,*rest=stock_stats(d[:6],lv,pid,ivs)
    raw=(bytes(h)+struct.pack("<HHIBBBB",i,0,xp,0,min(d[18],100),0 if w=="odyssey" else 3,0)
         +struct.pack("<4H4B",mid,0,0,0,pp,0,0,0)+bytes(12)
         +struct.pack("<BBHII",0,keeper[69],met,sum(v<<(5*j) for j,v in enumerate(ivs)),0)
         +struct.pack("<IBB7H",0,lv,255,hp,hp,*rest))
    require(len(raw)==100,"native diagnostic width differs")
    return raw

def rr_diagnostic(donor,prior,n,part,boxes):
    """Synthetic cart-only clone; preserve its original primary separately.

    Two historical live RR cards lack an authenticated compression/move row.
    No fabricated view, deletion, or promotion is performed in the source.
    The source remains exact, and the clone reports those omitted keepers.
    """
    p=n.profile; require(len(part)==6 and set(boxes)<set(range(p.slots)),"RR diagnostics exceed native reviewed PC page")
    raw=bytearray(prior);s=n.sections;b=s[1];native=bytearray(n.storage);allowed=set()
    def put(at,data):
        raw[at:at+len(data)]=data;allowed.update(range(at,at+len(data)))
    put(b+p.count_offset,len(part).to_bytes(p.count_width,"little"))
    put(b+p.party_offset,b"".join(part))
    for pos,card in boxes.items():native[4+58*pos:4+58*(pos+1)]=card
    cursor=0;changed={1}
    for i in range(5,14):
        size=p.layout[i][1];q=bytes(native[cursor:cursor+size])
        if q!=n.storage[cursor:cursor+size]:put(s[i],q);changed.add(i)
        cursor+=size
    for i in changed:put(s[i]+0xff6,struct.pack("<H",checksum(raw[s[i]:s[i]+p.layout[i][1]])))
    result=bytes(raw);new=read(p,donor,result)
    require(all(x==y or i in allowed for i,(x,y) in enumerate(zip(prior,result)))
            and new.sections==n.sections and new.generation==n.generation and new.storage==bytes(native),
            "RR diagnostic escaped exact native Flash slots")
    return result

def fixture(w,donor,runtime,prior,plan):
    check(w,donor,runtime);pin,g,keepers,width=PIN[w]
    require((digest(prior),digest(plan))==(pin,PLAN),"wrong exact fixture source")
    classic=w=="radical-red"
    p=profiles()["radical-red"] if classic else None
    n=read(p,donor,prior) if classic else native_other(w,donor,prior)
    require(n.generation==g and len(n.party)==keepers,"unexpected native source party")
    present=dict(n.boxed) if classic else {i:c for i,c in enumerate(n.boxes) if any(c)}
    s=n.sections if classic else dict(n.banks)
    gender=prior[s[0]+8];require(gender in (0,1),"unknown test trainer")
    doc=json.loads(plan); cat={q["name"]:q for q in doc["candidates"]}
    keeper=n.party[0];out={};skipped=[]
    for f in doc["fixtures"]:
        bs=[];rows=[];party={};boxes=dict(present)
        def add(kind,pos,c,label):
            native=View(w,(c,),None)
            boxed=c[:80] if width==80 else encode_box(w,donor,c,native)
            b=Binding(uid(c),w,label,(Revision(0,c,(View(w,(c,),boxed),)),))
            bs.append(b);rows.append(Owned(b.identity,0,Position(kind,pos)))
            if kind=="box":require(pos not in boxes,"native local slot collision");boxes[pos]=boxed
            else:party[pos]=c
        skipped=[]
        for i,c in enumerate(n.party):
            if classic:
                # Pure dry validation before modifying any diagnostic roster.
                try:encode_box(w,donor,c,View(w,(c,),None))
                except ValueError:
                    skipped.append((uid(c),digest(c)));continue
            add("box",(28 if classic else 50)+i,c,"original-native-local-keeper")
        for q in f["portable_specs"]:
            t=cat[q["name"]]["native"][w];a=q["position"]
            add("party" if a["area"]=="party" else "box",a["index"],construct(w,donor,keeper,q,t,gender),q["name"])
        q=next(x for x in f["native_box_specs"] if x["origin"]==w)
        t={"species":q["species"],"move":(q["native_move"],q["level"],q["pp"],
           native_move(TABLES[w],donor,q["native_move"])[2],q["move_row"])}
        add("box",q["position"]["index"],construct(w,donor,keeper,q,t,gender),q["name"])
        expected=tuple(c for _,c in sorted(party.items()))
        if classic:
            require(len(skipped)==2,"exact original RR extra local provenance differs")
            result=rr_diagnostic(donor,prior,n,expected,boxes)
            new=read(p,donor,result);actual_boxes=dict(new.boxed)
        else:
            result=rewrite_bound_pc(w,donor,prior,rows,bs,expected_sha=digest(prior),
                                    expected_save_generation=g,expected_binding_sha=binding_pin(bs))
            new=native_other(w,donor,result);actual_boxes={i:c for i,c in enumerate(new.boxes) if any(c)}
        require(new.party==expected and boxes==actual_boxes and new.generation==g and
                (classic or new.pockets==n.pockets),"plaintext diagnostic readback differs")
        out[f["id"]]=(result,new,skipped)
    require(len(out)==4 and len({digest(q[0]) for q in out.values()})==4,"diagnostic collision")
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("world",choices=PIN)
    for a in ("donor","runtime","baseline","plan","output"):p.add_argument(a,type=Path)
    a=p.parse_args()
    for label,(data,n,skipped) in fixture(a.world,a.donor.read_bytes(),a.runtime.read_bytes(),a.baseline.read_bytes(),a.plan.read_bytes()).items():
        write_once(a.output/(a.world+"-"+label+".sav"),data)
        print(a.world,label,n.generation,len(n.party),digest(data),"source-only-unpacked-keepers",skipped)
