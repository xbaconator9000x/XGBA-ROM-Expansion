"""R34 exact native Potion return only. Preserve inactive slots' physical
bytes; inactive records are not authoritative party ownership."""
import json
from pathlib import Path
import sys
from xgba_tardis_shared_transition import stage, native, read_roster, identity, durable_write
from xgba_tardis_shared_potion import EXPECTED_TABLE
from xgba_tardis_hoenn_party import check_crc, check_changes


def preserve_inactive_hns_party(base, projected):
    g, slots, before_items = native(base, 'hns')
    gp, ps, after_items = native(projected, 'hns')
    old, after = read_roster(base, 'hns'), read_roster(projected, 'hns')
    if g != gp or slots != ps or len(old.party) != 1 or len(after.party) != 1:
        raise ValueError('Unsupported native party shape')
    o = slots[1] + 0x23c
    if base[o+86:o+90] != bytes((14,0,20,0)) or projected[o+86:o+90] != bytes((20,0,20,0)):
        raise ValueError('Not exact reviewed healing')
    if before_items != (('items',28,1),) or after_items:
        raise ValueError('Not exact reviewed Potion consumption')
    # The bridge may normalize bytes in inactive slots on roster writes.
    # Revert those non-owned slot bytes, without altering semantic ownership.
    a, b = o+100, o+600
    result = bytearray(projected)
    result[a:b] = base[a:b]
    check_crc(result, slots, EXPECTED_TABLE, [1])
    check_changes(projected, result, set(range(a,b)), slots, [1])
    if native(result,'hns') != native(projected,'hns') or read_roster(result,'hns') != after:
        raise ValueError('Inactive preservation changed canonical state')
    if identity(result,slots[0]) != identity(projected,slots[0]):
        raise ValueError('Inactive preservation changed trainer identity')
    return bytes(result)


def main():
    state,source,target,generation,src,tar,out,candidate=sys.argv[1:]
    path=Path(state);doc=json.loads(path.read_text()) if path.exists() else None
    a,b=Path(src).read_bytes(),Path(tar).read_bytes()
    projected,new=stage(doc,source,target,int(generation),a,b)
    if source == 'firered' and target == 'heart-soul' and generation == '2':
        projected=preserve_inactive_hns_party(b,projected)
    durable_write(Path(out),projected)
    durable_write(Path(candidate),(json.dumps(new,separators=(',',':'))+'\n').encode())
    print('PASS canonical bridge returned verified native projection',flush=True)

if __name__=='__main__':
    main()
