"""Synthetic ABI regression only; see exact private native witness recipe."""
import struct,unittest
from xgba_tardis_odyssey_machine import *
from xgba_tardis_odyssey_fr_custody import od_restore_fr_starter,od_project_fr_starter
from xgba_tardis_fr_custody import starter_pp,GIGA_FULL,BULLET_FULL
from xgba_tardis_shared_potion import Identity
from xgba_tardis_shared_transition import load_profiles
from xgba_tardis_machine_bag import stage
from test_xgba_tardis_fr_custody import fixture

def flash():
    out=bytearray(b'\xff'*131072)
    for sid,(_,length) in enumerate(LAYOUT):
        at=sid*4096;out[at:at+0xff0]=bytes(0xff0)
        struct.pack_into('<HHII',out,at+0xff4,sid,checksum(out[at:at+length]),0x08012025,5)
    return bytes(out)
def update(raw,section,offset,row):
    out=bytearray(raw);_,s=banks(raw);p=s[section];struct.pack_into('<HH',out,p+offset,*row)
    struct.pack_into('<H',out,p+0xff6,checksum(out[p:p+LAYOUT[section][1]]));return bytes(out)
def tm_native(old,move,maximum):
    out=bytearray(od_project_fr_starter(old));struct.pack_into('<I',out,36,15**3)
    struct.pack_into('<4H4B',out,44,33,45,move,77,35,40,maximum,35);out[84]=15
    nature=struct.unpack_from('<I',out)[0]%25;stats=[]
    for i,b in enumerate((45,49,49,45,65,65)):
        v=2*b*15//100
        if i==0:v+=25
        else:
            v+=5
            if nature//5!=nature%5:
                if i-1==nature//5:v=v*110//100
                if i-1==nature%5:v=v*90//100
        stats.append(v)
    struct.pack_into('<7H',out,86,stats[0],*stats);return bytes(out)
