"""Exact fifth-world resident pilot, Hoenn via existing native New Bark ledger."""
from xgba_tardis_mixed_hns import *
from xgba_tardis_hoenn_party import EE_LAYOUT,EE_PARTY,EE_PARTY_COUNT,EE_FLAG,EE_FLAGS
EE='emerald'
EE_RAW='c93b15a5c0935fc32edc86c3cd6bb002755dbb4892964849ba78edea9803cb88'
EE_AVATAR='dd9b627a56fc05e48dc7e64026242917f2b6547b88596b1ee46a6f686957e0de'
CAUSE='exact Hoenn Ghost-native species/ability projection not reviewed'

def ee_card(rr):
    h=hns_card(rr)
    _,_,b=unpack_record(h);m=bytearray(b['M']);m[1]=209 # exact EE MAPSEC_NONE, not a false native catch
    c=pack_record(h[:32],{**b,'M':bytes(m)},h[80:])
    q=decode(c,True);a=decode(h,True)
    require(all(getattr(q,k)==getattr(a,k) for k in vars(q) if k!='met_location'),'Hoenn common native card drift')
    return c

def ee_records(raw):
    g,s=checked_sections(raw,EE_LAYOUT);b=s[1]
    require(raw[b+EE_PARTY_COUNT]==1,'unreviewed Hoenn party count')
    return g,[raw[b+EE_PARTY:b+EE_PARTY+100]]

def prepare_ee(raw,rr):
    require(digest(raw)==EE_RAW and digest(rr)==RR_PROGRESS,'exact natural Littleroot and RR seed required')
    gen,s=checked_sections(raw,EE_LAYOUT);q=s[1];z=s[0];_,r=checked_sections(rr,RR_LAYOUT)
    require(raw[q:q+6]==bytes.fromhex('020011000009') and raw[q+EE_PARTY_COUNT]==0,'exact Littleroot empty-party arrival required')
    require(raw[z+8]==rr[r[0]+8]==0,'exact Gold selection')
    flag=EE_FLAGS+EE_FLAG//8;sid=1+flag//3968;at=s[sid]+flag%3968
    require(not raw[at]&1,'Hoenn starter already owned')
    c=ee_card(rr[r[1]+0x38:r[1]+0x9c])
    o=bytearray(raw);o[z:z+9]=rr[r[0]:r[0]+9];o[z+10:z+14]=rr[r[0]+10:r[0]+14]
    o[q+EE_PARTY_COUNT]=1;o[q+EE_PARTY:q+EE_PARTY+100]=c;o[at]|=1<<(EE_FLAG%8)
    for i in {0,1,sid}:put16(o,s[i]+0xff6,checksum(o[s[i]:s[i]+EE_LAYOUT[i][1]]))
    require(ee_records(o)==(gen,[c]),'Hoenn projection readback')
    return bytes(o)

def initialize_ee(gg,rr,fr,hns,ee,progress,generation):
    native_fr,native_hns,doc=initialize_hns(gg,rr,fr,hns,progress,generation)
    projected,_=stage(doc['pair'],GG,RR,generation,progress,rr)
    native_ee=prepare_ee(ee,projected);g,c=ee_records(native_ee)
    doc['ee']={'sha256':digest(native_ee),'generation':g,'card':c[0].hex()}
    return native_fr,native_hns,native_ee,doc

def ee_stage(doc,s,t,generation,source,target):
    if EE not in (s,t):return hns_stage(doc,s,t,generation,source,target)
    require(doc and doc['schema']==MIXED and doc.get('ee') and doc['active']==s and doc['generation']==generation,'stale Hoenn mixed owner')
    out=copy.deepcopy(doc);pair=out['pair'];ee=out['ee']
    if (s,t)==(RR,EE):
        require(pair['active']==RR and pair['generation']==generation and out['custody'] is None,'invalid pair ownership')
        sg,src,_=records(source,RR)
        require(set(src)==set(pair['entries']) and all(src[k].hex()==e['views'][RR] for k,e in pair['entries'].items()),'unreviewed RR change')
        require(sg>=pair['flash'][RR]['generation'] and (sg>pair['flash'][RR]['generation'] or digest(source)==pair['flash'][RR]['sha256']),'stale RR owner')
        require(digest(target)==ee['sha256'] and ee_records(target)[1]==[bytes.fromhex(ee['card'])],'Hoenn dormant native drift')
        held=[(k,e) for k,e in pair['entries'].items() if e['origin']==GG];compatible=[(k,e) for k,e in pair['entries'].items() if e['origin']==RR]
        require(len(held)==len(compatible)==1 and ee_card(src[compatible[0][0]]).hex()==ee['card'],'Hoenn prepared representation mismatch')
        out['custody']={'origin_id':held[0][1]['kind'],'identity':held[0][0],'record_sha256':digest(bytes.fromhex(held[0][1]['canonical'])),'reason':CAUSE}
        pair['flash'][RR]={'sha256':digest(source),'generation':sg}
    elif {s,t}=={HNS,EE}:
        require(pair['active']==RR and out['custody'] is not None,'no pending mixed custody')
        held=out['custody'];e=pair['entries'][held['identity']]
        require(e['kind']==held['origin_id'] and digest(bytes.fromhex(e['canonical']))==held['record_sha256'],'custody changed')
        hns=out['hns'];sc,tc=(hns,ee) if s==HNS else (ee,hns)
        sr,tr=(hns_records,ee_records) if s==HNS else (ee_records,hns_records)
        g,cards=sr(source)
        require(g>=sc['generation'] and (g>sc['generation'] or digest(source)==sc['sha256']) and cards==[bytes.fromhex(sc['card'])],'native source view changed')
        require(digest(target)==tc['sha256'] and tr(target)[1]==[bytes.fromhex(tc['card'])],'native dormant view changed')
        out['hns' if s==HNS else 'ee']={**sc,'sha256':digest(source),'generation':g}
        out['custody']['reason']=CAUSE if t==EE else 'exact H&S Ghost-native species/ability projection not reviewed'
    elif (s,t)==(EE,RR):
        require(pair['active']==RR and out['custody'] is not None,'no pending Hoenn custody')
        g,cards=ee_records(source)
        require(g>=ee['generation'] and (g>ee['generation'] or digest(source)==ee['sha256']) and cards==[bytes.fromhex(ee['card'])],'Hoenn native party delta not reviewed')
        require(digest(target)==pair['flash'][RR]['sha256'],'RR dormant changed')
        held=out['custody'];e=pair['entries'][held['identity']]
        require(e['kind']==held['origin_id'] and digest(bytes.fromhex(e['canonical']))==held['record_sha256'],'custody changed')
        out['ee']={**ee,'sha256':digest(source),'generation':g};out['custody']=None;pair['generation']=generation+1
    else:raise ValueError('Hoenn mixed route not reviewed')
    out.update(active=t,generation=generation+1);return target,out

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('normal_ee','projected_rr','output'):p.add_argument(n,type=Path)
    a=p.parse_args();o=prepare_ee(a.normal_ee.read_bytes(),a.projected_rr.read_bytes())
    with a.output.open('xb') as f:f.write(o)
    print(digest(o))
