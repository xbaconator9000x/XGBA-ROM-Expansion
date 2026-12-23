"""Restricted native H&S/EE common Cyndaquil and semantic TM35/Roost proof.
Exact reviewed fixture, source/ROM layout and native save snapshots only.
No generalized bag/party or arbitrary title compatibility is implied.
"""
from pathlib import Path
import struct,argparse
from xgba_tardis_shared_potion import checked_sections,identity,checksum,digest,EXPECTED_TABLE,HNS_SHA
from xgba_tardis_party import decode,unpack_record,pack_record,HNS_PARTY_COUNT,HNS_PARTY,u16,put16
from xgba_tardis_machine_bag import load_profiles,decode as bag_decode,stage as bag_stage,reconcile as bag_reconcile
EE_ROM='aeb8682cfadacfdd9db9395a4140f6b75141e1bf8573b337a97e2cf39ce37dc1'
EE_FIXTURE='a9b272953f812ccbdf077ef72092710b6c69fd4c62471b0efbe30bc31b851096'
HNS_SEEDED='a048cfd086e5dcbfab32ce2f57a9a3cb7d12bad4a364fd8316b8428451ea44ea'
EE_LAYOUT=((0,3884),(0,3968),(3968,3968),(7936,3968),(11904,3664),(0,3968),(3968,3968),(7936,3968),(11904,3968),(15872,3968),(19840,3968),(23808,3968),(27776,3968),(31744,2400))
EE_TABLE=0xc9ebc8
EE_PARTY_COUNT=0x234;EE_PARTY=0x238;EE_FLAG=0x860;EE_FLAGS=0x1270
HNS_ITEMS=(0xe28,1); HNS_TM=(0xaa0,160)
EE_ITEMS=(0x560,30); EE_TM=(0x690,64)
POTION=28;FLAME_TM=616;ROOST_TM=632;FLAME_MOVE=53
def verify_ee(rom):
 b=Path(rom).read_bytes()
 if digest(b)!=EE_ROM or tuple(struct.iter_unpack('<HH',b[EE_TABLE:EE_TABLE+56]))!=EE_LAYOUT:raise ValueError('Unreviewed EE source build/layout')
def pocket(raw,slots,field):
 off,count=field;b=slots[1]+off;key=u16(raw,slots[0]+0xac)
 rows=tuple((i,q^key) for i,q in struct.iter_unpack('<HH',raw[b:b+count*4]))
 if any(bool(i)!=bool(q) for i,q in rows):raise ValueError('Malformed pocket entries')
 active=tuple((i,q) for i,q in rows if i)
 if len({i for i,q in active})!=len(active):raise ValueError('Duplicate pocket IDs')
 return active
def write_pocket(out,slots,field,rows):
 off,count=field;b=slots[1]+off;key=u16(out,slots[0]+0xac)
 if len(rows)>count or len({i for i,q in rows})!=len(rows) or any(not 0<i<65536 or not 0<q<65536 for i,q in rows):raise ValueError('Native pocket capacity or malformed entries')
 for j,(i,q) in enumerate(list(rows)+[(0,0)]*(count-len(rows))):struct.pack_into('<HH',out,b+4*j,i,q^key)
 return set(range(b,b+count*4))
def check_crc(out,slots,layout,sids):
 for i in sids:
  o=slots[i];put16(out,o+0xff6,checksum(out[o:o+layout[i][1]]))
def check_changes(a,b,allow,slots,sids):
 allow|={slots[i]+0xff6+j for i in sids for j in (0,1)}
 if any(x!=y and i not in allow for i,(x,y) in enumerate(zip(a,b))):raise ValueError('Unexpected native Flash mutation')
def stage_hoenn(hns_rom,ee_rom,source,dest):
 if digest(Path(hns_rom).read_bytes())!=HNS_SHA or digest(source)!=HNS_SEEDED or digest(dest)!=EE_FIXTURE:raise ValueError('Exact fictional source/destination inputs required')
 verify_ee(ee_rom)
 hg,hs=checked_sections(source,EXPECTED_TABLE);eg,es=checked_sections(dest,EE_LAYOUT);hb,eb=hs[1],es[1]
 if source[hb+HNS_PARTY_COUNT]!=1 or dest[eb+EE_PARTY_COUNT] or pocket(source,hs,HNS_ITEMS)!=((POTION,1),) or pocket(source,hs,HNS_TM) or pocket(dest,es,EE_ITEMS) or pocket(dest,es,EE_TM):raise ValueError('Unexpected starting party or bag')
 mon=source[hb+HNS_PARTY:hb+HNS_PARTY+100];q=decode(mon,True)
 if q.stats[:2]!=(16,24):raise ValueError('Reviewed injured Cyndaquil required')
 # Fictional test inventory only: add native TM35 and the unsupported Roost TM to the source seed.
 h=bytearray(source);allow=write_pocket(h,hs,HNS_TM,((FLAME_TM,1),(ROOST_TM,1)));check_crc(h,hs,EXPECTED_TABLE,[1]);check_changes(source,h,allow,hs,[1])
 profiles=load_profiles();ledger,local=bag_decode(profiles['johto'],pocket(h,hs,HNS_ITEMS)+pocket(h,hs,HNS_TM));proj=bag_stage(profiles['hoenn'],ledger)
 if local or proj.native!=((POTION,1),(FLAME_TM,1)) or proj.escrow!=(('tm:ROOST','single-use',1),):raise ValueError('Semantic projection differs from expected fixture')
 e=bytearray(dest);z=es[0];who=identity(source,hs[0]);e[z:z+8]=who.name;e[z+8]=who.gender;e[z+10:z+14]=who.trainer_id
 e[eb+EE_PARTY_COUNT]=1;e[eb+EE_PARTY:eb+EE_PARTY+100]=mon
 flag=EE_FLAGS+EE_FLAG//8;sid=1+flag//3968;fo=es[sid]+flag%3968;e[fo]|=1<<(EE_FLAG%8)
 allow={*range(z,z+9),*range(z+10,z+14),eb+EE_PARTY_COUNT,*range(eb+EE_PARTY,eb+EE_PARTY+100),fo}
 allow|=write_pocket(e,es,EE_ITEMS,((POTION,1),));allow|=write_pocket(e,es,EE_TM,((FLAME_TM,1),))
 check_crc(e,es,EE_LAYOUT,[0,1,sid]);check_changes(dest,e,allow,es,[0,1,sid])
 if checked_sections(h,EXPECTED_TABLE)[0]!=hg or checked_sections(e,EE_LAYOUT)[0]!=eg or identity(e,z)!=who or decode(bytes(e[eb+EE_PARTY:eb+EE_PARTY+100]),True)!=q:raise ValueError('Native layout roundtrip failed')
 return bytes(h),bytes(e),proj
