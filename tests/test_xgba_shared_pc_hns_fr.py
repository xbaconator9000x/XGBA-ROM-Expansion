import os,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_shared_pc_hns_fr import *

class Geometry(unittest.TestCase):
    def test_profiles_and_aliases(self):
        p=profiles()
        self.assertEqual((p[HNS].slots,p[HNS].width,p[HNS].storage_size,p[HNS].party_offset,p[HNS].count_width),(420,80,34144,0x23c,1))
        self.assertEqual(p[FR].storage_size,33744)
        self.assertEqual(hns_aliases(0x020124e4,0x02009f04).ranges()[-1],(0x02009f04,34144))
        with self.assertRaises(ValueError):hns_aliases(0x020124e4,0x020124e4)

@unittest.skipUnless(os.getenv('XGBA_R79_RECEIPTS') and os.getenv('XGBA_R79_ROM'),'private exact native H&S receipts')
class Native(unittest.TestCase):
    def setUp(self):
        d=Path(os.environ['XGBA_R79_RECEIPTS']);r=d/'deposit';w=d/'withdraw';c=d/'cold'
        self.rom=Path(os.environ['XGBA_R79_ROM']).read_bytes()
        self.raw=tuple(x.read_bytes() for x in (r/'baseline-normal.sav',r/'deposited-normal.sav',w/'withdrawn-normal.sav'))
        self.obs={k:(p.read_bytes(),a,b) for k,(p,a,b) in {
            'baseline':(r/'baseline.bin',0x020124e4,0x02009f04),'deposited':(r/'deposited-saved.bin',0x020124d8,0x02009ef8),
            'deposit-cold':(w/'cold.bin',0x020124b8,0x02009ed8),'withdrawn':(w/'withdrawn-saved.bin',0x020124b0,0x02009ed0),
            'withdraw-cold':(c/'cold.bin',0x020124b8,0x02009ed8)}.items()}
        self.assertEqual(self.raw[0],(r/'baseline-stable.sav').read_bytes())
        self.assertEqual(self.raw[1],(r/'deposited-stable.sav').read_bytes())
        self.assertEqual(self.raw[2],(w/'withdrawn-stable.sav').read_bytes())
    def test_actual_native_cycle_and_reversible_export(self):
        result=verify_native_cycle(self.rom,*self.raw,self.obs)
        self.assertEqual((result['generations'],result['origin_uid'],result['slot']),((7,8,9),'3aa9c76262c01e66',0))
        self.assertTrue(result['exact_roundtrip'])
    def test_refuse_bad_rom_fusion_and_live_alias(self):
        snap=read(profiles()[HNS],self.rom,self.raw[1])
        with self.assertRaisesRegex(ValueError,'executable'):read(profiles()[HNS],b'',self.raw[1])
        raw=bytearray(self.raw[1]);p=snap.sections[13];raw[p+2000]=1;put16(raw,p+0xff6,checksum(raw[p:p+2400]))
        with self.assertRaisesRegex(ValueError,'fusion'):read(profiles()[HNS],self.rom,bytes(raw))
        ram,a,b=self.obs['deposit-cold']
        with self.assertRaisesRegex(ValueError,'stale native'):plan(snap,snap,hns_aliases(a,b),ram)
        altered=bytearray(ram);altered[b-BASE+4]^=1;obs={**self.obs,'deposit-cold':(bytes(altered),a,b)}
        with self.assertRaisesRegex(ValueError,'scratch'):verify_native_cycle(self.rom,*self.raw,obs)
