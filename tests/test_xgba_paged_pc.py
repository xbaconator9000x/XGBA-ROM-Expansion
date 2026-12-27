import json,struct,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_paged_pc import *
from xgba_shared_pc_ledger import Revision,View,initialize
from xgba_shared_pc_rr_ghost import RR_LAYOUT,FR_LAYOUT
from test_xgba_shared_pc_ledger import fixture

def binding(i):
    key=struct.pack('<II',i+1,0xabc123)
    a=key+bytes([i%251+1])*92
    # Synthetic native records, not game-compatible Pokémon.
    av=View('a',(a,),a[:80])
    bv=View('b',(key+bytes([i%253+1])*92,),key+bytes([i%253+1])*50)
    return Binding(key.hex(),'a','fixture-species-%04d'%(i%1024),(Revision(0,a,(av,bv) if i%11 else (av,)),))

def large():
    bs=tuple(binding(i) for i in range(3072))
    # Party chosen with both reviewed synthetic views. Remaining identities
    # are distributed across all 120 logical boxes, including beyond 2100.
    entries=[entry(bs[1],0,Logical('party',0))]
    j=0
    for i,b in enumerate(bs):
        if i==1:continue
        pos=Logical('box',(j*37)%3600);j+=1
        if i%97==0:
            # Caller-provided opaque origin, no trusted native binding.
            raw=b.revisions[0].canonical
            entries.append(Entry(b.identity,'opaque-world','unknown-form-'+str(i),0,raw,pos))
        else:entries.append(entry(b,0,pos))
    registry=tuple(b for i,b in enumerate(bs) if i%97 or i==1)
    return make('a',40,120,entries,registry),registry

