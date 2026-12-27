"""R111 exact private Ghost origin-only actual direct mCore witness. No donor bytes distributed."""
import os,sys,json,tempfile
from pathlib import Path
from zipfile import ZipFile
from xgba_shared_pc_ledger import *
from xgba_ghost_shared_pc_request import PROFILE,ORIGIN_CART,ORIGIN_LCD
from xgba_paged_pc import migrate_v1
from xgba_resident_pc_coordinator import Checkpoint
from xgba_resident_pc_host import PCHost
from xgba_rr_held_xp_battle import BOOT
from xgba_rr_shared_pc_named import box_name,NAME_OFFSET,NAME_BYTES
from xgba_ghost_shared_pc_numeric import build
from xgba_tardis_party import unpack_record
import contextlib
import argparse
parser=argparse.ArgumentParser(description="Private direct mCore native Ghost-origin selector witness")
parser.add_argument("ghost",type=Path)
parser.add_argument("previous_archive",type=Path)
parser.add_argument("core",type=Path)
args=parser.parse_args()
orig=args.ghost.read_bytes()
archive=args.previous_archive
old=ZipFile(archive).read('ghost-withdrawn-normal.sav')
assert digest(old)=='7cfffa5ef5e38d2ecae63263587e848fa1378bfdbaa19abf7034f0913b006152'
cart=build(orig);assert digest(cart)==ORIGIN_CART
before=read(PROFILE,orig,old);q,row=before.party
assert unpack_record(row)[2]['G'][:2]==b'\1\0' and unpack_record(q)[2]['G'][:2]==b'\xb9\1' and not before.boxed
b=Binding(uid(row),'ghost-grey','ghost-grey.1.0.5.species.0001',(Revision(0,row,(View('ghost-grey',(row,),row[:80]),)),))
bs=(b,);seed=rewrite(before,(Owned(b.identity,0,Position('party',0)),),bs)
initial=read(PROFILE,orig,seed);store=migrate_v1(initialize('ghost-grey',(initial,),bs),bs,{'ghost-grey':PROFILE},120)
out=os.fdopen(os.dup(1),'w');z=os.open('/dev/null',os.O_WRONLY);os.dup2(z,1);os.close(z)
def log(*x):print(*x,file=out,flush=True)
with tempfile.TemporaryDirectory(prefix='xgba-r111-') as tmp:
 cp=Checkpoint(Path(tmp)/'paired.json',bs,'ghost-grey',orig,cart);cp.publish(store,seed,expected_sha=None)
 notices=[]
 def drive(h,spec):
  for tok in spec.split():
   n=int(tok[1:] or 1);count,ns=h.step(None if tok[0]=='-' else tok[0],n)
   assert count==n,(count,n,ns)
   for x in ns:notices.append((x.kind,x.box));log('notice',x.kind,x.box,x.message)
 with PCHost(args.core,cp,direct=True) as h:
  drive(h,BOOT+' b8 -100 b8 -100 b8 -120 -600')
  assert h._session.lcd_hash()==ORIGIN_LCD
  log('native field',h._session.lcd_hash())
  drive(h,'a8 -150 a8 -120 d8 -60 a8 -150 a8 -120')
  log('menu',h._session.lcd_hash(),notices)
  assert ('armed',None) in notices
  drive(h,'a8 -150 a8 -120')
  for _ in range(3):drive(h,'d8 -60 a8 -150 a8 -120')
  for _ in range(30):
   drive(h,'-120')
   if ('committed',111) in notices:break
  log('closed',h._session.lcd_hash(),h._session.ram(0x020370b8,4).hex(),notices)
  assert ('committed',111) in notices
  state,raw,sha=cp.recover();after=read(PROFILE,orig,raw)
  assert after.party==(row,) and state.entries==store.entries and state.cache('ghost-grey').page==110
  assert after.storage[NAME_OFFSET:NAME_OFFSET+NAME_BYTES]==box_name(110) and raw==h._session.flash()
  log('page111',digest(raw),sha,'owned',len(state.entries))
  drive(h,'a8 -150 a8 -120 a8 -150 '+('a1 -100 '*5)+'r8 -30')
  assert h._session.lcd_hash()=='1d12ef2b55a2847fd91b866104d84f3037391c1ad0254eaae89f3dc3192ca761'
  log('native Box111 title/empty storage LCD',h._session.lcd_hash())
  for _ in range(30):
   drive(h,'b1 -100')
   if h._session.lcd_hash()==ORIGIN_LCD:break
  assert h._session.lcd_hash()==ORIGIN_LCD
  drive(h,'s8 -60 d8 -20 d8 -20 d8 -20 d8 -20 a8 -80 a8 -100 a8 -900')
  for _ in range(25):
   drive(h,'-240')
   if ('checkpoint',111) in notices:break
  assert ('checkpoint',111) in notices
  state,raw,sha=cp.recover();after=read(PROFILE,orig,raw)
  assert after.generation==initial.generation+1 and after.party==(row,) and state.entries==store.entries
  log('ordinary Save generation',after.generation,digest(raw),sha)
 with PCHost(args.core,cp,direct=True) as h:
  drive(h,BOOT+' b8 -100 b8 -100 b8 -120 -600')
  assert h._session.flash()==raw and h._session.ram(0x02024029,1)==b'\1'
  pc=int.from_bytes(h._session.ram(0x03005010,4),'little');assert h._session.ram(pc,len(after.storage))==after.storage
  assert h._session.lcd_hash()==ORIGIN_LCD
  log('PASS cold direct mCore native Continue, logical Box111, same single origin owner and all native Flash/storage exact')
