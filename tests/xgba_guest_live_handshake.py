"""Run owner-authorized exact native guest paused projection group.
Manifest rows provide [route_id, donor, runtime, seed, candidate_flash].
No native owner publication or active travel occurs.
"""
import argparse,json,subprocess,sys
from pathlib import Path
from xgba_guest_live_plan import guest_plan,digest

def run(binary,manifest,output):
    output=Path(output).resolve();output.mkdir(exist_ok=False)
    m=json.loads(Path(manifest).read_text());assert set(m)=={'firered','unbound','odyssey'}
    receipt={}
    for world,(id,donor,runtime,seed,expected) in m.items():
        rom,seed,expected,donor=map(lambda x:Path(x).resolve(),(runtime,seed,expected,donor))
        before=output/(world+'-before.bin');after=output/(world+'-after.bin');stage=output/(world+'-staged.bin')
        p=subprocess.Popen([str(Path(binary).resolve()),str(id),str(rom),str(seed),str(before),str(stage)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        try:
            for line in p.stdout:
                print(world,line.strip(),flush=True)
                if line.startswith('FROZEN'):break
            else:raise RuntimeError('native guest did not freeze')
            raw=before.read_bytes();f=expected.read_bytes()
            z=guest_plan(world,donor.read_bytes(),rom.read_bytes(),raw,f,expected_before_sha=digest(raw),expected_after_sha=digest(f));after.write_bytes(z)
            p.stdin.write(f'{after} {digest(z)}\n');p.stdin.flush()
            for line in p.stdout:print(world,line.strip(),flush=True)
            if p.wait()!=0 or stage.read_bytes()!=z:raise ValueError('native staging or rollback refused')
            receipt[world]={'frozen_sha':digest(raw),'staged_sha':digest(z),'changed_bytes':sum(a!=b for a,b in zip(raw,z))}
        finally:
            if p.poll() is None:p.kill()
    (output/'receipt.json').write_text(json.dumps(receipt,indent=2));return receipt
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('binary','manifest','output'):p.add_argument(k)
    a=p.parse_args();print(json.dumps(run(a.binary,a.manifest,a.output),indent=2))
