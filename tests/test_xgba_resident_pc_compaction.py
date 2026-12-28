"""R125: original native-layout fixture and independently compiled C guard.

No commercial donor game session or owner receipt is re-created here.
"""
import struct, unittest
from dataclasses import replace
from unittest.mock import patch

import test_xgba_resident_pc_joint_guard as guard_fixture
from test_xgba_resident_pc_bag_owner import bag_flash, FrozenPeer, RR, GG, RAM, IWRAM, FLASH, SB, BASE, SB2
from xgba_resident_pc_multi_owner import MultiOwner
from xgba_resident_pc_frozen_plan import Event, SAVE_READY, prepare_save
from xgba_paged_pc import make
from xgba_shared_pc_ledger import digest, checksum, put16
from xgba_tardis_pair_bag_live import region
from regional_bag import project_pocket


def change_balls(world,snapshot,rows):
    """Coherent raw native aliases, even for cases Python would reject first."""
    adapter=region(world);start=RAM+IWRAM
    result=bytearray(snapshot);flash=bytearray(snapshot[start:start+FLASH])
    if world==GG:
        _,sections=adapter.checked_sections(flash,adapter.FR_LAYOUT)
        off,n,_=adapter.FIELDS['balls'];key=struct.unpack_from('<H',flash,sections[0]+adapter.KEY)[0]
        live=struct.unpack_from('<H',snapshot,SB2-BASE+adapter.KEY)[0]
        rows=rows+[(0,0)]*(n-len(rows))
        fresh=b''.join(struct.pack('<HH',i,q^key) for i,q in rows)
        at=sections[1]+off;flash[at:at+len(fresh)]=fresh
        put16(flash,sections[1]+0xff6,checksum(flash[sections[1]:sections[1]+adapter.FR_LAYOUT[1][1]]))
        addr=SB-BASE+off
        fresh=b''.join(struct.pack('<HH',i,q^live) for i,q in rows)
    else:
        _,sections=adapter.checked_sections(flash,adapter.RR_LAYOUT)
        off,n,_=adapter.FIELDS['balls'];ix=adapter.offsets(sections)
        rows=rows+[(0,0)]*(n-len(rows))
        fresh=b''.join(struct.pack('<HH',i,q) for i,q in rows)
        for at,val in zip(ix[off:off+len(fresh)],fresh):flash[at]=val
        addr=next(a for p,a,_ in adapter.POCKETS if p=='balls')-BASE
    result[addr:addr+len(fresh)]=fresh
    result[start:start+FLASH]=flash
    return bytes(result)


