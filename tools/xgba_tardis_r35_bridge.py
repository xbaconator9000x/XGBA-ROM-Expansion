from pathlib import Path
import sys,json
from xgba_tardis_shared_transition import stage,native,read_roster,identity,durable_write
from xgba_tardis_hoenn_party import check_crc,check_changes,HNS_TM
from xgba_tardis_shared_potion import EXPECTED_TABLE
from xgba_tardis_r35_tm_guard import *
from xgba_tardis_r35_tm_receipt import snapshot
def main():
    state,source,target,generation,src,tar,out,candidate=sys.argv[1:]
    path=Path(state);doc=json.loads(path.read_text()) if path.exists() else None
    a,b=Path(src).read_bytes(),Path(tar).read_bytes()
    projected,new=stage(doc,source,target,int(generation),a,b)
    if generation=='1':
        Path(out+'_fr_before').write_bytes(projected)
    if source=='firered' and target=='heart-soul' and generation=='2':
        g,slots,_=native(b,'hns');gp,ps,_=native(projected,'hns')
        require(g==gp and slots==ps,'slot generation changed')
        o=slots[1]+0x23c
        result=bytearray(projected);result[o+100:o+600]=b[o+100:o+600]
        check_crc(result,slots,EXPECTED_TABLE,[1])
        check_changes(projected,result,set(range(o+100,o+600)),slots,[1])
        stable=snapshot(Path(out+'_fr_before').read_bytes(),'fr')
        verify_semantics(stable[0],snapshot(a,'fr')[0],snapshot(b,'hns')[0],snapshot(result,'hns')[0])
        from xgba_tardis_hoenn_roster import unpack_record
        for old,new_raw in ((stable[1],snapshot(a,'fr')[1]),(snapshot(b,'hns')[1],snapshot(result,'hns')[1])):
            require(unpack_record(old)[2]['G'][9]==70 and unpack_record(new_raw)[2]['G'][9]==71,'unexpected native TM friendship delta')
        t=slots[1]+HNS_TM[0]
        verify_flash_delta(b,result,(o,o+100),(t,t+HNS_TM[1]*4),((slots[1]+0xff6,slots[1]+0xff8),))
        projected=bytes(result)
    durable_write(Path(out),projected)
    durable_write(Path(candidate),(json.dumps(new,separators=(',',':'))+'\n').encode())
    print('PASS verified canonical projection',flush=True)
if __name__=='__main__':main()
