"""Small ownership acceptance guards; see separate genuine cartridge replay."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from xgba_native_three_receipt import Ledger


def flash(owner):
    return bytes([owner]).ljust(0x20000,b"\0")


class NativeThreeReceiptTest(unittest.TestCase):
    def test_ownership_and_untouched_campaign(self):
        with tempfile.TemporaryDirectory() as tmp:
            l=Ledger(tmp,lambda name,raw:raw[0])
            initial={"emerald":flash(1),"rocket":flash(0),"hns":flash(0)}
            token=l.publish(None,"initial","emerald",initial,lambda _:None)
            valid_rocket=dict(initial,emerald=flash(0),rocket=flash(1))
            with self.assertRaises(ValueError):
                l.publish(token,"forward","rocket",dict(valid_rocket,hns=flash(0)[:-1]+b"\1"),lambda _:None)
            self.assertEqual(l.current()[0],token)
            with self.assertRaisesRegex(ValueError,"conserve"):
                l.publish(token,"forward","rocket",dict(valid_rocket,emerald=flash(1)),lambda _:None)
            next_token=l.publish(token,"forward","rocket",valid_rocket,lambda _:None)
            after=dict(valid_rocket,rocket=flash(0),hns=flash(1))
            final=l.publish(next_token,"onward","hns",after,lambda _:None)
            self.assertEqual(l.current()[:2],(final,after))
            progressed=dict(after,hns=flash(1)[:-1]+b"\x01")
            for game in ("emerald","rocket"):
                with self.assertRaisesRegex(ValueError,"Inactive original"):
                    l.publish(final,"hns-story","hns",dict(progressed,**{game:flash(0)[:-1]+b"\x01"}),lambda _:None)
            refreshed=l.publish(final,"hns-story","hns",progressed,lambda _:None)
            self.assertEqual(l.current()[:2],(refreshed,progressed))

    def test_native_failure_keeps_previous_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            l=Ledger(tmp,lambda name,raw:raw[0])
            initial={"emerald":flash(1),"rocket":flash(0),"hns":flash(0)}
            token=l.publish(None,"initial","emerald",initial,lambda _:None)
            wanted=dict(initial,emerald=flash(0),rocket=flash(1))
            def fail(_): raise RuntimeError("Failed native cold probe")
            with self.assertRaisesRegex(RuntimeError,"native cold"):
                l.publish(token,"forward","rocket",wanted,fail)
            self.assertEqual(l.current()[:2],(token,initial))


if __name__=="__main__":
    unittest.main()
