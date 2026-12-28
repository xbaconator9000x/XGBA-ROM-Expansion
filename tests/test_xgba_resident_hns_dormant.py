"""R127 owner topology only: exact third dormant mirror does not grant a live route."""
import json, os, tempfile, unittest
from pathlib import Path
from dataclasses import replace
from unittest.mock import patch
from test_xgba_resident_pc_portal import PortalOwner
from xgba_resident_pc_multi_owner import MultiOwner, Cart, DORMANT_HNS_SCHEMA
from xgba_shared_pc_ledger import digest
from xgba_paged_pc import Cache, make, stable
import xgba_resident_hns_dormant as hns

class ThirdDormant(unittest.TestCase):
    def setUp(self):
        f=PortalOwner();self.addCleanup(f.doCleanups);f.setUp();self.f=f
        # Original synthetic Flash token; exact H&S verification has a
        # separate optional test with privately supplied native fixtures.
        self.seed=bytes(0x20000)
        self.rom=b'fictional third cartridge'
        self.cart=Cart(hns.HNS,self.rom,self.rom)
        self.stack=self.f.f.stack
        self.stack.enter_context(patch.object(hns,'reviewed',lambda *x:hns.DormantProfile()))
        self.stack.enter_context(patch.object(hns,'SEED_SHA',digest(self.seed)))
        def cache(rom,raw,epoch):
            if (rom,raw)!=(self.rom,self.seed):raise ValueError('H&S dormant seed fingerprint differs')
            return Cache(hns.HNS,0,420,3,digest(raw),(),epoch)
        self.stack.enter_context(patch.object(hns,'cache',cache))
        self.carts=tuple(self.f.owner.carts.values())+(self.cart,)
        self.owner=MultiOwner(self.f.owner.path,self.f.owner.bindings,
                              self.carts,shared_bag=True,allow_dormant_hns=True)
    def test_exact_migration_pair_custody_and_ordinary_portal(self):
        before=self.f.owner.path.read_bytes()
        sha=self.owner.register_dormant_hns(self.f.owner,self.f.sha,self.seed)
        s,fl,b,bag=self.owner.recover_joint()
        self.assertEqual(b,sha);self.assertEqual(fl[hns.HNS],self.seed)
        self.assertEqual(s.entries,self.f.state.entries)
        self.assertEqual(s.generation,self.f.state.generation)
        self.assertEqual(dict(bag.buckets)[hns.HNS],())
        with self.assertRaises(ValueError):self.f.owner.recover_joint()
        out,newbag,receipt=self.owner.travel_portal(sha,self.f.event,self.f.adapter)
        now,fl,current,nb=self.owner.recover_joint()
        self.assertEqual((now,nb,current),(out,newbag,receipt))
        self.assertEqual(fl[hns.HNS],self.seed)
        self.assertEqual(now.cache(hns.HNS),s.cache(hns.HNS))
        self.assertEqual(now.entries,s.entries)
        with self.assertRaises(ValueError):self.f.owner.recover_joint()
        self.assertEqual(dict(nb.buckets)[hns.HNS],())
        self.assertEqual(json.loads(self.owner.path.read_bytes())['payload']['schema'],DORMANT_HNS_SCHEMA)
        with self.assertRaises(ValueError):self.owner.view(hns.HNS)
        with self.assertRaises(ValueError):self.owner._stage(now,fl,hns.HNS,0)
    def test_explicit_topology_stale_migration_and_immutable_native_seed(self):
        with self.assertRaises(ValueError):MultiOwner(self.owner.path,self.owner.bindings,self.carts,shared_bag=True)
        with self.assertRaises(ValueError):self.owner.register_dormant_hns(self.f.owner,'stale',self.seed)
        with self.assertRaises(ValueError):self.owner.register_dormant_hns(self.f.owner,self.f.sha,b'bad')
        self.assertEqual(self.f.owner.recover_joint()[2],self.f.sha)
        other=MultiOwner(self.owner.path.with_name('other.json'),self.owner.bindings,self.carts,shared_bag=True,allow_dormant_hns=True)
        with self.assertRaises(ValueError):other.register_dormant_hns(self.f.owner,self.f.sha,self.seed)
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):self.owner.register_dormant_hns(self.f.owner,self.f.sha,self.seed)
        self.assertEqual(self.f.owner.recover_joint()[2],self.f.sha)
        self.owner.register_dormant_hns(self.f.owner,self.f.sha,self.seed)
        s,fl,b,bag=self.owner.recover_joint()
        with self.assertRaises(ValueError):self.owner._data(s,{**fl,hns.HNS:b'x'+self.seed[1:]},bag)
        wrong=replace(bag,buckets=tuple((w,(('key',1,1),) if w==hns.HNS else rows) for w,rows in bag.buckets))
        with self.assertRaises(ValueError):self.owner._data(s,fl,wrong)
        with self.assertRaises(ValueError):self.owner.register_dormant_hns(self.f.owner,self.f.sha,self.seed)
        with self.assertRaises(ValueError):self.owner.verify_bag_snapshot(hns.HNS,b'')
        # Even a coherently rehashed forged checkpoint cannot change any
        # byte of the reviewed H&S save.
        payload=json.loads(self.owner.path.read_bytes())['payload']
        payload['flashes'][hns.HNS]=(b'x'+self.seed[1:]).hex()
        self.owner.path.write_bytes(stable(dict(payload=payload,sha256=digest(stable(payload))))+b'\n')
        with self.assertRaises(ValueError):self.owner.recover_joint()

@unittest.skipUnless(os.getenv('XGBA_R127_HNS_ROM') and os.getenv('XGBA_R127_HNS_SEED'),
                     'private exact H&S executable and native seed')
class RealSeed(unittest.TestCase):
    def test_actual_native_empty_checkpoint(self):
        rom=Path(os.environ['XGBA_R127_HNS_ROM']).read_bytes()
        flash=Path(os.environ['XGBA_R127_HNS_SEED']).read_bytes()
        self.assertEqual(hns.reviewed(rom,rom).cart_sha,hns.HNS_SHA)
        s=hns.verify_seed(rom,flash)
        self.assertEqual((s.generation,s.party,s.boxed),(3,(),()))
        self.assertEqual(hns.cache(rom,flash,14).flash_sha,hns.SEED_SHA)
        with self.assertRaises(ValueError):hns.verify_seed(rom,b'x'+flash[1:])
        with self.assertRaises(ValueError):hns.reviewed(rom,b'other')

if __name__=='__main__':unittest.main()
