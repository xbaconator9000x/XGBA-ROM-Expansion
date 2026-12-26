import os,sys,unittest,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_ghost_foreign_battle import *

def mons(p):
    b=p.read_bytes();return tuple(b[0x23be4+i*88:0x23be4+(i+1)*88] for i in range(2))
class NativeBattle(unittest.TestCase):
    def test_refuse_unreviewed(self):
        for fn,args in ((stage_lab,(b'',b'')),(battle_animation,(b'',b'')),(controlled_damage,(b'',)),(changed_party,(b'',b'',b'',b''))):
            with self.assertRaises(ValueError):fn(*args)
    @unittest.skipUnless(os.environ.get('XGBA_R68_INPUT'),'exact private inputs')
    def test_fixture_and_inverse(self):
        p=Path(os.environ['XGBA_R68_INPUT']);d=Path(os.environ['XGBA_R68_RIVAL'])
        ghost=(p/'ghost.gba').read_bytes();rr=(p/'rr.gba').read_bytes()
        old=(p/'rowlet-native.sav').read_bytes();returned=Path(os.environ['XGBA_R68_RETURN']).read_bytes()
        self.assertEqual(digest(stage_lab(old,returned)),LAB_SEED)
        candidate=Path(os.environ['XGBA_R68_CANDIDATE']).read_bytes();stock=Path(os.environ['XGBA_R68_FR']).read_bytes()
        ready=battle_animation(candidate,stock);self.assertEqual(digest(ready),ANIM)
        self.assertTrue(all(x==y or 0x90336c+MOVE*4<=i<0x90336c+(MOVE+1)*4 for i,(x,y) in enumerate(zip(candidate,ready))))
        fix=controlled_damage(ready);self.assertEqual(digest(fix),DAMAGE)
        allowed={0x3c8e60+j*4+k for j in (0,3) for k in (2,3)}
        self.assertTrue(all(x==y or i in allowed for i,(x,y) in enumerate(zip(ready,fix))))
        source=(p/'normal-town.sav').read_bytes();out=changed_party(source,(d/'rival-actual.sav').read_bytes(),ghost,rr)
        self.assertEqual(digest(out),'295527ffc97a909db0a54aa9aebc2d754912d4261f921e0df3326cb45557650c')
        old=partida(source,RR_LAYOUT)[1];new=partida(out,RR_LAYOUT)[1]
        self.assertEqual([u16(q,32) for q in new],[155,252]);self.assertEqual([u32(q,0) for q in new],[u32(old[1],0),u32(old[0],0)])
        self.assertEqual([u32(q,36) for q in new],[186,168]);self.assertEqual(u16(new[0],34),0)
        self.assertEqual(new[0][:32],old[1][:32]);self.assertEqual(new[0][68:80],old[1][68:80])
        self.assertEqual(new[1][:32],old[0][:32]);self.assertEqual(new[1][68:80],old[0][68:80])
    @unittest.skipUnless(os.environ.get('XGBA_R68_RIVAL') and os.environ.get('XGBA_R68_DAMAGE'),'actual private battle frames and RAM')
    def test_native_rival_immunity_item_and_damage(self):
        p=Path(os.environ['XGBA_R68_RIVAL']);d=Path(os.environ['XGBA_R68_DAMAGE'])
        a,o=mons(p/'before-battle.bin');self.assertEqual(u16(a,0),440);self.assertEqual(a[32:35],bytes([66,10,10]))
        self.assertEqual((u16(a,40),u16(a,46),a[36]),(20,52,35))
        aa,oo=mons(p/'tackle.bin');self.assertEqual(aa[36],34);self.assertEqual(u16(oo,40),u16(o,40))
        aa,oo=mons(p/'leer1.bin');self.assertEqual(aa[37],29);self.assertEqual(oo[26],5)
        aa,_=mons(p/'hurt1.bin');self.assertEqual(u16(aa,40),14)
        aa,_=mons(p/'hurt2a.bin');self.assertEqual((u16(aa,40),u16(aa,46)),(9,52))
        aa,_=mons(p/'berry3.bin');self.assertEqual((u16(aa,40),u16(aa,46)),(19,0))
        a,o=mons(d/'before.bin');self.assertEqual((u16(a,0),u16(o,0),u16(o,40)),(440,222,19))
        aa,oo=mons(d/'after-hit.bin');self.assertEqual((aa[36],u16(oo,40)),(34,16))
        aa,oo=mons(d/'after-hit2.bin');self.assertEqual(u16(aa,40),19)
        self.assertIn('PASS FLASH UNCHANGED',(d/'log').read_text())
        native=(p/'rival-actual.sav').read_bytes();self.assertEqual(digest(native),RIVAL_SAVE)
        gen,rows=partida(native,FR_LAYOUT);self.assertEqual(gen,3);c=rows[0];_,_,b=unpack_record(c)
        self.assertEqual((u16(b['G'],0),u16(b['G'],2),u32(b['G'],4),c[84],u16(c,86),u16(c,88)),(440,0,186,6,22,22))
        self.assertEqual(b['A'][8:10],bytes([35,30])) # ordinary story healed PP after fight
        self.assertEqual(digest((p/'route-native.sav').read_bytes()),ROUTE_SAVE)
if __name__=='__main__':unittest.main()
