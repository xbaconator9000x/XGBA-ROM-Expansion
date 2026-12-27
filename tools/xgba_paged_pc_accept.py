"""Private exact R100 high logical page native RAM acceptance (silent).

Inputs prior owner-authorized native test receipts and exact donor/pinned
candidate ROMs. Outputs only hash metadata; no ROM/save/image/audio export.
"""
import argparse,json,zipfile,struct
from pathlib import Path
from xgba_paged_pc import *
from xgba_shared_pc_rr_ghost import RR,GG,profiles,bindings
from xgba_shared_pc_ledger import initialize
from xgba_rr_held_xp_battle import NativeSession,BOOT as RR_BOOT
RR_CART='dbc70098167bf7eff8ee8d784fafa49a8a43ecca42c5691bedace4cca1d2a2cd'
GG_CART='3b0acc493b636339a664fed478161e5af60a5009c83cc6bcc2a17e62c74540a4'

def accept(base,core):
    def zipped(name,member):
        with zipfile.ZipFile(base/name) as z:return z.read(member)
    prior=zipped('XGBA-R73-evolved-return-private.zip','native/rr-normal-evolved.sav')
    settled=zipped('XGBA-R76-native-boxed-private.zip','settled-moved.sav')
    ghost=zipped('XGBA-R71-foreign-evolution-private.zip','guarded/evolved-normal.sav')
    withdrawn=zipped('XGBA-R74-native-pc-private.zip','rr-withdraw/withdrawn-normal.sav')
    final=zipped('XGBA-R76-native-boxed-private.zip','ghost-withdrawn-normal.sav')
    roms={RR:(base/'rr.exact.gba').read_bytes(),GG:(base/'ghost.exact.gba').read_bytes()}
    candidate={RR:(base/'carts/rr-scoped.gba').read_bytes(),GG:(base/'carts/gg-guarded.gba').read_bytes()}
    require(digest(candidate[RR])==RR_CART and digest(candidate[GG])==GG_CART,'unreviewed cold cartridge')
    ps=profiles();bs=bindings(prior,settled,ghost,roms[RR],roms[GG],withdrawn,final)
    snap={RR:read(ps[RR],roms[RR],settled),GG:read(ps[GG],roms[GG],ghost)}
    old=initialize(RR,tuple(snap.values()),bs);s=migrate_v1(old,bs,ps,120)
    row=next(x for x in s.entries if x.position.kind=='box')
    s=relocate(s,row.identity,Logical('box',3301),bs,s.generation);rows=[]
    for world,page in ((RR,0),(RR,110),(GG,7)):
        p=stage_native(s,ps[world],page,bs,roms[world],snap[world]);a=read(ps[world],roms[world],p.staged)
        expected=() if (world,page)==(RR,0) else ((1,) if world==RR else (361,))
        require(tuple(i for i,c in a.boxed)==expected,'wrong physical selected logical page mapping')
        n=NativeSession(core,candidate[world],a.flash)
        try:
            n.drive(RR_BOOT if world==RR else '-300 s1 -30 a1 -180 a8 -600 a12 -600 b6 -100')
            ptr=struct.unpack('<I',n.ram(0x03005010,4))[0]
            require(0x02000000<=ptr<=0x02040000-len(a.storage),'native PC pointer outside EWRAM')
            require(n.ram(ptr,len(a.storage))==a.storage,'complete native cold PC differs')
            require(n.ram(0x02024284,len(a.party)*100)==b''.join(a.party)
                and n.ram(0x02024029,1)==bytes([len(a.party)]),'native cold party/count differs')
            require(n.flash()==a.flash,'native cold Flash changed')
            rows.append(dict(world=world,page=page,capacity=ps[world].slots,native_width=ps[world].width,
                native_slots=[i for i,c in a.boxed],native_storage_sha=digest(a.storage),native_pc_ptr=hex(ptr),
                native_party_count=len(a.party),native_flash_sha=digest(a.flash),native_cold_readback=True,
                cartridge_sha=digest(candidate[world]),original_donor_sha=digest(roms[world])))
        finally:n.close()
        s=commit_page(s,ps[world],p,bs,roms[world],snap[world],a);snap[world]=a
        require(len(s.entries)==2 and next(x.position.index for x in s.entries if x.identity==row.identity)==3301,
                'canonical ownership/slot drift')
        require(decode(encode(s,bs),bs)==s,'cold canonical recovery mismatch')
    return dict(schema='xgba-paged-pc-r100-native',logical_slot=3301,logical_boxes=s.boxes,canonical_owners=2,rows=rows,
        separate_cold_mounts=True,whole_collection_native_ui=False,resident_tardis_transfer=False,migrated_r77_ledger=True,
        native_page_switch_while_mounted=False)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('private_receipts_directory',type=Path);p.add_argument('core',type=Path);a=p.parse_args()
    print(json.dumps(accept(a.private_receipts_directory,a.core),indent=2))
