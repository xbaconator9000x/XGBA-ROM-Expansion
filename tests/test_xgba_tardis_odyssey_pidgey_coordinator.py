"""Synthetic Flash/sidecar coordinator acceptance; no genuine save recreated."""
import copy, hashlib, struct, unittest
from unittest.mock import patch
import xgba_tardis_odyssey_shared as od
from xgba_tardis_shared_transition import *
from xgba_tardis_odyssey_pidgey_projection import PIDGEY_ID, project_fr
from test_xgba_tardis_odyssey_pidgey_projection import fixture
from test_xgba_tardis_shared_transition import base
from test_xgba_tardis_fr_shared import frblank

def pair(species,pid):
    raw=bytearray(100)
    struct.pack_into('<II',raw,0,pid,17);raw[18:20]=b'\x02\x02'
    struct.pack_into('<H',raw,32,species);struct.pack_into('<I',raw,36,125)
    struct.pack_into('<4H',raw,44,84,33,270,268)
    raw[52:56]=bytes((30,35,20,20));raw[84]=5;raw[85]=255
    stats=od.expected_pair_stats(raw);struct.pack_into('<7H',raw,86,stats[0],*stats)
    return bytes(raw)

class Coordinator(unittest.TestCase):
    def setUp(self):
        self.record=fixture()
        self.pair=(pair(353,101),pair(354,102))
        for name,value in [('PIDGEY_WITNESS_SHA',hashlib.sha256(self.record).hexdigest()),
                           ('NATURAL_CUSTODY_SHA',tuple(hashlib.sha256(x).hexdigest() for x in self.pair))]:
            p=patch.object(od,name,value);p.start();self.addCleanup(p.stop)
        self.h=base('hns',items=((28,1),))
        self.fr,doc=stage(None,'heart-soul','firered',1,self.h,frblank())
        self.h,self.doc=stage(doc,'firered','heart-soul',2,self.fr,self.h)
        # Inject only explicitly synthetic previously reconciled Odyssey escrow.
        self.doc['odyssey_custody']=dict(kind='native-party',initial=[m.hex() for m in self.pair],
                  records=[m.hex() for m in self.pair],slots=[0,1],wild=dict(record=self.record.hex(),slot=2))
        self.doc['bag']['buckets']=[*self.doc['bag']['buckets'],('talrega',(('machines',328,1),))]
        self.doc['bag']['buckets'].sort()
        self.before=copy.deepcopy(self.doc)
    def enter(self):
        return stage(self.doc,'heart-soul','firered',3,self.h,self.fr)
    def test_native_flash_roundtrip_and_entitlement(self):
        f,d=self.enter();p=project_fr(self.record)
        self.assertEqual(read_roster(f,'fr').party[-1],p)
        self.assertTrue(d['odyssey_pidgey_fr_projection'])
        self.assertEqual(d['odyssey_custody'],self.before['odyssey_custody'])
        self.assertEqual(global_ids(d),global_ids(self.doc))
        self.assertEqual(self.doc,self.before)
        self.assertIn(('machines',328,1),dict(decode_state(d)[1].buckets)['talrega'])
        self.assertNotIn(('machines',328,1),native(f,'fr')[2])
        h,d2=stage(d,'firered','heart-soul',4,f,self.h)
        self.assertNotIn(PIDGEY_ID,[struct.unpack_from('<II',x) for x in read_roster(h,'hns').party])
        self.assertEqual(h,self.h)
        self.assertEqual(d2['odyssey_custody'],self.before['odyssey_custody'])
        f2,d3=stage(d2,'heart-soul','firered',5,h,f)
        self.assertEqual(f2,f)
        self.assertEqual(global_ids(d3),global_ids(d))
        self.assertEqual(d3['odyssey_custody'],self.before['odyssey_custody'])
    def test_direct_odyssey_firered_odyssey_whole_flash(self):
        from dataclasses import replace
        from test_xgba_tardis_odyssey_machine import flash,update
        from xgba_tardis_odyssey_machine import OD_MACHINE_OFFSET,OD_KEY_SECTION,OD_KEY_OFFSET
        pc,bag=decode_state(self.doc)
        pc=replace(pc,active='od');bag=replace(bag,active='talrega')
        raw=bytearray(flash());g,sec=od.banks(raw)
        r=od.with_local(page(pc,0).native,self.doc['odyssey_custody'])
        who=identity(self.h,native(self.h,'hns')[1][0]);z=sec[0];b=sec[1]
        raw[z:z+8]=who.name;raw[z+8]=who.gender;raw[z+10:z+14]=who.trainer_id
        struct.pack_into('<I',raw,b+od.COUNT,len(r.party))
        raw[b+od.PARTY:b+od.PARTY+600]=b''.join(r.party)+od.VAC*(6-len(r.party))
        for i in (0,1):
            at=sec[i];struct.pack_into('<H',raw,at+0xff6,od.checksum(raw[at:at+od.LAYOUT[i][1]]))
        raw=update(bytes(raw),1,OD_MACHINE_OFFSET,(328,1))
        raw=update(raw,OD_KEY_SECTION,OD_KEY_OFFSET,(364,1))
        patcher=patch.object(od,'STORAGE_SHA',hashlib.sha256(bytes(33744)).hexdigest());patcher.start();self.addCleanup(patcher.stop)
        self.assertEqual(od.roster(raw),r)
        d=encode(pc,bag,{**self.doc['dormant'],'hns':digest(self.h)},{**self.doc['generations'],'od':g})
        d['odyssey_custody']=copy.deepcopy(self.doc['odyssey_custody'])
        # First reconcile local raw100 ownership, then project stock FR.
        f,new=stage(d,'odyssey','firered',3,raw,self.fr)
        self.assertEqual(read_roster(f,'fr').party[-1],project_fr(self.record))
        restored,done=stage(new,'firered','odyssey',4,f,raw)
        self.assertEqual(restored,raw)
        self.assertEqual(done['odyssey_custody'],d['odyssey_custody'])
        self.assertEqual(global_ids(done),global_ids(d))
        self.assertEqual(native(restored,'od')[2],(('machines',328,1),))
        # Real coordinator entry point, explicitly synthetic native Flash:
        # preserved condition changes in both directions and exact old anchor.
        from xgba_tardis_odyssey_pidgey_condition import native_fr_condition,native_od_condition
        f2,d2=stage(done,'odyssey','firered',5,restored,f)
        condition=dict(hp=0,pp=[29,0,17,0],friendship=103)
        fr_roster=read_roster(f2,'fr')
        damaged=write_fr(f2,Roster((*fr_roster.party[:-1],native_fr_condition(self.record,condition)),fr_roster.boxes))
        from xgba_tardis_odyssey_pidgey_condition import native_fr_box
        boxes=list(fr_roster.boxes);boxes[12]=native_fr_box(self.record)
        boxed=write_fr(f2,Roster(fr_roster.party[:-1],tuple(boxes)))
        with self.assertRaisesRegex(ValueError,'Withdraw Pidgey'):
            stage(d2,'firered','odyssey',6,boxed,restored)
        # FireRed-only status must not silently clear or map into Odyssey.
        poisoned=write_fr(f2,Roster((*fr_roster.party[:-1],native_fr_condition(self.record,{**condition, 'fr_status':8})),fr_roster.boxes))
        before_doc=copy.deepcopy(d2)
        with self.assertRaisesRegex(ValueError,'cure it in FireRed'):
            stage(d2,'firered','odyssey',6,poisoned,restored)
        self.assertEqual(d2,before_doc)
        od2,d3=stage(d2,'firered','odyssey',6,damaged,restored)
        wild=d3['odyssey_custody']['wild']
        self.assertEqual(wild['record'],self.record.hex())
        self.assertEqual(wild['condition'],condition)
        self.assertEqual(od.roster(od2).party[wild['slot']],native_od_condition(self.record,condition))
        self.assertEqual(native(od2,'od')[2],(('machines',328,1),))
        self.assertEqual(u16(od.roster(od2).party[wild['slot']],86),0)
        self.assertEqual(global_ids(d3),global_ids(d))
        self.assertEqual(d2['odyssey_custody']['wild'],d['odyssey_custody']['wild'])
        # Ordinary-condition model only; simulate heal in native Odyssey card.
        healed=dict(hp=17,pp=[35,40,20,0],friendship=104)
        party=list(od.roster(od2).party);party[wild['slot']]=native_od_condition(self.record,healed)
        od_healed=od.write(od2,Roster(tuple(party),od.roster(od2).boxes))
        f3,d4=stage(d3,'odyssey','firered',7,od_healed,damaged)
        self.assertEqual(read_roster(f3,'fr').party[-1],native_fr_condition(self.record,healed))
        self.assertEqual(d4['odyssey_custody']['wild']['record'],self.record.hex())
        self.assertEqual(d4['odyssey_custody']['wild']['condition'],healed)
        self.assertEqual(global_ids(d4),global_ids(d))
        self.assertEqual(native(f3,'fr')[2],native(f,'fr')[2])

    def test_actual_route_shape_with_separate_fr_starter(self):
        from test_xgba_tardis_fr_ee_custody import first_hns
        from test_xgba_tardis_fr_custody import fixture as starter
        h=first_hns()
        f,d=stage(None,'heart-soul','firered',1,h,frblank())
        b=starter(ot=int.from_bytes(b'ABCD','little'))
        f=write_fr(f,Roster((b,),(EMPTY,)*420))
        h,d=stage(d,'firered','heart-soul',2,f,h)
        d['odyssey_custody']=copy.deepcopy(self.doc['odyssey_custody'])
        d['bag']['buckets']=sorted([*d['bag']['buckets'],('talrega',(('machines',328,1),))])
        fr,out=stage(d,'heart-soul','firered',3,h,f)
        self.assertEqual(read_roster(fr,'fr').party,(b,project_fr(self.record)))
        self.assertEqual(len(global_ids(out)),4)
        result,again=stage(out,'firered','heart-soul',4,fr,h)
        self.assertEqual(result,h)
        final,last=stage(again,'heart-soul','firered',5,result,fr)
        self.assertEqual(final,fr)
        self.assertEqual(last['firered_custody'],out['firered_custody'])
        self.assertEqual(last['odyssey_custody'],out['odyssey_custody'])
    def test_missing_native_or_marker(self):
        f,d=self.enter();r=read_roster(f,'fr')
        missing=write_fr(f,Roster(r.party[:-1],r.boxes))
        with self.assertRaisesRegex(ValueError,'Missing/duplicate'):
            stage(d,'firered','heart-soul',4,missing,self.h)
        d.pop('odyssey_pidgey_fr_projection')
        with self.assertRaisesRegex(ValueError,'Unmarked'):
            stage(d,'firered','heart-soul',4,f,self.h)
    def test_mutated_exact_native_and_dormant(self):
        f,d=self.enter();r=read_roster(f,'fr')
        from xgba_tardis_party import pack_record,unpack_record
        p=r.party[-1];_,_,b=unpack_record(p)
        growth=bytearray(b['G']);growth[4]+=1;b['G']=bytes(growth)
        mutated=pack_record(p[:32],b,p[80:])
        raw=write_fr(f,Roster((*r.party[:-1],mutated),r.boxes))
        with self.assertRaisesRegex(ValueError,'Unreviewed native FR Pidgey mutation'):
            stage(d,'firered','heart-soul',4,raw,self.h)
        h,d2=stage(d,'firered','heart-soul',4,f,self.h)
        with self.assertRaisesRegex(ValueError,'Stale or modified dormant Flash'):
            stage(d2,'heart-soul','firered',5,h,raw)
    def test_mutable_fr_condition_through_johto_escrow(self):
        from xgba_tardis_odyssey_pidgey_condition import native_fr_condition
        f,d=self.enter();r=read_roster(f,'fr')
        condition=dict(hp=8,pp=[34,3,17,0],friendship=88)
        card=native_fr_condition(self.record,condition)
        active=write_fr(f,Roster((*r.party[:-1],card),r.boxes))
        h,d2=stage(d,'firered','heart-soul',4,active,self.h)
        self.assertEqual(d2['odyssey_custody']['wild']['record'],self.record.hex())
        self.assertEqual(d2['odyssey_custody']['wild']['condition'],condition)
        self.assertNotIn('condition',d['odyssey_custody']['wild'])
        self.assertEqual(h,self.h)
        f2,d3=stage(d2,'heart-soul','firered',5,h,active)
        self.assertEqual(f2,active)
        self.assertEqual(d3['odyssey_custody'],d2['odyssey_custody'])
        forged=copy.deepcopy(d2);forged['odyssey_custody']['wild']['condition']['hp']=999
        with self.assertRaisesRegex(ValueError,'HP outside'):stage(forged,'heart-soul','firered',5,h,active)
    def test_fainted_last_member_refused(self):
        from xgba_tardis_odyssey_pidgey_condition import native_fr_condition
        f,d=self.enter();r=read_roster(f,'fr')
        other=[]
        for m in r.party[:-1]:
            raw=bytearray(m);struct.pack_into('<H',raw,86,0);other.append(bytes(raw))
        condition=dict(hp=0,pp=[34,3,17,0],friendship=88)
        card=native_fr_condition(self.record,condition)
        active=write_fr(f,Roster((*other,card),r.boxes))
        with self.assertRaisesRegex(ValueError,'conscious companion'):
            stage(d,'firered','heart-soul',4,active,self.h)
        self.assertNotIn('condition',d['odyssey_custody']['wild'])
    def test_fr_status_escrow_johto_and_cure(self):
        from xgba_tardis_odyssey_pidgey_condition import native_fr_condition
        f,d=self.enter();r=read_roster(f,'fr')
        condition=dict(hp=8,pp=[34,3,17,0],friendship=88,fr_status=8)
        active=write_fr(f,Roster((*r.party[:-1],native_fr_condition(self.record,condition)),r.boxes))
        h,d2=stage(d,'firered','heart-soul',4,active,self.h)
        self.assertEqual(d2['odyssey_custody']['wild']['condition'],condition)
        f2,d3=stage(d2,'heart-soul','firered',5,h,active)
        self.assertEqual(f2,active)
        self.assertEqual(global_ids(d3),global_ids(d))
        cured=condition.copy();cured.pop('fr_status')
        r2=read_roster(f2,'fr')
        healed=write_fr(f2,Roster((*r2.party[:-1],native_fr_condition(self.record,cured)),r2.boxes))
        h2,d4=stage(d3,'firered','heart-soul',6,healed,h)
        self.assertEqual(d4['odyssey_custody']['wild']['condition'],cured)
        f3,d5=stage(d4,'heart-soul','firered',7,h2,healed)
        self.assertEqual(f3,healed)
        self.assertEqual(global_ids(d5),global_ids(d))
    def test_fr_box_deposit_escrow_return_and_withdraw(self):
        from xgba_tardis_odyssey_pidgey_condition import native_fr_condition,native_fr_box
        f,d=self.enter();r=read_roster(f,'fr')
        c=dict(hp=17,pp=[35,40,20,0],friendship=91)
        boxes=list(r.boxes);boxes[419]=native_fr_box(self.record,c)
        deposited=write_fr(f,Roster(r.party[:-1],tuple(boxes)))
        h,d2=stage(d,'firered','heart-soul',4,deposited,self.h)
        self.assertEqual(d2['odyssey_custody']['wild']['fr_box_slot'],419)
        self.assertEqual(d2['odyssey_custody']['wild']['condition'],c)
        self.assertEqual(global_ids(d2),global_ids(d))
        self.assertEqual(h,self.h)
        f2,d3=stage(d2,'heart-soul','firered',5,h,deposited)
        self.assertEqual(f2,deposited)
        self.assertEqual(d3['odyssey_custody'],d2['odyssey_custody'])
        r2=read_roster(f2,'fr');box=list(r2.boxes);box[419]=EMPTY
        withdrawn=write_fr(f2,Roster((*r2.party,native_fr_condition(self.record,c)),tuple(box)))
        h2,d4=stage(d3,'firered','heart-soul',6,withdrawn,h)
        self.assertNotIn('fr_box_slot',d4['odyssey_custody']['wild'])
        f3,d5=stage(d4,'heart-soul','firered',7,h2,withdrawn)
        self.assertEqual(f3,withdrawn)
        self.assertEqual(global_ids(d5),global_ids(d))
        unmarked=copy.deepcopy(d2);unmarked.pop('odyssey_pidgey_fr_projection')
        with self.assertRaisesRegex(ValueError,'Unmarked or impossible'):
            stage(unmarked,'heart-soul','firered',5,h,deposited)
        forged=copy.deepcopy(d2);forged['odyssey_custody']['wild']['fr_box_slot']=418
        with self.assertRaisesRegex(ValueError,'PC placement differs'):
            stage(forged,'heart-soul','firered',5,h,deposited)
        # Full box slot collision must not silently evict the canonical mon.
        from xgba_tardis_odyssey_pidgey_projection import with_fr
        collision=list(r.boxes);collision[419]=r.party[0][:80]
        with self.assertRaisesRegex(ValueError,'box slot unavailable'):
            with_fr(Roster(r.party[:-1],tuple(collision)),self.record,condition=c,box_slot=419)
    def test_missing_regional_entitlement(self):
        self.doc['bag']['buckets']=[x for x in self.doc['bag']['buckets'] if x[0]!='talrega']
        with self.assertRaisesRegex(ValueError,'Aerial Ace entitlement'):self.enter()

if __name__=='__main__':unittest.main()
