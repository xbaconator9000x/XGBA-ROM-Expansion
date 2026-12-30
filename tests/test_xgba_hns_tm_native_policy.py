"""R165 exact native original H&S Protect TM policy witness.

The Flash inputs are isolated owner-private test fixtures, not acquired items
or the multi-world primary. Native mGBA gameplay, save and independent cold
Continue produced the receipts; these tests revalidate those receipts.
"""
import hashlib,itertools,os,struct,unittest,zipfile
from pathlib import Path
from xgba_tardis_machine_bag import load_profiles,stage,decode,reconcile,Rule
from regional_bag import RegionalLedger,partition,project,depart
BUNDLE=os.getenv("XGBA_R164_NATIVE_BUNDLE")
PROOF=os.getenv("XGBA_R165_NATIVE_PROOF")
SEED="981c45594435ca84cc5da3c176ccea477725a208702a685d7dfb56b491388925"
SAVED="8ee6146129fb1056f5dd44a48f87ae1299155189bb40e423ec0d0dac316e4329"
DONOR="cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191"
LENGTHS=(3892,3968,3968,3968,3856,3968,3968,3968,3968,3968,3968,3968,3968,2400)
def digest(x):return hashlib.sha256(x).hexdigest()
def checksum(raw):
    total=sum(struct.unpack("<%dI"%(len(raw)//4),raw))&0xffffffff
    return ((total>>16)+(total&65535))&65535
def bank(raw):
    valid=[]
    for start in (0,0xe000):
        slots={};gens=set()
        for a in range(start,start+0xe000,4096):
            i,c,s,g=struct.unpack_from("<HHII",raw,a+0xff4)
            if i>=14 or i in slots or s!=0x08012025 or checksum(raw[a:a+LENGTHS[i]])!=c:break
            slots[i]=a;gens.add(g)
        if len(slots)==14 and len(gens)==1:valid.append((gens.pop(),slots))
    if not valid:raise ValueError("No valid native bank")
    return max(valid,key=lambda row:row[0])
def inspect(raw):
    g,s=bank(raw);b,z=s[1],s[0];k=struct.unpack_from("<H",raw,z+0xac)[0]
    assert raw[b+0x238]==1
    slots=tuple((i,q^k) for i,q in struct.iter_unpack("<HH",raw[b+0xaa0:b+0xaa0+640]))
    assert all(bool(i)==bool(q) for i,q in slots)
    mon=raw[b+0x23c:b+0x23c+100];pid,ot=struct.unpack_from("<II",mon)
    plain=b''.join(struct.pack("<I",v^pid^ot) for v, in struct.iter_unpack("<I",mon[32:80]))
    assert sum(v for v, in struct.iter_unpack("<H",plain))&65535==struct.unpack_from("<H",mon,28)[0]
    parts={n:plain[i*12:(i+1)*12] for i,n in enumerate(list(itertools.permutations("GAEM"))[pid%24])}
    return g,tuple(sorted((i,q) for i,q in slots if i)),mon,parts,raw[z:z+14],raw[b:b+6]
class NativePolicy(unittest.TestCase):
    def test_unverified_runtime_fails_closed(self):
        p=load_profiles();h,fr=p["johto"],p["firered"]
        self.assertEqual(h.native[598],Rule(598,"tm:PROTECT","local",True))
        src,_=decode(fr,[(305,1)])
        self.assertEqual(src,(("tm:PROTECT","single-use",1),))
        self.assertEqual(stage(h,src).escrow,src)
        self.assertEqual(stage(h,src).native,())
        self.assertEqual(partition(h,(("machines",598,1),)),((),(("machines",598,1),)))
        self.assertEqual(stage(h,(("tm:PROTECT","reusable",1),)).native,())
        self.assertEqual(h.native[600],Rule(600,"tm:GIGA_DRAIN","single-use"))
        with self.assertRaisesRegex(ValueError,"Unreviewed H&S native TM runtime"):
            load_profiles(native_hns_rom=b"bad")
    @unittest.skipUnless(BUNDLE,"optional original native donor required")
    def test_exact_native_donor_allows_only_reviewed_protect(self):
        with zipfile.ZipFile(BUNDLE) as z:rom=z.read("campaigns/heart-soul.gba")
        self.assertEqual(digest(rom),DONOR)
        row=rom[0x78efc0+598*44:0x78efc0+599*44]
        self.assertEqual(digest(row),"fe1a78471e6fd121e0ccb28bfda7dff5b474abf9f46ff9a4c9d5224bc6a90104")
        p=load_profiles(native_hns_rom=rom);h,fr=p["johto"],p["firered"]
        self.assertEqual(h.native[598],Rule(598,"tm:PROTECT","reusable"))
        self.assertEqual(h.native[600],Rule(600,"tm:GIGA_DRAIN","single-use"))
        src,_=decode(h,[(598,1)])
        self.assertEqual(src,(("tm:PROTECT","reusable",1),))
        self.assertEqual(stage(fr,src).escrow,src)
        single,_=decode(fr,[(305,1)])
        self.assertEqual(stage(h,single).escrow,single)
        self.assertEqual(reconcile(stage(h,src),[(598,1)])[0],src)
        b=bytearray(rom);b[-1]^=1
        with self.assertRaisesRegex(ValueError,"Unreviewed H&S native TM runtime"):
            load_profiles(native_hns_rom=bytes(b))
    @unittest.skipUnless(PROOF,"optional owner-private native Flash receipts required")
    def test_actual_native_save_and_cold(self):
        d=Path(PROOF)
        seed=(d/"hns-tm-positive-fixture.sav").read_bytes()
        saved=(d/"hns-native-saved.sav").read_bytes()
        cold=(d/"hns-cold-flash.sav").read_bytes()
        self.assertEqual((digest(seed),digest(saved),digest(cold)),(SEED,SAVED,SAVED))
        self.assertEqual(saved,cold)
        a,b=inspect(seed),inspect(saved)
        self.assertEqual((a[0],b[0]),(4,5))
        self.assertEqual(a[1],((598,1),(600,1)))
        self.assertEqual(a[1],b[1])
        self.assertEqual(a[2][:28],b[2][:28])
        self.assertEqual(a[2][30:32],b[2][30:32]);self.assertEqual(a[2][80:],b[2][80:])
        self.assertEqual(a[3]["A"],bytes.fromhex("21002b0000000000231e0000"))
        self.assertEqual(b[3]["A"],bytes.fromhex("21002b00b6000000231e0a00"))
        growth=bytearray(a[3]["G"]);growth[9]+=2
        self.assertEqual(b[3]["G"],growth)
        self.assertEqual(a[3]["E"],b[3]["E"]);self.assertEqual(a[3]["M"],b[3]["M"])
        self.assertEqual(a[4:],b[4:])
if __name__=="__main__":unittest.main()