class OdysseyTMTests(unittest.TestCase):
    def test_machine_case_preserved_noop_and_erase(self):
        raw=flash();self.assertEqual(native_machines(raw),())
        # Existing unrelated local key remains at its exact position.
        raw=update(raw,OD_KEY_SECTION,OD_KEY_OFFSET,(352,1))
        raw=update(raw,OD_KEY_SECTION,OD_KEY_OFFSET+4,(OD_TM_CASE,1))
        out=write_machines(raw,((307,1),))
        self.assertEqual(native_machines(out),(('machines',307,1),));self.assertEqual(key_rows(out)[:2],((352,1),(364,1)))
        self.assertEqual(banks(out),banks(raw));self.assertEqual(write_machines(out,((307,1),)),out)
        erased=write_machines(out,());self.assertEqual(native_machines(erased),());self.assertEqual(key_rows(erased),key_rows(out));self.assertEqual(erased,raw)
    def test_unsupported_machine_preserved_and_hole_refused(self):
        raw=flash();raw=update(raw,1,OD_MACHINE_OFFSET,(320,1))
        raw=update(raw,OD_KEY_SECTION,OD_KEY_OFFSET,(OD_TM_CASE,1));out=write_machines(raw,((297,1),));self.assertEqual(machine_rows(out)[:2],((320,1),(297,1)))
        self.assertEqual(machine_rows(write_machines(out,()))[0],(320,1))
        raw=update(raw,1,OD_MACHINE_OFFSET+4,(297,1));raw=update(raw,1,OD_MACHINE_OFFSET,(307,1));raw=update(raw,OD_KEY_SECTION,OD_KEY_OFFSET,(364,1));
        with self.assertRaisesRegex(ValueError,'hole'):write_machines(raw,((297,1),))
        with self.assertRaises(ValueError):write_machines(flash(),((999,1),))
        with self.assertRaises(ValueError):write_machines(flash(),((297,2),))
        with self.assertRaises(ValueError):write_machines(flash(),((297,1),(297,1)))
        with self.assertRaises(ValueError):native_machines(update(flash(),1,OD_MACHINE_OFFSET,(999,1)))
    def test_machine_requires_local_case_and_native_policy(self):
        with self.assertRaises(ValueError):native_machines(update(flash(),1,OD_MACHINE_OFFSET,(297,1)))
        profiles=load_profiles();result=stage(profiles['talrega'],(('tm:BULLET_SEED','single-use',1),))
        self.assertEqual(result.native,());self.assertEqual(result.escrow,(('tm:BULLET_SEED','single-use',1),))
        result=stage(profiles['talrega'],(('tm:BULLET_SEED','reusable',1),));self.assertEqual(result.native,((297,1),))
    def test_legacy_direct_and_route_writer_refuse_missing_local_case(self):
        from regional_bag import RegionalLedger
        from xgba_tardis_shared_transition import rewrite_bag
        raw=update(flash(),OD_KEY_SECTION,OD_KEY_OFFSET,(352,1))
        original=bytes(raw)
        self.assertEqual(write_machines(raw,()),original)
        with self.assertRaisesRegex(ValueError,'must already be owned locally'):
            write_machines(raw,((307,1),))
        profiles=load_profiles()
        owner=RegionalLedger((('tm:GIGA_DRAIN','reusable',1),),(('talrega',()),),'talrega',1)
        with self.assertRaisesRegex(ValueError,'must already be owned locally'):
            rewrite_bag(raw,'od',owner,profiles)
        self.assertEqual(raw,original)
        self.assertEqual(key_rows(raw)[0],(352,1))
        # Explicit synthetic local-key fixture; never call a projection to
        # provision an entitlement. The seven-native planner gates escrow.
        owned=update(raw,OD_KEY_SECTION,OD_KEY_OFFSET+4,(OD_TM_CASE,1))
        direct=write_machines(owned,((307,1),))
        self.assertEqual(rewrite_bag(owned,'od',owner,profiles),direct)
        self.assertEqual(key_rows(direct),key_rows(owned))
        self.assertEqual(banks(direct),banks(owned))
        self.assertEqual(write_machines(direct,()),owned)
        malformed=update(raw,1,OD_MACHINE_OFFSET,(307,1))
        with self.assertRaisesRegex(ValueError,'must already be owned locally'):
            write_machines(malformed,())
    def test_new_native_TM_requires_entitlement_and_exact_inverse(self):
        old=fixture();who=Identity(b'\xbb'*7+b'\xff',0,(9876).to_bytes(4,'little'))
        for tm,move,pp,capacity in [(307,202,10,GIGA_FULL),(297,331,30,BULLET_FULL)]:
            actual=tm_native(old,move,pp)
            with self.assertRaisesRegex(ValueError,'entitlement'):od_restore_fr_starter(old,actual,who)
            with self.assertRaisesRegex(ValueError,'entitlement'):od_restore_fr_starter(old,actual,who,native_tm=(299,))
            reverse=od_restore_fr_starter(old,actual,who,native_tm=(tm,));self.assertEqual(od_project_fr_starter(reverse),actual)
            attack=actual[44:56];fr=starter_pp(attack,'od','fr',15)
            for mode,maximum in capacity.items():
                p=starter_pp(fr,'fr',mode,15);self.assertEqual(p[10],maximum);self.assertEqual(starter_pp(p,mode,'fr',15),fr)
    def test_aerial_ace_native_regional_custody(self):
        from regional_bag import partition,RegionalLedger,depart,project
        from xgba_tardis_shared_transition import rewrite_bag
        raw=update(flash(),1,OD_MACHINE_OFFSET,(328,1))
        raw=update(raw,OD_KEY_SECTION,OD_KEY_OFFSET,(364,1))
        self.assertEqual(native_machines(raw),(('machines',328,1),))
        profiles=load_profiles();od=profiles['talrega'];fr=profiles['firered']
        shared,local=partition(od,native_machines(raw));self.assertEqual(shared,());self.assertEqual(local,(('machines',328,1),))
        ledger=RegionalLedger(shared,(('talrega',local),),'talrega',1)
        foreign=depart(ledger,od,native_machines(raw),1,fr);self.assertEqual(project(foreign,fr)[0].native,());self.assertEqual(project(foreign,fr)[1],())
        back=depart(foreign,fr,(),2,od);self.assertEqual(rewrite_bag(raw,'od',back,profiles),raw)
        with self.assertRaisesRegex(ValueError,'regional TM40'):write_machines(raw,())
        with self.assertRaisesRegex(ValueError,'regional TM40'):write_machines(flash(),((328,1),))
        projected=write_machines(raw,((328,1),(307,1)));self.assertEqual(machine_rows(projected)[:2],((328,1),(307,1)))
        self.assertEqual(write_machines(projected,((328,1),)),raw)
    def test_minun_native_swift_level15_only(self):
        from xgba_tardis_odyssey_shared import expected_pair_stats,validate_pair_mutation
        initial=bytearray(100);struct.pack_into('<II',initial,0,42,17);initial[18:20]=b'\x02\x02'
        struct.pack_into('<H',initial,32,354);struct.pack_into('<I',initial,36,14**3)
        struct.pack_into('<4H',initial,44,98,33,84,268);initial[52:56]=bytes((30,35,30,20));initial[84]=14;initial[85]=255
        actual=bytearray(initial);struct.pack_into('<I',actual,36,15**3);actual[84]=15
        struct.pack_into('<H',actual,50,129);actual[55]=20
        stats=expected_pair_stats(actual);struct.pack_into('<7H',actual,86,stats[0],*stats)
        self.assertEqual(validate_pair_mutation(bytes(initial),bytes(actual)),bytes(actual))
        wrong=bytearray(actual);wrong[55]=21
        with self.assertRaises(ValueError):validate_pair_mutation(bytes(initial),bytes(wrong))
        wrong=bytearray(actual);wrong[84]=14
        with self.assertRaises(ValueError):validate_pair_mutation(bytes(initial),bytes(wrong))
        wrong=bytearray(actual);struct.pack_into('<H',wrong,50,130)
        with self.assertRaises(ValueError):validate_pair_mutation(bytes(initial),bytes(wrong))
if __name__=='__main__':unittest.main()
