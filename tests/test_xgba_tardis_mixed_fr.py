"""Exact three-world resident topology; private inputs and receipts optional."""
import copy, json, os, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_mixed_fr import *

FIX=Path(os.environ.get('XGBA_PAIR_FIXTURES','/not-provided'))
FR_SEED_PATH=os.environ.get('XGBA_MIXED_FR_SEED')
RECEIPT=Path(os.environ.get('XGBA_MIXED_RECEIPT','/not-provided'))
def witness(pattern):return next(FIX.glob(pattern)).read_bytes()
class MixedFR(unittest.TestCase):
    def test_wrong_owner_rejected(self):
        with self.assertRaises(ValueError):mixed_stage(None,GG,FR,1,b'',b'')
    @unittest.skipUnless(FIX.exists() and FR_SEED_PATH,'private exact bootstrap')
    def test_stages_and_custody(self):
        ghost=witness('R67-foreign/*/ghost-normal.sav')
        rr=witness('R65-Private/normal-town.sav')
        later=witness('R68-native/*/rival-actual.sav')
        fr=Path(FR_SEED_PATH).read_bytes()
        prepared,doc=initialize_mixed(ghost,rr,fr,later,1)
        self.assertIsNone(doc['custody']);before=copy.deepcopy(doc)
        projected,d2=mixed_stage(doc,GG,RR,1,later,rr)
        self.assertEqual(digest(projected),RR_PROGRESS)
        self.assertEqual(doc,before)
        result,d3=mixed_stage(d2,RR,FR,2,projected,prepared)
        self.assertEqual(result,prepared)
        custody=d3['custody'];e=d3['pair']['entries'][custody['identity']]
        self.assertEqual(e['origin'],GG)
        self.assertEqual(custody['record_sha256'],digest(bytes.fromhex(e['canonical'])))
        self.assertEqual(len(partida(result,FR_LAYOUT)[1]),1)
        self.assertEqual(len(d3['pair']['entries']),2)
        for bad_args in ((FR,RR,2,result,projected),(FR,GG,3,result,later),(FR,RR,3,result,projected[:-1])):
            with self.assertRaises(ValueError):mixed_stage(d3,*bad_args)
        corrupt=copy.deepcopy(d3);corrupt['custody']['record_sha256']='0'*64
        with self.assertRaises(ValueError):mixed_stage(corrupt,FR,RR,3,result,projected)
        rr_return,d4=mixed_stage(d3,FR,RR,3,result,projected)
        self.assertEqual(rr_return,projected);self.assertIsNone(d4['custody'])
        self.assertEqual(d4['pair']['entries'],d2['pair']['entries'])
        self.assertEqual(d4['pair']['generation'],4)
        ghost_return,d5=mixed_stage(d4,RR,GG,4,rr_return,later)
        self.assertEqual(ghost_return,later)
        self.assertEqual(len(records(ghost_return,GG)[1]),2)
    @unittest.skipUnless(RECEIPT.exists(),'private continuous native host receipt')
    def test_actual_mixed_native(self):
        log=(RECEIPT/'log').read_text()
        self.assertIn('TRANSFER ghost-grey radical-red generation=1',log)
        self.assertIn('TRANSFER radical-red firered generation=2',log)
        self.assertIn('Ghost Rowlet held in explicit non-playable custody',log)
        self.assertNotIn('REFUSED',log)
        self.assertNotIn('TARDIS:',log)
        self.assertGreaterEqual(log.count('RESIDENT WARP native walk-out complete'),2)
        self.assertTrue((RECEIPT/'fr-party.ppm').read_bytes().startswith(b'P6\n'))
        fr=(RECEIPT/'fr-arrival.sav').read_bytes();rr=(RECEIPT/'rr-native.sav').read_bytes()
        self.assertEqual(len(partida(fr,FR_LAYOUT)[1]),1)
        self.assertEqual(partida(fr,FR_LAYOUT)[1][0],fr_card(partida(rr,RR_LAYOUT)[1][0]))
        if 'TRANSFER firered radical-red generation=3' in log:
            self.assertEqual((RECEIPT/'rr-restored.sav').read_bytes(),rr)

if __name__=='__main__':unittest.main()
