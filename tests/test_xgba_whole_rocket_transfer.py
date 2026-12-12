"""Unit guards for the bounded host transaction, separate from native LCD acceptance."""
from pathlib import Path
import struct
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import xgba_whole_rocket_transfer as transfer
from xgba_whole_rocket_recovery import recover


def fixture(target, qty, generation=1, map_number=None):
    data=bytearray(b"\xff"*0x20000)
    extent=0xff4 if target else 0xf80
    for sec in range(28 if target else 14):
        a=0x1000*sec
        data[a:a+extent]=bytes(extent)
        if sec==1:
            if target:data[a+4:a+6]=bytes((34,58 if map_number is None else map_number))
            else:struct.pack_into("<H",data,a+0x32,10)
            offset=transfer.TARGET_ITEM_SLOT if target else transfer.SOURCE_ITEM_SLOT
            struct.pack_into("<HH",data,a+offset,28 if qty else 0,qty)
        struct.pack_into("<HHII",data,a+0xff4,sec,transfer.checksum(data[a:a+extent]),transfer.SIGNATURE,generation)
    return bytes(data)



class WholeRocketTest(unittest.TestCase):
    def make(self, root, target):
        source=root/"source.gba";source.write_bytes(b"source build")
        rocket=root/"rocket.gba";rocket.write_bytes(b"exact target build")
        expected=transfer.digest(rocket.read_bytes())
        if target=="bad-rom":rocket.write_bytes(b"different build")
        if target=="missing-rom":rocket.unlink()
        a,b=root/"a.sav",root/"b.sav"
        a.write_bytes(fixture(False,1))
        b.write_bytes(fixture(True,int(target=="occupied"),map_number=1 if target=="wrong-map" else None))
        return source,rocket,a,b,expected

    def test_refuse_without_transaction_or_input_mutation(self):
        for target in ("bad-rom","missing-rom","occupied","wrong-map","no-request"):
            with self.subTest(target=target), tempfile.TemporaryDirectory() as folder:
                root=Path(folder)
                source,rocket,a,b,expected=self.make(root,target)
                before=(a.read_bytes(),b.read_bytes())
                with patch.object(transfer,"TRE_SHA",expected), self.assertRaises(ValueError):
                    transfer.stage(root/"never",source,transfer.digest(source.read_bytes()),a,rocket,b,
                        "" if target=="no-request" else "target_ready=1 request=1 item=28 no_local_warp=1")
                self.assertFalse((root/"never").exists())
                self.assertEqual((a.read_bytes(),b.read_bytes()),before)

    def test_saffron_keeps_warehouse_slot_and_prefix_items(self):
        data=bytearray(fixture(True,0))
        base=0x1000
        data[base+4:base+6]=transfer.SAFFRON
        for k, entry in enumerate(((124,80),(481,1),(79,4))):
            struct.pack_into("<HH",data,base+transfer.TARGET_ITEM_SLOT+4*k,*entry)
        struct.pack_into("<H",data,base+0xff6,transfer.checksum(data[base:base+0xff4]))
        credited=transfer.edit(bytes(data),True,+1)
        self.assertEqual(credited[base+0x4c0:base+0x4cc],data[base+0x4c0:base+0x4cc])
        self.assertEqual(transfer.section(credited,True)[3],1)
        self.assertEqual(transfer.edit(credited,True,-1),bytes(data))
        with self.assertRaises(ValueError):
            transfer.edit(credited,True,+1)

    def test_commit_only_after_next_native_generation(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            source,rocket,a,b,expected=self.make(root,"valid")
            pair=root/"pair"
            with patch.object(transfer,"TRE_SHA",expected):
                pending=transfer.stage(pair,source,transfer.digest(source.read_bytes()),a,rocket,b,
                    "target_ready=1 request=1 item=28 no_local_warp=1")
            self.assertFalse((pair/"CURRENT").exists())
            self.assertEqual(transfer.section((pending/"source.after.private.sav").read_bytes(),False)[3],0)
            self.assertEqual(transfer.section((pending/"rocket.after.private.sav").read_bytes(),True)[3],1)
            with self.assertRaises(ValueError):
                transfer.commit(pending,pending/"rocket.after.private.sav")
            self.assertFalse((pair/"CURRENT").exists())
            candidate=root/"native-resave.sav"
            candidate.write_bytes(fixture(True,1,generation=2))
            transfer.commit(pending,candidate)
            self.assertEqual((pair/"CURRENT").read_text().strip(),pending.name)
            self.assertEqual(recover(pair)[2],(0,1))
            # Files from a terminated later attempt cannot become authoritative.
            orphan=pair/("f"*32);orphan.mkdir()
            (orphan/"accepted.json").write_text("{}")
            self.assertEqual(recover(pair)[2],(0,1))
            receipt=pending/"accepted.json"
            event=json.loads(receipt.read_text())
            event["rocket_after"]="0"*64
            receipt.write_text(json.dumps(event))
            with self.assertRaises(ValueError):
                recover(pair)



if __name__=="__main__":
    unittest.main()
