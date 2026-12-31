"""Diagnostic fixture source-table preflight. No data writes or ownership grant."""
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
import argparse,json,struct
from xgba_shared_pc_ledger import digest,require
from xgba_seven_world_admission import PROFILES
from xgba_shared_dex_extract import learnset as f3_learnset,FR,GG
from xgba_shared_dex_hns import ids_at
from xgba_shared_dex_odyssey import PROFILE as OD
from xgba_shared_dex_rr import learnset as rr_learnset

@dataclass(frozen=True)
class Table:
    species:int; species_stride:int; names:int; name_stride:int; moves:int; move_stride:int
    move_names:int; move_name_stride:int; learnsets:int; abi:str

TABLES={
 "firered":Table(0x254784,28,0x245ee0,11,0x250c04,12,0x247094,13,0x25d7b4,"g3"),
 "ghost-grey":Table(0x254784,28,0x245ee0,11,0x900000,12,0x901800,13,0x25d7b4,"g3"),
 "odyssey":Table(0x254784,28,0x245ee0,11,0x1377cc0,12,0x1109b00,13,0x25d7b4,"g3"),
 "radical-red":Table(0x17b98ec,28,0x14042cc,11,0x11521d0,12,0x10eeedc,17,0x180175c,"cfru"),
 "unbound":Table(0x19e0c9c,28,0x166a98c,11,0xa769af,12,0xa40a10,13,0x1a2457c,"cfru"),
 "heart-soul":Table(0x7e6544,268,0,0,0x7b5c68,68,0,0,0,"expanded"),
 "emerald":Table(0x6dcbc8,264,0,0,0x6c1d1c,64,0,0,0,"expanded"),
}

# Deliberately ordinary damaging moves whose identities are cross-checked by
# both native learnset eligibility and full native row data, not guessed IDs.
SIMPLE=("TACKLE","SCRATCH","POUND","PECK","BITE","QUICK ATTACK","WATER GUN","EMBER","LICK",
        "GUST","VINE WHIP","BUBBLE","THUNDERSHOCK","CONFUSION","CUT","WING ATTACK","RAZOR LEAF",
        "PSYBEAM","HORN ATTACK","VINEWHIP","SLAM","ROCK THROW","HYDRO PUMP","TWISTER",
        "ABSORB","MEGA DRAIN","ACID","ASTONISH","NIGHT SHADE","ICY WIND","POISON STING","ICE BEAM")
BASE=0x08000000

def name(b):
    if 255 not in b:return ""
    out=[]
    for x in b[:b.index(255)]:
        if x==0:out.append(" ")
        elif 187<=x<=238:out.append(chr(65+(x-187)%26))
        else:return ""
    return "".join(out)

def row(raw,start,n,width):
    at=start+n*width;require(0<=at<=len(raw)-width,"native table row outside cart")
    return raw[at:at+width]

def dword(raw,at):return struct.unpack_from("<I",raw,at)[0]

def check(world,donor,runtime):
    p=PROFILES[world];t=TABLES[world]
    require((digest(donor),digest(runtime))==(p.donor_sha,p.runtime_sha),"wrong exact native build")
    require(dword(donor,0x1bc)==BASE+t.species and dword(donor,0x1cc)==BASE+t.moves,
            "pinned native registry pointer mismatch")

def native_species(t,raw,i):
    b=row(raw,t.species,i,t.species_stride)
    n=name(b[44:57] if t.abi=="expanded" else row(raw,t.names,i,t.name_stride))
    if not n or not all(b[:6]) or b[:6]==bytes([1])*6:return None
    return n,b

def learned(world,t,raw,n,record):
    if t.abi=="expanded":
        return ids_at(raw,dword(record,0x98 if world=="heart-soul" else 148),4)[0]
    if world=="radical-red":
        return [(x["native_move_id"],x["level"]) for x in rr_learnset(raw,n)[0]]
    if world=="unbound":
        at=dword(raw,t.learnsets+4*n)-BASE;out=[]
        for i in range(256):
            move,lvl=struct.unpack("<HB",row(raw,at,i,3))
            if (move,lvl)==(0,255):return out
            require(0<move<2048 and lvl<=100,"native learnset exceeds bounds")
            out.append((move,lvl))
        raise ValueError("unterminated native learnset")
    p={"ghost-grey":GG,"firered":FR,"odyssey":OD}[world]
    return [(x["native_move_id"],x["level"]) for x in f3_learnset(raw,n,p)[0]]

def native_move(t,raw,i):
    b=row(raw,t.moves,i,t.move_stride)
    if t.abi=="expanded":
        at=dword(b,0)-BASE;require(0<=at<=len(raw)-24,"native move name pointer")
        n=name(raw[at:at+24]);pp=b[14];key=struct.unpack_from("<H",b,10)[0]; power=key>>7
    else:
        n=name(row(raw,t.move_names,i,t.move_name_stride));pp=b[4];power=b[1]
    return n,pp,power,digest(b)

def index(world,raw,max_species):
    t=TABLES[world];out=defaultdict(list)
    for i in range(1,max_species+1):
        x=native_species(t,raw,i)
        if x is not None:out[x[0]].append((i,x[1]))
    return out

