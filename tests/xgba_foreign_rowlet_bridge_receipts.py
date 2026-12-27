"""Private receipt replay, no ROM bytes or save fixtures shipped."""
import argparse
from dataclasses import replace
from pathlib import Path
import zipfile

import xgba_foreign_rowlet_bridge as bridge
from xgba_tardis_party import (checked_sections,digest,pack_record,put16,
                               u16,u32,unpack_record)

SAVES={
    'rr':('resident/rr-normal-postbattle.sav','0e121971745166a0460625eb88cd748ea2dddf39c2edd0e2e90a013072261237',1,4),
    'hns':('hns-native.private.sav','6cce6ef63cdbece526bb2daf2ec06acf58d99b6f4888c8681233d6e1d7a9c9f6',0,6),
    'fr':('normal-save/native.sav','929126e4bfca4e06a09d8bbc6046d93e1897aae932392a300da99f2d847deca8',0,3),
}
FR_BASE='2d3344c5b2bf9702b1c5d2991c3843bd84e2e6e64e50541fabd3dbea5d096b45'
HNS_BASE='488caf297fd8a819e3fc9bfd0fe37c49c7b9e87aa9db156bf35da05642459565'

def saved_card(z, name, signature, pos, gen, b):
    data=z.read(name)
    assert digest(data)==signature,(name,'native save SHA')
    actual,s=checked_sections(data,b.layout)
    assert actual==gen
    off=s[1]+b.party
    assert u32(data,off-4)==2
    return data[off+pos*100:off+(pos+1)*100]

def refused(f,*args):
    try:
        f(*args)
    except ValueError:
        return
    raise AssertionError('unexpected acceptance')

def check(rr,hns,fr):
    p=bridge.PROFILES
    with zipfile.ZipFile(rr) as zr, zipfile.ZipFile(hns) as zh, zipfile.ZipFile(fr) as zf:
        live={k:saved_card(z,*SAVES[k],p[k]) for k,z in zip(('rr','hns','fr'),(zr,zh,zf))}
        f=saved_card(zf,'fr-project.private.sav',FR_BASE,0,2,p['fr'])
        h=saved_card(zh,'hns-staged.private.sav',HNS_BASE,0,5,p['hns'])
    # Exact R79 inverse of the two staged field substitutions. No donor save
    # distributed; original nickname padding (Ghost metadata) remains opaque.
    _,_,parts=unpack_record(f)
    grow,attack=bytearray(parts['G']),bytearray(parts['A'])
    put16(grow,0,1);put16(attack,0,33)
    origin=pack_record(f[:32],{**parts,'G':grow,'A':attack},f[80:])
    ot=bridge.original(origin)
    assert ot.pp==(35,40) and ot.hp==19 and ot.progress==34
    assert ot.catch_ball==4 and ot.catch_location==88
    assert ot.species==bridge.ROWLET and ot.moves==(bridge.STARTLE,bridge.GROWL)
    assert ot.ability==bridge.SCRAPPY
    views={'rr':live['rr'],'hns':h,'fr':f}
    expected={'rr':(19,35,168),'hns':(13,34,169),'fr':(19,34,169)}
    for world in views:
        b=p[world]
        assert (bridge.original(bridge.restore(origin,live[world],views[world],b)).catch_location,
                bridge.original(bridge.restore(origin,live[world],views[world],b)).catch_ball)==(88,4)
        restored=bridge.restore(origin,live[world],views[world],b)
        r=bridge.original(restored)
        hp,pp,xp=expected[world]
        assert (r.hp,r.pp,r.progress+b.xp5,r.ivs,r.evs)==(hp,(pp,40),xp,ot.ivs,ot.evs)
        assert r.pid==ot.pid and r.ot==ot.ot
        projected=bridge.project(origin,views[world],b)
        assert projected==views[world]
        for other,target in views.items():
            k=p[other]
            assert bridge.restore(origin,bridge.project(restored,target,k),target,k)==restored
        altered=bytearray(live[world]);altered[4]^=1
        refused(bridge.restore,origin,bytes(altered),views[world],b)
        # Controlled codec-only mutation, not a native gameplay claim.
        variant=replace(r,progress=35,pp=(33,39),ivs=1,evs=b'\x02\x00\x00\x00\x00\x00',hp=11,
                        stats=(20,*r.stats[1:]))
        derived=bridge._replace(views[world],b,variant)
        assert bridge.original(bridge.restore(origin,derived,views[world],b))==variant
        print('PASS',world,'native Save generation',SAVES[world][3], 'XP',xp,'HP',hp,'Startle PP',pp)
    for other, b in p.items():
        refused(bridge.project,origin,views[next(k for k in views if k!=other)],b)
    refused(bridge.bound_profile,bytes(32<<20))
    print('PASS native receipt cards=3 cross-view round-trips=9 mutation controls=3; no fresh gameplay replay')
    return origin

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('rr','hns','fr'):
        parser.add_argument(name,type=Path)
    a=parser.parse_args()
    check(a.rr,a.hns,a.fr)

