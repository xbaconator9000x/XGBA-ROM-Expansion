"""Both actual mounted-native joint transactions, no public/private inputs bundled."""
import json,os,re,sys,tempfile,unittest
from dataclasses import replace
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_shared_pc_bag import *
from xgba_shared_pc_rr_ghost import profiles,bindings,RR,GG
from xgba_shared_pc_ledger import read,observe
from xgba_shared_pc_live import apply_bytes
from xgba_tardis_pair_bag_live import parse_snapshot,live_read

class Basic(unittest.TestCase):
    def test_bad_joint_document(self):
        for x in ({},[],{'schema':SCHEMA,'pc':{},'bag':{}}):
            with self.assertRaises(ValueError):decode(x,())

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R78_RECEIPTS','XGBA_R78_INPUT','XGBA_R78_FORWARD','XGBA_R78_REVERSE')),'exact mounted private joint receipts')
class Native(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        base=Path(os.environ['XGBA_R78_RECEIPTS']);p=Path(os.environ['XGBA_R78_INPUT']);r=base/'XGBA-R76-native-boxed-private';g=base/'XGBA-R71-foreign-evolution-private';c.ps=profiles();c.roms={RR:(p/'rr.gba').read_bytes(),GG:(p/'ghost.gba').read_bytes()}
        prior=(base/'XGBA-R73-evolved-return-private/native/rr-normal-evolved.sav').read_bytes();settled=(r/'settled-moved.sav').read_bytes();ghost=(g/'guarded/evolved-normal.sav').read_bytes();final=(r/'ghost-withdrawn-normal.sav').read_bytes();wid=(base/'XGBA-R74-native-pc-private/rr-withdraw/withdrawn-normal.sav').read_bytes();c.bs=bindings(prior,settled,ghost,c.roms[RR],c.roms[GG],wid,final)
        c.forward={RR:settled,GG:ghost};c.reverse={RR:(r/'r76-rr-depart.sav').read_bytes(),GG:(r/'ghost-boxed-normal.sav').read_bytes()}
    def make(self,reverse=False):
        files=self.reverse if reverse else self.forward;src,dst=(GG,RR) if reverse else (RR,GG);p=Path(os.environ['XGBA_R78_REVERSE' if reverse else 'XGBA_R78_FORWARD']);snaps={w:read(self.ps[w],self.roms[w],files[w]) for w in files};state=seed(src,(snaps[src],snaps[dst]),self.bs,self.roms);snap={RR:(p/'rr-before.bin').read_bytes(),GG:(p/'gg-before.bin').read_bytes()};m=re.search(r'RR PC=([0-9a-f]+) GG PC=([0-9a-f]+)',(p/'run.log').read_text());ptr=dict(zip((RR,GG),(int(x,16) for x in m.groups())))
        plan=stage_joint(state,snaps[src],snaps[dst],self.bs,self.roms,snap[src],snap[dst],ptr[src],ptr[dst],generation=0)
        return p,state,snaps,snap,ptr,plan,src,dst
    def test_both_native_directions_and_one_publication(self):
        for reverse in (False,True):
            with self.subTest(reverse=reverse):
                p,state,old,snap,ptr,plan,src,dst=self.make(reverse);q=plan.transfer.pair;expected=(76,39) if reverse else (37,250)
                self.assertEqual((len(plan.transfer.source.changes),len(plan.transfer.destination.changes)),expected)
                self.assertEqual(plan.candidate.pc.generation,1);self.assertEqual(plan.candidate.bag.active,dst);self.assertEqual(plan.candidate.bag.shared,(('item:POKE_BALL','single-use',10),) if reverse else ())
                self.assertEqual(dict(plan.candidate.bag.buckets)[GG],(('key',68,1),));self.assertEqual(decode(json.loads((p/'joint-published.json').read_text()),self.bs),plan.candidate);self.assertEqual((p/'joint-published.json').read_bytes(),(p/'joint-ledger.json').read_bytes())
                for w,lp,raw,packet in ((src,plan.transfer.source,q.source_after,plan.native_packets()[0]),(dst,plan.transfer.destination,q.destination_after,plan.native_packets()[1])):
                    tag='rr' if w==RR else 'gg';self.assertEqual((p/f'{tag}-after.sav').read_bytes(),raw);self.assertEqual((p/f'{tag}.plan').read_bytes(),packet)
                    before=parse_snapshot(snap[w]);after_bytes=(p/f'{tag}-after.bin').read_bytes();after=live_read(w,self.roms[w],raw,after_bytes)[0];self.assertEqual(after.ram,apply_bytes(lp,before.ram));self.assertEqual(after.flash_sha,digest(raw));self.assertEqual(after.mounted_rom,before.mounted_rom);self.assertEqual((after.sb1,after.sb2,after.callbacks),(before.sb1,before.sb2,before.callbacks))
                    projected=read(self.ps[w],self.roms[w],raw);self.assertEqual(after.ram[ptr[w]-0x02000000:ptr[w]-0x02000000+33744],projected.storage);b=projected.sections[1];self.assertEqual(after.ram[0x24284:0x24284+600],raw[b+0x38:b+0x38+600]);self.assertEqual(after.ram[after.sb1-0x02000000+0x34:after.sb1-0x02000000+0x38+600],raw[b+0x34:b+0x38+600]);self.assertEqual(len(projected.boxed),0 if w==src else 1)
                    if w==dst:self.assertEqual(projected.boxed[0][0],1);self.assertEqual(observe(projected,self.bs,plan.candidate.pc.owned),plan.candidate.pc.owned)
                log=(p/'run.log').read_text();self.assertIn('PASS JOINT STALE TARGET REJECTED BEFORE SOURCE WRITE',log);self.assertIn('PASS JOINT PARTIAL TARGET FAILURE RESTORED BOTH FULL NATIVE SNAPSHOTS',log);self.assertIn('PASS JOINT PUBLICATION REFUSAL RESTORED BOTH FULL NATIVE SNAPSHOTS',log);self.assertIn('PASS JOINT NATIVE TWO PEER APPLY AND ONE PUBLICATION',log)
                self.assertEqual(region(dst).capture(self.roms[dst],q.destination_after)[0],plan.candidate.bag.shared)
    def test_stale_bag_pc_and_generation_refusal(self):
        p,state,old,snap,ptr,plan,src,dst=self.make(True)
        def call(snapshots=snap,st=state,dp=ptr[dst]):return stage_joint(st,old[src],old[dst],self.bs,self.roms,snapshots[src],snapshots[dst],ptr[src],dp,generation=0)
        bad=bytearray(snap[dst]);bad[84+0x3c354+2]^=1
        with self.assertRaises(ValueError):call({**snap,dst:bytes(bad)})
        bad=bytearray(snap[src]);bad[84+ptr[src]-0x02000000+33333]^=1
        with self.assertRaises(ValueError):call({**snap,src:bytes(bad)})
        with self.assertRaisesRegex(ValueError,'generation'):call(st=replace(state,bag=replace(state.bag,generation=1)))
        with self.assertRaises(ValueError):call(dp=ptr[dst]+4)
        bad=bytearray(snap[src]);bad[4]^=1
        with self.assertRaises(ValueError):call({**snap,src:bytes(bad)})
    def test_private_export_no_partial_ledger_overwrite(self):
        p,state,old,snap,ptr,plan,src,dst=self.make(True)
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/'staged';m=export_joint_candidate(target,plan,self.bs);self.assertEqual(m['files']['destination.sav'],digest(plan.transfer.pair.destination_after));self.assertEqual(decode(json.loads((target/'joint-ledger.json').read_text()),self.bs),plan.candidate)
            with self.assertRaises(FileExistsError):export_joint_candidate(target,plan,self.bs)
if __name__=='__main__':unittest.main()
