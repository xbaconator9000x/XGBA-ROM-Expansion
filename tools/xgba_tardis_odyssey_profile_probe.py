"""Read-only exact Odyssey save ABI observation; no transfers or save writes.
Use only local user-authorized prepared ROM and private native test Flash.
Do not assume a CFRU fork uses Unbound's bag, storage, or record semantics.
"""
import argparse,struct
from pathlib import Path
from hashlib import sha256
from xgba_tardis_unbound_bag_witness import LAYOUT,checksum
SHA='cf763fdf82055ff01fa78176fa2574e0eb3c3b919cef39e6d61da73fa096aad4'
TABLE=0x3fec94
def bank_candidates(raw):
    if len(raw)!=131072:raise ValueError('Expected native 128KiB Flash')
    valid=[];observed=[]
    for bank in (0,0xe000):
        slots={};bad=False;sigset=set();gens=set()
        for off in range(bank,bank+0xe000,4096):
            sid,crc,sig,gen=struct.unpack_from('<HHII',raw,off+0xff4)
            if sid>=14:bad=True;continue
            observed.append((sig,gen))
            if sid in slots or checksum(raw[off:off+LAYOUT[sid][1]])!=crc:bad=True
            slots[sid]=off;sigset.add(sig);gens.add(gen)
        if not bad and len(slots)==14 and len(sigset)==len(gens)==1:
            valid.append((next(iter(gens)),next(iter(sigset)),slots))
    if not valid or len(valid)==2 and valid[0][0]==valid[1][0]:raise ValueError('No unique native complete bank observed')
    g,sig,slots=max(valid,key=lambda r:r[0])
    if any(s==sig and k>g for s,k in observed):raise ValueError('Newer corruption')
    return g,sig,slots
def inspect(rom,raw):
    if len(rom)!=32<<20 or sha256(rom).hexdigest()!=SHA:raise ValueError('Wrong exact Odyssey prepared build')
    if tuple(struct.iter_unpack('<HH',rom[TABLE:TABLE+56]))!=LAYOUT:raise ValueError('Native bank table drift')
    g,sig,slots=bank_candidates(raw);a,b=slots[0],slots[1]
    count=struct.unpack_from('<I',raw,b+0x34)[0]
    if not 0<=count<=6:raise ValueError('No reviewed count at candidate offset')
    records=[]
    for i in range(count):
        p=b+0x38+100*i;r=raw[p:p+100]
        records.append(dict(index=i,sha=sha256(r).hexdigest(),possible_species=struct.unpack_from('<H',r,32)[0],possible_held=struct.unpack_from('<H',r,34)[0],possible_moves=struct.unpack_from('<4H',r,44),possible_level=r[84],possible_met=r[69]))
    storage=b''.join(raw[slots[i]:slots[i]+LAYOUT[i][1]] for i in range(5,14))
    return dict(bank_generation=g,native_signature=hex(sig),save_block_position=struct.unpack_from('<hhBB',raw,b),candidate_party_count=count,candidate_plaintext_records=records,storage_digest=sha256(storage).hexdigest(),storage_first_nonzero=next((i for i,x in enumerate(storage) if x),None),no_writes=True)
if __name__=='__main__':
    import json
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('rom',type=Path);p.add_argument('save',type=Path);a=p.parse_args();print(json.dumps(inspect(a.rom.read_bytes(),a.save.read_bytes()),indent=2))
