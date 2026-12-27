import unittest
from test_xgba_tardis_party import specimen
from xgba_tm_acquired_reverse import *
from xgba_item_compatibility import Index

class Reverse(unittest.TestCase):
    ledger=((SEMANTIC,'reusable',1),(SEMANTIC,'single-use',2))
    def test_policy_and_failure_guards(self):
        old=specimen(23);new=expected_learn(old)
        for origin,slot in ((RR_ID,323),(EE_ID,616),(HNS_ID,616)):
            b=Index().refs[(origin,slot)]
            t=begin(self.ledger,4,origin=origin,source_slot=slot,donor_sha=b.donor_sha256,source_pin=b.source_pin)
            got=settle_reverse(t,self.ledger,4,old,new,((616,1),),(),completed=True)
            expected=(self.ledger,((616,1),),5) if t.policy=='reusable' else (((SEMANTIC,'reusable',1),(SEMANTIC,'single-use',1)),(),5)
            self.assertEqual(got,expected)
            self.assertEqual(settle_reverse(t,self.ledger,4,old,old,((616,1),),((616,1),),completed=False),(self.ledger,((616,1),),5))
            for generation,before,after,rows,complete in ((5,old,new,(),True),(4,old,old,(),True),(4,old,new,((616,1),),True),(4,old,new,(),False)):
                with self.assertRaises(ValueError):settle_reverse(t,self.ledger,generation,before,after,((616,1),),rows,completed=complete)
    def test_bad_recipient_and_multiple_physical_rows(self):
        old=specimen();new=expected_learn(old);b=Index().refs[(RR_ID,323)]
        t=begin(self.ledger,4,origin=RR_ID,source_slot=323,donor_sha=b.donor_sha256,source_pin=b.source_pin)
        for r in (((616,2),),((616,1),(617,1))):
            with self.assertRaises(ValueError):settle_reverse(t,self.ledger,4,old,new,r,(),completed=True)
        corrupt=bytearray(old);corrupt[33]^=1
        with self.assertRaises(ValueError):expected_learn(bytes(corrupt))
