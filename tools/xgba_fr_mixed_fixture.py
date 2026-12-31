"""Construct four disposable diagnostic FR records; never modify source saves."""
from pathlib import Path
import argparse,json,struct,os
from xgba_seven_fixture_catalogue import TABLES, row, name, native_move, native_species, check
from xgba_shared_pc_ledger import Binding,Revision,View,Position,Owned,digest,require,uid
from xgba_general_fr_codec import read_fr,rewrite_pc,PC_PROFILE
from xgba_tardis_party import pack_record,unpack_record
from xgba_resident_pc_coordinator import binding_pin

BASELINE="ba92bbca429769da400d015fb8a4bb337a062d2e322bf2e55c9ebb7346052b68"
PLAN="1e613f522008194262de088bb2ff7eed79b2d9922960fc3a155c2f3ea53e0317"
XP_TABLE=0x253ae4
XP_PIN="019648f612bed152144e49c1919b9551ed6556ac9ba6b510fcbe1c6156d3836f"
WORLD=PC_PROFILE.world
TABLE=TABLES["firered"]

def ascii_native(label,width):
    encoded=bytes(0 if c==" " else 187+ord(c)-65 for c in label)
    require(0<len(encoded)<width and all(x==0 or 187<=x<=212 for x in encoded),"test Pokémon name outside native slots")
    return encoded+b"\xff"*(width-len(encoded))

def stock_experience(rom,growth,level):
    table=rom[XP_TABLE:XP_TABLE+6*101*4]
    require(digest(table)==XP_PIN and 0<=growth<6 and 5<=level<=100,"wrong native growth table/level")
    return struct.unpack_from("<I",table,4*(growth*101+level))[0]

def stock_stats(bases,level,pid,ivs):
    neutral=pid%25;plus,minus=divmod(neutral,5);out=[]
    for i,(base,iv) in enumerate(zip(bases,ivs)):
        base=(2*base+iv)*level//100
        if i==0:out.append(base+level+10);continue
        base+=5
        if plus!=minus:
            if i-1==plus:base=base*110//100
            if i-1==minus:base=base*90//100
        out.append(base)
    return tuple(out)

def native_card(rom,keeper,spec,target,trainer_gender):
    pid=spec["pid"];lv=spec["level"];sid=target["species"]
    b=native_species(TABLE,rom,sid)
    require(b is not None and b[0]==spec["name"],"exact native species label drift")
    base=b[1];mid,level,pp,power,sha=target["move"]
    result=native_move(TABLE,rom,mid)
    require(result==(spec["move"],pp,power,sha) and level<=lv,"exact native move eligibility drift")
    if "species_row" in target:require(digest(base)==target["species_row"],"exact native species row drift")
    header=bytearray(keeper[:32]);struct.pack_into("<I",header,0,pid)
    header[8:18]=ascii_native(spec["name"][:9],10);header[18:20]=b"\x02\x02";header[27]=0;header[28:32]=bytes(4)
    ivs=tuple(18+(pid//25+i)%12 for i in range(6));xp=stock_experience(rom,base[19],lv)
    met=lv|(4<<7)|(4<<11)|(trainer_gender<<15)
    # Explicit fixture zone: stock MAPSEC_NONE. Origin scenario tags live in
    # the private manifest, not a false claim one of these was caught in FR.
    blocks={"G":struct.pack("<HHIBBH",sid,0,xp,0,min(base[18],100),0),
            "A":struct.pack("<4H4B",mid,0,0,0,pp,0,0,0),"E":bytes(12),
            "M":struct.pack("<BBHII",0,197,met,sum(v<<(5*i) for i,v in enumerate(ivs)),0)}
    hp,*others=stock_stats(base[:6],lv,pid,ivs)
    card=pack_record(header,blocks,struct.pack("<IBB7H",0,lv,255,hp,hp,*others))
    require(unpack_record(card)[2]==blocks,"native encrypted record round-trip")
    return card

def fixtures(rom,runtime,prior,plan_raw):
    check("firered",rom,runtime);require(digest(prior)==BASELINE and digest(plan_raw)==PLAN,"wrong exact fixture evidence")
    data=json.loads(plan_raw); n=read_fr(rom,prior); original=n.snapshot
    require(len(original.party)==1 and not original.boxed and uid(original.party[0])=="3aa9c76262c01e66","fixture keeper changed")
    keeper=original.party[0];gender=prior[original.sections[0]+8];require(gender in (0,1),"invalid diagnostic trainer")
    catalogue={x["name"]:x for x in data["candidates"]}
    results={}
    for f in data["fixtures"]:
        bs=[];rows=[];expected_party=[];expected_box={}
        def add(pos,card,species):
            b=Binding(uid(card),WORLD,species,(Revision(0,card,(View(WORLD,(card,),card[:80]),)),))
            bs.append(b);rows.append(Owned(b.identity,0,pos))
            if pos.kind=="party":expected_party.append((pos.index,card))
            else:expected_box[pos.index]=card[:80]
        # No fixture candidate overwrites or releases the original keeper.
        add(Position("box",29),keeper,"original-diagnostic-keeper")
        for q in f["portable_specs"]:
            t=catalogue[q["name"]]["native"]["firered"]
            a=q["position"];k="party" if a["area"]=="party" else "box"
            add(Position(k,a["index"]),native_card(rom,keeper,q,t,gender),q["name"])
        q=next(x for x in f["native_box_specs"] if x["origin"]=="firered")
        t={"species":q["species"],"move":(q["native_move"],q["level"],q["pp"],
             native_move(TABLE,rom,q["native_move"])[2],q["move_row"])}
        add(Position("box",q["position"]["index"]),native_card(rom,keeper,q,t,gender),q["name"])
        result=rewrite_pc(rom,prior,rows,bs,expected_sha=digest(prior),expected_save_generation=n.generation,
                          expected_binding_sha=binding_pin(bs))
        q=read_fr(rom,result)
        require(q.generation==n.generation and q.pockets==n.pockets and q.snapshot.party==tuple(c for _,c in sorted(expected_party))
                and q.snapshot.boxed==tuple(sorted(expected_box.items())) and q.snapshot.boxed[-1]==(29,keeper[:80]),
                "wrong fixture storage, party, regional pockets, or original keeper")
        results[f["id"]]=(result,q)
    require(len(results)==4 and len({digest(x[0]) for x in results.values()})==4,"non-unique test outputs")
    return results

def write_once(path,data):
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"wb") as o:
        o.write(data);o.flush();os.fsync(o.fileno())

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for a in ("donor","runtime","baseline","plan","output"):p.add_argument(a,type=Path)
    a=p.parse_args()
    result=fixtures(a.donor.read_bytes(),a.runtime.read_bytes(),a.baseline.read_bytes(),a.plan.read_bytes())
    for label,(raw,n) in result.items():
        write_once(a.output/(label+".sav"),raw)
        print(label,n.generation,len(n.snapshot.party),tuple(i for i,_ in n.snapshot.boxed),digest(raw))
