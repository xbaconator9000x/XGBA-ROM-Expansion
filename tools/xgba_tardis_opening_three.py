"""Bounded new-game native three-world ledger (Johto, Kanto, Ghost Grey).

Uses canonical native records, not pre-acquired party fixtures. Only actual
Kanto Bulbasaur or Squirtle and actual Ghost native Rowlet supported. No general
inventory/PC claim; native bags and local story fields are untouched during
the two new hops. Prior H&S→FR uses the existing ordinary first-hop bridge.
"""
import json,sys,struct
from pathlib import Path
from xgba_tardis_party import *
from xgba_tardis_fr_custody import starter_id,hns_project
from xgba_tardis_shared_transition import stage as first_stage,decode_state
from xgba_ghost_foreign_bulbasaur import project as gg_bulba,restore as canonical_bulba
from xgba_ghost_foreign_squirtle import squirtle_id,project_squirtle,restore_squirtle
from xgba_hns_kanto_squirtle import hns_project_squirtle
from dataclasses import dataclass
from xgba_ghost_ev_escrow import reconcile as reconcile_ghost_evs
from xgba_tardis_shared_potion import identity,durable_write
from xgba_foreign_ghost_rowlet_pages import check

GG_WALK='660c854ba796a45f7e31ed4abcf776879bdf1de9080910d937274b5406b34e89'
GG='ghost-grey';HNS='heart-soul';FR='firered'
VAC=bytes(85)+b'\xff'+bytes(14)

def snapshot(raw,layout,off):
    gen,ss=checked_sections(raw,layout);a=ss[1]+off;n=u32(raw,a-4)
    check(n<=6,'native party count')
    cards=tuple(raw[a+100*i:a+100*(i+1)] for i in range(n))
    check(len({unpack_record(c)[:2] for c in cards})==n,'duplicate native identity')
    return gen,ss,identity(raw,ss[0]),cards

def retarget_gg(empty,hns):
    check(digest(empty)==GG_WALK,'exact reviewed empty Ghost walker seed')
    g,ss,_,party=snapshot(empty,FR_LAYOUT,0x38);_,_,who,h=snapshot(hns,EXPECTED_TABLE,HNS_PARTY)
    check(not party and not h,'empty campaign party required')
    z=ss[0];out=bytearray(empty)
    out[z:z+8]=who.name;out[z+8]=who.gender;out[z+10:z+14]=who.trainer_id
    put16(out,z+0xff6,checksum(out[z:z+FR_LAYOUT[0][1]]))
    check(snapshot(out,FR_LAYOUT,0x38)==(g,ss,who,()),'Ghost identity retarget readback')
    return bytes(out)

def write(raw,layout,off,cards):
    g,s,who,prior=snapshot(raw,layout,off);a=s[1]+off
    check(len(cards)<=6 and len({unpack_record(c)[:2] for c in cards})==len(cards),'native party capacity or duplicate')
    check(not prior,'this bounded new-game destination must still have empty party')
    out=bytearray(raw);put32(out,a-4,len(cards))
    out[a:a+100*len(cards)]=b''.join(cards)
    put16(out,s[1]+0xff6,checksum(out[s[1]:s[1]+layout[1][1]]))
    check(snapshot(out,layout,off)==(g,s,who,tuple(cards)),'native written party readback')
    return bytes(out)

def hns_ghost(raw,who):
    pid,ot,b=unpack_record(raw);g,a,e,m=(b[k] for k in 'GAEM')
    check(ot==int.from_bytes(who.trainer_id,'little') and raw[20:27]==who.name[:7],'native Rowlet OT differs')
    check(raw[8:18].split(b'\xff',1)[0]==bytes.fromhex('cce3ebe0d9e8') and raw[18:20]==b'\x02\x02','native Ghost Rowlet identity drift')
    check(u16(g,0)==1 and u16(g,2)==0 and 135<=u32(g,4)<236 and raw[84] in (5,6) and raw[85]==255,'unreviewed Ghost Rowlet level or species')
    check(a[:8]==struct.pack('<4H',33,45,0,0) and u32(m,4)>>30 in (0,2) and m[8:]==bytes(4),'unreviewed Ghost moves/ability')
    check(a[8]<=35 and a[9]<=40 and not g[8] and raw[80:84]==bytes(4),'unreviewed battle status')
    gg=bytearray(g);put16(gg,0,1524|13<<11);put16(gg,10,1)
    aa=bytearray(a);put16(aa,0,935);aa[10:12]=bytes(2)
    mm=bytearray(m);mm[1]=0xd7;put16(mm,2,u16(mm,2)&~0x7800)
    ability=u32(mm,4)>>31;put32(mm,4,u32(mm,4)&0x3fffffff);put32(mm,8,ability<<29)
    header=bytearray(raw[:32]);header[15:18]=b'\xff'*3;put16(header,30,u16(raw,88)-u16(raw,86))
    return pack_record(header,dict(G=gg,A=aa,E=e,M=mm),raw[80:])

