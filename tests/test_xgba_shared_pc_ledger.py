import copy,json,os,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_shared_pc_rr_ghost import *
from xgba_shared_pc_live import *

class Peer:
    def __init__(self,flash,ram,fail=None):self.flash=flash;self.ram=ram;self.fail=fail;self.writes=0
    def read_flash(self):return self.flash
    def read_ram(self):return self.ram
    def write_flash(self,data):self.writes+=1;self.flash=data
    def write_changes(self,changes):
        self.writes+=1;r=bytearray(self.ram)
        for j,c in enumerate(changes):
            assert r[c.address-BASE]==c.before;r[c.address-BASE]=c.after
            if self.fail and j==0:self.ram=bytes(r);self.fail=None;return False
        self.ram=bytes(r)

def sample(uid8,tag,n=100):return uid8+bytes([tag])*(n-8)
def fixture(profile,party,boxes=(),gen=1):
    raw=bytearray(b'\xff'*FLASH);store=bytearray(PC_SIZE)
    for i,c in boxes:store[4+i*profile.width:4+(i+1)*profile.width]=c
    off=0
    for k in range(14):
        at=k*4096;n=profile.layout[k][1];buf=bytearray(n)
        if k==1:struct.pack_into('<I',buf,COUNT,len(party));buf[PARTY:PARTY+len(party)*CARD]=b''.join(party)
        if 5<=k<=13:buf[:]=store[off:off+n];off+=n
        raw[at:at+n]=buf;struct.pack_into('<HHII',raw,at+0xff4,k,checksum(buf),0x08012025,gen)
    return bytes(raw)

class Synthetic(unittest.TestCase):
    def setUp(self):
        self.ps={w:Profile(w,RR_LAYOUT if n==58 else FR_LAYOUT,n,30,4+n*30,lambda rom,flash:None) for w,n in [('a',80),('b',58),('c',80)]};self.roms={w:b'' for w in self.ps}
        self.m=[]
        for i,key in enumerate((b'ALPHA123',b'BETA1234')):
            views=tuple(View(w,(sample(key,10*j+i),),sample(key,30+j+i,p.width)) for j,(w,p) in enumerate(self.ps.items()))
            self.m.append(Binding(key.hex(),'a','species-'+str(i),(Revision(0,views[0].parties[0],views),)))
        self.m=tuple(self.m)
        self.a=self.read('a',[(0,0)],[(1,4)]);self.b=self.read('b',[(0,0),(1,0)]);self.c=self.read('c',[(0,0)])
        self.l=initialize('a',(self.a,self.b,self.c),self.m)
    def read(self,w,party,boxes=(),gen=1):
        p=self.ps[w];cards=[self.m[i].revision(0).view(w).parties[v] for i,v in party];box=[(j,self.m[i].revision(0).view(w).boxed) for i,j in boxes]
        return read(p,b'',fixture(p,cards,box,gen))
    def test_three_world_reconcile_and_serialization(self):
        q=stage(self.l,self.a,self.b,self.m,0,self.roms);b=read(self.ps['b'],b'',q.destination_after)
        self.assertEqual(b.boxed[0][0],4);self.assertEqual(len(b.boxed[0][1]),58);self.assertEqual(read(self.ps['a'],b'',q.source_after).boxed,())
        self.assertEqual(load_ledger(json.loads(json.dumps(ledger_doc(q.ledger,self.m))),self.m),q.ledger)
        changed=self.read('b',[(0,0),(1,0)],gen=2);p=stage(q.ledger,changed,self.c,self.m,1,self.roms);self.assertEqual(len(read(self.ps['c'],b'',p.destination_after).party),2);self.assertEqual(p.ledger.generation,2)
        bad=ledger_doc(p.ledger,self.m);bad['owned'][0]['canonical']='00'*100
        with self.assertRaisesRegex(ValueError,'provenance'):load_ledger(bad,self.m)
    def test_explicit_empty_dormant_first_visit(self):
        p=self.ps['b']; empty=fixture(p,[])
        with self.assertRaisesRegex(ValueError,'party count'):read(p,b'',empty)
        reviewed=replace(p,allow_empty_seed=True);b=read(reviewed,b'',empty)
        with self.assertRaisesRegex(ValueError,'canonical party'):initialize('b',(self.a,b),self.m)
        concealed=bytearray(empty);off=4096
        concealed[off+PARTY:off+PARTY+CARD]=self.b.party[0]
        struct.pack_into('<H',concealed,off+0xff6,checksum(concealed[off:off+p.layout[1][1]]))
        with self.assertRaisesRegex(ValueError,'stale occupied'):read(reviewed,b'',bytes(concealed))
        # All the canonical owned records are projected, not just the party.
        l=initialize('a',(self.a,b),self.m)
        out=stage(l,self.a,b,self.m,0,self.roms)
        target=read(reviewed,b'',out.destination_after)
        self.assertEqual(len(target.party),1)
        self.assertEqual(len(target.boxed),1)
        self.assertEqual(out.ledger.active,'b')
        self.assertEqual(load_ledger(ledger_doc(l,self.m),self.m),l)
    def test_native_checkpoint_without_world_switch(self):
        moved=self.read('a',[(0,0),(1,0)],gen=2)
        checkpoint=accept_checkpoint(self.l,moved,self.m,0,b'')
        self.assertEqual((checkpoint.active,checkpoint.generation),('a',1))
        self.assertEqual([x.position.kind for x in checkpoint.owned],['party','party'])
        self.assertEqual(checkpoint.checkpoint('b'),self.l.checkpoint('b'))
        with self.assertRaisesRegex(ValueError,'stale'):accept_checkpoint(checkpoint,self.a,self.m,1,b'')
    def test_refusals(self):
        with self.assertRaisesRegex(ValueError,'stale'):stage(self.l,self.a,self.b,self.m,1,self.roms)
        stale=self.read('b',[(0,0),(1,0)],gen=2)
        with self.assertRaisesRegex(ValueError,'dormant'):stage(self.l,self.a,stale,self.m,0,self.roms)
        lost=self.read('a',[(0,0)],gen=2)
        with self.assertRaisesRegex(ValueError,'acquisition/release'):stage(self.l,lost,self.b,self.m,0,self.roms)
        with self.assertRaisesRegex(ValueError,'duplicate'):self.read('a',[(0,0),(0,0)])
        with self.assertRaisesRegex(ValueError,'duplicate'):self.read('a',[(0,0)],[(0,0)])
        forged=replace(self.a,party=self.b.party)
        with self.assertRaisesRegex(ValueError,'forged'):stage(self.l,forged,self.b,self.m,0,self.roms)
        bad=ledger_doc(self.l,self.m);bad['owned'][1]['position']=bad['owned'][0]['position']
        with self.assertRaisesRegex(ValueError,'duplicate'):load_ledger(bad,self.m)

