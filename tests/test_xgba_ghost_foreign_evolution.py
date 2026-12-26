"""Private exact origin and native evolution receipt checks."""
import os, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_ghost_foreign_evolution import *

CANDIDATE='3b0acc493b636339a664fed478161e5af60a5009c83cc6bcc2a17e62c74540a4'
SEED='880856e4facb2a22ef1f21900a91d797d3757adebd738c9ede581e9642b37157'
RESULT='135effa77fb0a76c6490e62f520439961b5dca8715252c743087e4cc6c596543'

class Evolution(unittest.TestCase):
    def test_unreviewed_inputs_refuse(self):
        for fn,args in ((origin_evolution,(b'',)),(evolution_pages,(b'',)),(bind_evolution,(b'',b'',None)),(stage_threshold,(b'',b''))):
            with self.assertRaises(ValueError):fn(*args)

    @unittest.skipUnless(os.environ.get('XGBA_R71_INPUT'),'exact private donors and resource catalogue')
    def test_source_profile_and_native_table_extension(self):
        p=Path(os.environ['XGBA_R71_INPUT']); g=(p/'ghost.gba').read_bytes();r=(p/'rr.gba').read_bytes();base=(p/'ghost-bound.gba').read_bytes()
        edge=json.loads(origin_evolution(r));self.assertEqual(edge['source_edges'],[[4,16,156,0]])
        out=bind_evolution(g,base,p/'evolutioncat'/'manifest.json')
        self.assertEqual(digest(out),CANDIDATE)
        for off,width,count in ((0x245ee0,11,441),(0x254784,28,441),(0x2350ac,8,441),(0x23654c,8,441),(0x23730c,8,441),(0x2380cc,8,441),(0x2349cc,4,441),(0x235e6c,4,441),(0x3d37a0,4,441),(0x3d3e80,1,441),(0x259754,40,440),(0x25d7b4,4,441)):
            refs=references(g,off);old=u32(base,refs[0])-BASE;new=u32(out,refs[0])-BASE
            self.assertEqual(out[new:new+width*count],base[old:old+width*count])
            self.assertEqual(out[old:old+width*441],base[old:old+width*441])
        evo=u32(out,references(g,0x259754)[0])-BASE
        self.assertEqual(struct.unpack_from('<4H',out,evo+440*40),(4,16,441,0))
        self.assertEqual(out[evo+441*40:evo+442*40],bytes(40))
        self.assertEqual(out[0xced7e:0xced86],struct.pack('<4H',0x89a0,0x0841,0x29dc,0xd00b))
        self.assertEqual(out[0x1fc0000:0x1fd0000],base[0x1fc0000:0x1fd0000])

    @unittest.skipUnless(os.environ.get('XGBA_R71_RECEIPT') and os.environ.get('XGBA_R71_INPUT'),'exact native receipt')
    def test_native_evolution_and_dex_guard(self):
        p=Path(os.environ['XGBA_R71_RECEIPT']);i=Path(os.environ['XGBA_R71_INPUT']);s=(i/'evolution-seed2.sav').read_bytes();a=(p/'evolved-normal.sav').read_bytes()
        self.assertEqual(digest(s),SEED);self.assertEqual(digest(a),RESULT)
        sg,ss=checked_sections(s,FR_LAYOUT);ag,sa=checked_sections(a,FR_LAYOUT)
        self.assertEqual((sg,ag),(3,4))
        old=s[ss[1]+0x38:ss[1]+0x9c];now=a[sa[1]+0x38:sa[1]+0x9c]
        pid,ot,x=unpack_record(old);p2,o2,y=unpack_record(now)
        self.assertEqual((pid,ot),(p2,o2))
        self.assertEqual((u16(x['G'],0),u32(x['G'],4),old[84]),(440,2534,15))
        self.assertEqual((u16(y['G'],0),u32(y['G'],4),now[84],u16(now,86),u16(now,88)),(441,2535,16,48,48))
        self.assertEqual(y['G'][9]-x['G'][9],5)
        self.assertEqual((x['A'],x['E'],x['M']),(y['A'],y['E'],y['M']))
        self.assertEqual(s[ss[1]+0x9c:ss[1]+0x100],a[sa[1]+0x9c:sa[1]+0x100])
        self.assertEqual(s[ss[0]+0x18:ss[0]+0x90],a[sa[0]+0x18:sa[0]+0x90])
        for k,off in ((1,0x61c),(4,0xbbc)):self.assertEqual(s[ss[k]+off],a[sa[k]+off])
        self.assertEqual(u16(a,sa[1]+0x3b8),68);self.assertEqual(u16(a,sa[1]+0x3ba)^u16(a,sa[0]+0xf20),1)
        self.assertIn('native Flash SHA256='+RESULT,(p/'log').read_text())
        for f in ('candy-party','level-result','evo-start','evolution-result','summary','stats','moves'):
            self.assertTrue((p/f'{f}.ppm').read_bytes().startswith(b'P6\n'))
        if os.environ.get('XGBA_R71_UNGUARDED'):
            u=(Path(os.environ['XGBA_R71_UNGUARDED'])/'evolved-normal.sav').read_bytes()
            _,su=checked_sections(u,FR_LAYOUT)
            diffs=[(k,j) for k in range(14) for j in range(FR_LAYOUT[k][1]) if u[su[k]+j]!=a[sa[k]+j]]
            self.assertEqual(diffs,[(0,0x4c),(0,0x80),(1,0x61c),(4,0xbbc)])
            self.assertTrue(all(u[su[k]+j]^a[sa[k]+j]==128 for k,j in diffs))

    @unittest.skipUnless(os.environ.get('XGBA_R71_COLD') and os.environ.get('XGBA_R71_RECEIPT'),'exact private cold Continue witness')
    def test_cold_continue(self):
        p=Path(os.environ['XGBA_R71_RECEIPT']);c=Path(os.environ['XGBA_R71_COLD'])
        s=(p/'evolved-normal.sav').read_bytes();_,q=checked_sections(s,FR_LAYOUT);a=s[q[1]+0x38:q[1]+0x100]
        b=(c/'cold.bin').read_bytes()
        self.assertEqual(b[0x24284:0x24284+200],a);self.assertEqual(b[0x25570+0x38:0x25570+0x38+200],a)
        for n in ('summary','stats','moves'):self.assertEqual((p/f'{n}.ppm').read_bytes(),(c/f'{n}.ppm').read_bytes())
        self.assertEqual((c/'log').read_text().count('PASS FLASH UNCHANGED'),2)
if __name__=='__main__':unittest.main()
