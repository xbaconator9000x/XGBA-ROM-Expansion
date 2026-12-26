"""Source/target proof gates for the exact foreign Cyndaquil summary fixture."""
import os,sys,unittest,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_ghost_foreign_cyndaquil import *

class ForeignCyndaquil(unittest.TestCase):
    def test_unreviewed_inputs_refuse(self):
        with self.assertRaises(ValueError):source_pages(b'')
        with self.assertRaises(ValueError):bind(b'',b'',Path('not-read'))
        with self.assertRaises(ValueError):project(b'',b'',b'',Path('not-read'))

    @unittest.skipUnless(os.environ.get('XGBA_R67_PRIVATE') and os.environ.get('XGBA_R67_INPUT'),'exact private native inputs')
    def test_native_table_prefixes_and_two_card_projection(self):
        d=Path(os.environ['XGBA_R67_PRIVATE']);i=Path(os.environ['XGBA_R67_INPUT'])
        ghost=(i/'ghost.gba').read_bytes();prepared=(d/'ghost-town.gba').read_bytes();rr=(i/'rr.gba').read_bytes()
        mf=Path(os.environ['XGBA_R67_CATALOG'])/'manifest.json';target=bind(ghost,prepared,mf)
        self.assertEqual(digest(target),'d927cc661dfe1aae8f2a0831b7d632797700e9ad4a6be2177d25056cbf01f4a5')
        for table,width,count in [(0x245ee0,11,412),(0x254784,28,412),(0x2350ac,8,440),(0x23654c,8,440),(0x23730c,8,440),(0x2380cc,8,440),(0x2349cc,4,440),(0x235e6c,4,440),(0x3d37a0,4,440),(0x3d3e80,1,440),(0x259754,40,412),(0x25d7b4,4,412)]:
            refs=references(ghost,table);new=u32(target,refs[0])-BASE
            self.assertGreaterEqual(new,FREE)
            self.assertTrue(all(u32(target,p)==BASE+new for p in refs))
            self.assertEqual(target[new:new+width*count],ghost[table:table+width*count])
            self.assertEqual(target[table:table+width*count],ghost[table:table+width*count])
        self.assertEqual(target[0x3db028+139*44:0x3db028+140*44],ghost[0x3db028+139*44:0x3db028+140*44])
        self.assertEqual(target[0x900000+33*12:0x900000+34*12],ghost[0x900000+33*12:0x900000+34*12])
        self.assertEqual(target[0x3db028+ITEM*44+18:0x3db028+ITEM*44+20],bytes([1,10]))
        self.assertEqual(target[0x901800+MOVE*13:0x901800+MOVE*13+7],enc('Tackle'))
        g=(d/'ghost-town.sav').read_bytes();r=(i/'normal-town.sav').read_bytes()
        result=project(g,r,ghost,mf)
        self.assertEqual(digest(result),'85eac04e5e33d267b4babdfba5f45ab59b2a4aea7cde6bd9257c48dd3a0651a2')
        gcards=partida(result,FR_LAYOUT)[1];rcards=partida(r,RR_LAYOUT)[1]
        self.assertEqual(gcards[0],partida(g,FR_LAYOUT)[1][0])
        raw=rcards[1];pid,ot,blocks=unpack_record(gcards[1]);self.assertEqual((pid,ot),(u32(raw,0),u32(raw,4)))
        self.assertEqual(u16(blocks['G'],0),SLOT);self.assertEqual(u16(blocks['G'],2),ITEM)
        self.assertEqual(u32(blocks['G'],4),135);self.assertEqual(u32(raw,36),134)
        self.assertEqual(struct.unpack_from('<4H',blocks['A']),(MOVE,43,0,0));self.assertEqual(blocks['A'][8:12],bytes([35,30,0,0]))
        self.assertEqual(blocks['E'],raw[56:68]);self.assertEqual(blocks['M'][4:],raw[72:80]);self.assertEqual(gcards[1][80:],raw[80:])
        self.assertEqual(gcards[1][:28],raw[:28])

    @unittest.skipUnless(os.environ.get('XGBA_R67_NATIVE'),'native summary/roundtrip evidence')
    def test_actual_native_summary_flash(self):
        p=Path(os.environ['XGBA_R67_NATIVE']);self.assertIn('PASS FLASH UNCHANGED',(p/'log').read_text())
        for n in ('party.ppm','summary.ppm','stats.ppm','moves.ppm'):
            self.assertTrue((p/n).read_bytes().startswith(b'P6\n240 160\n255\n'))

    @unittest.skipUnless(os.environ.get('XGBA_R67_ROUNDTRIP') and os.environ.get('XGBA_R67_COLD') and os.environ.get('XGBA_R67_PRIVATE') and os.environ.get('XGBA_R67_INPUT'),'actual native roundtrip and cold receipts')
    def test_actual_native_return_normal_save_cold(self):
        n=Path(os.environ['XGBA_R67_ROUNDTRIP']);c=Path(os.environ['XGBA_R67_COLD']);d=Path(os.environ['XGBA_R67_PRIVATE'])
        before=(d/'candidate4.sav').read_bytes();raw=(n/'ghost-normal.sav').read_bytes()
        g,s=checked_sections(raw,FR_LAYOUT);prior,ps=checked_sections(before,FR_LAYOUT);q=s[1];pq=ps[1]
        self.assertEqual((prior,g),(1,2));self.assertEqual(raw[q:q+6],bytes.fromhex('19000e000300'))
        self.assertEqual(raw[q+0x38:q+0x100],before[pq+0x38:pq+0x100])
        self.assertEqual(digest(raw),'8ca1eea453bc85f1cd6db132a3000012d2e68b163dc8e71948a3908f60830fe9')
        self.assertEqual((n/'retained-rr.sav').read_bytes(),(Path(os.environ['XGBA_R67_INPUT'])/'normal-town.sav').read_bytes())
        mem=(c/'native.bin').read_bytes();cards=raw[q+0x38:q+0x100]
        self.assertEqual(mem[0x24029],2);self.assertEqual(mem[0x24284:0x2434c],cards)
        self.assertEqual(mem[0x255a8:0x25670],cards)
        self.assertIn('PASS FLASH UNCHANGED',(c/'log').read_text())
        log=(n/'log').read_text()
        self.assertIn('PASS FULL TWO-CARD LIVE GHOST RETURN PROJECTION',log)
        self.assertIn('PASS NATIVE REVERSE WALK-OUT',log)
        self.assertEqual(log.count('PASS FULL NATIVE RETURN PARTY ALIASES'),2)
        self.assertIn('Ghost ordinary native two-card Save',log)
        for a,b in [('party.ppm','returned-party.ppm'),('summary.ppm','returned-summary.ppm'),('stats.ppm','returned-stats.ppm'),('moves.ppm','returned-moves.ppm')]:
            self.assertEqual((c/a).read_bytes(),(n/b).read_bytes())

if __name__=='__main__':unittest.main()
