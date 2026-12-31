"""Isolated synthetic native writer test. Never a gameplay acquisition proof."""
from pathlib import Path
from hashlib import sha256
import struct,json,argparse
import xgba_general_ee_inventory as e
from xgba_tardis_hoenn_roster import Roster,fictional_roster,read_roster
from xgba_shared_pc_ledger import Binding,Revision,View,Owned,Position,uid
from regional_bag import RegionalLedger
from xgba_tardis_machine_bag import _ledger_rows
p=argparse.ArgumentParser(description=__doc__)
for key in ('rom','save','hns','out'):p.add_argument(key,type=Path)
a=p.parse_args();a.out.mkdir(exist_ok=False);rom=a.rom.read_bytes();raw=a.save.read_bytes()
assert e.digest(raw)=='722ee2aa9dfe94f558f3ee5991e8384e49960fb10492b25927fbe080b589ea56'

n=e.read_ee(rom,raw);s=n.pc.sections;original=n.party[0]
# Exact existing Cyndaquil, fictional native same-species diagnostic local
# record with distinct PID/name, never presented as a genuine wild capture.
fictional=fictional_roster(Roster((original,),tuple(bytes(80) for _ in range(420)))).party[1]
assert uid(original)!=uid(fictional)
out=bytearray(raw);b=s[1];out[b+e.COUNT]=2;out[b+e.PARTY:b+e.PARTY+200]=fictional+original
key=struct.unpack_from('<H',out,s[0]+e.KEY)[0]
for off,rows in [(0x560,[(168,1),(168,2),(28,5)]),(0x5d8,[(709,1)]),(0x690,[(682,1)])]:
 for i,(item,q) in enumerate(rows):struct.pack_into('<HH',out,b+off+4*i,item,q^key)
struct.pack_into('<H',out,b+0xff6,e.checksum(out[b:b+e.EE_LAYOUT[1][1]]))
seed=bytes(out);n=e.read_ee(rom,seed);(a.out/'ee-diagnostic-seed.sav').write_bytes(seed)
assert n.local==(('items',168,3),('keys',709,1),('machines',682,1))
desired=_ledger_rows({('item:POTION','single-use'):1001,('item:POKE_BALL','single-use'):12,('item:ORAN_BERRY','single-use'):4,('tm:FLAMETHROWER','single-use'):2,('tm:FLAMETHROWER','reusable'):1})
ledger=RegionalLedger(desired,(('emerald',n.local),),'emerald',0)
bag=e.rewrite_bag(rom,seed,ledger,expected_sha=n.sha,expected_generation=n.generation)
nb=e.read_ee(rom,bag);assert nb.local==n.local and nb.party==n.party
assert [(i,q) for i,q in dict(nb.pockets)['items'] if i==28]==[(28,999),(28,2)]
assert ('tm:FLAMETHROWER','reusable',1) not in nb.shared
h=read_roster(a.hns.read_bytes(),'hns').party[0]
assert uid(h)==uid(original)
binding=Binding(uid(original),'heart-soul','reviewed-common-cyndaquil',(Revision(0,h,(View('heart-soul',(h,),h[:80]),View('emerald',(original,),original[:80]))),))
boxed=e.rewrite_pc(rom,bag,(Owned(uid(original),0,Position('box',49)),),(binding,),expected_sha=nb.sha,expected_generation=nb.generation)
box_result=e.read_ee(rom,boxed)
assert box_result.party==(fictional,) and box_result.pc.boxed==((49,original[:80]),) and box_result.local==n.local
(a.out/'ee-diagnostic-box49.sav').write_bytes(boxed)
returned=e.rewrite_pc(rom,boxed,(Owned(uid(original),0,Position('party',1)),),(binding,),expected_sha=box_result.sha,expected_generation=box_result.generation)
z=e.read_ee(rom,returned);assert z.party==(fictional,original) and z.pc.boxed==() and z.shared==box_result.shared
(a.out/'ee-diagnostic-return.sav').write_bytes(returned)
assert e.rewrite_bag(rom,returned,ledger,expected_sha=z.sha,expected_generation=z.generation)==returned
print(json.dumps({'scope':'isolated synthetic local card/seeded local inventory, no genuine acquisition claim','seed':e.digest(seed),'candidate_box49':e.digest(boxed),'candidate_return':e.digest(returned),'shared':box_result.shared,'local':box_result.local,'box':[i for i,_ in box_result.pc.boxed],'native_storage':len(box_result.storage),'grouped_test':'PASS'},indent=2))
