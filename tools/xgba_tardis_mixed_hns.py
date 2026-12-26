"""Opt-in four-world extension of R73; exact H&S New Bark empty-party seed."""
from xgba_tardis_mixed_fr import *
from xgba_tardis_party import decode,EXPECTED_TABLE,HNS_PARTY_COUNT,HNS_PARTY
HNS='heart-soul'
HNS_RAW='ed9c651aa19139495d3f629177f7f1077df2541bb539354f8cf8db59c23fdc83'
HNS_ROM='4eba64103cd7f700e800c6a972a12b7a2368daa76e09e8790d371124deb347e0'

def hns_card(rr):
    f=fr_card(rr)
    _,_,b=unpack_record(f);g=bytearray(b['G']);m=bytearray(b['M']);header=bytearray(f[:32])
    put16(g,0,155|(11<<11));put16(g,10,1)
    m[1]=0xd7;put16(m,2,u16(m,2)&~0x7800)
    put16(header,30,u16(f,88)-u16(f,86))
    result=pack_record(header,{**b,'G':bytes(g),'M':bytes(m)},f[80:])
    q=decode(result,True);base=decode(f,False)
    require(all(getattr(q,k)==getattr(base,k) for k in vars(q) if k not in ('ball','met_location')),'H&S normalized card drift')
    return result

def hns_records(raw):
    gen,sec=checked_sections(raw,EXPECTED_TABLE);q=sec[1]
    n=raw[q+HNS_PARTY_COUNT]
    require(n==1,'unreviewed H&S party count')
    return gen,[raw[q+HNS_PARTY:q+HNS_PARTY+100]]

def prepare_hns(raw,rr):
    require(digest(raw)==HNS_RAW and digest(rr)==RR_PROGRESS,'exact empty H&S and reviewed RR required')
    gen,sec=checked_sections(raw,EXPECTED_TABLE);q=sec[1];z=sec[0]
    _,r=checked_sections(rr,RR_LAYOUT)
    require(raw[q:q+10]==bytes.fromhex('0500000014000c000000') and raw[q+HNS_PARTY_COUNT]==0,'H&S native New Bark empty-party geometry')
    require(u16(raw,sec[2]+0x1abc+2*0xf7-3968)==0 and u16(raw,sec[2]+0x1abc+2*0x75-3968)==2,'H&S exact pre-intro story gate')
    require(raw[z+8]==rr[r[0]+8]==0,'unreviewed Gold selection')
    c=hns_card(rr[r[1]+0x38:r[1]+0x9c]);a=bytearray(raw)
    a[z:z+9]=rr[r[0]:r[0]+9];a[z+10:z+14]=rr[r[0]+10:r[0]+14]
    a[q+HNS_PARTY_COUNT]=1;a[q+HNS_PARTY:q+HNS_PARTY+100]=c
    flag=sec[2]+0x1a9e-3968;require(not a[flag]&1,'H&S already received starter')
    a[flag]|=1
    for i in (0,1,2):put16(a,sec[i]+0xff6,checksum(a[sec[i]:sec[i]+EXPECTED_TABLE[i][1]]))
    require(hns_records(a)==(gen,[c]),'H&S native readback')
    return bytes(a)

def initialize_hns(ghost,rr,fr,hns,progress,generation):
    native_fr,doc=initialize_mixed(ghost,rr,fr,progress,generation)
    projected,_=stage(doc['pair'],GG,RR,generation,progress,rr)
    native_hns=prepare_hns(hns,projected)
    g,c=hns_records(native_hns)
    doc['hns']={'sha256':digest(native_hns),'generation':g,'card':c[0].hex()}
    return native_fr,native_hns,doc

