"""Isolated Ghost Grey fixture writer with explicit donor table remapping."""
from pathlib import Path
import argparse,json,struct
from xgba_seven_fixture_catalogue import TABLES,native_species,native_move,check
from xgba_fr_mixed_fixture import PLAN,stock_experience,stock_stats,ascii_native,write_once
from xgba_shared_pc_rr_ghost import profiles
from xgba_shared_pc_ledger import read,digest,require,uid,checksum,put16
from xgba_tardis_party import pack_record,unpack_record
from xgba_tardis_ghost_bag import capture
GHOST="ghost-grey"
TABLE=TABLES[GHOST]
PIN="7cb590238181969eeb7034d3a5b120fac62d7ba39e99bd82c6dbaf13b462819d"

def construct(donor,keeper,spec,tgt,gender):
    i=tgt["species"];a=native_species(TABLE,donor,i);lv=spec["level"];pid=spec["pid"]
    require(a is not None and a[0]==spec["name"],"unknown exact Ghost Grey diagnostic species");_,sp=a
    mid,mlv,pp,power,sha=tgt["move"]
    require(native_move(TABLE,donor,mid)==(spec["move"],pp,power,sha) and mlv<=lv,"unreviewed native Ghost move")
    if "species_row" in tgt:require(digest(sp)==tgt["species_row"],"native Ghost species row differs")
    header=bytearray(keeper[:32]);struct.pack_into("<I",header,0,pid)
    header[8:18]=ascii_native(spec["name"][:9],10);header[18:20]=b"\x02\x02";header[27:32]=bytes(5)
    ivs=tuple(18+(pid//25+j)%12 for j in range(6)); xp=stock_experience(donor,sp[19],lv)
    old=unpack_record(keeper)[2]["M"];met=lv|(struct.unpack_from("<H",old,2)[0]&0x7f80)|(gender<<15)
    blocks={"G":struct.pack("<HHIBBH",i,0,xp,0,min(sp[18],100),0),
            "A":struct.pack("<4H4B",mid,0,0,0,pp,0,0,0),"E":bytes(12),
            "M":struct.pack("<BBHII",0,old[1],met,sum(v<<(5*j) for j,v in enumerate(ivs)),0)}
    hp,*rest=stock_stats(sp[:6],lv,pid,ivs)
    out=pack_record(header,blocks,struct.pack("<IBB7H",0,lv,255,hp,hp,*rest))
    require(unpack_record(out)[2]==blocks,"Ghost Grey encryption roundtrip")
    return out

def fixture(donor,runtime,source,plan):
    check(GHOST,donor,runtime);require((digest(source),digest(plan))==(PIN,PLAN),"wrong diagnostic input")
    p=profiles()[GHOST]; n=read(p,donor,source);require(n.generation==9 and len(n.party)==3 and len(n.boxed)==1,
            "expected native Ghost donor custody")
    who=source[n.sections[0]+8];require(who in (0,1),"unknown diagnostic trainer gender")
    doc=json.loads(plan); choices={x["name"]:x for x in doc["candidates"]}
    stock_bag=capture(donor,source);out={}
    for f in doc["fixtures"]:
        party={};boxes=dict(n.boxed)
        def put_box(pos,c):
            require(pos not in boxes," Ghost diagnostic local slot collision")
            boxes[pos]=c[:80]
        for i,c in enumerate(n.party):put_box(50+i,c)
        for q in f["portable_specs"]:
            t=choices[q["name"]]["native"][GHOST];c=construct(donor,n.party[0],q,t,who);pos=q["position"]
            if pos["area"]=="party":party[pos["index"]]=c
            else:put_box(pos["index"],c)
        q=next(x for x in f["native_box_specs"] if x["origin"]==GHOST)
        t={"species":q["species"],"move":(q["native_move"],q["level"],q["pp"],
           native_move(TABLE,donor,q["native_move"])[2],q["move_row"])}
        put_box(q["position"]["index"],construct(donor,n.party[0],q,t,who))
        party=tuple(c for _,c in sorted(party.items()))
        require(len(party)==6 and len({uid(c) for c in (*party,*boxes.values())})==len(party)+len(boxes),
                "Ghost diagnostic cardinality mismatch")
        a=bytearray(source);s=n.sections; b=s[1];native=bytearray(n.storage);allowed=set()
        def put(at,data):
            a[at:at+len(data)]=data;allowed.update(range(at,at+len(data)))
        put(b+p.count_offset,len(party).to_bytes(p.count_width,"little"))
        put(b+p.party_offset,b"".join(party))
        for pos,c in boxes.items():native[4+80*pos:4+80*(pos+1)]=c
        at=0;which={1}
        for i in range(5,14):
            size=p.layout[i][1];now=bytes(native[at:at+size])
            if now!=n.storage[at:at+size]:put(s[i],now);which.add(i)
            at+=size
        for i in which:put(s[i]+0xff6,struct.pack("<H",checksum(a[s[i]:s[i]+p.layout[i][1]])))
        result=bytes(a);actual=read(p,donor,result)
        require(all(x==y or i in allowed for i,(x,y) in enumerate(zip(source,result)))
                and actual.generation==n.generation and actual.party==party and actual.boxed==tuple(sorted(boxes.items()))
                and capture(donor,result)==stock_bag,"native Ghost fixture escaped exact allowed domains")
        out[f["id"]]=(result,actual)
    require(len(out)==len({digest(x[0]) for x in out.values()})==4,"non-unique Ghost fixtures")
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for x in ("donor","runtime","baseline","plan","folder"):p.add_argument(x,type=Path)
    a=p.parse_args()
    for label,(data,n) in fixture(a.donor.read_bytes(),a.runtime.read_bytes(),a.baseline.read_bytes(),a.plan.read_bytes()).items():
        write_once(a.folder/(label+".sav"),data)
        print(label,n.generation,len(n.party),tuple(i for i,c in n.boxed),digest(data))
