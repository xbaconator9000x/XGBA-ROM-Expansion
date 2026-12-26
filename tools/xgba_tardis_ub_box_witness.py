"""Restricted native Unbound box compression witness. No storage writer.
Verified against two actual native deposits and a cold reopen withdrawal.
Only the reviewed exact Cyndaquil record shape; unknown metadata refuses.
"""
import struct
from pathlib import Path
from hashlib import sha256
from xgba_tardis_ub_shared import banks,LAYOUT,u32,UB_PARTY,UB_PARTY_COUNT,ub_id,VAC,require,project_ub_mon
STRIDE=58
START=4
SLOT1=4
BOX2_SLOT1=4+30*STRIDE
def compress_reviewed(party):
    ub_id(party)
    require(party[27:32]==bytes(5) and party[43]==0 and party[62:69]==bytes(7) and party[76:84]==bytes(8),'Unreviewed compressed fields')
    moves=struct.unpack_from('<4H',party,44)
    require(moves==(33,43,52,0) and party[52:55]==bytes((35,30,25)) and party[55] in (0,35),'Unreviewed move/PP')
    return party[:28]+party[32:43]+sum(v<<(10*i) for i,v in enumerate(moves)).to_bytes(5,'little')+party[56:62]+b'\0'+party[69:76]
def storage(raw):
    _,s=banks(raw);return b''.join(raw[s[i]:s[i]+LAYOUT[i][1]] for i in range(5,14))
def party(raw):
    _,s=banks(raw);b=s[1];n=u32(raw,b+UB_PARTY_COUNT)
    require(1<=n<=6,'Native party count')
    return tuple(raw[b+UB_PARTY+i*100:b+UB_PARTY+(i+1)*100] for i in range(n))
def check_deposit(before,after,at):
    old,new=party(before),party(after);require(len(old)==5 and new==old[1:],'Native deposit party')
    a,b=storage(before),storage(after);slot=compress_reviewed(old[0])
    require(a[at:at+STRIDE]==bytes(STRIDE) and b==a[:at]+slot+a[at+STRIDE:],'Native compressed deposit')
    require(banks(after)[0]==banks(before)[0]+1,'Native Save generation')
    return slot
def check_withdraw(initial,deposit,withdraw):
    old,new=party(initial),party(withdraw);want=bytearray(old[0]);want[55]=35
    require(new==old[1:]+(bytes(want),),'Native withdrawal exact except empty-move PP default')
    require(storage(initial)==storage(withdraw) and banks(withdraw)[0]==banks(deposit)[0]+1,'Native cold withdrawal storage/generation')
    return bytes(want)
def verify(initial,deposit,withdraw,second):
    a,b,c,d=map(Path,(initial,deposit,withdraw,second));x,y,z,w=(p.read_bytes() for p in (a,b,c,d))
    q1=check_deposit(x,y,SLOT1);q2=check_deposit(z,w,BOX2_SLOT1);check_withdraw(x,y,z)
    require(q1[:8]!=q2[:8],'Distinct native deposited identities')
    print('PASS_NATIVE_UNBOUND_COMPRESSED_PC box1slot1=4 box2slot1=1744 stride58 native_deposit_withdraw exact_storage empty_move_pp_normalized')
if __name__=='__main__':
    import sys
    verify(*sys.argv[1:])
