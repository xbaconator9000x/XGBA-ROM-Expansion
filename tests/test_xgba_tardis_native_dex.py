import unittest
from xgba_tardis_native_dex import Dex,merge,NATIONAL
from xgba_tardis_shared_dex_transition import ledger
class DexTest(unittest.TestCase):
    def test_union(self):
        a=Dex(frozenset((155,10)),frozenset((155,)))
        b=Dex(frozenset((1,16,4)),frozenset((1,16)))
        self.assertEqual(merge(a,b),Dex(frozenset((1,4,10,16,155)),frozenset((1,16,155))))
    def test_reject(self):
        for d in (Dex(frozenset(),frozenset((1,))),Dex(frozenset((999,)),frozenset())):
            with self.assertRaises(ValueError):merge(d)
        with self.assertRaises(ValueError):ledger({'dex':dict(generation=2,seen=[1],caught=[1])},3)
        with self.assertRaises(ValueError):ledger({'dex':dict(generation=2,seen=[1,1],caught=[1])},2)
if __name__=='__main__':unittest.main()
