"""Exact original FR/H&S independent native Protect witnesses.

The model comparison uses the measured Protect quantities and exact FR case
custody from those receipts. It is NOT a native between-world transfer, and
other items and Pokémon do not enter the scoped comparison ledger.
"""
import hashlib,itertools,os,struct,unittest,zipfile
from pathlib import Path
from xgba_tardis_machine_bag import load_profiles
from regional_bag import RegionalLedger,project,depart,reconcile
from test_xgba_hns_tm_native_policy import inspect as hns_inspect,SEED as HSEED,SAVED as HSAVED

FR_PROOF=os.getenv("XGBA_R166_NATIVE_PROOF")
HNS_PROOF=os.getenv("XGBA_R165_NATIVE_PROOF")
BUNDLE=os.getenv("XGBA_R164_NATIVE_BUNDLE")
FR_HASH="3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac"
START="b13b4b93b14796796fd51d70773e55f644433a1284fe92173ae0084b868c9be5"
SEED="58a4f6993bb930f75be2a5ef603e3c40b9f4107520032242e7e06eae6335e783"
SAVED="89b8542a245c5efac608c621f280df2c2121b6e4466ae19f86010604ac452950"
LAYOUT=(3876,3968,3968,3968,3816,3968,3968,3968,3968,3968,3968,3968,3968,2000)
def digest(b):return hashlib.sha256(b).hexdigest()
def crc(raw):
    n=sum(struct.unpack("<%dI"%(len(raw)//4),raw))&0xffffffff
    return ((n>>16)+(n&65535))&65535
def banks(raw):
    if len(raw)!=131072:raise ValueError("Wrong native Flash length")
    valid=[];observed=[]
    for bank in (0,0xe000):
        slots={};gens=set();bad=False
        for a in range(bank,bank+0xe000,4096):
            i,c,s,g=struct.unpack_from("<HHII",raw,a+0xff4)
            if i>=14 or s!=0x08012025:bad=True;continue
            observed.append(g)
            if i in slots or crc(raw[a:a+LAYOUT[i]])!=c:bad=True
            slots[i]=a;gens.add(g)
        if not bad and len(slots)==14 and len(gens)==1:valid.append((gens.pop(),slots))
    if not valid:raise ValueError("No native bank")
    g,slots=max(valid,key=lambda row:row[0])
    if any(x>g for x in observed):raise ValueError("Incomplete later native bank")
    return g,slots
def inspect(raw):
    g,s=banks(raw);b,z=s[1],s[0];key=struct.unpack_from("<H",raw,z+0xf20)[0]
    if struct.unpack_from("<I",raw,b+0x34)[0]!=1:raise ValueError("Expected native first starter party")
    def pocket(off,count):
        rows=tuple((i,q^key) for i,q in struct.iter_unpack("<HH",raw[b+off:b+off+count*4]))
        if any(bool(i)!=bool(q) for i,q in rows):raise ValueError("Invalid native pocket")
        return tuple((i,q) for i,q in rows if i)
    mon=raw[b+0x38:b+0x38+100];pid,ot=struct.unpack_from("<II",mon)
    plain=b"".join(struct.pack("<I",v^pid^ot) for v, in struct.iter_unpack("<I",mon[32:80]))
    if sum(v for v, in struct.iter_unpack("<H",plain))&65535!=struct.unpack_from("<H",mon,28)[0]:
        raise ValueError("Native party checksum")
    parts={n:plain[i*12:(i+1)*12] for i,n in enumerate(list(itertools.permutations("GAEM"))[pid%24])}
    return g,s,pocket(0x3b8,30),pocket(0x464,58),mon,parts,raw[z:z+14],raw[b:b+6]
class NativeProtectPolicyPair(unittest.TestCase):
    @unittest.skipUnless(FR_PROOF,"optional owner-private native FR receipts")
    def test_actual_native_fr_consumed_and_cold(self):
        p=Path(FR_PROOF);start=(p/"fr-native-starter.sav").read_bytes()
        seed=(p/"fr-tm-fixture.sav").read_bytes()
        saved=(p/"fr-native-confirmed.sav").read_bytes()
        cold=(p/"fr-cold-flash.sav").read_bytes()
        self.assertEqual(tuple(map(digest,(start,seed,saved,cold))),(START,SEED,SAVED,SAVED))
        self.assertEqual(cold,saved)
        o,a,b=map(inspect,(start,seed,saved))
        self.assertEqual((o[0],a[0],b[0]),(1,1,2))
        self.assertEqual(o[2:4],((),()))
        self.assertEqual(a[2:4],(((364,1),),((305,1),(326,1))))
        self.assertEqual(b[2:4],(((364,1),),((326,1),)))
        self.assertEqual(o[4:],a[4:]) # no roster, player or location mutation preparing the isolated fixture
        off=a[1][1]
        allowed={*range(off+0x3b8,off+0x3bc),*range(off+0x464,off+0x46c),off+0xff6,off+0xff7}
        self.assertTrue(all(x==y or i in allowed for i,(x,y) in enumerate(zip(start,seed))))
        self.assertEqual(a[4][:28],b[4][:28])
        self.assertEqual(a[4][30:32],b[4][30:32]);self.assertEqual(a[4][80:],b[4][80:])
        self.assertEqual(a[5]["A"],bytes.fromhex("21002d000000000023280000"))
        self.assertEqual(b[5]["A"],bytes.fromhex("21002d00b600000023280a00"))
        growth=bytearray(a[5]["G"]);growth[9]+=2
        self.assertEqual(b[5]["G"],growth)
        self.assertEqual(a[5]["E"],b[5]["E"]);self.assertEqual(a[5]["M"],b[5]["M"]);self.assertEqual(a[6:],b[6:])
        changed=bytearray(saved)
        changed[b[1][1]+0x464]^=1
        with self.assertRaisesRegex(ValueError,"Incomplete later native bank"):inspect(changed)
    @unittest.skipUnless(FR_PROOF and HNS_PROOF and BUNDLE,"optional exact donor and both native receipts")
    def test_measured_quantities_never_fuse_policies(self):
        frp=Path(FR_PROOF);hnsp=Path(HNS_PROOF)
        fs=(frp/"fr-tm-fixture.sav").read_bytes()
        fe=(frp/"fr-native-confirmed.sav").read_bytes()
        hs=(hnsp/"hns-tm-positive-fixture.sav").read_bytes()
        he=(hnsp/"hns-native-saved.sav").read_bytes()
        self.assertEqual(tuple(map(digest,(fs,fe,hs,he))),(SEED,SAVED,HSEED,HSAVED))
        with zipfile.ZipFile(BUNDLE) as z:
            self.assertEqual(digest(z.read("campaigns/firered.gba")),FR_HASH)
            rom=z.read("campaigns/heart-soul.gba")
        profiles=load_profiles(native_hns_rom=rom);fr,hns=profiles["firered"],profiles["johto"]
        fg0,fg1=inspect(fs),inspect(fe)
        hg0,hg1=hns_inspect(hs),hns_inspect(he)
        fslots=lambda g:tuple(("machines",i,q) for i,q in g[3] if i==305)+tuple(("key",i,q) for i,q in g[2])
        hslots=lambda g:tuple(("machines",i,q) for i,q in g[1] if i==598)
        both=(("tm:PROTECT","reusable",1),("tm:PROTECT","single-use",1))
        keys=(("key",364,1),)
        l=RegionalLedger(both,(("firered",keys),("johto",())),"johto",1)
        self.assertEqual(project(l,hns)[0].native,((598,1),))
        self.assertEqual(project(l,hns)[0].escrow,(("tm:PROTECT","single-use",1),))
        self.assertEqual(hslots(hg0),hslots(hg1))
        arrival=depart(l,hns,hslots(hg1),1,fr)
        self.assertEqual(arrival.shared,both)
        self.assertEqual(project(arrival,fr)[0].native,((305,1),))
        self.assertEqual(project(arrival,fr)[1],keys)
        self.assertEqual(project(arrival,fr)[0].escrow,(("tm:PROTECT","reusable",1),))
        self.assertEqual(fslots(fg0),(("machines",305,1),)+keys)
        final=reconcile(arrival,fr,fslots(fg1),2)
        self.assertEqual(final.shared,(("tm:PROTECT","reusable",1),))
        self.assertEqual(dict(final.buckets)["firered"],keys)
        self.assertEqual(project(final,hns)[0].native,((598,1),))
        self.assertEqual(project(final,fr)[0].native,())
        # Original measured policy differs; default unreviewed H&S runtime
        # must keep both canonical variants out until authenticated.
        unverified=load_profiles()["johto"]
        self.assertEqual(project(l,unverified)[0].native,())
        self.assertEqual(project(l,unverified)[0].escrow,both)
if __name__=="__main__":unittest.main()
