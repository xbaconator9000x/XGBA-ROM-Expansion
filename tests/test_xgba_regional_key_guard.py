"""R164 regression: exact native item metadata versus regional semantic custody.

Pass XGBA_R164_NATIVE_BUNDLE for optional actual-donor audit. No ROM writes,
gameplay claims, artificial acquisition or native save changes.
"""
import hashlib
import os
from pathlib import Path
import struct
import unittest
import zipfile
from regional_bag import RegionalLedger, partition, project, depart, reconcile
from xgba_tardis_machine_bag import load_profiles, Profile, Rule

BUNDLE=os.environ.get('XGBA_R164_NATIVE_BUNDLE')
SHA={
 'heart-soul':'cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191',
 'firered':'3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac',
 'unbound':'7aa25bbf568f7cfcf6ee1cf2e9e6ff637350b3d0705c2375cabb6baa7d9739f7',
}
BASE={'heart-soul':0x78efc0,'firered':0x3db028,'unbound':0x876200}
# SHA256 of complete native item row and description; actual reviewed pocket
# and importance independent of displayed name. These facts are metadata,
# not execution or evidence that a TM is reusable.
KEYS={
 'firered':((355,'CARD KEY','c4d6c85fcb07617e2849756c72cf14e62f7f40dc3efb71d0634c9683cd17e0f9','7e059b2c37a3cfc90c7a528e700ec545f11901c7e455d3fdd907f6adaa56b14b'),
            (356,'LIFT KEY','f3ee2ec5738a3c92384858c6e00c2e24391c2659f562cf80fbb2bcea12346be0','9bcff3e183556dfa7598a9e2f842b468a77e4c29874f99cabf19bd99aab8fed6')),
 'heart-soul':((750,'CARD KEY','3802fba5da8d65925372c06e6e2289aaa2a72ce9b2e8731294633be8e59ac87c','b39a01a8ce53c34b78c437ae8f2db7cde767086e895aaf391da984620ca515b5'),
               (751,'LIFT KEY','793893daf21ccdf4cc50096b4cd4d4e1318c6a55cc88436f86efac5bc0b18978','7ecaa79b6bc572ef7f1cb8a2c19c87319f79a376ca985d6479fc4b973066a932')),
}
def digest(x):return hashlib.sha256(x).hexdigest()
def native_row(rom,world,i):
    base=BASE[world]
    assert struct.unpack_from('<I',rom,0x1c8)[0]==0x8000000+base
    return rom[base+44*i:base+44*(i+1)]
def string(rom,p):
    p-=0x8000000
    assert 0<=p<len(rom)
    return rom[p:rom.index(b'\xff',p,min(p+512,len(rom)))+1]
def glyphs(name):
    return ''.join(chr(65+x-0xbb) if 0xbb<=x<=0xd4 else ' ' if x==0 else '?' for x in name.split(b'\xff')[0])
