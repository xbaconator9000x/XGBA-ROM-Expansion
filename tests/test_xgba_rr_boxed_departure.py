"""Exact paired source removal + destination projection and resident receipts."""
import os,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_rr_boxed_departure import *

SOURCE_OUT='813659e6a9aa3986ba5c8066a1245b65d896ebc87a88f90c689bfb73e4317108'
TARGET_OUT='6c5428863194f15c4ee029afa0f9d060b885bf3ea5baa66bf84d01b1df6491e2'
BOXED='2032e92991ad54bb38fbf16d9d0ebf68b7b228c59565a7757c59220745e036c7'
WITHDRAWN='7cfffa5ef5e38d2ecae63263587e848fa1378bfdbaa19abf7034f0913b006152'
KEYS=('XGBA_R76_PRIOR','XGBA_R76_SETTLED','XGBA_R76_GHOST','XGBA_R76_INPUT','XGBA_R76_RECEIPTS')
class BoxedDeparture(unittest.TestCase):
    def test_refuse_unreviewed(self):
        with self.assertRaises(ValueError):stage_pair(b'',b'',b'',b'',b'')
    @unittest.skipUnless(all(os.getenv(k) for k in KEYS),'native private receipts only')
    def test_exact_native_transaction(self):
        p,s,g,i,d=map(lambda k:Path(os.environ[k]),KEYS)
        before=p.read_bytes();source=s.read_bytes();ghost=g.read_bytes();rr=(i/'rr.gba').read_bytes();origin=(i/'ghost.gba').read_bytes()
        departed,target,c=stage_pair(before,source,ghost,origin,rr)
        self.assertEqual((digest(departed),digest(target)),(SOURCE_OUT,TARGET_OUT));self.assertTrue(c['source_slot_cleared']);self.assertEqual(c['active_world'],'ghost-grey')
        _,ss,pre=storage(source,RR_LAYOUT);_,_,post=storage(departed,RR_LAYOUT)
        self.assertEqual(pre[62:120],bytes.fromhex(c['rr_box_record']));self.assertEqual(post[62:120],bytes(58));self.assertEqual(pre[:62]+pre[120:],post[:62]+post[120:]);self.assertEqual(partida(source,RR_LAYOUT),partida(departed,RR_LAYOUT))
        allowed=set(range(ss[5]+62,ss[5]+120))|{ss[5]+0xff6,ss[5]+0xff7};self.assertTrue(all(j in allowed for j,(a,b) in enumerate(zip(source,departed)) if a!=b))
        log=(d/'run.log').read_text();self.assertIn('PASS NATIVE BOXED MOVE',log);self.assertIn('PASS NATIVE BOXED TARDIS WALK-OUT no initialization/Continue after request',log);self.assertIn('PASS source absent/suspended and exact Ghost boxed live/Flash',log)
        for stem,sha in [('boxed',BOXED),('withdrawn',WITHDRAWN)]:
            a=(d/f'ghost-{stem}-normal.sav').read_bytes();b=(d/f'ghost-{stem}-stable.sav').read_bytes();self.assertEqual(a,b);self.assertEqual(digest(a),sha)
        boxed=(d/'ghost-boxed-normal.sav').read_bytes();withdrawn=(d/'ghost-withdrawn-normal.sav').read_bytes();self.assertEqual(partida(boxed,FR_LAYOUT)[0],5);self.assertEqual(partida(withdrawn,FR_LAYOUT)[0],6)
        self.assertEqual(storage(boxed,FR_LAYOUT)[2],storage(target,FR_LAYOUT)[2]);self.assertEqual(partida(boxed,FR_LAYOUT)[1],partida(target,FR_LAYOUT)[1])
        self.assertEqual(partida(withdrawn,FR_LAYOUT)[1][1],bytes.fromhex(c['origin_record']));self.assertFalse(any(storage(withdrawn,FR_LAYOUT)[2][4:4+420*80]))
        ram=(d/'final-saved.bin').read_bytes();self.assertEqual(ram[0x24284:0x24284+200],b''.join(partida(withdrawn,FR_LAYOUT)[1]));self.assertEqual(ram[0x25550+0x38:0x25550+0x38+200],b''.join(partida(withdrawn,FR_LAYOUT)[1]))
        self.assertEqual(log.count('Ghost ordinary boxed Save SHA256='+BOXED),2);self.assertEqual(log.count('Ghost ordinary withdrawn Save SHA256='+WITHDRAWN),2)
        if os.getenv('XGBA_R76_COLD'):
            cold_dir=Path(os.environ['XGBA_R76_COLD']);cold=(cold_dir/'cold.bin').read_bytes();cards=b''.join(partida(withdrawn,FR_LAYOUT)[1]);self.assertEqual(cold[0x24284:0x24284+200],cards);self.assertEqual(cold[0x2557c+0x38:0x2557c+0x38+200],cards);self.assertEqual(cold[0x29364:0x29364+33744],storage(withdrawn,FR_LAYOUT)[2])
            for name in ('summary','stats','moves'):self.assertEqual((cold_dir/f'{name}.ppm').read_bytes(),(d/f'ghost-{name}-real.ppm').read_bytes())
            self.assertEqual((cold_dir/'run.log').read_text().count('PASS FLASH UNCHANGED'),2)
if __name__=='__main__':unittest.main()
