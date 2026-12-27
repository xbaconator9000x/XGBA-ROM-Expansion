import sys
from pathlib import Path
import struct
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tm_acquired_policy import *
from xgba_item_compatibility import HNS_ID,EE_ID,FR_ID,RR_ID

class AcquiredPolicy(unittest.TestCase):
    ledger=((SEMANTIC,'reusable',1),(SEMANTIC,'single-use',2))
    def ticket(self,origin=HNS_ID,slot=616):
        b=Index().refs[(origin,slot)]
        return begin(self.ledger,4,origin=origin,source_slot=slot,donor_sha=b.donor_sha256,source_pin=b.source_pin)
    def setUp(self):
        r=bytearray(100);struct.pack_into('<H',r,32,155);struct.pack_into('<4H',r,44,33,43,0,0)
        r[41]=70;r[52:56]=bytes((35,30,35,35));self.before=bytes(r)
        r[41]+=1;struct.pack_into('<H',r,48,53);r[54]=15;self.after=bytes(r)
    def settlement(self,t,**kwargs):
        params=dict(ticket=t,ledger=self.ledger,generation=4,before_card=self.before,after_card=self.after,
                    before_row=PHYSICAL,after_row=PHYSICAL,completed=True)
        params.update(kwargs);return settle(**params)
    def test_consume_exact_acquired_class(self):
        for origin,slot in [(HNS_ID,616),(EE_ID,616),(FR_ID,323)]:
            self.assertEqual(self.settlement(self.ticket(origin,slot)),(((SEMANTIC,'reusable',1),(SEMANTIC,'single-use',1)),EMPTY,5))
    def test_reusable_preserves_both(self):
        self.assertEqual(self.settlement(self.ticket(RR_ID,323)),(self.ledger,PHYSICAL,5))
    def test_cancel_unchanged(self):
        self.assertEqual(self.settlement(self.ticket(),after_card=self.before,completed=False),(self.ledger,PHYSICAL,5))
    def test_incompatible_or_failed_cannot_debit(self):
        for r in (self.before,self.after[:55]+b'\xff'+self.after[56:]):
            with self.assertRaises(ValueError):self.settlement(self.ticket(),after_card=r)
        with self.assertRaises(ValueError):self.settlement(self.ticket(),completed=False)
    def test_stale_replay_and_ledger_changes(self):
        t=self.ticket()
        for k in (dict(generation=5),dict(ledger=((SEMANTIC,'single-use',1),)),dict(after_row=EMPTY)):
            with self.assertRaises(ValueError):self.settlement(t,**k)
    def test_forged_origin_and_mapping(self):
        b=Index().refs[(HNS_ID,616)]
        for k in (dict(origin=RR_ID),dict(source_slot=323),dict(donor_sha='0'*64),dict(source_pin='0'*40)):
            args=dict(origin=HNS_ID,source_slot=616,donor_sha=b.donor_sha256,source_pin=b.source_pin)
            args.update(k)
            with self.assertRaises(ValueError):begin(self.ledger,4,**args)
    def test_unowned_and_duplicates(self):
        b=Index().refs[(HNS_ID,616)]
        for rows in ((),self.ledger+self.ledger):
            with self.assertRaises(ValueError):begin(rows,4,origin=HNS_ID,source_slot=616,donor_sha=b.donor_sha256,source_pin=b.source_pin)

if __name__=='__main__':unittest.main()
