"""R124 private exact R123 cold-save return witness (no game data bundled).

Requires a separately retained R123 owner file. Copy it into a fresh private
directory; the original is never opened as an editable canonical owner.
Only normal native button inputs are submitted. A failure cannot authorize
a guard exception, a warp, or a manual modification of native Flash.
"""
import argparse
import ctypes
import json
import struct
import zipfile
from pathlib import Path

from xgba_shared_pc_rr_ghost import RR, GG, bindings
from xgba_shared_pc_ledger import read, digest, require
from xgba_resident_pc_multi_owner import MultiOwner, Cart
from xgba_resident_pc_frozen_plan import ResidentHandoff
from xgba_resident_pc_coordinator import reviewed
from xgba_tardis_direct_routes import choices

R123_RECEIPT = '6bae4f2d92c6ac8774d41d819a302c02cd2e3849e6683e7e3fb8e80d0a29c086'
R123_RR_SAVE = '464cc987714fa513cbd9d3cb38ad622d0d785e59055c4239f8f2b90c22075b23'
GHOST_PALLET = '2032e92991ad54bb38fbf16d9d0ebf68b7b228c59565a7757c59220745e036c7'
A, START, UP, DOWN = 1, 8, 64, 128

def accept(source, selectors, core, prior_owner, out):
    def historical(version, member):
        paths = tuple(source.glob('XGBA-R' + version + '-*'))
        require(len(paths) == 1, 'ambiguous private native receipt')
        with zipfile.ZipFile(paths[0]) as z:
            return z.read(member)
    originals = {RR:(source/'rr-original.gba').read_bytes(),
                 GG:(source/'ghost-original.gba').read_bytes()}
    carts = {RR:(selectors/'rr-selector.gba').read_bytes(),
             GG:(selectors/'gg-selector.gba').read_bytes()}
    bs = bindings(historical('73', 'native/rr-normal-evolved.sav'),
                  historical('76', 'settled-moved.sav'),
                  historical('71', 'guarded/evolved-normal.sav'),
                  originals[RR], originals[GG],
                  historical('74', 'rr-withdraw/withdrawn-normal.sav'),
                  historical('76', 'ghost-withdrawn-normal.sav'))
    prior = prior_owner.read_bytes()
    out.mkdir(mode=0o700, exist_ok=False)
    with (out/'owner.json').open('xb') as f:
        f.write(prior)
    (out/'owner.json').chmod(0o600)
    owner = MultiOwner(out/'owner.json', bs,
                       tuple(Cart(w, originals[w], carts[w]) for w in (RR,GG)),
                       shared_bag=True)
    profiles = {w:reviewed(w).native for w in (RR,GG)}
    initial, initial_flash, initial_sha, initial_bag = owner.recover_joint()
    require(initial.active == RR and initial.generation == 2 and initial_sha == R123_RECEIPT,
            'exact R123 owner required')
    require(digest(initial_flash[RR]) == R123_RR_SAVE and
            digest(initial_flash[GG]) == GHOST_PALLET,
            'exact R123 paired native Flash required')

    def saved_at(world, raw):
        n = read(profiles[world], originals[world], raw)
        return n.generation, struct.unpack_from('<hhBB', n.flash, n.sections[1])

    require(saved_at(RR, initial_flash[RR]) == (6, (20,15,3,0)),
            'R123 source is not at the actual off-portal Save')
    require(saved_at(GG, initial_flash[GG]) == (5, (25,14,3,0)),
            'dormant Ghost Pallet Save differs')

    library = ctypes.CDLL(str(core))
    from PIL import Image
    host = ResidentHandoff.open_recovered(library, owner, portal=True)
    frame = 0
    receipts = []
    try:
        def run(keys, frames, label):
            nonlocal frame
            while frames:
                raw,n,receipt = host.step_recovered(keys,frames)
                require(0 < n <= frames, 'native frame count differs')
                frame += n
                frames -= n
                Image.frombytes('RGBA',(240,160),raw,'raw','BGRA').convert('RGB').save(
                    out/f'{frame:06d}-{label}.png')
                if receipt:
                    receipts.append((label,frame,receipt))
                    if keys:
                        break

        def steps(rows):
            for k,n,label in rows:
                run(k,n,label)

        def save_world(world, downs, label):
            steps(((START,8,label+'-start'),(0,60,label+'-menu')))
            for i in range(downs):
                steps(((DOWN,8,f'{label}-down{i}'),(0,30,f'{label}-menu{i}')))
            steps(((A,8,label+'-select'),(0,100,label+'-prompt'),
                   (A,8,label+'-yes'),(0,120,label+'-overwrite-prompt'),
                   (A,8,label+'-overwrite-yes'),(0,1200,label+'-settle')))
            require(owner.recover_joint()[0].active == world,'Save changed active world')

        def audit(world,generation,count,unchanged_world,unchanged_flash):
            s,fl,sha,bag = owner.recover_joint()
            require(s.active == world and s.generation == generation and
                    bag.active == world and bag.generation == generation and
                    host._current().value().route == (6 if world == RR else 3) and
                    len(receipts) == count and receipts[-1][2] == sha,
                    'expected exactly one new native canonical receipt')
            require(s.entries == initial.entries and bag.shared == initial_bag.shared and
                    bag.buckets == initial_bag.buckets and fl[unchanged_world] == unchanged_flash,
                    'canonical identity, bag, or untouched native peer changed unexpectedly')
            return s,fl,sha,bag

        run(0,1,'cold-rr')
        require(owner.recover_joint() == (initial,initial_flash,initial_sha,initial_bag)
                and not receipts,'cold R123 receipt or native mirrors changed')
        # Real walk back to the portal. The current saved field is one tile
        # south of the admission point. Save here normally; no coordinate edit.
        steps(((UP,8,'rr-face-north'),(0,30,'rr-facing'),
               (UP,8,'rr-walk-north'),(0,30,'rr-settled')))
        save_world(RR,3,'rr-pallet-save')
        rr_saved, rr_flash, rr_sha, _ = audit(RR,3,1,GG,initial_flash[GG])
        require(saved_at(RR,rr_flash[RR]) == (7,(20,14,3,0)),
                'native reboard requires actual ordinary Pallet Save')

        # Reuse the reviewed native door/menu controls. The exact RR donor
        # orders its seven other worlds via choices(6); Future: Kanto is 3.
        steps(((UP,8,'rr-face-door'),(0,30,'rr-door-ready'),
               (A,8,'rr-interact'),(0,120,'rr-dialogue'),
               (A,8,'rr-a1'),(0,80,'rr-dialogue1'),
               (A,8,'rr-a2'),(0,80,'rr-menu')))
        destinations=[r for r,_ in choices(6)]
        for i in range(destinations.index(3)):
            steps(((DOWN,8,f'rr-route-down{i}'),(0,30,f'rr-route-menu{i}')))
        steps(((A,8,'rr-route-select'),(0,80,'rr-confirm'),
               (A,8,'rr-travel-yes'),(0,720,'gg-walk-out')))
        arrived, arrived_flash, arrived_sha, _=audit(GG,4,2,RR,rr_flash[RR])
        require(saved_at(GG,arrived_flash[GG]) == (5,(25,14,3,0)),
                'arrival must preserve dormant native saved field until ordinary Save')

        # A real newly saved position one tile south verifies host walk-out,
        # input routing, and normal Save in the returned native world.
        steps(((DOWN,8,'gg-walk-south'),(0,30,'gg-settled')))
        save_world(GG,4,'gg-field-save')
        settled, settled_flash, settled_sha, settled_bag=audit(GG,5,3,RR,rr_flash[RR])
        require(saved_at(GG,settled_flash[GG]) == (6,(25,15,3,0)),
                'return native Save position or native generation differs')
    finally:
        host.close_recovered()
    expected=owner.recover_joint()
    again=ResidentHandoff.open_recovered(library,owner,portal=True)
    try:
        require(again._current().value().route == 3 and owner.recover_joint() == expected,
                'returned Ghost active cold owner differs')
        raw,n,receipt=again.step_recovered(0,1)
        require(n == 1 and receipt is None and owner.recover_joint() == expected,
                'returned Ghost native idle changed checkpoint')
        Image.frombytes('RGBA',(240,160),raw,'raw','BGRA').convert('RGB').save(
            out/'gg-cold-restored.png')
    finally:
        again.close_recovered()
    require(owner.recover_joint() == expected and prior_owner.read_bytes() == prior,
            'recovery mutated owner or original private input')
    return dict(schema='xgba-r124-native-cold-return', initial=initial_sha,
                rr_native_save=rr_sha, rr_native_save_position=(20,14,3,0),
                destination=arrived_sha, ghost_native_save=settled_sha,
                ghost_native_save_position=(25,15,3,0),
                flash={w:digest(f) for w,f in settled_flash.items()},
                owners=len(settled.entries), receipts=receipts,
                cold_checkpoint_unchanged=True, original_owner_unchanged=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','selectors','core','prior_owner','out'):
        p.add_argument(name,type=Path)
    args=p.parse_args()
    print(json.dumps(accept(args.source,args.selectors,args.core,args.prior_owner,args.out),indent=2))
