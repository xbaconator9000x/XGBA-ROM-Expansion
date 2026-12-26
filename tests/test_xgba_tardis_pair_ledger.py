"""Exact private witnesses and forged-native/ledger failure cases."""
import copy,json,os,struct,subprocess,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_pair_ledger import *

FIX=Path(os.environ.get('XGBA_PAIR_FIXTURES','/not-provided'))
def witness(pattern):return next(FIX.glob(pattern)).read_bytes()
class PairLedger(unittest.TestCase):
    def test_invalid_bootstrap_and_unknown_routes(self):
        with self.assertRaises(ValueError): initialize(bytes(131072),bytes(131072))
        with self.assertRaises(ValueError): stage(None,GG,RR,0,b'',b'')
        with self.assertRaises(ValueError): stage({'schema':SCHEMA},GG,'firered',0,b'',b'')

    @unittest.skipUnless(FIX.exists(),'exact private native witnesses')
    def test_reusable_bridge_and_roundtrip(self):
        g=witness('R67-foreign/*/ghost-normal.sav');r=witness('R65-Private/normal-town.sav')
        later=witness('R68-native/*/rival-actual.sav')
        actual=witness('R68-native/r68-rr-projected.sav')
        rr_saved=witness('R69-private/resident/rr-normal-postbattle.sav')
        ledger=initialize(g,r)
        # Exercise the same executable bridge protocol as the common host.
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            for n,v in [('source',later),('target',r),('state',json.dumps(ledger).encode())]:
                (d/n).write_bytes(v)
            script=Path(__file__).resolve().parents[1]/'tools/xgba_tardis_shared_transition.py'
            args=[sys.executable,str(script),str(d/'state'),GG,RR,'0',str(d/'source'),str(d/'target'),str(d/'projected'),str(d/'candidate')]
            p=subprocess.run(args,capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr);self.assertEqual((d/'projected').read_bytes(),actual)
            nextdoc=json.loads((d/'candidate').read_bytes())
            nextg,nextdoc2=stage(nextdoc,RR,GG,1,rr_saved,later)
            self.assertEqual(nextg,later)
            self.assertEqual(nextdoc2['generation'],2)
            a=nextdoc2['entries']
            for e in a.values():
                c=bytes.fromhex(e['canonical']);v=values(c,e['origin'])
                self.assertEqual(v['xp'],169 if e['origin']==GG else 186)
                self.assertFalse(v['held'])
                self.assertEqual(ident(c),ident(bytes.fromhex(e['anchors'][e['origin']])))
            # A genuinely later ordinary native Route1 save, with a new
            # friendship delta (not an exact-hash whitelist), also stages.
            route=witness('R68-native/*/route-native.sav')
            r3,nextdoc3=stage(nextdoc2,GG,RR,2,route,rr_saved)
            self.assertEqual(nextdoc3['active'],RR)
            self.assertEqual(next(iter(records(r3,RR)[1].values()))[41],55)

    @unittest.skipUnless(FIX.exists(),'exact private native witnesses')
    def test_attacks_refuse_without_mutation(self):
        g=witness('R67-foreign/*/ghost-normal.sav');r=witness('R65-Private/normal-town.sav')
        later=witness('R68-native/*/rival-actual.sav')
        d=initialize(g,r)
        before=json.dumps(d,sort_keys=True)
        for args in ((GG,RR,1,later,r),(RR,GG,0,r,g),(GG,RR,0,later,r[:-1])):
            with self.assertRaises(ValueError):stage(d,*args)
        for field in ('anchors','canonical'):
            bad=copy.deepcopy(d);entry=next(iter(bad['entries'].values()))
            if field=='anchors':entry[field][GG]='00'*100
            else:entry[field]='00'*100
            with self.assertRaises(ValueError):stage(bad,GG,RR,0,later,r)
        _,sections=checked_sections(later,FR_LAYOUT);off=sections[1]
        def forged(record):
            v=bytearray(later);v[off+0x38:off+0x9c]=record
            put16(v,off+0xff6,checksum(v[off:off+FR_LAYOUT[1][1]]));return bytes(v)
        rec=later[off+0x38:off+0x9c]
        b=mon(rec,GG);bad=bytearray(b['G']);put16(bad,0,155)
        with self.assertRaises(ValueError):stage(d,GG,RR,0,forged(pack_record(rec[:32],{**b,'G':bad},rec[80:])),r)
        badtail=bytearray(rec[80:]);put16(badtail,10,500)
        with self.assertRaises(ValueError):stage(d,GG,RR,0,forged(rec[:80]+badtail),r)
        nextRR,d2=stage(d,GG,RR,0,later,r)
        rr_saved=witness('R69-private/resident/rr-normal-postbattle.sav')
        _,sec=checked_sections(rr_saved,RR_LAYOUT);off=sec[1]
        dup=bytearray(rr_saved);dup[off+0x9c:off+0x100]=dup[off+0x38:off+0x9c]
        put16(dup,off+0xff6,checksum(dup[off:off+RR_LAYOUT[1][1]]))
        with self.assertRaises(ValueError):stage(d2,RR,GG,1,bytes(dup),later)
        revived=bytearray(rr_saved);put16(revived,off+0x38+34,139)
        put16(revived,off+0xff6,checksum(revived[off:off+RR_LAYOUT[1][1]]))
        with self.assertRaises(ValueError):stage(d2,RR,GG,1,bytes(revived),later)
        self.assertEqual(json.dumps(d,sort_keys=True),before)

if __name__=='__main__':unittest.main()
