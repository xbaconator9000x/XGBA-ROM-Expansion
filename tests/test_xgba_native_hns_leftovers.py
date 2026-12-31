"""Exact original H&S held persistent healing after native normal battle and cold boot."""
import hashlib,struct,itertools,os,unittest,zipfile,json
from pathlib import Path
from xgba_native_held_effects import review_hns_leftovers,HNS_CART,review_hns_oran_berry

PROOF=os.getenv('XGBA_R171_NATIVE_PROOF');BUNDLE=os.getenv('XGBA_R164_NATIVE_BUNDLE');DONOR=os.getenv('XGBA_R171_HNS_DONOR')
CONTROL='bfe458abb9ea12a05bd264e3af4a94de8b1ff322458ac928a50c55a71ea813e1'
FIXTURE='ac1c66b371fe3e7bac1f699b8fab962de5b209fadd428bf8b25835f8f55721c3'
SAVED='51d01a424085755b48c09cb21a890fb76c39ba34ef070cbbb48126816b7679de'
L=(3892,3968,3968,3968,3856,3968,3968,3968,3968,3968,3968,3968,3968,2400)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def inspect(raw):
    if len(raw)!=131072:raise ValueError('Invalid Flash size')
    valid=[];observed=[]
    for off in (0,0xe000):
        slots={};gens=set();bad=False
        for a in range(off,off+0xe000,4096):
            i,c,s,g=struct.unpack_from('<HHII',raw,a+0xff4)
            if i>=14 or s!=0x08012025:bad=True;continue
            observed.append(g)
            total=sum(struct.unpack('<%dI'%(L[i]//4),raw[a:a+L[i]]))&0xffffffff
            if i in slots or ((total>>16)+(total&65535))&65535!=c:bad=True
            slots[i]=a;gens.add(g)
        if not bad and len(slots)==14 and len(gens)==1:valid.append((gens.pop(),slots))
    if not valid:raise ValueError('No valid Flash bank')
    g,s=max(valid,key=lambda x:x[0]);b,z=s[1],s[0]
    if any(x>g for x in observed):raise ValueError('Later invalid Flash bank')
    if raw[b+0x238]!=1:raise ValueError('Expected native starter-only party')
    m=raw[b+0x23c:b+0x23c+100];pid,ot=struct.unpack_from('<II',m)
    plain=b''.join(struct.pack('<I',v^pid^ot)for v, in struct.iter_unpack('<I',m[32:80]))
    if sum(v for v, in struct.iter_unpack('<H',plain))&65535!=struct.unpack_from('<H',m,28)[0]:raise ValueError('Bad native Pokemon checksum')
    parts={n:plain[i*12:(i+1)*12] for i,n in enumerate(list(itertools.permutations('GAEM'))[pid%24])}
    key=struct.unpack_from('<H',raw,z+0xac)[0];pot=tuple((i,q^key)for i,q in struct.iter_unpack('<HH',raw[b+0xe28:b+0xe28+4]) if i)
    return g,s,m,parts,raw[z:z+14],pot
class NativeHnsLeftovers(unittest.TestCase):
    def test_unknown_refused(self):
        with self.assertRaises(ValueError):review_hns_leftovers(b'bad')
    @unittest.skipUnless(DONOR or BUNDLE,'optional exact original donor')
    def test_exact_native_effect_contrast(self):
        if DONOR:rom=Path(DONOR).read_bytes()
        else:
            with zipfile.ZipFile(BUNDLE) as z:rom=z.read('campaigns/heart-soul.gba')
        self.assertEqual(digest(rom),HNS_CART)
        r=review_hns_leftovers(rom);o=review_hns_oran_berry(rom)
        self.assertEqual((r['native_item_id'],r['native_hold_effect'],r['native_hold_parameter']),(472,41,10))
        self.assertEqual(r['observed_hp_ticks'],[[14,15],[12,13]])
        self.assertEqual(r['subsequent_native_turn_end_hp'],14)
        self.assertTrue(r['held_item_retained']);self.assertFalse(o['held_item_retained'])
        self.assertEqual((r['transfer_policy'],r['destination_behavior']),('origin-local','native-unmapped'))
        from xgba_shared_item_catalogue import extract,HNS_ID
        from xgba_shared_dex_extract import packed
        pages,audit=extract(rom,HNS_ID,packed)
        self.assertEqual((audit['items'],audit['reviewed_held_identities']),(898,5))
        row=json.loads(pages[HNS_ID+'.item.01d8.definition.json'])
        self.assertEqual(row['reviewed_held_identity']['key'],'held:LEFTOVERS')
        self.assertEqual(row['native_behavior_review'],r)
        self.assertEqual(row['transfer_policy'],'origin-local')
        self.assertIsNone(row['existing_bag_rule'])
    @unittest.skipUnless(PROOF,'optional owner-native receipts')
    def test_persistent_item_native_save_cold(self):
        p=Path(PROOF);raw,seed,saved,cold=((p/n).read_bytes()for n in ('control-fixture.sav','leftovers-fixture.sav','leftovers-saved.sav','leftovers-cold.sav'))
        self.assertEqual(tuple(map(digest,(raw,seed,saved,cold))),(CONTROL,FIXTURE,SAVED,SAVED));self.assertEqual(saved,cold)
        a,b,c=map(inspect,(raw,seed,saved));self.assertEqual((a[0],b[0],c[0]),(5,5,6))
        held=lambda q:struct.unpack_from('<H',q[3]['G'],2)[0]&1023
        xp=lambda q:struct.unpack_from('<I',q[3]['G'],4)[0]&0x1fffff
        self.assertEqual(tuple(map(held,(a,b,c))),(0,472,472));self.assertEqual(tuple(map(xp,(a,b,c))),(149,149,167))
        self.assertEqual(a[2][:28],b[2][:28]);self.assertEqual(b[2][:28],c[2][:28]);self.assertEqual(a[2][80:],b[2][80:]);self.assertEqual(c[2][86],14)
        self.assertEqual(a[3]['M'],b[3]['M']);self.assertEqual(b[3]['M'],c[3]['M']);self.assertEqual(c[3]['A'],bytes.fromhex('21002b00000000001e1c0000'));self.assertEqual(c[3]['E'],bytes.fromhex('000100010000000000000000'))
        self.assertEqual(a[4:],b[4:]);self.assertEqual(b[4:],c[4:]);self.assertEqual(c[5],((28,1),))
        k=a[1][1];start=k+0x23c;allow={start+28,start+29,start+34,start+35,k+0xff6,k+0xff7}
        self.assertTrue(all(x==y or i in allow for i,(x,y) in enumerate(zip(raw,seed))))
        changed=bytearray(saved);changed[c[1][1]+0x23c]^=1
        with self.assertRaises(ValueError):inspect(changed)
