import unittest,struct
from xgba_tardis_odyssey_fr_custody import *
from xgba_tardis_shared_transition import Roster,EMPTY,global_ids
from xgba_tardis_fr_custody import split_native,with_local
from xgba_tardis_shared_potion import Identity
from sidecar_pc import PC,SLOTS,page
from test_xgba_tardis_fr_custody import fixture

class OdysseyNativeCustody(unittest.TestCase):
    def test_projection_actual_slot_and_inverse(self):
        raw=fixture();owner=Identity(b'\xbb'*7+b'\xff',0,(9876).to_bytes(4,'little'));p=od_project_fr_starter(raw)
        self.assertEqual(od_fr_starter_id(p),(1234,9876));self.assertEqual(od_restore_fr_starter(raw,p,owner),raw)
        _,_,blocks=unpack_record(raw);self.assertEqual(p[72:76],(int.from_bytes(blocks['M'][4:8],'little')|0x80000000).to_bytes(4,'little'));self.assertEqual(p[32:68],blocks['G']+blocks['A']+blocks['E']);self.assertEqual(p[69],255);self.assertEqual(p[80:],raw[80:])
    def test_mutation_or_wrong_ability_refused(self):
        raw=fixture();owner=Identity(b'\xbb'*7+b'\xff',0,(9876).to_bytes(4,'little'));p=bytearray(od_project_fr_starter(raw));p[75]&=0x7f
        with self.assertRaises(ValueError):od_restore_fr_starter(raw,bytes(p),owner)
        p=bytearray(od_project_fr_starter(raw));p[52]-=1
        with self.assertRaises(ValueError):od_restore_fr_starter(raw,bytes(p),owner)
        with self.assertRaises(ValueError):od_project_fr_starter(raw[:80])
        with self.assertRaises(ValueError):od_restore_fr_starter(raw,od_project_fr_starter(raw),Identity(owner.name,0,b'xxxx'))
    def test_native_pair_remembered_thundershock(self):
        from xgba_tardis_odyssey_shared import validate_pair_mutation,expected_pair_stats
        for species,new,last in ((353,160,86),(354,98,268)):
            initial=bytearray(100);struct.pack_into('<II',initial,0,42,17);initial[18:20]=b'\x02\x02'
            struct.pack_into('<H',initial,32,species);struct.pack_into('<I',initial,36,125)
            struct.pack_into('<4H',initial,44,84,33,270,last);initial[52:56]=bytes((30,35,20,20));initial[84]=5;initial[85]=255
            actual=bytearray(initial);struct.pack_into('<I',actual,36,14**3);actual[84]=14
            struct.pack_into('<4H',actual,44,new,33,84,last);actual[52:56]=bytes((10 if new==160 else 30,35,30,20))
            stats=expected_pair_stats(actual);struct.pack_into('<7H',actual,86,stats[0],*stats)
            self.assertEqual(validate_pair_mutation(bytes(initial),bytes(actual)),bytes(actual))
            wrong=bytearray(actual);wrong[54]=31
            with self.assertRaises(ValueError):validate_pair_mutation(bytes(initial),bytes(wrong))
            wrong=bytearray(actual);struct.pack_into('<H',wrong,48,85)
            with self.assertRaises(ValueError):validate_pair_mutation(bytes(initial),bytes(wrong))

    def test_sole_custody_projection(self):
        raw=fixture();owner=Identity(b'\xbb'*7+b'\xff',0,(9876).to_bytes(4,'little'));r=Roster((raw,),(EMPTY,)*420);common,c=split_native(r,None,owner);self.assertEqual(common.party,());od=with_local(common,c,mode='od');self.assertEqual(od.party,(od_project_fr_starter(raw),));r2,c2=split_native(od,c,owner,mode='od');self.assertEqual(r2,common);self.assertEqual(c,c2)
        self.assertEqual(page(PC((),(EMPTY,)*SLOTS,'od',1),0).native.party,())

if __name__=='__main__':unittest.main()
