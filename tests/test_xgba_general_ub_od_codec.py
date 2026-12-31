"""Native diagnostic candidate projections and every expanded pocket alias."""
import os,unittest
from pathlib import Path
from xgba_general_ub_od_codec import *
from xgba_general_fr_codec import read_fr
from xgba_tardis_ub_fr_custody import ub_project_fr_starter
from xgba_shared_pc_ledger import Binding,Revision,View
from xgba_tardis_shared_transition import read_roster
from regional_bag import RegionalLedger

@unittest.skipUnless(os.getenv('XGBA_UB_OD_MANIFEST'),'exact diagnostic owner-private receipts required')
class UbOdNative(unittest.TestCase):
    def test_group(self):
        import json
        m=json.loads(Path(os.environ['XGBA_UB_OD_MANIFEST']).read_text());r=Path(m['root'])
        fr=Path(m['fr_donor']).read_bytes();fr2=Path(m['fr_second']).read_bytes();h=read_roster(Path(m['hns_return']).read_bytes(),'hns').party[0];b=read_fr(fr,fr2).snapshot.party[0]
        for w,short,wanted,expected_saved,expected_cold in (
            ('unbound','ub',(('item:POTION','single-use',6),),'785a30b54762f729f72e10131561a3e1694756085ba201dd33c2f7fe8e6c1cf7','863ffafd9504447d3473e012ea8660d0722436424b435bd8e7c3c832eb2de0dc'),
            ('odyssey','od',(('tm:GIGA_DRAIN','reusable',1),),'63a7a6fa116820a0111f3da601bfa73ed03b5cfb403916cd398f9530cccd0f0a','42e239d7147ceb62e106c033ee6d4c733a5440b90175c0c0166d75a6edda7535')):
            donor=Path(m[w]).read_bytes();raw=(r/(short+'-diag.sav')).read_bytes();n=read(w,donor,raw);origin=sha256(raw).hexdigest();_,local=capture(w,donor,raw);ledger=RegionalLedger(wanted,((w,local),),w,1)
            with self.assertRaises(ValueError):rewrite_shared(w,donor,raw,ledger,expected_sha='bad',expected_save_generation=1)
            with self.assertRaises(ValueError):rewrite_shared(w,donor,raw,RegionalLedger(wanted,((w,()),),w,1),expected_sha=origin,expected_save_generation=1)
            a=rewrite_shared(w,donor,raw,ledger,expected_sha=origin,expected_save_generation=1,compact_shared=True)
            self.assertEqual(a,(r/(short+'-candidate.sav')).read_bytes())
            c=n.party[0] if w=='unbound' else n.party[2];cb=Binding(uid(h),'heart-soul','diagnostic-reviewed-cyndaquil',(Revision(0,h,(View('heart-soul',(h,),h[:80]),View(w,(c,),None if w=='unbound' else c[:80]))),))
            if w=='unbound':
                u=ub_project_fr_starter(b);bindings=(cb,Binding(uid(b),'fire-red','diagnostic-reviewed-bulbasaur',(Revision(0,b,(View('fire-red',(b,),b[:80]),View(w,(u,),None))),)))
                rows=(Owned(uid(c),0,Position('party',0)),Owned(uid(b),0,Position('party',1)))
                # No 58-byte view for these specific cards: do not guess.
                with self.assertRaises(ValueError):rewrite_bound_pc(w,donor,a,(rows[1],Owned(uid(c),0,Position('box',0))),bindings,expected_sha=sha256(a).hexdigest(),expected_save_generation=1,expected_binding_sha=binding_pin(bindings))
            else:
                bindings=(cb,);rows=(Owned(uid(c),0,Position('box',0)),)
                # Native local Plusle and Minun cannot be overwritten.
                with self.assertRaises(ValueError):rewrite_bound_pc(w,donor,a,(Owned(uid(c),0,Position('party',0)),),bindings,expected_sha=sha256(a).hexdigest(),expected_save_generation=1,expected_binding_sha=binding_pin(bindings))
            with self.assertRaises(ValueError):rewrite_bound_pc(w,donor,a,rows,bindings,expected_sha=sha256(a).hexdigest(),expected_save_generation=1,expected_binding_sha='bad')
            z=rewrite_bound_pc(w,donor,a,rows,bindings,expected_sha=sha256(a).hexdigest(),expected_save_generation=1,expected_binding_sha=binding_pin(bindings));self.assertEqual(sha256(z).hexdigest(),expected_saved);q=read(w,donor,z)
            cold=(r/(short+'-general-roster-cold.bin')).read_bytes();self.assertEqual(sha256(cold).hexdigest(),expected_cold);self.assertEqual(cold[0x48000:0x68000],z)
            self.assertEqual(cold[0x24029],len(q.party));self.assertEqual(cold[0x24284:0x24284+100*len(q.party)],b''.join(q.party))
            pc=struct.unpack_from('<I',cold,0x45010)[0]-0x02000000;layout=ub.LAYOUT if w=='unbound' else od.LAYOUT;s=dict(q.banks);storage=b''.join(z[s[i]:s[i]+layout[i][1]] for i in range(5,14));self.assertEqual(cold[pc:pc+len(storage)],storage)
            pointers=tuple((a,count) for p,a,count in ub.POCKETS) if w=='unbound' else tuple(struct.iter_unpack('<II',cold[0x3988c:0x3988c+40]))
            for (p,rows),(addr,count) in zip(q.pockets,pointers):
                self.assertEqual(len(rows),count);self.assertEqual(tuple(struct.iter_unpack('<HH',cold[addr-0x02000000:addr-0x02000000+count*4])),rows,p)
            self.assertEqual(capture(w,donor,z),(wanted,local));self.assertEqual((r/(short+'-diag.sav')).read_bytes(),raw)
if __name__=='__main__':unittest.main()