@unittest.skipUnless(os.getenv('XGBA_R77_RECEIPTS') and os.getenv('XGBA_R77_INPUT'),'private exact native receipts')
class Native(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        d=Path(os.environ['XGBA_R77_RECEIPTS']);p=Path(os.environ['XGBA_R77_INPUT']);r=d/'XGBA-R76-native-boxed-private';g=d/'XGBA-R71-foreign-evolution-private';c.r=r
        c.roms={RR:(p/'rr.gba').read_bytes(),GG:(p/'ghost.gba').read_bytes()};ps=profiles();c.ps=ps
        prior=(d/'XGBA-R73-evolved-return-private/native/rr-normal-evolved.sav').read_bytes();settled=(r/'settled-moved.sav').read_bytes();ghost=(g/'guarded/evolved-normal.sav').read_bytes();final=(r/'ghost-withdrawn-normal.sav').read_bytes();wid=(d/'XGBA-R74-native-pc-private/rr-withdraw/withdrawn-normal.sav').read_bytes()
        c.bs=bindings(prior,settled,ghost,c.roms[RR],c.roms[GG],wid,final);c.source=read(ps[RR],c.roms[RR],settled);c.destination=read(ps[GG],c.roms[GG],ghost);c.ledger=initialize(RR,(c.source,c.destination),c.bs);c.pair=stage(c.ledger,c.source,c.destination,c.bs,0,c.roms);c.final=read(ps[GG],c.roms[GG],final)
        c.sram=(r/'source-start.bin').read_bytes();c.dram=(g/'cold/cold.bin').read_bytes();c.lp=paired_plan(c.pair,c.roms,Aliases(0x0202552c,0x02029314),Aliases(0x02025570,0x02029358),c.sram,c.dram)
    def test_actual_native_receipt_equivalence_and_new_static_return(self):
        self.assertEqual(self.pair.source_after,(self.r/'r76-rr-depart.sav').read_bytes());self.assertEqual(digest(self.pair.destination_after),'6c5428863194f15c4ee029afa0f9d060b885bf3ea5baa66bf84d01b1df6491e2');self.assertEqual((len(self.lp.source.changes),len(self.lp.destination.changes)),(37,248))
        rows=reconcile(self.pair.ledger,self.final,self.bs,1);self.assertEqual([x.position.kind for x in rows],['party','party']);self.assertEqual([x.revision for x in rows],[1,0]);back=stage(self.pair.ledger,self.final,read(self.ps[RR],self.roms[RR],self.pair.source_after),self.bs,1,self.roms)
        self.assertEqual(digest(back.destination_after),'10634cbeba51151aff7ab5ab7799790f070bff7aa1ee474e836082c7d2e2641f');self.assertEqual(len(read(self.ps[RR],self.roms[RR],back.destination_after).party),2)
    def test_private_candidate_export(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/'candidate';manifest=export_candidate(target,self.lp,self.bs)
            self.assertEqual(manifest['files']['source.sav'],digest(self.pair.source_after));self.assertEqual(load_ledger(json.loads((target/'candidate-ledger.json').read_text()),self.bs),self.pair.ledger)
            self.assertEqual((target/'destination.sav').read_bytes(),self.pair.destination_after)
            with self.assertRaises(FileExistsError):export_candidate(target,self.lp,self.bs)
    def test_native_alias_guards_and_composition(self):
        bad=bytearray(self.sram);bad[0x24284+599]^=1
        with self.assertRaisesRegex(ValueError,'stale native'):paired_plan(self.pair,self.roms,Aliases(0x0202552c,0x02029314),Aliases(0x02025570,0x02029358),bad,self.dram)
        with self.assertRaisesRegex(ValueError,'overlapping'):compose(self.lp.source,(Change(0x02024284+599,0,1),))
        extra=Change(0x02000010,self.sram[16],self.sram[16]^1);c=compose(self.lp.source,(extra,));self.assertEqual(len(c.changes),38)
        with self.assertRaisesRegex(ValueError,'outside reviewed scope'):combine(self.lp,self.roms,self.bs,ExternalDelta(self.pair.source_after[:-1]+bytes([self.pair.source_after[-1]^1]),frozenset(),()))
        # Real candidate sector CRC resealed but forbidden PC byte changed.
        raw=bytearray(self.pair.source_after);sec=self.source.sections[5];raw[sec+4]=1;put16(raw,sec+0xff6,checksum(raw[sec:sec+self.source.profile.layout[5][1]]))
        with self.assertRaisesRegex(ValueError,'PC or party'):combine(self.lp,self.roms,self.bs,ExternalDelta(bytes(raw),frozenset({sec+4,sec+0xff6,sec+0xff7}),()))
    def test_live_apply_and_rollback_using_actual_receipt_bytes(self):
        for mode in ('pass','partial','publication','stale'):
            a=Peer(self.source.flash,self.sram);b=Peer(self.destination.flash,self.dram,'partial' if mode=='partial' else None);published=[]
            if mode=='stale':b.ram=bytes([b.ram[0]^1])+b.ram[1:]
            def publish(x):
                if mode=='publication':raise ValueError('publication refused')
                published.append(x)
            if mode=='pass':
                self.assertEqual(commit(self.lp,a,b,publish),self.pair.ledger);self.assertEqual(a.flash,self.pair.source_after);self.assertEqual(b.flash,self.pair.destination_after);self.assertEqual(published,[self.pair.ledger])
            else:
                with self.assertRaises(ValueError):commit(self.lp,a,b,publish)
                self.assertEqual(a.flash,self.source.flash);self.assertEqual(a.ram,self.sram);self.assertEqual(b.flash,self.destination.flash);self.assertFalse(published)
                if mode!='stale':self.assertEqual(b.ram,self.dram)
                else:self.assertEqual(a.writes+b.writes,0)
if __name__=='__main__':unittest.main()