class CompactOwner(unittest.TestCase):
    def setUp(self):
        fixture=guard_fixture.NativeJointGuard()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        self.f=fixture.f
        self.guard=lambda w,a,b:fixture.guard(2 if w==GG else 1,a,b)

    def pair(self,src):
        f=self.f;dest=GG if src==RR else RR
        # The local ball rows deliberately follow the shared Poké Ball row.
        # Ghost item 2 is not RR Ultra Ball; use it only as Ghost-local.
        local={GG:[(2,2),(5,3)],RR:[(5,4),(6,5)]}
        fs={w:bag_flash(w,f.flashes[w],10 if w==src else 20,1,
                       pockets={'balls':[(4,10 if w==src else 20),*local[w]]})
            for w in (RR,GG)}
        caches=tuple(replace(c,flash_sha=digest(fs[c.world])) for c in f.s.caches)
        s=make(src,0,f.s.boxes,f.s.entries,f.bs,caches)
        f.p=MultiOwner(f.o.path.with_name('compact-owner.json'),f.bs,f.carts,shared_bag=True)
        h=f.p.initialize(s,fs)
        # An ordinary save after the player spends the last shared ball;
        # native game has already compacted its own active pocket.
        source=bag_flash(src,fs[src],0,1,gen=2,pockets={'balls':local[src]})
        raw=f.snapshot(src,source)
        ev=Event(SAVE_READY,6 if src==RR else 3,1 if src==RR else 2,7 if src==RR else 8,0,0)
        fp=prepare_save(f.p,ev,raw,h)
        h=f.p.view(src).publish(fp.next_store,source,expected_sha=h,bag_snapshot=raw)
        prior=f.p.recover_joint()
        self.assertEqual(prior[3].shared,())
        self.assertEqual(prior[1][dest],fs[dest]) # still stale
        return src,dest,local,prior,FrozenPeer(raw),FrozenPeer(f.snapshot(dest,fs[dest]))

    def check_trip(self,src):
        src,dest,local,prior,source,target=self.pair(src)
        f=self.f;adapter=region(dest);cart=f.p.carts[dest].original
        before=target.raw;old_source=source.raw
        # The legacy / stand-alone checkpoint path still refuses rather than
        # moving local rows. Only the joint owner has the whole native proof.
        bag=replace(prior[3],active=dest)
        with self.assertRaisesRegex(ValueError,'hide local item'):
            adapter.rewrite(cart,prior[1][dest],bag,expected_sha=digest(prior[1][dest]),
                            expected_save_generation=adapter.native(cart,prior[1][dest])[0])
        s,b,h=f.p.travel_joint(dest,prior[0].cache(dest).page,prior[2],source,target,
                            projection_guard=self.guard)
        self.assertTrue(self.guard(dest,before,target.raw))
        self.assertEqual(source.raw,old_source)
        self.assertEqual(source.writes,0)
        saved=f.p.recover_joint()
        self.assertEqual(saved[2],h)
        self.assertEqual((s.generation,b.generation,s.active),(2,2,dest))
        self.assertEqual(saved[1][src],prior[1][src])
        self.assertEqual(b.buckets,prior[3].buckets)
        self.assertEqual(b.shared,())
        self.assertEqual(s.entries,prior[0].entries)
        flash=saved[1][dest];native=adapter.slots(cart,flash)[3]
        self.assertEqual(native['balls'][:3],(*local[dest],(0,0)))
        self.assertEqual(adapter.capture(cart,flash), ((),dict(b.buckets)[dest]))

        # Construct coherent RAM + Flash + CRC tampering of the *same* exact
        # snapshot. Local quantity change, reorder and duplication all fail
        # the independently compiled native byte guard.
        tampered=(list(reversed(local[dest])),
                  [(local[dest][0][0],99),local[dest][1]],
                  [local[dest][0],local[dest][0]],
                  local[dest]+[(4,0)],
                  local[dest]+[(4,100)])
        self.assertTrue(self.guard(dest,before,f.snapshot(dest,flash)))
        for rows in tampered:
            bad_snapshot=change_balls(dest,target.raw,rows)
            self.assertFalse(self.guard(dest,before,bad_snapshot),rows)
        # Entire prior generation stays refused; no mutation on stale CAS.
        with self.assertRaisesRegex(ValueError,'stale canonical checkpoint'):
            f.p.travel_joint(src,prior[0].cache(src).page,prior[2],target,source,
                             projection_guard=self.guard)
        self.assertEqual(f.p.recover_joint(),saved)

    def test_ghost_local_rows_compact_after_rr_spends_last_ball(self):
        self.check_trip(RR)

    def test_rr_local_rows_compact_after_ghost_spends_last_ball(self):
        self.check_trip(GG)

    def test_compacted_publication_rolls_back_both_mirrors_on_write_failure(self):
        src,dest,local,prior,source,target=self.pair(RR)
        before=source.raw,target.raw
        target.fail=True
        with self.assertRaisesRegex(ValueError,'target RAM refused'):
            self.f.p.travel_joint(dest,prior[0].cache(dest).page,prior[2],source,target,
                                  projection_guard=self.guard)
        self.assertEqual((source.raw,target.raw),before)
        self.assertEqual(self.f.p.recover_joint(),prior)
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before rename')):
            with self.assertRaises(OSError):
                self.f.p.travel_joint(dest,prior[0].cache(dest).page,prior[2],source,target,
                                      projection_guard=self.guard)
        self.assertEqual((source.raw,target.raw),before)
        self.assertEqual(self.f.p.recover_joint(),prior)

    def test_portal_compacts_frozen_destination_and_acknowledges_once(self):
        # Exercise guest-request-shaped owner path, not just the diagnostic
        # PC-context handoff. The independently compiled header checks
        # portal coordinate scratch and complete target projection.
        from test_xgba_resident_pc_portal import PortalOwner, Adapter
        fixture=PortalOwner();self.addCleanup(fixture.doCleanups);fixture.setUp()
        f=fixture.f;src,dest=RR,GG
        fs={w:bag_flash(w,fixture.flashes[w],0,1,pockets={
                'balls':[(4,20),(2,2),(5,3)] if w==GG else [(5,4)]
            }) for w in (RR,GG)}
        for w,x in ((RR,20),(GG,25)):
            a=region(w);layout=a.RR_LAYOUT if w==RR else a.FR_LAYOUT
            raw=bytearray(fs[w]);_,sections=a.checked_sections(raw,layout)
            raw[sections[1]:sections[1]+6]=struct.pack('<hhBB',x,14,3,0)
            put16(raw,sections[1]+0xff6,checksum(raw[sections[1]:sections[1]+layout[1][1]]))
            fs[w]=bytes(raw)
        caches=tuple(replace(c,flash_sha=digest(fs[c.world])) for c in fixture.state.caches)
        state=make(RR,0,fixture.state.boxes,fixture.state.entries,f.bs,caches)
        owner=MultiOwner(f.o.path.with_name('compact-portal.json'),f.bs,f.carts,shared_bag=True)
        h=owner.initialize(state,fs);before=owner.recover_joint()
        pair=tuple(fixture.snap(w,fs[w]) for w in (RR,GG))
        adapter=Adapter(pair,lambda p,a,b:fixture.native.guard(p,a,b,len(a)))
        s,bag,h2=owner.travel_portal(h,fixture.event,adapter)
        after=owner.recover_joint()
        self.assertEqual((s.active,s.generation,bag.generation,after[2]),(GG,1,1,h2))
        self.assertEqual(adapter.pair[0],pair[0])
        self.assertEqual(after[1][RR],fs[RR])
        self.assertEqual(adapter.resolved,[True])
        self.assertEqual(adapter.stage_count,1)
        self.assertEqual(after[3].buckets,before[3].buckets)
        self.assertEqual(region(GG).slots(owner.carts[GG].original,after[1][GG])[3]['balls'][:3],
                         ((2,2),(5,3),(0,0)))
        with self.assertRaisesRegex(ValueError,'stale portal'):
            owner.travel_portal(h,fixture.event,adapter)
        self.assertEqual(adapter.stage_count,1)
        self.assertEqual(owner.recover_joint(),after)

    def test_rr_items_projection_preserves_regional_medicine(self):
        # RR's reviewed Potion is the only mutable ordinary item in this pair;
        # its absence in Ghost means this is a direct candidate-byte test,
        # not a claim about consuming a Potion while in Ghost.
        f=self.f;adapter=region(RR);cart=f.p.carts[RR].original
        raw=bag_flash(RR,f.flashes[RR],10,1,pockets={'items':[(13,2),(14,7)]})
        from regional_bag import RegionalLedger
        locals=adapter.capture(cart,raw)[1]
        ledger=RegionalLedger((('item:POKE_BALL','single-use',10),),((RR,locals),),RR,0)
        g=adapter.native(cart,raw)[0]
        with self.assertRaisesRegex(ValueError,'hide local item'):
            adapter.rewrite(cart,raw,ledger,expected_sha=digest(raw),expected_save_generation=g)
        after=adapter.rewrite(cart,raw,ledger,expected_sha=digest(raw),expected_save_generation=g,
                              compact_shared=True)
        self.assertEqual(adapter.capture(cart,after),(ledger.shared,locals))
        self.assertEqual(adapter.slots(cart,after)[3]['items'][:2],((14,7),(0,0)))
        self.assertTrue(self.guard(RR,f.snapshot(RR,raw),f.snapshot(RR,after)))
        altered=bag_flash(RR,after,10,1,pockets={'items':[(14,8)]})
        self.assertFalse(self.guard(RR,f.snapshot(RR,raw),f.snapshot(RR,altered)))

    def test_projection_only_compacts_residual_holes(self):
        existing=((4,10),(5,4),(6,8),(0,0))
        self.assertEqual(project_pocket(existing,{1,3,4},((3,2),),compact_shared=True),
                         ((3,2),(5,4),(6,8),(0,0))) # fill vacant shared slot
        self.assertEqual(project_pocket(existing,{1,3,4},(),compact_shared=True),
                         ((5,4),(6,8),(0,0),(0,0)))
        self.assertEqual(project_pocket(existing,{1,3,4},((4,9),),compact_shared=True),
                         ((4,9),(5,4),(6,8),(0,0)))
        with self.assertRaisesRegex(ValueError,'capacity'):
            project_pocket(existing,{1,3,4},((1,1),(3,1),(4,1)),compact_shared=True)
        with self.assertRaisesRegex(ValueError,'Unreviewed'):
            project_pocket(existing,{1,3,4},((5,1),),compact_shared=True)


if __name__=='__main__': unittest.main()