def reconcile_hoenn(hns_rom,ee_rom,source,ee_original,ee_saved):
 if digest(Path(hns_rom).read_bytes())!=HNS_SHA or digest(source)!='80866c3eb93d90a609730611a3748645966b48727ed6dc5cd82bdc6b1b1bcd98' or digest(ee_original)!='e99ec4be4912f145f78a60ad20bd5b2f33f6c7ca844de756de3aff9e3132a0e3':raise ValueError('Exact staged fixtures required')
 verify_ee(ee_rom);hg,hs=checked_sections(source,EXPECTED_TABLE);eg,es0=checked_sections(ee_original,EE_LAYOUT);eg1,es=checked_sections(ee_saved,EE_LAYOUT)
 hb,eb=hs[1],es[1];eb0=es0[1]
 if eg1!=eg+1 or identity(ee_saved,es[0])!=identity(source,hs[0]) or ee_saved[eb+EE_PARTY_COUNT]!=1:raise ValueError('Wrong native saved generation/trainer/party')
 orig=source[hb+HNS_PARTY:hb+HNS_PARTY+100];after=ee_saved[eb+EE_PARTY:eb+EE_PARTY+100]
 if ee_original[eb0+EE_PARTY:eb0+EE_PARTY+100]!=orig:raise ValueError('Wrong staged common mon')
 pid,ot,blocks=unpack_record(after);before=decode(orig,True);_,_,old_blocks=unpack_record(orig)
 # Restricted witness: expect only Potion healing and the new third move plus native PP.
 if (pid,ot)!=(before.pid,before.ot) or tuple(struct.unpack_from('<4H',blocks['A']))!=(33,43,FLAME_MOVE,0):raise ValueError('Expected native Flamethrower learned in vacant third slot')
 atk=bytearray(blocks['A']);newpp=atk[10]&127
 if newpp!=15:raise ValueError('Expected real Flamethrower PP')
 growth=bytearray(old_blocks['G']);growth[9]=min(255,growth[9]+1)
 if blocks['G']!=bytes(growth):raise ValueError('Expected the native one-point TM friendship gain and unchanged other growth data')
 for k in 'EM':
  if blocks[k]!=old_blocks[k]:raise ValueError('Unexpected non-move substructure mutation: '+k)
 atk[4:6]=old_blocks['A'][4:6];atk[10]=old_blocks['A'][10]
 if bytes(atk)!=old_blocks['A']:raise ValueError('Unexpected other move or PP mutation')
 if after[8:28]!=orig[8:28] or after[80:86]!=orig[80:86] or struct.unpack_from('<7H',after,86)!=(24,)+before.stats[1:] or u16(after,30)&0x3fff!=0:raise ValueError('Expected only healed HP with same identity/stats')
 profiles=load_profiles();ledger,local=bag_decode(profiles['johto'],pocket(source,hs,HNS_ITEMS)+pocket(source,hs,HNS_TM));proj=bag_stage(profiles['hoenn'],ledger)
 final,local_after=bag_reconcile(proj,pocket(ee_saved,es,EE_ITEMS)+pocket(ee_saved,es,EE_TM))
 if local or local_after or final!=(('tm:ROOST','single-use',1),):raise ValueError('Expected Potion and native TM consumed and Roost retained in escrow')
 dest=bag_stage(profiles['johto'],final);h=bytearray(source)
 allow=set(range(hb+HNS_PARTY,hb+HNS_PARTY+100));h[hb+HNS_PARTY:hb+HNS_PARTY+100]=after
 allow|=write_pocket(h,hs,HNS_ITEMS,());allow|=write_pocket(h,hs,HNS_TM,dest.native);check_crc(h,hs,EXPECTED_TABLE,[1]);check_changes(source,h,allow,hs,[1])
 if checked_sections(h,EXPECTED_TABLE)[0]!=hg or pocket(h,hs,HNS_TM)!=((ROOST_TM,1),) or pocket(h,hs,HNS_ITEMS):raise ValueError('Return semantic bag verification failed')
 return bytes(h)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);[p.add_argument(k,type=Path) for k in ('hns_original','ee_rom','hns_seeded','ee_fixture','output')];a=p.parse_args();h,e,proj=stage_hoenn(a.hns_original,a.ee_rom,a.hns_seeded.read_bytes(),a.ee_fixture.read_bytes());a.output.mkdir(exist_ok=False);(a.output/'hns.sav').write_bytes(h);(a.output/'ee.sav').write_bytes(e);print(digest(h),digest(e),proj.native,proj.escrow)