class RegionalKeyGuard(unittest.TestCase):
    def setUp(self):
        profiles=load_profiles()
        self.fr=profiles['firered'];self.hns=profiles['johto']
    def test_same_name_progression_keys_are_not_merged(self):
        fr=(('key',355,1),('key',356,1))
        hns=(('key',750,1),('key',751,1))
        l=RegionalLedger((),(('firered',fr),('johto',())), 'firered',4)
        next=depart(l,self.fr,fr,4,self.hns)
        self.assertEqual(project(next,self.hns)[1],())
        acquired=reconcile(next,self.hns,hns,5)
        self.assertEqual(dict(acquired.buckets),{'firered':fr,'johto':hns})
        back=depart(acquired,self.hns,hns,6,self.fr)
        self.assertEqual(project(back,self.fr)[1],fr)
        self.assertEqual(back.shared,())
        self.assertEqual(dict(back.buckets)['johto'],hns)
    def test_bad_catalogue_cannot_export_a_native_progression_key(self):
        # Deliberately fault the catalogue using a real FireRed key ID.
        bad=Profile('firered',self.fr.pin,(Rule(356,'item:POTION','single-use'),))
        for name in ('key','keys'):
            with self.assertRaisesRegex(ValueError,'conflicts with native key pocket'):
                partition(bad,((name,356,1),))
        self.assertEqual(partition(bad,(('items',356,1),))[0],(('item:POTION','single-use',1),))
        # Reject a malformed active ordinary save before touching other region.
        l=RegionalLedger((),(('firered',()),('johto',())), 'firered',8)
        with self.assertRaisesRegex(ValueError,'conflicts with native key pocket'):
            reconcile(l,bad,(('key',356,1),),8)
        self.assertEqual(l.generation,8)
    def test_consumption_policy_and_unknown_tm_stay_in_escrow(self):
        # These are semantic fixtures, not a claim that Unbound was played.
        # Real current Unbound projection only reviews Potion as shared.
        ub=Profile('borrius',SHA['unbound'],(Rule(13,'item:POTION','single-use'),))
        l=RegionalLedger((('tm:FOCUS_PUNCH','single-use',1),), (('borrius',()),('firered',())), 'firered',9)
        next=depart(l,self.fr,(('machines',289,1),),9,ub)
        p,_=project(next,ub)
        self.assertEqual(p.native,())
        self.assertEqual(p.escrow,(('tm:FOCUS_PUNCH','single-use',1),))
        back=depart(next,ub,(('machines',289,1),),10,self.fr)
        self.assertEqual(project(back,self.fr)[0].native,((289,1),))
        self.assertEqual(dict(back.buckets)['borrius'],(('machines',289,1),))
        # A reviewed reusable destination must still never fuse use policies.
        reusable=Profile('synthetic-reusable','fixture',(Rule(289,'tm:FOCUS_PUNCH','reusable'),))
        mismatch=project(back,reusable)[0]
        self.assertEqual(mismatch.native,())
        self.assertEqual(mismatch.escrow,(('tm:FOCUS_PUNCH','single-use',1),))
    @unittest.skipUnless(BUNDLE,'optional exact authorised native donor audit required')
    def test_actual_donor_key_rows_and_unbound_tm_metadata(self):
        with zipfile.ZipFile(BUNDLE) as z:
            roms={k:z.read('campaigns/'+k+'.gba') for k in SHA}
        for k,rom in roms.items():self.assertEqual(digest(rom),SHA[k])
        for world,rows in KEYS.items():
            rom=roms[world];modern=world=='heart-soul'
            profile=self.hns if modern else self.fr
            for item,label,expected,desc in rows:
                row=native_row(rom,world,item)
                self.assertEqual(digest(row),expected)
                self.assertEqual(digest(string(rom,struct.unpack_from('<I',row,12 if modern else 20)[0])),desc)
                self.assertEqual(glyphs(string(rom,struct.unpack_from('<I',row,20)[0]) if modern else row[:14]),label)
                self.assertEqual((row[30]>>3,row[30]&3) if modern else (row[26],row[24]),(5,1) if modern else (2,1))
                rule=profile.native[item]
                self.assertEqual((rule.semantic,rule.policy,rule.local),('key:'+label.replace(' ','_'),'local',True))
        # Same TM01 description & slot across original FR and Unbound, but
        # differing field flags/row hash and no reviewed Unbound TM policy.
        fr=native_row(roms['firered'],'firered',289)
        ub=native_row(roms['unbound'],'unbound',289)
        self.assertEqual(digest(fr),'1e393faefb2e2d06c294f3f5b00e6e9e68163becaf16074b97aaab2cb27cfc21')
        self.assertEqual(digest(ub),'f481a08d9fd297799791577fdd54351e1fa01d8af08c3ce9c77a1cef15cff944')
        d=lambda r,w:digest(string(roms[w],struct.unpack_from('<I',r,20)[0]))
        self.assertEqual(d(fr,'firered'),d(ub,'unbound'))
        self.assertNotEqual(fr,ub)
        self.assertEqual((fr[26],ub[26]),(4,4))
        self.assertEqual((fr[25],ub[25]),(0,1))
if __name__=='__main__':unittest.main()
