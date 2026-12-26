"""Actual native RR/ Ghost PC receipt and exact scoped custody checks."""
import os,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_foreign_rowlet_pc import *

PROJECTED='6c5428863194f15c4ee029afa0f9d060b885bf3ea5baa66bf84d01b1df6491e2'
GHOST_NORMAL='560195da8521709f7af4f958b02d3ece793b3ac3492b7ffcc0bf603d9af7f824'

def available(*keys):return all(os.environ.get(k) for k in keys)
def files(key):return Path(os.environ[key])
def saved(key,name):return (files(key)/name).read_bytes()
class ForeignPC(unittest.TestCase):
    def test_unreviewed_input_refused(self):
        with self.assertRaises(ValueError):encode_reviewed_rr_box(b'')
        for fn in (capture_custody,project_origin_box):
            with self.assertRaises(ValueError):fn(b'',b'',b'',b'',b'')

    @unittest.skipUnless(available('XGBA_R74_INPUT','XGBA_R74_PRIOR','XGBA_R74_GHOST_PRIOR','XGBA_R74_DEPOSIT','XGBA_R74_MOVE'),'exact native inputs')
    def test_box_and_origin_projection(self):
        old=files('XGBA_R74_PRIOR').read_bytes(); gg=files('XGBA_R74_GHOST_PRIOR').read_bytes();p=files('XGBA_R74_INPUT')
        g=(p/'ghost.gba').read_bytes();r=(p/'rr.gba').read_bytes()
        deposited=saved('XGBA_R74_DEPOSIT','deposited-normal.sav');moved=saved('XGBA_R74_MOVE','moved-normal.sav')
        self.assertEqual(digest(deposited),R74_DEPOSIT);self.assertEqual(digest(moved),R74_MOVE)
        a=capture_custody(old,deposited,gg,g,r);b=capture_custody(old,moved,gg,g,r)
        self.assertEqual(a['canonical_id'],CANON);self.assertEqual((a['box'],a['slot'],b['box'],b['slot']),(0,0,0,1))
        self.assertEqual(a['rr_box_record'],b['rr_box_record']);self.assertEqual(a['origin_record'],b['origin_record'])
        self.assertEqual((b['origin_xp'],b['destination_xp']),(169,168))
        out,c=project_origin_box(old,moved,gg,g,r)
        self.assertEqual(c,b);self.assertEqual(digest(out),PROJECTED)
        _,ss,_=storage(gg,FR_LAYOUT);_,_,st=storage(out,FR_LAYOUT)
        self.assertEqual(st[84:164],bytes.fromhex(b['origin_record'])[:80])
        self.assertFalse(any(st[4:84]));self.assertFalse(any(st[164:4+420*80]))
        self.assertEqual(partida(out,FR_LAYOUT)[1],partida(gg,FR_LAYOUT)[1][:1])
        allowed=set(range(ss[1]+0x34,ss[1]+0x38))|set(range(ss[1]+0x9c,ss[1]+0x100))|set(range(ss[5]+84,ss[5]+164))
        allowed|={ss[k]+0xff6+j for k in (1,5) for j in range(2)}
        self.assertTrue(all(i in allowed for i,(x,y) in enumerate(zip(out,gg)) if x!=y))
        # Actual native in-memory box placement and independent cold readback.
        rrbase=0x29314
        q=bytes.fromhex(b['rr_box_record'])
        self.assertEqual(saved('XGBA_R74_DEPOSIT','deposited.bin')[rrbase+4:rrbase+4+58],q)
        self.assertEqual(saved('XGBA_R74_MOVE','cold-start.bin')[rrbase+4:rrbase+4+58],q)
        self.assertEqual(saved('XGBA_R74_MOVE','slot2.bin')[rrbase+4:rrbase+4+58],bytes(58))
        self.assertEqual(saved('XGBA_R74_MOVE','slot2.bin')[rrbase+4+58:rrbase+4+116],q)

    @unittest.skipUnless(available('XGBA_R74_PRIOR','XGBA_R74_MOVE','XGBA_R74_WITHDRAW','XGBA_R74_RR_COLD'),'actual native RR withdrawal')
    def test_rr_withdraw_and_cold(self):
        old=files('XGBA_R74_PRIOR').read_bytes();_,rows=partida(old,RR_LAYOUT)
        moved=saved('XGBA_R74_MOVE','moved-normal.sav');gen,_,st=storage(moved,RR_LAYOUT)
        self.assertEqual(gen,7)
        b=saved('XGBA_R74_WITHDRAW','cold-box2.bin')
        self.assertEqual(b[0x29314:0x29314+33744],st)
        actual=saved('XGBA_R74_WITHDRAW','withdrawn-normal.sav');self.assertEqual(digest(actual),R74_WITHDRAW)
        gen,r=partida(actual,RR_LAYOUT);self.assertEqual(gen,8);self.assertEqual(r[0],rows[0])
        # Native BoxMonToMon fills the two unused-move PP bytes and sets an
        # opaque native flag. Actual learned moves and every meaningful
        # identity/stat/custody field are otherwise identical.
        self.assertEqual([(i,x,y) for i,(x,y) in enumerate(zip(rows[1],r[1])) if x!=y],[(54,0,35),(55,0,35),(79,0,128)])
        _,_,st=storage(actual,RR_LAYOUT);_,_,original=storage(old,RR_LAYOUT);self.assertEqual(st,original)
        cold=saved('XGBA_R74_RR_COLD','cold-withdrawn.bin');al=b''.join(r)
        self.assertEqual(cold[0x24284:0x24284+200],al);self.assertEqual(cold[0x2552c+0x38:0x2552c+0x38+200],al)
        self.assertEqual(cold[0x29314:0x29314+33744],st)
        for name in ('summary','stats','moves'):
            self.assertEqual(saved('XGBA_R74_WITHDRAW','rowlet-'+name+'.ppm'),saved('XGBA_R74_RR_COLD',name+'.ppm'))
        self.assertEqual((files('XGBA_R74_RR_COLD')/'log').read_text().count('PASS FLASH UNCHANGED'),2)

    @unittest.skipUnless(available('XGBA_R74_GHOST_PRIOR','XGBA_R74_GHOST_PROJECTED','XGBA_R74_GHOST','XGBA_R74_GHOST_COLD'),'actual Ghost projected native PC withdrawal')
    def test_ghost_box_read_and_restore(self):
        prior=files('XGBA_R74_GHOST_PRIOR').read_bytes();_,r=partida(prior,FR_LAYOUT)
        proj=files('XGBA_R74_GHOST_PROJECTED').read_bytes();self.assertEqual(digest(proj),PROJECTED)
        _,s,st=storage(proj,FR_LAYOUT);cold=saved('XGBA_R74_GHOST','ghost-cold.bin')
        self.assertEqual(cold[0x29358:0x29358+33744],st)
        self.assertEqual(cold[0x24284:0x24284+100],r[0]);self.assertEqual(cold[0x25570+0x38:0x25570+0x9c],r[0])
        native=saved('XGBA_R74_GHOST','ghost-withdrawn.bin')
        self.assertEqual(native[0x242e8:0x242e8+100],r[1]);self.assertEqual(native[0x29390+84:0x29390+164],bytes(80))
        n=saved('XGBA_R74_GHOST','ghost-withdrawn-normal.sav');self.assertEqual(digest(n),GHOST_NORMAL)
        gen,now=partida(n,FR_LAYOUT);self.assertEqual(gen,5);self.assertEqual(now[1],r[1])
        # Genuine walking/encounter escape gave Quilava +2 friendship, nothing else.
        p1,p2,oldb=unpack_record(r[0]);q1,q2,newb=unpack_record(now[0]);self.assertEqual((p1,p2),(q1,q2))
        self.assertEqual(newb['G'][9],oldb['G'][9]+2)
        oldb['G']=oldb['G'][:9]+newb['G'][9:10]+oldb['G'][10:];self.assertEqual(newb,oldb)
        self.assertEqual(now[0][80:],r[0][80:])
        _,_,st=storage(n,FR_LAYOUT);self.assertFalse(any(st[4:4+420*80]))
        b=saved('XGBA_R74_GHOST_COLD','cold.bin');cards=b''.join(now)
        self.assertEqual(b[0x24284:0x24284+200],cards);self.assertEqual(b[0x25574+0x38:0x25574+0x38+200],cards)
        self.assertEqual(b[0x2935c:0x2935c+33744],st)
        for name in ('summary','stats','moves'):
            self.assertEqual(saved('XGBA_R74_GHOST','ghost-'+name+'.ppm'),saved('XGBA_R74_GHOST_COLD',name+'.ppm'))
        self.assertEqual((files('XGBA_R74_GHOST_COLD')/'log').read_text().count('PASS FLASH UNCHANGED'),2)
if __name__=='__main__':unittest.main()
