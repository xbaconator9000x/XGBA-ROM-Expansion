"""Exact private R155 fixture helper; caller owns disposable temp path."""
import os,json,gzip
from pathlib import Path
from xgba_primary_ghost_boxed_transfer import *
from xgba_resident_pc_multi_owner import Cart
from xgba_hns_owner_bindings import project_cards,verify_native_pc_cycle
from xgba_shared_pc_rr_ghost import bindings,profiles as pair_profiles
from xgba_shared_pc_hns_fr import profiles as hns_profiles
from xgba_paged_pc import decode,stable as canonical_json
from xgba_ghost_shared_pc_request import PROFILE as ghost_profile
import gc,zipfile
def load_fixture(path):
    base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R151_LIVE'])
    q=Path(os.environ['XGBA_R128_PAIR']);p=Path(os.environ['XGBA_R128_INPUTS'])
    r0=(q/'rr-original.gba').read_bytes();g0=(q/'ghost-original.gba').read_bytes()
    h0=(q/'Pokémon Heart and Soul (v2.0.6).gba').read_bytes()
    def hist(v,m):
        with zipfile.ZipFile(next(q.glob('XGBA-R'+v+'-*'))) as z:return z.read(m)
    bs=bindings(hist('73','native/rr-normal-evolved.sav'),hist('76','settled-moved.sav'),
                hist('71','guarded/evolved-normal.sav'),r0,g0,hist('74','rr-withdraw/withdrawn-normal.sav'),
                hist('76','ghost-withdrawn-normal.sav'))
    raw=Path(os.environ['XGBA_R128_OWNER']).read_bytes()
    require(digest(raw)=='af70d36c0ddc117ebbfcfa6f5e71c0755b6cb7ac45ca0637c4b7cc7f3dd8c5be','exact historical owner')
    state=decode(canonical_json(json.loads(raw)['payload']['store']),bs)
    rom=(p/'hns-foreign-prepared.private.gba').read_bytes()
    cards=project_cards(rom,bs,state)
    receipts=tuple((p/n).read_bytes() for n in (
        'hns-owner-pc-diagnostic.private.sav','native-pc-live/saved.sav','native-pc-live/stable.sav',
        'native-cold/cold.sav','native-pc-live/saved.bin','native-cold/cold.bin'))
    extended=verify_native_pc_cycle(rom,bs,cards,*receipts)
    del rom,receipts,cards,state,bs,raw;gc.collect()
    prior=Path(os.environ['XGBA_R153_LIVE'])/'owner.json.gz'
    original=gzip.decompress(prior.read_bytes());require(digest(original)==GEN64,'exact gen64 primary')
    t=capture(RR,r0,bytes.fromhex(json.loads(original)['payload']['flashes'][RR])).player
    retired=tuple(tuple(x) for x in dict(json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']['buckets'])[GG])
    path=Path(path);path.write_bytes(original);path.chmod(0o600)
    h=Cart(HNS,h0,(base/'r129-prepared-portal.private.gba').read_bytes())
    g=Cart(GG,g0,(base/'pair2/gg-selector.gba').read_bytes())
    r=Cart(RR,r0,(base/'pair2/rr-selector.gba').read_bytes())
    args=(path,extended,(r,g,h),t,retired)
    hp,rp=hns_profiles()[HNS],pair_profiles()[RR]
    card=read(hp,h.original,(base/'r138-live/saved.private.sav').read_bytes()).party[1]
    damage=read(hp,h.original,(base/'r138-live/damaged.private.sav').read_bytes()).party[1]
    rr_changed=read(rp,r.original,(base/'r140-live/saved.private.sav').read_bytes()).party[1]
    manifest=base/'r141-common-species/manifest.json';mounted,_=materialize(h.original,g.original,g.selector,manifest,os.environ['XGBA_COMPRESSMOL'])
    a=(*args,card,damage,rr_changed,mounted,manifest);p=ghost_profile
    sp=read(p,g.original,(base/'r142-starter/saved.private.sav').read_bytes()).party[2]
    n=read(p,g.original,(base/'r143-battle/saved.private.sav').read_bytes())
    origin=dict(spiritile=sp,gg_chiko_after=n.party[1],spiritle_after=n.party[2])
    hm=base/'r144-spiritle-pack/manifest.json';hmounted,_=materialize_spiritle(g.original,h.selector,hm)
    opts=dict(**origin,hns_mounted=hmounted,hns_manifest=hm)

    initial=read(hp,h.original,(base/'r146-battle/saved.private.sav').read_bytes())

    final=read(hp,h.original,(base/'r147-name/saved.private.sav').read_bytes())



    old_native=read(rp,r.original,(base/'r150/saved.private.sav').read_bytes())
    current=read(rp,r.original,(live/'portal.private.sav').read_bytes())
    proof=Path(os.environ['XGBA_R152_LIVE']);deposit=read(hp,h.original,(proof/'deposit.private.sav').read_bytes())
    old=PrimaryBoxedDepartureOwner(*a,**opts,party_after=initial.party,name_party=final.party,rr_manifest=hm,rr_party_after=old_native.party,rr_portal_party=current.party,deposit_party=deposit.party,spiritle_box=deposit.boxed[0][1])

    diag=Path(os.environ['XGBA_R154_PROOF']);receipts=tuple(gzip.decompress((diag/(n+'.bin.gz')).read_bytes()) for n in ('initial','withdrawal-live','saved','stable','field','cold'))
    reviewed,_=verify_diagnostic(old,*receipts)
    proof5=Path(os.environ['XGBA_R155_PROOF'])
    before=gzip.decompress((Path(os.environ['XGBA_R153_LIVE'])/'deposit-cold.bin.gz').read_bytes())
    saved,stable=(gzip.decompress((proof5/(n+'.bin.gz')).read_bytes()) for n in ('portal-save','portal-stable'))
    n=read(hp,h.original,flash(saved))
    current=PrimaryGhostBoxedTransfer.from_previous(old,reviewed,n.party)
    old.recover_joint() # exact current primary registry, all cart/binding pins and native aliases
    return old,current,before,saved,stable,receipts
