"""One closed candidate registry containing native mirrors and local custody.

Migration is a read-only preparation from an existing strict owner. A
candidate is deliberately not a second active owner and cannot accept travel
or Save publication without the independently reviewed live adapters.
"""
from copy import copy
from dataclasses import asdict,replace
from pathlib import Path
from tempfile import TemporaryDirectory,mkstemp
import os,stat,json
from xgba_seven_world_admission import admit,dormant_escrow,PROFILES
from xgba_shared_pc_ledger import digest,require
from xgba_paged_pc import stable,_unique,DurabilityUncertain
from regional_bag import RegionalLedger
SCHEMA='xgba-staged-native-registry-v1'
MAX=12*1024*1024

def _private(path):
    info=path.lstat();require(stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid() and not info.st_mode&0o077 and info.st_size<=MAX,'private staged registry file required')

class StagedRegistry:
    def __init__(self,path,prior,inputs):
        self.path=Path(path);self.prior=prior
        require(self.path.resolve()!=prior.path.resolve(),'separate disposable candidate path required')
        self.inputs={w:tuple(v) for w,v in inputs.items()}
        require(self.inputs and all(PROFILES[w].owner_scope=='dormant-mount' for w in self.inputs),'only reviewed exact dormant worlds may join')
        self.admissions={w:admit(w,*v) for w,v in self.inputs.items()}

    def _base_state(self,base):
        # The exact existing reader validates the saved inner authority with
        # the original trusted registry. It must not read/modify live base.
        with TemporaryDirectory() as t:
            p=Path(t)/'embedded.json';p.write_bytes(base);p.chmod(0o600)
            reader=copy(self.prior);reader.path=p
            return reader.recover_joint()

    def _payload(self,base):
        state,flash,base_sha,bag=self._base_state(base)
        require(not set(flash).intersection(self.inputs),'native world already exists')
        require(bag is not None and bag.active==state.active and bag.generation==state.generation,'base bag owner diverges')
        custody=dormant_escrow(tuple(self.admissions.values()),tuple(e.identity for e in state.entries))
        additional=[]
        # The exact reviewed historical new seeds contain no items/keys.
        # Nonempty new region inventory requires explicit native full-pockets
        # adapter capture; do not infer an empty bucket from a partial reader.
        from xgba_general_fr_codec import read_fr
        from xgba_general_ub_od_codec import read as read_ubod,capture
        for w,(donor,runtime,seed,cold) in self.inputs.items():
            if w=='firered':
                native=read_fr(donor,seed);shared,local=native.shared,native.local
            elif w=='emerald':
                from xgba_general_ee_inventory import capture as ee_capture
                shared,local=ee_capture(donor,seed)
            else:
                native=read_ubod(w,donor,seed);shared,local=capture(w,donor,seed)
            require(not shared,'new dormant shared ownership must be explicitly reconciled before admission')
            additional.append((w,local))
        extended=replace(bag,buckets=tuple(sorted((*bag.buckets,*additional))))
        return dict(schema=SCHEMA,mode='closed-diagnostic-candidate',base_sha=base_sha,base_owner=base.hex(),
            canonical_active=state.active,canonical_generation=state.generation,
            new_worlds={w:dict(admission=asdict(a),flash=self.inputs[w][2].hex()) for w,a in self.admissions.items()},
            regional_bag=asdict(extended),local_custody=custody)

    def prepare(self,expected_base_sha):
        with self.prior._lock():
            self.prior._read_joint()
            base=self.prior.path.read_bytes();require(digest(base)==expected_base_sha,'stale existing owner')
            payload=self._payload(base)
            raw=stable(dict(payload=payload,sha256=digest(stable(payload))))+b'\n'
            require(len(raw)<=MAX,'staged registry exceeds bounded size')
            # Atomic exclusive publication; no overwrite, no source mutation.
            require(not self.path.exists() and not self.path.is_symlink(),'candidate already exists')
            fd,tmp=mkstemp(prefix='.'+self.path.name+'.',dir=self.path.parent)
            try:
                with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
                os.link(tmp,self.path)
                try:
                    parent=os.open(self.path.parent,os.O_RDONLY|os.O_DIRECTORY)
                    try:os.fsync(parent)
                    finally:os.close(parent)
                except OSError as e:raise DurabilityUncertain('candidate durability uncertain') from e
            finally:os.unlink(tmp)
            require(self.prior.path.read_bytes()==base,'existing owner unexpectedly changed')
            return digest(raw)

    def recover(self):
        _private(self.path);raw=self.path.read_bytes()
        try:
            doc=json.loads(raw,object_pairs_hook=_unique);p=doc['payload'];base=bytes.fromhex(p['base_owner'])
            require(set(doc)=={'payload','sha256'} and doc['sha256']==digest(stable(p)) and p==json.loads(stable(self._payload(base))),'staged registry checksum, native mirrors or local custody differs')
        except (KeyError,TypeError,UnicodeError) as e:raise ValueError('invalid staged registry') from e
        state,flashes,_,bag=self._base_state(base)
        merged={**flashes,**{w:bytes.fromhex(x['flash']) for w,x in p['new_worlds'].items()}}
        b=p['regional_bag'];regional=RegionalLedger(tuple(tuple(x) for x in b['shared']),tuple((w,tuple(tuple(r) for r in rows)) for w,rows in b['buckets']),b['active'],b['generation'])
        return state,merged,regional,p['local_custody'],digest(raw)

    def travel(self,*_a,**_kw):
        raise ValueError('staged registry is closed; live native route admission not yet authorized')
    def save(self,*_a,**_kw):
        raise ValueError('staged registry is closed; no live owner publication')
