"""Exact R128 native owner view diagnostic; optional private fixtures."""
import json,os,unittest,zipfile
from pathlib import Path
from xgba_hns_owner_bindings import *
from xgba_shared_pc_rr_ghost import bindings
from xgba_paged_pc import decode,stable

@unittest.skipUnless(os.getenv('XGBA_R128_INPUTS') and os.getenv('XGBA_R128_PAIR') and os.getenv('XGBA_R128_OWNER'),
                     'private staged candidate and native controller receipts required')
class NativeOwnerViews(unittest.TestCase):
    def setUp(self):
        p=Path(os.environ['XGBA_R128_INPUTS']);q=Path(os.environ['XGBA_R128_PAIR'])
        def hist(v,m):
            with zipfile.ZipFile(next(q.glob('XGBA-R'+v+'-*'))) as z:return z.read(m)
        self.bs=bindings(hist('73','native/rr-normal-evolved.sav'),hist('76','settled-moved.sav'),
                         hist('71','guarded/evolved-normal.sav'),(q/'rr-original.gba').read_bytes(),
                         (q/'ghost-original.gba').read_bytes(),hist('74','rr-withdraw/withdrawn-normal.sav'),
                         hist('76','ghost-withdrawn-normal.sav'))
        raw=Path(os.environ['XGBA_R128_OWNER']).read_bytes()
        self.assertEqual(digest(raw),'af70d36c0ddc117ebbfcfa6f5e71c0755b6cb7ac45ca0637c4b7cc7f3dd8c5be')
        self.s=decode(stable(json.loads(raw)['payload']['store']),self.bs)
        self.rom=(p/'hns-foreign-prepared.private.gba').read_bytes()
        self.cards=project_cards(self.rom,self.bs,self.s)
        with zipfile.ZipFile(p/'XGBA-R78-private-HNS-Rowlet.zip') as z:
            self.history=tuple(z.read(n) for n in ('hns-staged.private.sav','hns-native.private.sav',
                'cold-party.private.bin','battle-before.private.bin','battle-turn.private.bin','battle-growl.private.bin'))
        with zipfile.ZipFile(p/'XGBA-R79-HNS-PC-private.zip') as z:self.baseline=z.read('deposit/baseline-normal.sav')
        self.receipts=tuple((p/n).read_bytes() for n in (
            'hns-owner-pc-diagnostic.private.sav','native-pc-live/saved.sav','native-pc-live/stable.sav',
            'native-cold/cold.sav','native-pc-live/saved.bin','native-cold/cold.bin'))
    def test_historical_native_rowlet_and_current_owner(self):
        result=verify_historical_rowlet(self.cards,*self.history)
        self.assertEqual(result['native_species'],1524)
        self.assertEqual(result['native_move'],935)
        self.assertEqual(result['ability'],113)
        self.assertEqual(stage_pc_diagnostic(self.rom,self.baseline,self.cards),self.receipts[0])
    def test_actual_pc_withdraw_save_cold_and_non_destructive_binding_extension(self):
        extended=verify_native_pc_cycle(self.rom,self.bs,self.cards,*self.receipts)
        for a,b in zip(self.bs,extended):
            self.assertEqual((a.identity,a.origin,a.species,a.progression),(b.identity,b.origin,b.species,b.progression))
            self.assertEqual(a.revisions[1:],b.revisions[1:])
            self.assertEqual(a.revision(0).canonical,b.revision(0).canonical)
            self.assertEqual(a.revision(0).views,b.revision(0).views[:-1])
            self.assertEqual(b.revision(0).view(HNS).parties,(self.cards[b.identity],))
            self.assertEqual(b.revision(0).view(HNS).boxed,self.cards[b.identity][:80] if b.identity==ROWLET else None)
            with self.assertRaises(ValueError):b.revision(1).view(HNS)
    def test_refuse_tamper_or_unsupported_revision(self):
        with self.assertRaises(ValueError):project_cards(self.rom[:-1],self.bs,self.s)
        with self.assertRaises(ValueError):project_cards(self.rom,self.bs,replace(self.s,generation=17))
        for i,off in [(0,1),(1,2),(2,3),(3,4),(4,0x34764),(5,0x34764)]:
            x=list(self.receipts);q=bytearray(x[i]);q[off]^=1;x[i]=bytes(q)
            with self.subTest(i=i),self.assertRaises(ValueError):verify_native_pc_cycle(self.rom,self.bs,self.cards,*x)

if __name__=='__main__':unittest.main()
