"""R36 distinct native full FR menu diagnostic on exact R32-reviewed source build.
Only the reviewed old return script and two static-list references change.
Original native menu entries are copied unchanged into verified free ROM.
"""
import argparse,struct
from pathlib import Path
from xgba_tardis_direct_ee import menu,build_request,digest,BASE
from xgba_tardis_direct_routes import choices
PIN='e22554fa6c4b3bf968564f4cc0ef3dcfc07653e48c003865b3b779a1ebdb889d'
ENTRY=0x18915f;ANCHOR=bytes.fromhex('6a0f009c9118080905')
FREE=0xff0000
TABLE=0x4caa60;TABLE_COUNT=65;TABLE_SHA='8979784dc6ef3dc9ca281b4cb58c97a6c72e873f19f8613b6c2fff247dfbcdfe'
TABLE_REFS=(0x13802c,0x1383e0)
REQUEST_SHA='a31903a5640c690b793fd3eee958c5c953f5eabeb328c83d29825f5397c326ac'
def patch(raw,request):
    from xgba_tardis_fr_r32_candidate_abi import verify
    verify(raw)
    if len(raw)!=16777216 or digest(raw)!=PIN or raw[ENTRY:ENTRY+len(ANCHOR)]!=ANCHOR:raise ValueError('Wrong reviewed FireRed ROM')
    if digest(request)!=REQUEST_SHA:raise ValueError('Unexpected authored FireRed machine code')
    old_table=raw[TABLE:TABLE+TABLE_COUNT*8]
    if digest(old_table)!=TABLE_SHA:raise ValueError('Native menu table drift')
    script,labels=menu(BASE+FREE+len(request),BASE+FREE+1,current=1,static_id=65,labels=True)
    data=bytearray(request+script)
    while len(data)%4:data.append(0)
    list_ptr=BASE+FREE+len(data)
    for k in ['route'+str(i) for i,_ in choices(1)]+['cancel']:data.extend(struct.pack('<II',labels[k],0))
    table_ptr=BASE+FREE+len(data);data.extend(old_table);data.extend(struct.pack('<IB3x',list_ptr,7))
    if raw[FREE:FREE+len(data)]!=b'\xff'*len(data):raise ValueError('Reserved ROM padding occupied')
    out=bytearray(raw);out[ENTRY:ENTRY+5]=b'\x05'+struct.pack('<I',BASE+FREE+len(request))
    for addr in TABLE_REFS:
        if struct.unpack_from('<I',raw,addr)[0]!=BASE+TABLE:raise ValueError('Native menu table reference drift')
        struct.pack_into('<I',out,addr,table_ptr)
    out[FREE:FREE+len(data)]=data;return bytes(out)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('rom',type=Path);p.add_argument('output',type=Path);p.add_argument('toolchain_bin',type=Path);a=p.parse_args()
    b=patch(a.rom.read_bytes(),build_request(a.toolchain_bin,1))
    with a.output.open('xb') as f:f.write(b)
    print(digest(b))
