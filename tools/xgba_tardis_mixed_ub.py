"""Exact six-world native Shadow Base continuation; no fabricated escape flags."""
from xgba_tardis_mixed_ee import *
from xgba_tardis_ub_shared import ub_roster,write_ub,native_ub_party,banks,UB_PARTY_COUNT,UB_PARTY,UB_FLAG_OFFSET,Roster,EMPTY
from xgba_tardis_ub_story_gate import escape_checkpoint
from xgba_tardis_shared_potion import identity
from xgba_tardis_hoenn_roster import replace_met
UB='unbound'
UB_RAW='6dcb8fd89a20019d8b0acd9663664902e219c4e380840c99a1fee29dc66d91e4'
UB_ROM='1cfc98a9e2afc1912ca4786b821176f64fba4bd79e2ffdbb5cae44200a024275'
UB_CAUSE='exact Unbound Ghost-native species/ability projection not reviewed'

def ub_card(rr):
    # The existing native CFRU Cyndaquil encoder has independently witnessed
    # Blaze slot3, ordinary ball and the foreign location sentinel.
    h=hns_card(rr);q=decode(h,True)
    require(q.species==155 and q.ability==0 and q.held==0 and q.ball==1,'unreviewed native Unbound card')
    return native_ub_party(replace_met(h,215,63))

def ub_records(raw):
    escaped,position,g=escape_checkpoint(raw)
    require(not escaped and position==(4,10,3,4),'unreviewed native UB checkpoint: initial Shadow Base only')
    r=ub_roster(raw)
    require(len(r.party)==1 and all(x==EMPTY for x in r.boxes),'unreviewed Unbound roster')
    return g,list(r.party)

def prepare_ub(raw,rr):
    require(digest(raw)==UB_RAW and digest(rr)==RR_PROGRESS,'exact initial native Unbound and RR source required')
    escaped,location,g=escape_checkpoint(raw)
    require(not escaped and location==(4,10,3,4),'native initial Shadow Base gate')
    _,s=banks(raw);_,r=checked_sections(rr,RR_LAYOUT)
    who=identity(rr,r[0])
    require(who.gender==raw[s[0]+8]==0,'reviewed Gold selection')
    c=ub_card(rr[r[1]+0x38:r[1]+0x9c]);out=write_ub(raw,Roster((c,),(EMPTY,)*420),who=who)
    require(ub_records(out)==(g,[c]),'native Unbound projection readback')
    return out

def initialize_ub(gg,rr,fr,hns,ee,ub,progress,generation):
    f,h,e,doc=initialize_ee(gg,rr,fr,hns,ee,progress,generation)
    p,_=stage(doc['pair'],GG,RR,generation,progress,rr)
    u=prepare_ub(ub,p);g,c=ub_records(u)
    doc['ub']={'sha256':digest(u),'generation':g,'card':c[0].hex()}
    return f,h,e,u,doc

def ub_stage(doc,s,t,generation,source,target):
    if UB not in (s,t):return ee_stage(doc,s,t,generation,source,target)
    require(doc and doc['schema']==MIXED and doc.get('ub') and doc['active']==s and doc['generation']==generation,'stale Unbound mixed owner')
    out=copy.deepcopy(doc);pair=out['pair'];ub=out['ub']
    if (s,t)==(RR,UB):
        require(pair['active']==RR and pair['generation']==generation and out['custody'] is None,'invalid pair ownership')
        sg,src,_=records(source,RR)
        require(set(src)==set(pair['entries']) and all(src[k].hex()==e['views'][RR] for k,e in pair['entries'].items()),'unreviewed RR delta')
        require(sg>=pair['flash'][RR]['generation'] and (sg>pair['flash'][RR]['generation'] or digest(source)==pair['flash'][RR]['sha256']),'stale RR owner')
        require(digest(target)==ub['sha256'] and ub_records(target)[1]==[bytes.fromhex(ub['card'])],'UB dormant native drift')
        held=[(k,e) for k,e in pair['entries'].items() if e['origin']==GG];compatible=[(k,e) for k,e in pair['entries'].items() if e['origin']==RR]
        require(len(held)==len(compatible)==1 and ub_card(src[compatible[0][0]]).hex()==ub['card'],'UB prepared representation mismatch')
        out['custody']={'origin_id':held[0][1]['kind'],'identity':held[0][0],'record_sha256':digest(bytes.fromhex(held[0][1]['canonical'])),'reason':UB_CAUSE}
        pair['flash'][RR]={'sha256':digest(source),'generation':sg}
    elif ({s,t}=={HNS,UB} or {s,t}=={EE,UB}):
        require(pair['active']==RR and out['custody'] is not None,'no pending mixed custody')
        held=out['custody'];p=pair['entries'][held['identity']]
        require(p['kind']==held['origin_id'] and digest(bytes.fromhex(p['canonical']))==held['record_sha256'],'custody changed')
        keys={HNS:'hns',EE:'ee',UB:'ub'};readers={HNS:hns_records,EE:ee_records,UB:ub_records}
        sc,tc=out[keys[s]],out[keys[t]]
        g,cards=readers[s](source)
        require(g>=sc['generation'] and (g>sc['generation'] or digest(source)==sc['sha256']) and cards==[bytes.fromhex(sc['card'])],'native source view changed')
        require(digest(target)==tc['sha256'] and readers[t](target)[1]==[bytes.fromhex(tc['card'])],'native dormant view changed')
        out[keys[s]]={**sc,'sha256':digest(source),'generation':g}
        out['custody']['reason']=UB_CAUSE if t==UB else CAUSE if t==EE else 'exact H&S Ghost-native species/ability projection not reviewed'
    elif (s,t)==(UB,RR):
        require(pair['active']==RR and out['custody'] is not None,'no pending Unbound custody')
        g,cards=ub_records(source)
        require(g>=ub['generation'] and (g>ub['generation'] or digest(source)==ub['sha256']) and cards==[bytes.fromhex(ub['card'])],'Unbound party delta not reviewed')
        require(digest(target)==pair['flash'][RR]['sha256'],'RR dormant changed')
        held=out['custody'];p=pair['entries'][held['identity']]
        require(p['kind']==held['origin_id'] and digest(bytes.fromhex(p['canonical']))==held['record_sha256'],'custody changed')
        out['ub']={**ub,'sha256':digest(source),'generation':g};out['custody']=None;pair['generation']=generation+1
    else:raise ValueError('Unbound mixed route not reviewed')
    out.update(active=t,generation=generation+1);return target,out

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('normal_ub','projected_rr','output'):p.add_argument(n,type=Path)
    a=p.parse_args();o=prepare_ub(a.normal_ub.read_bytes(),a.projected_rr.read_bytes())
    with a.output.open('xb') as f:f.write(o)
    print(digest(o))
