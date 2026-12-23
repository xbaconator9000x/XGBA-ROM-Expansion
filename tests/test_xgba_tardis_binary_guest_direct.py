import hashlib,struct,unittest
from pathlib import Path
import os
from xgba_tardis_binary_guest_direct import build,request,PROFILES,FREE,PTRS
from xgba_tardis_direct_routes import choices
B=0x08000000
class DirectGuest(unittest.TestCase):
    def test_no_current_campaign_and_other_ids_once(self):
        for current in (3,5,6):
            self.assertEqual([i for i,_ in choices(current)], [i for i in range(1,8) if i!=current])
    def test_fails_closed_unpinned_inputs(self):
        for game in PROFILES:
            with self.assertRaises(ValueError):build(b'wrong rom',game,b'bad routine')
    @unittest.skipUnless(os.environ.get('GHOST_FIXTURE') and os.environ.get('RR_FIXTURE') and os.environ.get('ARM_BIN'),'local private developer cartridge inputs required')
    def test_exact_deltas_preserve_all_stock_rows(self):
        toolchain=Path(os.environ['ARM_BIN'])
        for game,env,pin in (
            ('ghost-grey','GHOST_FIXTURE','c710a0880e0a541eb664f9e098ac8698743b96f76db0875490c4415664857c19'),
            ('radical-red','RR_FIXTURE','4b4390c126e2806a1d69e4f428b45794e048bec27dac31e21308eb97c0118feb')):
            current,_,table,rows,_=PROFILES[game]
            s=Path(os.environ[env]).read_bytes()
            out=build(s,game,request(toolchain,current))
            self.assertEqual(hashlib.sha256(out).hexdigest(),pin)
            u=lambda x,a:struct.unpack_from('<I',x,a)[0]-B
            remap=u(out,PTRS[0]);self.assertEqual(u(out,PTRS[1]),remap)
            self.assertEqual(s[table:table+rows*8],out[remap:remap+rows*8])
            self.assertEqual(out[remap+rows*8+4],7)
            e=u(s,0x35061c);obj=u(s,e+4)+(s[e]-1)*24+16
            for a,z in sorted([(0,min(PTRS)),(PTRS[0]+4,PTRS[1]),(PTRS[1]+4,obj),(obj+4,FREE)]):
                self.assertEqual(s[a:z],out[a:z])

    @unittest.skipUnless(os.environ.get('ODYSSEY_FIXTURE') and os.environ.get('ARM_BIN'),'local private Odyssey fixture required')
    def test_exact_odyssey_menu_delta_preserves_stock_rows(self):
        current,_,table,rows,_=PROFILES['odyssey']
        s=Path(os.environ['ODYSSEY_FIXTURE']).read_bytes()
        out=build(s,'odyssey',request(Path(os.environ['ARM_BIN']),current))
        self.assertEqual(hashlib.sha256(out).hexdigest(),'cf763fdf82055ff01fa78176fa2574e0eb3c3b919cef39e6d61da73fa096aad4')
        u=lambda x,a:struct.unpack_from('<I',x,a)[0]-B
        remap=u(out,PTRS[0])
        self.assertEqual(u(out,PTRS[1]),remap)
        self.assertEqual(s[table:table+rows*8],out[remap:remap+rows*8])
        self.assertEqual(out[remap+rows*8+4],7)
        e=u(s,0x3506e0);obj=u(s,e+4)+(s[e]-1)*24+16
        for a,z in sorted([(0,min(PTRS)),(PTRS[0]+4,PTRS[1]),(PTRS[1]+4,obj),(obj+4,FREE)]):
            self.assertEqual(s[a:z],out[a:z])