def build(inputs):
    require(set(inputs)==set(TABLES),"seven exact native campaign inputs required")
    raws={};tables={}
    for w,(d,r) in inputs.items():
        check(w,d,r);raws[w]=d;tables[w]=index(w,d,411)
    names=set.intersection(*(set(k for k,v in rows.items() if len(v)==1) for rows in tables.values()))
    ready=[];blocked=[]
    for label in sorted(names):
        by={};sets=[]
        for w,t in TABLES.items():
            i,sp=tables[w][label][0];raw=raws[w]
            m={}
            for mid,lv in learned(w,t,raw,i,sp):
                key,pp,power,sha=native_move(t,raw,mid)
                if key in SIMPLE and 1<=pp<=40 and power:
                    v=(mid,lv,pp,power,sha)
                    if key in m:require(m[key][0]==mid,"ambiguous native move")
                    if key not in m or m[key][1]>lv:m[key]=v
            ability=struct.unpack_from("<3H",sp,24) if t.abi=="expanded" else tuple(sp[k] for k in (22,23,26))
            by[w]=(i,sp,ability,m)
            sets.append(set(m))
        options=set.intersection(*sets)
        if not options:
            blocked.append((label,"no common straightforward level-up move in verified list"));continue
        move=min(options,key=lambda k:(max(by[w][3][k][1] for w in by),SIMPLE.index(k)))
        level=max(10,max(by[w][3][move][1] for w in by))
        if level>45:
            blocked.append((label,"common move arrives after fixture level 45"));continue
        ready.append({"name":label,"level":level,"move":move,"native":{
            w:{"species":i,"stats":tuple(sp[:6]),"types":tuple(sp[6:8]),"ability_slots":ability,
               "species_row":digest(sp),"move":m[move]} for w,(i,sp,ability,m) in by.items()}})
    return {"status":"exact native table candidates only; not native records or authorized cross-world bindings",
            "candidates":ready,"blocked":blocked,"named_candidates":len(names),
            "fixtures":fixture_plan(ready,tables,raws)}

ROUTES=(
    ("firered","emerald","unbound","odyssey","heart-soul","ghost-grey","radical-red"),
    ("odyssey","radical-red","heart-soul","unbound","firered","ghost-grey","emerald"),
    ("ghost-grey","firered","heart-soul","radical-red","emerald","odyssey","unbound"),
    ("unbound","emerald","ghost-grey","odyssey","firered","radical-red","heart-soul"),
)
# Stable discrete stat/level brackets and regional progression observations.
# These hints must later be backed by real native badge/HM/interaction proofs;
# the manifest never grants a badge, unlock or quest key.
CASES=(
    ("first-journey",0,"cut badge but no locally owned HM","potion then ordinary Save"),
    ("regional-key",2,"owned Cut HM but badge missing","regional key refusal"),
    ("machine-policy",4,"Cut HM plus its local badge","reusable vs single-use TM"),
    ("late-fields",6,"Surf badge and different regional key flags","held effect with no foreign key grant"),
)

def fixture_plan(candidates,tables,raws):
    available=sorted((r for r in candidates if r["name"] not in {"RAIKOU","SUICUNE","ENTEI"}),
                     key=lambda r:(str(r["native"]["firered"]["species"]).zfill(4),r["name"]))
    require(len(available)>=28,"fewer than 28 distinct portable diagnostic candidates")
    used={r["name"] for r in available[:28]}; fixtures=[]
    for ci,(key,rotate,hm,bag) in enumerate(CASES):
        route=ROUTES[ci];extra=route[rotate]
        require(set(route)==set(TABLES) and len(route)==7,"fixture route coverage")
        portable=[];local=[]
        for wi,w in enumerate(route):
            r=available[ci*7+wi]
            slot={"area":"regional-shared-box","index":ci*7+wi} if w==extra else {
                "area":"party","index":sum(x!=extra for x in route[:wi])}
            portable.append({"name":r["name"],"origin":w,"position":slot,
                             "pid":0x6c000000+25*(1+ci*14+wi),"level":r["level"],"move":r["move"],
                             "status":"planned diagnostic, no native data installed"})
            # Separate fixtures intentionally use different native-origin
            # box witnesses; these need not be portable and never silently
            # enter shared ownership without a reviewed destination binding.
            picks=[]
            for n,v in tables[w].items():
                if n in used or len(v)!=1:continue
                mid,sp=v[0];t=TABLES[w]
                for move,level in learned(w,t,raws[w],mid,sp):
                    label,pp,power,sha=native_move(t,raws[w],move)
                    if label in SIMPLE and 1<=pp<=40 and power and level<=32:
                        picks.append((level,mid,n,move,label,pp,sha))
            require(bool(picks),"no suitably distinct native-local box candidate")
            level,mid,n,move,label,pp,sha=min(picks);used.add(n)
            local.append({"name":n,"origin":w,"species":mid,"position":{"area":"native-box","index":20+ci},
                          "pid":0x6c000000+25*(1+ci*14+7+wi),"move":label,"native_move":move,
                          "move_row":sha,"pp":pp,"level":max(10,level),
                          "status":"planned diagnostic; not portable without another reviewed binding"})
        require(len({x["origin"] for x in portable})==7 and len({x["origin"] for x in local})==7
                and sum(x["position"]["area"]=="party" for x in portable)==6,"unexpected diagnostic roster coverage")
        fixtures.append({"id":key,"visits":route,"portable_specs":portable,"native_box_specs":local,
                         "hm_probe":hm,"bag_probe":bag,
                         "per_visit_native_actions":["board actual phonebox","native battle","use/check a bag item",
                             "deposit and withdraw different Pokémon","native NPC/field interaction","ordinary Save","fresh Continue"],
                         "status":"preflighted specifications; no playable saves or native cycles yet"})
    require(len(used)==56,"only distinct labels are admitted to the fixture matrix")
    return fixtures

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("manifest",type=Path)
    a=p.parse_args(); m=json.loads(a.manifest.read_bytes())
    inputs={w:(Path(x[0]).read_bytes(),Path(x[1]).read_bytes()) for w,x in m.items()}
    print(json.dumps(build(inputs),sort_keys=True))
