import copy,os,struct,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_joint_held import *
from xgba_shared_pc_ledger import Checkpoint,Ledger,Owned,Position
from xgba_shared_pc_bag import Joint
from xgba_trainer_identity import Trainer
from regional_bag import RegionalLedger

class HeldOrigin(unittest.TestCase):
    def setUp(self):
        self.t=Trainer(b'\xbb',0,0x12345678);header=bytearray(32)
        struct.pack_into('<II',header,0,0x11223344,self.t.ot_id);header[18:20]=b'\x02\x02';header[20:27]=self.t.name+b'\xff'*6
        self.g=pack_record(header,dict(G=struct.pack('<HH',1,ITEM_SLOT)+bytes(8),A=bytes(12),E=bytes(12),M=bytes(12)),bytes(20))
        r=bytearray(self.g[:32])+bytearray(68);put16(r,32,252);put16(r,34,DIAG_ALIAS);self.r=bytes(r)
        self.b=self.binding(self.g,self.r);self.origin=origin_binding(self.b)
        row=(Owned(self.b.identity,0,Position('party',0)),)
        self.j=Joint(Ledger(GG,1,row,(Checkpoint(GG,1,'a'*64,row),Checkpoint(RR,1,'b'*64,()))),
                     RegionalLedger((),((GG,()),(RR,())),GG,1),self.t)
    def binding(self,g,r):
        return Binding(uid(g),GG,'test',(Revision(0,g,(View(GG,(g,),None),View(RR,(r,),None))),))
    def test_exact_origin_persistent_and_wrong_receipts_refuse(self):
        d=pack(self.j,(self.b,),self.origin)
        self.assertEqual(unpack(d,(self.b,),self.t,self.origin),self.j)
        for wrong in ({'schema':SCHEMA,'joint':d['joint']},d['joint'],dict(d,held_origin={}),dict(d,held_origin=dict(self.origin,acquired_effect_percent=250))):
            with self.assertRaisesRegex(ValueError,'held-origin'):unpack(wrong,(self.b,),self.t,self.origin)
    def test_native_local_197_never_substituted_for_375(self):
        fake=bytearray(self.r);put16(fake,34,ITEM_SLOT)
        with self.assertRaisesRegex(ValueError,'alias drift'):origin_binding(self.binding(self.g,bytes(fake)))
        with self.assertRaisesRegex(ValueError,'canonical held identity'):origin_binding(self.binding(equip_ghost(self.g,0),self.r))

P=Path(os.getenv('XGBA_R92_INPUT','/not-supplied'));Q=Path(os.getenv('XGBA_R95_INPUT','/not-supplied'))
@unittest.skipUnless(P.is_dir() and Q.is_dir(),'private exact native receipts')
class Native(unittest.TestCase):
    def test_exact_composition_and_native_fixture(self):
        g=(P/'ghost.exact.gba').read_bytes();r=(P/'rr.exact.gba').read_bytes()
        self.assertEqual(combine_rom(r,g,(P/'carts/rr-scoped.gba').read_bytes()),(Q/'rr-held-resident.gba').read_bytes())
        a=(P/'ghost-origin.sav').read_bytes();b=held_fixture(g,a)
        self.assertEqual(b,(Q/'ghost-held-origin.sav').read_bytes())
        self.assertEqual([i for i,(u,v) in enumerate(zip(a,b)) if u!=v],[12372,12373,12402,16375])
        j,bs,t,origin=initialize(Q,P/'ghost.exact.gba',P/'rr.exact.gba',b,(P/'rr-empty-canonical.sav').read_bytes())
        self.assertEqual(unpack(pack(j,bs,origin),bs,t,origin),j)
        self.assertEqual(origin['native_slots'],{GG:197,RR:375})

    def test_actual_native_roundtrip_and_normal_save_receipts(self):
        from xgba_trainer_identity import capture
        from xgba_tardis_pair_bag_live import region
        ps,bs,roms,t,origin=registry(Q,P/'ghost.exact.gba',P/'rr.exact.gba')
        witnesses=(
          (GG,'ghost-held-origin.sav',HELD_GHOST_SEED,2,197),
          (RR,'rr-verified-arrival.sav','0cfb89b0ac5b9e0d07162469f2a2d0e67772c747d0d23bce5d5d817c892677b8',1,375),
          (RR,'rr-confirmed-normal.sav','2ebcc768cd3e6d2f43a40fd704d840b353b7a0f7bc1be4321ab4d919f3d75530',2,375),
          (RR,'rr-held-cold.sav','2ebcc768cd3e6d2f43a40fd704d840b353b7a0f7bc1be4321ab4d919f3d75530',2,375),
          (GG,'gg-held-return.sav',HELD_GHOST_SEED,2,197),
          (GG,'gg-final-normal.sav','299da19b28dae71fd9d013d85501d2daa5d676412d9bba62a0aabaa197edaa7f',3,197),
          (GG,'gg-final-cold.sav','299da19b28dae71fd9d013d85501d2daa5d676412d9bba62a0aabaa197edaa7f',3,197))
        for w,n,h,g,i in witnesses:
            raw=(Q/n).read_bytes();self.assertEqual(digest(raw),h);s=capture(w,roms[w],raw)
            self.assertEqual((s.generation,s.player,len(s.party),len(s.boxes)),(g,t,1,0))
            c=s.party[0];self.assertTrue(same_owner(t,c))
            self.assertEqual(u16(c,34) if w==RR else u16(unpack_record(c)[2]['G'],2),i)
            self.assertIn(c,bs[0].revision(0).view(w).parties)
            self.assertEqual(region(w).capture(roms[w],raw),((('item:POKE_BALL','single-use',10),),()))
        for n in ('source-summary.ppm','gg-return-summary.ppm','gg-final-cold-summary.ppm'):
            self.assertEqual(digest((Q/n).read_bytes()),'4caeba546653646f9be02dd71feded4513b2ce698ab31a2df55695b8910b050d')

if __name__=='__main__':unittest.main()
