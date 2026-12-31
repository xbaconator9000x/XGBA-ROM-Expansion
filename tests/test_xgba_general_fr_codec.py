"""Validated diagnostic FR projection, actual native free-field cold receipts."""
import os,unittest
from pathlib import Path
from xgba_general_fr_codec import *
from xgba_shared_pc_ledger import Binding,Revision,View
from regional_bag import RegionalLedger
from xgba_projected_world_cold import bag_aliases

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_FR_GENERAL_ROOT','XGBA_FR_GENERAL_DONOR','XGBA_FR_GENERAL_SECOND')),'exact FR native fixture inputs required')
class GeneralFr(unittest.TestCase):
    def test_native_party_and_box_projection(self):
        d=Path(os.environ['XGBA_FR_GENERAL_ROOT']);o=Path(os.environ['XGBA_FR_GENERAL_DONOR']).read_bytes();raw=(d/'fr-projected.private.sav').read_bytes();second=Path(os.environ['XGBA_FR_GENERAL_SECOND']).read_bytes()
        n=read_fr(o,raw);c=n.snapshot.party[0];b=read_fr(o,second).snapshot.party[0]
        self.assertEqual(n.shared,(('item:POTION','single-use',1),));bindings=tuple(Binding(uid(x),'fire-red','diagnostic-exact-native-card',(Revision(0,x,(View('fire-red',(x,),x[:80]),)),)) for x in (c,b));pin=binding_pin(bindings)
        local=((WORLD,()),);l=RegionalLedger((('item:POKE_BALL','single-use',9),('item:POTION','single-use',1)),local,WORLD,1)
        with self.assertRaises(ValueError):rewrite_bag(o,raw,l,expected_sha='bad',expected_save_generation=1)
        with self.assertRaises(ValueError):rewrite_bag(o,raw,RegionalLedger((('tm:PROTECT','single-use',1),),local,WORLD,1),expected_sha=digest(raw),expected_save_generation=1)
        with self.assertRaises(ValueError):rewrite_bag(o,raw,RegionalLedger(l.shared,((WORLD,(('keys',364,1),)),),WORLD,1),expected_sha=digest(raw),expected_save_generation=1)
        bag=rewrite_bag(o,raw,l,expected_sha=digest(raw),expected_save_generation=1)
        self.assertEqual(read_fr(o,bag).shared,l.shared)
        rows=(Owned(uid(c),0,Position('party',0)),Owned(uid(b),0,Position('party',1)))
        with self.assertRaises(ValueError):rewrite_pc(o,bag,rows,bindings,expected_sha=digest(bag),expected_save_generation=1,expected_binding_sha='bad')
        with self.assertRaises(ValueError):rewrite_pc(o,bag,rows[1:],bindings,expected_sha=digest(bag),expected_save_generation=1,expected_binding_sha=pin)
        party=rewrite_pc(o,bag,rows,bindings,expected_sha=digest(bag),expected_save_generation=1,expected_binding_sha=pin)
        boxed=rewrite_pc(o,party,(rows[0],Owned(uid(b),0,Position('box',0))),bindings,expected_sha=digest(party),expected_save_generation=1,expected_binding_sha=pin)
        self.assertEqual(digest(party),'22e4b54de75b54e25ea98a6223d14513cbfddfc3463a257e931a0ceba03aeded');self.assertEqual(digest(boxed),'78513b1cbe9df2b96362271776f1c50df72ead4c27e2d8325438b12e9d87bc00')
        for label,raw2,sha in (('fr-general-party',party,'a7eb699521d1d694619883ce45448217eddd9ee02a188ed39ca987e2085a82c3'),('fr-general-box',boxed,'238964738800357aef71410841900d7d6539c641885c5fe80cbf9ac97a46dcec')):
            live=(d/(label+'-field-clear.bin')).read_bytes();self.assertEqual(digest(live),sha);n2=read_fr(o,raw2)
            self.assertEqual(live[0x48000:0x68000],raw2)
            self.assertEqual(struct.unpack_from('<II',live,0x430f0),(0x08056535,0x080565b5))
            self.assertEqual(live[0x24029],len(n2.snapshot.party));self.assertEqual(live[0x24284:0x24284+100*len(n2.snapshot.party)],b''.join(n2.snapshot.party))
            pc=struct.unpack_from('<I',live,0x45010)[0]-0x02000000;self.assertEqual(live[pc:pc+len(n2.snapshot.storage)],n2.snapshot.storage)
            self.assertEqual(bag_aliases(WORLD,o,raw2,live),('items','balls','machines','berries','keys'))
        self.assertEqual((d/'fr-projected.private.sav').read_bytes(),raw);self.assertEqual(Path(os.environ['XGBA_FR_GENERAL_SECOND']).read_bytes(),second)

if __name__=='__main__':unittest.main()