def hns_stage(doc,s,t,generation,source,target):
    if HNS not in (s,t):return mixed_stage(doc,s,t,generation,source,target)
    require(doc and doc['schema']==MIXED and doc.get('hns') and doc['active']==s and doc['generation']==generation,'stale H&S mixed owner')
    out=copy.deepcopy(doc);pair=out['pair'];hns=out['hns']
    if (s,t)==(RR,HNS):
        require(pair['active']==RR and pair['generation']==generation and out['custody'] is None,'invalid pair ownership')
        sg,src,_=records(source,RR)
        require(set(src)==set(pair['entries']) and all(src[k].hex()==e['views'][RR] for k,e in pair['entries'].items()),'unreviewed RR delta')
        require(sg>=pair['flash'][RR]['generation'] and (sg>pair['flash'][RR]['generation'] or digest(source)==pair['flash'][RR]['sha256']),'stale RR owner')
        require(digest(target)==hns['sha256'] and hns_records(target)[1]==[bytes.fromhex(hns['card'])],'H&S dormant native drift')
        held=[(k,e) for k,e in pair['entries'].items() if e['origin']==GG];compatible=[(k,e) for k,e in pair['entries'].items() if e['origin']==RR]
        require(len(held)==len(compatible)==1 and hns_card(src[compatible[0][0]]).hex()==hns['card'],'H&S prepared representation mismatch')
        out['custody']={'origin_id':held[0][1]['kind'],'identity':held[0][0],'record_sha256':digest(bytes.fromhex(held[0][1]['canonical'])),'reason':'exact H&S Ghost-native species/ability projection not yet reviewed'}
        pair['flash'][RR]={'sha256':digest(source),'generation':sg}
    elif {s,t}=={HNS,FR}:
        # Direct cross-region travel retains the same canonical owner while
        # replacing only the reviewed compatible view. No intermediate RR hop.
        require(pair['active']==RR and out['custody'] is not None,'no pending mixed custody')
        held=out['custody'];e=pair['entries'][held['identity']]
        require(e['kind']==held['origin_id'] and digest(bytes.fromhex(e['canonical']))==held['record_sha256'],'custody changed')
        fr=out['fr']
        sc,tc=(fr,hns) if s==FR else (hns,fr)
        source_reader,target_reader=(lambda r:partida(r,FR_LAYOUT),hns_records) if s==FR else (hns_records,lambda r:partida(r,FR_LAYOUT))
        g,cards=source_reader(source)
        require(g>=sc['generation'] and (g>sc['generation'] or digest(source)==sc['sha256']) and cards==[bytes.fromhex(sc['card'])],'mixed source view drift')
        require(digest(target)==tc['sha256'] and target_reader(target)[1]==[bytes.fromhex(tc['card'])],'mixed target view drift')
        out['fr' if s==FR else 'hns']={**sc,'sha256':digest(source),'generation':g}
        out['custody']['reason']='exact H&S Ghost-native species/ability projection not yet reviewed' if t==HNS else 'stock FireRed lacks native Scrappy'
    elif (s,t)==(HNS,RR):
        require(pair['active']==RR and out['custody'] is not None,'no pending H&S custody')
        g,cards=hns_records(source)
        require(g>=hns['generation'] and (g>hns['generation'] or digest(source)==hns['sha256']) and cards==[bytes.fromhex(hns['card'])],'H&S native party delta not yet reviewed')
        require(digest(target)==pair['flash'][RR]['sha256'],'RR dormant changed')
        held=out['custody'];e=pair['entries'][held['identity']]
        require(e['kind']==held['origin_id'] and digest(bytes.fromhex(e['canonical']))==held['record_sha256'],'custody changed')
        out['hns']={**hns,'sha256':digest(source),'generation':g};out['custody']=None;pair['generation']=generation+1
    else:raise ValueError('H&S mixed route not reviewed')
    out.update(active=t,generation=generation+1);return target,out

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('normal_hns','projected_rr','output'):p.add_argument(n,type=Path)
    a=p.parse_args();payload=prepare_hns(a.normal_hns.read_bytes(),a.projected_rr.read_bytes())
    with a.output.open('xb') as f:f.write(payload)
    print(digest(payload))
