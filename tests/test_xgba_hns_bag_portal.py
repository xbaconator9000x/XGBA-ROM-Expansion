"""R129 exact native diagnostic H&S source and six-pocket bag receipts."""
import os,ctypes,subprocess,tempfile,struct,unittest
from pathlib import Path
from dataclasses import replace
from xgba_tardis_hns_bag import *
from xgba_hns_prepared_portal import verify_diagnostic_request,PORTAL_CANDIDATE
from regional_bag import RegionalLedger
from xgba_tardis_rr_bag import PROFILE as RR_PROFILE
from xgba_tardis_ghost_bag import PROFILE as GG_PROFILE

@unittest.skipUnless(os.getenv('XGBA_R129_ROOT') and os.getenv('XGBA_R129_HNS_DONOR'),'private exact native H&S source receipts')
class NativeHns(unittest.TestCase):
    def setUp(self):
        self.root=Path(os.environ['XGBA_R129_ROOT'])
        self.rom=Path(os.environ['XGBA_R129_HNS_DONOR']).read_bytes()
        self.mounted=(self.root/'r128-inputs/hns-foreign-prepared.private.gba').read_bytes()
        self.portal=(self.root/'r129-prepared-portal.private.gba').read_bytes()
        self.bag=tuple((self.root/n).read_bytes() for n in ('r129-bag-native/before.bin',
            'r129-bag-native/saved.bin','r129-bag-native/stable.bin','r129-bag-cold/cold.bin'))
        self.menu=(self.root/'r129-bag-native/menu.bin').read_bytes()
        self.approach=(self.root/'r129-portal-live/approach.bin').read_bytes()
        self.boarded=(self.root/'r129-portal-live/request.bin').read_bytes()
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        p=Path(self.t.name);src=p/'guard.c';lib=p/'guard.so'
        src.write_text('#include "xgba_hns_bag_guard.h"\nbool guard(const uint8_t*a,const uint8_t*b,size_t n){return xgba_hns_bag_guard(a,b,n);}')
        root=Path(__file__).resolve().parents[1]
        subprocess.run(['cc','-std=c11','-Werror','-Wno-unused-function','-shared','-fPIC','-I',str(root/'integration/mgba'),str(src),'-o',str(lib)],check=True)
        self.guard=ctypes.CDLL(str(lib)).guard;self.guard.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_size_t];self.guard.restype=ctypes.c_bool
    def flash(self,s):return s[RAM+IWRAM:RAM+IWRAM+FLASH]
    def projection(self,s,ledger):
        f,changes=live_plan(self.rom,self.mounted,self.flash(s),s,ledger)
        out=bytearray(s);out[RAM+IWRAM:RAM+IWRAM+FLASH]=f
        for c in changes:
            self.assertEqual(out[c.address-BASE],c.before);out[c.address-BASE]=c.after
        self.assertTrue(self.guard(s,bytes(out),len(s)))
        live_aliases(self.rom,self.mounted,f,bytes(out))
        return bytes(out)
    def test_actual_native_potion_and_cold_key_custody(self):
        out=verify_native_potion(self.rom,self.mounted,*self.bag)
        self.assertEqual(out.shared,());self.assertEqual(out.buckets,((HNS,(('key',461,1),('key',874,1))),))
        with self.assertRaises(ValueError):live_aliases(self.rom,self.mounted,self.flash(self.menu),self.menu)
    def test_actual_native_field_projection_and_independent_c_refusal(self):
        s=self.bag[0];f=self.flash(s);local=capture(self.rom,f)[1]
        ledger=RegionalLedger((('item:POKE_BALL','single-use',10),('item:POTION','single-use',2)),((HNS,local),),HNS,16)
        out=self.projection(s,ledger)
        self.assertEqual(capture(self.rom,self.flash(out)),(ledger.shared,local))
        for at in (0x100,0x6dd0,RAM+0x5bd8,RAM+0x41d8,RAM+IWRAM+0x100,len(s)-1):
            bad=bytearray(out);bad[at]^=1
            self.assertFalse(self.guard(s,bytes(bad),len(s)))
        wrong=replace(ledger,buckets=((HNS,(('key',461,1),)),))
        with self.assertRaises(ValueError):live_plan(self.rom,self.mounted,f,s,wrong)
    def test_compacted_shared_stack_preserves_local_tm_and_key(self):
        # Authored private native-layout fixture, not observed acquisition.
        s=bytearray(self.bag[0]);f=bytearray(self.flash(s));g,sec,sk,_=slots(self.rom,f)
        sb1,_,_,lk=live_aliases(self.rom,self.mounted,bytes(f),bytes(s))
        def row(name,j,i,q):
            off=FIELDS[name][0]+4*j;sid=1+off//3968;at=sec[sid]+off%3968
            struct.pack_into('<HH',f,at,i,q^sk);struct.pack_into('<HH',s,sb1-BASE+off,i,q^lk)
            put16(f,sec[sid]+0xff6,checksum(f[sec[sid]:sec[sid]+EXPECTED_TABLE[sid][1]]))
        row('balls',0,1,10);row('balls',1,5,2);row('machines',0,616,1)
        s[RAM+IWRAM:RAM+IWRAM+FLASH]=f;s=bytes(s);shared,local=capture(self.rom,f)
        self.assertIn(('machines',616,1),local);self.assertIn(('balls',5,2),local)
        ledger=RegionalLedger((('item:POTION','single-use',1),),((HNS,local),),HNS,16)
        out=self.projection(s,ledger)
        self.assertEqual(capture(self.rom,self.flash(out)),(ledger.shared,local))
        departed=stage_depart(self.rom,self.flash(out),ledger,16,RR_PROFILE)
        self.assertEqual(departed.active,'radical-red');self.assertEqual(dict(departed.buckets)[HNS],local)
        self.assertEqual(project(departed,RR_PROFILE)[0].native,((13,1),))
        self.assertEqual(project(departed,GG_PROFILE)[0].native,())
    def test_authentic_native_portal_request_and_tamper_refusal(self):
        kwargs=dict(route=3,generation=1,source_sha=PORTAL_CANDIDATE,inside=True,consumed_once=True)
        r=verify_diagnostic_request(self.portal,self.approach,self.boarded,**kwargs)
        self.assertEqual((r['source'],r['target'],r['generation']),(7,3,1))
        for field,value in [('route',6),('generation',2),('inside',False),('consumed_once',False)]:
            with self.assertRaises(ValueError):verify_diagnostic_request(self.portal,self.approach,self.boarded,**(kwargs|{field:value}))
        for off in (0x1782,0x1d10,RAM+0x5bd8,RAM+IWRAM+0x100):
            bad=bytearray(self.boarded);bad[off]^=1
            with self.assertRaises(ValueError):verify_diagnostic_request(self.portal,self.approach,bytes(bad),**kwargs)

if __name__=='__main__':unittest.main()