class Paged(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.s,c.bs=large();c.reg=registry(c.bs)
        c.a=Profile('a',FR_LAYOUT,80,420,4+420*80,lambda r,s:None)
        c.b=Profile('b',RR_LAYOUT,58,30,4+30*58,lambda r,s:None)
    def check_conservation(self,a,b):
        self.assertEqual({x.identity:(x.origin,x.species,x.revision,x.canonical) for x in a.entries},
                         {x.identity:(x.origin,x.species,x.revision,x.canonical) for x in b.entries})
    def test_3072_roundtrip_expand_relocate_sort(self):
        s=self.s;self.assertEqual(len(s.entries),3072);self.assertGreater(max(x.position.index for x in s.entries),2100)
        self.assertEqual(decode(encode(s,self.bs),self.bs),s)
        grown=expand(s,150,self.bs,s.generation)
        self.assertEqual(grown.boxes,150)
        high=next(x for x in s.entries if x.position.kind=='box' and x.position.index>3000 and x.identity in self.reg)
        moved=relocate(grown,high.identity,Logical('box',4499),self.bs,grown.generation)
        withdrawn=relocate(moved,high.identity,Logical('party',1),self.bs,moved.generation)
        deposited=relocate(withdrawn,high.identity,Logical('box',4498),self.bs,withdrawn.generation)
        sortedpc=sort_boxes(deposited,0,150,self.bs,deposited.generation)
        self.check_conservation(s,sortedpc)
        self.assertEqual(decode(encode(sortedpc,self.bs),self.bs),sortedpc)
        with self.assertRaisesRegex(ValueError,'stale'):relocate(sortedpc,high.identity,Logical('box',4499),self.bs,40)
        with self.assertRaises(ValueError):relocate(s,s.entries[0].identity,Logical('box',3599),self.bs,40)
    def test_page_capacity_escrow_and_reconcile_high_slot(self):
        s=self.s
        for n in (0,5,8):
            a=project(s,self.a,n,self.bs);self.assertLessEqual(len([x for x in a.native if x.position.kind=='box']),420)
        p=project(s,self.b,110,self.bs);self.assertTrue(p.escrow)
        self.assertTrue(all(x.position.index<30 for x in p.native if x.position.kind=='box'))
        x=next(x for x in p.native if x.position.kind=='box')
        actual=tuple(Owned(y.identity,y.revision,Position('party',1)) if y==x else y for y in p.native)
        n=reconcile_page(s,self.b,p,actual,self.bs,40)
        self.check_conservation(s,n)
        self.assertEqual(next(y.position for y in n.entries if y.identity==x.identity),Logical('party',1))
        blocked=p.escrow[0][0]-110*30
        bad=tuple(Owned(y.identity,y.revision,Position('box',blocked)) if y==x else y for y in p.native)
        for rows in (bad,p.native+(p.native[0],),p.native[:-1]):
            with self.assertRaises(ValueError):reconcile_page(s,self.b,p,rows,self.bs,40)
        with self.assertRaises(ValueError):reconcile_page(n,self.b,p,p.native,self.bs,41)
    def test_every_page_conserves_all_owners_without_duplicate(self):
        expected={x.identity for x in self.s.entries if x.position.kind=='box'}
        for profile in (self.a,self.b):
            seen=set();escrow=set();pages=(self.s.boxes*BOX_SIZE+profile.slots-1)//profile.slots
            for page in range(pages):
                w=project(self.s,profile,page,self.bs)
                visible={x.identity for x in w.native if x.position.kind=='box'}
                hidden={key for _,key in w.escrow}
                self.assertFalse(visible&hidden or seen&(visible|hidden) or escrow&(visible|hidden))
                seen|=visible;escrow|=hidden
            self.assertEqual(seen|escrow,expected)
            self.assertTrue(escrow)
    def test_last_partial_native_window_and_opaque_unwithdrawable(self):
        p=project(self.s,self.a,8,self.bs);self.assertEqual(p.limit,240)
        x=next(x for x in p.native if x.position.kind=='box')
        bad=tuple(Owned(y.identity,y.revision,Position('box',300)) if y==x else y for y in p.native)
        with self.assertRaises(ValueError):reconcile_page(self.s,self.a,p,bad,self.bs,40)
        unknown=next(x for x in self.s.entries if x.identity not in self.reg)
        with self.assertRaises(ValueError):relocate(self.s,unknown.identity,Logical('party',1),self.bs,40)
        self.assertEqual(next(e.canonical for e in decode(encode(self.s,self.bs),self.bs).entries if e.identity==unknown.identity),unknown.canonical)
    def test_native_scoped_projection_switch_and_reconcile(self):
        s=self.s;b=self.b;party=self.reg[s.entries[0].identity].revision(0).view('b').parties[0]
        before=read(b,b'',fixture(b,(party,)))
        p=stage_native(s,b,110,self.bs,b'',before);after=read(b,b'',p.staged)
        n=commit_page(s,b,p,self.bs,b'',before,after)
        observed=p.window.native
        x=next(x for x in observed if x.position.kind=='box')
        newparty=(party,self.reg[x.identity].revision(0).view('b').parties[0])
        boxes=tuple((y.position.index,self.reg[y.identity].revision(0).view('b').boxed) for y in observed if y.position.kind=='box' and y!=x)
        actual=read(b,b'',fixture(b,newparty,boxes,gen=2))
        m=reconcile_native(n,b,self.bs,b'',actual,n.generation)
        self.check_conservation(s,m)
        with self.assertRaises(ValueError):stage_native(m,b,111,self.bs,b'',before)
        nxt=stage_native(m,b,111,self.bs,b'',actual);end=read(b,b'',nxt.staged)
        v=commit_page(m,b,nxt,self.bs,b'',actual,end)
        self.check_conservation(s,v)
        self.assertEqual(v.cache('b').page,111)
        self.assertEqual(decode(encode(v,self.bs),self.bs),v)
        with self.assertRaises(ValueError):commit_page(v,b,nxt,self.bs,b'',actual,end)
    def test_corruption_and_duplicate_guard(self):
        data=json.loads(encode(self.s,self.bs))
        data['payload']['entries'][0]['canonical']='00'*100
        with self.assertRaisesRegex(ValueError,'checksum'):decode(stable(data),self.bs)
        data['sha256']=hashdoc(data['payload'])
        with self.assertRaises(ValueError):decode(stable(data),self.bs)
        data=json.loads(encode(self.s,self.bs));data['payload']['entries'].append(data['payload']['entries'][-1]);data['sha256']=hashdoc(data['payload'])
        with self.assertRaises(ValueError):decode(stable(data),self.bs)
        with self.assertRaises(ValueError):decode(b'{"payload":null,"payload":null,"sha256":""}',self.bs)
    def test_durable_cas_atomic_interruption_recovery(self):
        s=self.s;n=expand(s,121,self.bs,s.generation)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'pc.json';h=publish(p,s,self.bs,expected_sha=None)
            with patch('xgba_paged_pc.os.replace',side_effect=OSError('interrupted')):
                with self.assertRaises(OSError):publish(p,n,self.bs,expected_sha=h)
            self.assertEqual(recover(p,self.bs),(s,h))
            (p.parent/'.pc.json.partial').write_bytes(b'broken uncommitted file')
            self.assertEqual(recover(p,self.bs),(s,h))
            h2=publish(p,n,self.bs,expected_sha=h)
            self.assertEqual(recover(p,self.bs),(n,h2))
            with self.assertRaises(ValueError):publish(p,n,self.bs,expected_sha=h)
            missing=replace(n,generation=n.generation+1,entries=n.entries[:-1])
            with self.assertRaisesRegex(ValueError,'acquisition/release'):publish(p,missing,self.bs,expected_sha=h2)
            self.assertEqual(recover(p,self.bs),(n,h2))
    def test_directory_durability_uncertain_never_rolls_back_commit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'pc.json';s=self.s;h=publish(p,s,self.bs,expected_sha=None)
            n=expand(s,121,self.bs,s.generation)
            with patch('xgba_paged_pc.os.fsync',side_effect=[None,OSError('directory sync failed')]):
                with self.assertRaises(DurabilityUncertain):publish(p,n,self.bs,expected_sha=h)
            self.assertEqual(recover(p,self.bs)[0],n)
            with self.assertRaises(ValueError):publish(p,n,self.bs,expected_sha=h)
    def test_old_ledger_migration_with_exact_native_cache(self):
        s=self.s;first=self.reg[s.entries[0].identity]
        another=next(b for b in self.bs if b.identity!=first.identity)
        bs=(first,another);a=self.a
        f=read(a,b'',fixture(a,(first.revision(0).view('a').parties[0],),((419,another.revision(0).view('a').boxed),)))
        old=initialize('a',(f,),bs,7);new=migrate_v1(old,bs,{'a':a},boxes=120)
        self.assertEqual((new.generation,new.boxes,new.cache('a').flash_sha),(7,120,digest(f.flash)))
        self.assertEqual(new.entries[-1].position,Logical('box',419))
        self.assertEqual(decode(encode(new,bs),bs),new)
