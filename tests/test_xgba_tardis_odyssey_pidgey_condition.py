"""Synthetic condition inverse tests; no recreated real save or ROM."""
import copy, hashlib, unittest
from unittest.mock import patch
import xgba_tardis_odyssey_shared as od
from xgba_tardis_odyssey_pidgey_projection import project_fr, fr_id
from xgba_tardis_odyssey_pidgey_condition import *
from test_xgba_tardis_odyssey_pidgey_projection import fixture

class Condition(unittest.TestCase):
    def setUp(self):
        self.anchor = fixture()
        p = patch.object(od, "PIDGEY_WITNESS_SHA", hashlib.sha256(self.anchor).hexdigest())
        p.start(); self.addCleanup(p.stop)
    def test_exact_original(self):
        c = original_condition(self.anchor)
        self.assertEqual(native_od_condition(self.anchor,c),self.anchor)
        self.assertEqual(native_fr_condition(self.anchor,c),project_fr(self.anchor))
    def test_damage_pp_friendship_roundtrip_heal(self):
        c = {"hp":7,"pp":[29,0,17,0],"friendship":103}
        actual = native_fr_condition(self.anchor,c)
        decoded = read_fr_condition(self.anchor,actual)
        self.assertEqual(decoded,c)
        restored = native_od_condition(self.anchor,decoded)
        self.assertEqual(read_od_condition(self.anchor,restored),c)
        self.assertEqual(native_fr_condition(self.anchor,read_od_condition(self.anchor,restored)),actual)
        changed={i for i,(a,b) in enumerate(zip(self.anchor,restored)) if a!=b}
        self.assertTrue(changed <= {41,52,53,54,55,86,87})
        self.assertEqual(restored[69:80],self.anchor[69:80])
        heal={"hp":17,"pp":[35,40,20,0],"friendship":104}
        self.assertEqual(read_od_condition(self.anchor,native_od_condition(self.anchor,heal)),heal)
        self.assertEqual(self.anchor,fixture())
    def test_fainted_reversible_without_status_or_revive(self):
        c=dict(hp=0,pp=[1,2,3,0],friendship=19)
        fr=native_fr_condition(self.anchor,c)
        self.assertEqual(read_fr_condition(self.anchor,fr),c)
        od=native_od_condition(self.anchor,c)
        self.assertEqual(read_od_condition(self.anchor,od),c)
        self.assertEqual(od[80:84],bytes(4))
        self.assertEqual(native_fr_condition(self.anchor,read_od_condition(self.anchor,od)),fr)
        revived={**c,"hp":8}
        self.assertEqual(read_fr_condition(self.anchor,native_fr_condition(self.anchor,revived)),revived)
    def test_fire_red_only_status_and_unsupported_odyssey_status(self):
        c=original_condition(self.anchor)
        for status in (1,7,8,16,32,64,128,0xf80):
            with self.subTest(status=status):
                poisoned={**c,"fr_status":status}
                raw=native_fr_condition(self.anchor,poisoned)
                self.assertEqual(read_fr_condition(self.anchor,raw),poisoned)
                self.assertEqual(fr_id(raw),od.PIDGEY_ID)
                self.assertEqual(u32(raw,80),status)
                with self.assertRaisesRegex(ValueError,"cure it in FireRed"):
                    native_od_condition(self.anchor,poisoned)
                forged=bytearray(self.anchor);put32(forged,80,status)
                with self.assertRaises(ValueError):
                    read_od_condition(self.anchor,bytes(forged))
        for status in (0,-1,True,9,24,0x108,0x1000,0x100):
            with self.subTest(status=status),self.assertRaises(ValueError):
                native_fr_condition(self.anchor,{**c,"fr_status":status})
        wild={"record":self.anchor.hex(),"slot":2}
        update_wild_condition(wild,{**c,"fr_status":8})
        self.assertEqual(wild["condition"]["fr_status"],8)
        update_wild_condition(wild,c)
        self.assertNotIn("condition",wild)
    def test_exact_fr_box_card_and_immutable_mutations(self):
        c=original_condition(self.anchor);c["friendship"]=91
        raw=native_fr_box(self.anchor,c)
        self.assertEqual(len(raw),80)
        self.assertEqual(fr_id(raw),od.PIDGEY_ID)
        self.assertEqual(read_fr_box(self.anchor,raw),c)
        for change in ({"hp":3},{"pp":[1,2,3,0]},{"fr_status":8}):
            with self.assertRaisesRegex(ValueError,"healed condition"):
                native_fr_box(self.anchor,{**c,**change})
        for offset in (18,27,28,33,69,72):
            forged=bytearray(raw);forged[offset]^=1
            with self.assertRaises(ValueError):read_fr_box(self.anchor,bytes(forged))
    def test_bad_condition(self):
        c=original_condition(self.anchor)
        for k,v in [("hp",-1),("hp",18),("hp",True),("pp",[36,40,20,0]),
                    ("pp",[35,40,20,1]),("pp",[35,40,20]),("friendship",256),("friendship",-1)]:
            with self.subTest(k=k,v=v),self.assertRaises(ValueError):
                native_fr_condition(self.anchor,{**c,k:v})
        with self.assertRaises(ValueError):native_od_condition(self.anchor,{**c,"exp":100})
    def test_immutable_mutations_refused(self):
        c=original_condition(self.anchor)
        for make,read in [(native_fr_condition,read_fr_condition),(native_od_condition,read_od_condition)]:
            for offset in (0,18,27,36,44,60,69,72,81,84,88,90,99):
                actual=bytearray(make(self.anchor,c));actual[offset]^=1
                with self.subTest(fn=make.__name__,offset=offset),self.assertRaises(ValueError):read(self.anchor,bytes(actual))
    def test_correct_checksum_but_unaudited_exp_refused(self):
        c=original_condition(self.anchor)
        raw=native_fr_condition(self.anchor,c)
        _,_,b=unpack_record(raw)
        growth=bytearray(b["G"]);growth[4]^=1;b["G"]=bytes(growth)
        forged=pack_record(raw[:32],b,raw[80:])
        with self.assertRaisesRegex(ValueError,"Unreviewed native FR"):
            read_fr_condition(self.anchor,forged)
    def test_pinned_source_tamper(self):
        forged=bytearray(self.anchor);forged[69]^=1
        with self.assertRaises(ValueError):native_fr_condition(bytes(forged),original_condition(self.anchor))
if __name__=="__main__":unittest.main()