@dataclass(frozen=True)
class KantoBinding:
    key:str
    verify:object
    to_ghost:object
    from_ghost:object
    to_johto:object

# Version-specific bindings; all five operations must be reviewed before a
# foreign origin can enter this route. Never fall back to numeric species ID.
KANTO_BINDINGS={
    1:KantoBinding('bulbasaur',starter_id,gg_bulba,canonical_bulba,hns_project),
    7:KantoBinding('squirtle',squirtle_id,project_squirtle,restore_squirtle,hns_project_squirtle),
}

def stage(doc,a,b,n,source,target):
    if (a,b)==(HNS,FR):
        check(doc is None and n==1,'unexpected first native route')
        return first_stage(doc,a,b,n,source,target)
    if (a,b)==(FR,GG):
        check(doc is not None and n==2,'expected actual Kanto owner')
        pc,_=decode_state(doc);check(pc.active=='fr' and pc.generation==2,'canonical Kanto route stale')
        g,_,who,party=snapshot(source,FR_LAYOUT,0x38)
        t,_,other,none=snapshot(target,FR_LAYOUT,0x38)
        check(who==other and not none and len(party)==1,'native foreign arrival identity/party drift')
        check(g>=2 and g>=doc['generations']['fr'],'native Kanto Save is stale')
        species=u16(unpack_record(party[0])[2]['G'],0)
        binding=KANTO_BINDINGS.get(species)
        check(binding is not None,'unreviewed Kanto origin binding')
        binding.verify(party[0],who)
        out=write(target,FR_LAYOUT,0x38,(binding.to_ghost(party[0]),))
        # No local story or UI ownership flag set: native GG Oak still gives
        # its own starter. Retain both region-specific native bags unchanged.
        return out,dict(schema='xgba-opening-three-v1',active=GG,generation=3,
                        prior=doc,**{binding.key:party[0].hex()},fr_native_save=digest(source),
                        gg_expected_generation=t,gg_native_seed=digest(out))
    if (a,b)==(GG,HNS):
        check(doc is not None and doc.get('schema')=='xgba-opening-three-v1' and doc.get('active')==GG and doc.get('generation')==n==3,'native Ghost route stale')
        g,_,who,party=snapshot(source,FR_LAYOUT,0x38);t,_,other,prior=snapshot(target,EXPECTED_TABLE,HNS_PARTY)
        check(g>doc['gg_expected_generation'] and who==other and len(party)==2 and not prior,'actual native Ghost acquisition/return required')
        # The dormant Johto owner was the normal Save after D; never silently
        # replace a changed local party or an unrelated trainer save.
        check(digest(target)==doc['prior']['dormant']['hns'],'dormant Johto Save drift')
        choices=[(species,binding) for species,binding in KANTO_BINDINGS.items() if binding.key in doc]
        check(len(choices)==1,'missing or ambiguous Kanto origin binding')
        species,binding=choices[0]
        old=bytes.fromhex(doc[binding.key]);identity0=binding.verify(old,who)
        check(u16(unpack_record(old)[2]['G'],0)==species,'mismatched Kanto origin binding')
        a0=[c for c in party if unpack_record(c)[:2]==identity0];a1=[c for c in party if unpack_record(c)[:2]!=identity0]
        check(len(a0)==len(a1)==1,'Kanto identity or new Ghost origin absent')
        observed=binding.from_ghost(old,a0[0])
        canon,ev_receipt=reconcile_ghost_evs(old,observed)
        binding.verify(canon,who);rowlet=a1[0]
        # Preserve the actual ordering of the native Ghost party.
        views={identity0:binding.to_johto(canon),unpack_record(rowlet)[:2]:hns_ghost(rowlet,who)}
        out=write(target,EXPECTED_TABLE,HNS_PARTY,tuple(views[unpack_record(c)[:2]] for c in party))
        return out,{**doc,'active':HNS,'generation':4,binding.key:canon.hex(),'ghost_ev_receipt':ev_receipt,'rowlet':rowlet.hex(),'gg_native_save':digest(source),'hns_native_seed':digest(out)}
    raise ValueError('unsupported new-game native route')

def cli(args):
    st,a,b,n,x,y,o,c=args
    state=Path(st);doc=json.loads(state.read_text()) if state.exists() else None
    raw,new=stage(doc,a,b,int(n),Path(x).read_bytes(),Path(y).read_bytes())
    durable_write(Path(o),raw);durable_write(Path(c),(json.dumps(new,separators=(',',':'))+'\n').encode())
    print('SHARED opening native staged generation',int(n)+1,flush=True)

if __name__=='__main__':
    if len(sys.argv)==4 and sys.argv[1]=='--retarget':
        raise ValueError('use API with output explicitly')
    cli(sys.argv[1:])

