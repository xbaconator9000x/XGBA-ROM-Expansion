"""Exact seven-world native Talrega continuation with original local starter custody."""
from xgba_tardis_mixed_ub import *
from xgba_tardis_odyssey_shared import (banks as od_banks,roster as od_roster,custody as od_custody,
    with_local as od_with_local,write as od_write,project_mon as od_project,validate_custody as od_validate,
    NATURAL_ARRIVAL_R50_SHA)
OD='odyssey'
OD_RAW=NATURAL_ARRIVAL_R50_SHA
OD_ROM='7e7ac97dec9dd0743ee52c396b2bd2be0fdbd8af15c4370ce2a273925fff65f6'
OD_CAUSE='exact Odyssey Ghost-native species/ability projection not reviewed'

def od_card(rr):
    h=hns_card(rr);q=decode(h,True)
    require(q.species==155 and q.ability==0 and q.held==0 and q.ball==1,'unreviewed native Odyssey card')
    return od_project(replace_met(h,215,63))

def od_records(raw):
    g,s=od_banks(raw);require(raw[s[1]:s[1]+6]==bytes.fromhex('0e000f000307'),'unreviewed Odyssey native doorway')
    r=od_roster(raw)
    require(len(r.party)==3 and all(x==EMPTY for x in r.boxes),'unreviewed Odyssey roster')
    return g,list(r.party)

def prepare_od(raw,rr):
    require(digest(raw)==OD_RAW and digest(rr)==RR_PROGRESS,'exact natural Talrega and RR seed required')
    _,s=od_banks(raw);_,r=checked_sections(rr,RR_LAYOUT)
    require(raw[s[1]:s[1]+6]==bytes.fromhex('0e000f000307'),'exact native Talrega door')
    who=identity(rr,r[0]);require(raw[s[0]+8]==who.gender==0,'reviewed Gold selection')
    c=od_card(rr[r[1]+0x38:r[1]+0x9c]);projection=Roster((c,),(EMPTY,)*420)
    local=od_custody(raw,projection);require(local['kind']=='native-party','natural pair required for native story')
    out=od_write(raw,od_with_local(projection,local),who)
    require(od_records(out)[1]==[*od_roster(raw).party,c],'native Odyssey roster readback')
    return out,local

def initialize_od(gg,rr,fr,hns,ee,ub,od,progress,generation):
    f,h,e,u,doc=initialize_ub(gg,rr,fr,hns,ee,ub,progress,generation)
    p,_=stage(doc['pair'],GG,RR,generation,progress,rr)
    o,local=prepare_od(od,p);g,c=od_records(o)
    doc['od']={'sha256':digest(o),'generation':g,'cards':[m.hex() for m in c],'local':local}
    return f,h,e,u,o,doc

def od_verify(od,raw,*,active):
    g,cards=od_records(raw);local,slots=od_validate(od['local'])
    require(slots==(0,1) and tuple(cards[:2])==local and [c.hex() for c in cards]==od['cards'],'Odyssey original local pair or common record drift')
    require((g>=od['generation'] and (g>od['generation'] or digest(raw)==od['sha256'])) if active else digest(raw)==od['sha256'],'Odyssey stale or changed native owner')
    return g

def od_stage(doc,s,t,generation,source,target):
    if OD not in (s,t):return ub_stage(doc,s,t,generation,source,target)
    require(doc and doc['schema']==MIXED and doc.get('od') and doc['active']==s and doc['generation']==generation,'stale Odyssey owner')
    out=copy.deepcopy(doc);pair=out['pair'];od=out['od']
    if (s,t)==(RR,OD):
        require(pair['active']==RR and pair['generation']==generation and out['custody'] is None,'invalid pair ownership')
        sg,src,_=records(source,RR)
        require(set(src)==set(pair['entries']) and all(src[k].hex()==e['views'][RR] for k,e in pair['entries'].items()),'unreviewed RR change')
        require(sg>=pair['flash'][RR]['generation'] and (sg>pair['flash'][RR]['generation'] or digest(source)==pair['flash'][RR]['sha256']),'stale RR owner')
        od_verify(od,target,active=False)
        held=[(k,e) for k,e in pair['entries'].items() if e['origin']==GG];compatible=[(k,e) for k,e in pair['entries'].items() if e['origin']==RR]
        require(len(held)==len(compatible)==1 and od_card(src[compatible[0][0]]).hex()==od['cards'][2],'Odyssey prepared representation mismatch')
        out['custody']={'origin_id':held[0][1]['kind'],'identity':held[0][0],'record_sha256':digest(bytes.fromhex(held[0][1]['canonical'])),'reason':OD_CAUSE}
        pair['flash'][RR]={'sha256':digest(source),'generation':sg}
    elif (s==OD and t in (HNS,EE,UB,FR)) or (t==OD and s in (HNS,EE,UB,FR)):
        require(pair['active']==RR and out['custody'] is not None,'no pending custody')
        held=out['custody'];p=pair['entries'][held['identity']]
        require(p['kind']==held['origin_id'] and digest(bytes.fromhex(p['canonical']))==held['record_sha256'],'custody changed')
        keys={HNS:'hns',EE:'ee',UB:'ub',FR:'fr'}
        readers={HNS:hns_records,EE:ee_records,UB:ub_records,FR:lambda r:partida(r,FR_LAYOUT)}
        other=t if s==OD else s;sc=out[keys[other]]
        native=target if s==OD else source;g,cards=readers[other](native)
        require(cards==[bytes.fromhex(sc['card'])],'native other card drift')
        if s==OD:
            n=od_verify(od,source,active=True)
            require(digest(target)==sc['sha256'],'native dormant owner drift')
            out['od']={**od,'sha256':digest(source),'generation':n}
        else:
            require(g>=sc['generation'] and (g>sc['generation'] or digest(source)==sc['sha256']),'native source owner drift')
            od_verify(od,target,active=False);out[keys[s]]={**sc,'sha256':digest(source),'generation':g}
        out['custody']['reason']=OD_CAUSE if t==OD else UB_CAUSE if t==UB else CAUSE if t==EE else 'stock FireRed lacks native Scrappy' if t==FR else 'exact H&S Ghost-native species/ability projection not reviewed'
    elif (s,t)==(OD,RR):
        require(pair['active']==RR and out['custody'] is not None,'no pending Odyssey custody')
        g=od_verify(od,source,active=True)
        require(digest(target)==pair['flash'][RR]['sha256'],'RR dormant changed')
        held=out['custody'];p=pair['entries'][held['identity']]
        require(p['kind']==held['origin_id'] and digest(bytes.fromhex(p['canonical']))==held['record_sha256'],'custody changed')
        out['od']={**od,'sha256':digest(source),'generation':g};out['custody']=None;pair['generation']=generation+1
    else:raise ValueError('Odyssey mixed route not reviewed')
    out.update(active=t,generation=generation+1);return target,out

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('normal_od','projected_rr','output'):p.add_argument(n,type=Path)
    a=p.parse_args();o,_=prepare_od(a.normal_od.read_bytes(),a.projected_rr.read_bytes())
    with a.output.open('xb') as f:f.write(o)
    print(digest(o))
