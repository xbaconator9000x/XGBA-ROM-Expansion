#!/usr/bin/env python3
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
ROOT=Path(__file__).resolve().parents[1]
cli=argparse.ArgumentParser(description="Privately verify Burned Tower in native mGBA")
cli.add_argument("--upstream",type=Path,required=True)
cli.add_argument("--private-input",type=Path,required=True)
cli.add_argument("--emulator",type=Path,required=True)
args=cli.parse_args()
priv=args.private_input.resolve()

import xgba_expansion_native_acceptance as a, xgba_resource_sidecar as s, xgba_mgba_run as launch
rom=priv/'ported-private.gba'
ident=json.loads((priv/'emerald-identity.json').read_text())
symbol=subprocess.check_output(['arm-none-eabi-nm','-g',rom.with_suffix('.elf')],text=True)
probe=int([r.split()[0] for r in symbol.splitlines() if r.endswith(' gXgbaExpansionProof')][0],16)
addresses=a.rocket_fly_addresses(symbol)
resources=json.loads((priv/'port-pages.json').read_text())['pages']
with (priv/'runtime-sidecar.bin').open('wb') as out:
 out.seek(a.RESOURCE_OFFSET)
 out.write(a.PAGE_PAYLOAD)
 delta=out.tell()
 out.write((priv/'port-private.bin').read_bytes())
resources=[dict(x,offset=x['offset']+delta) for x in resources]
# Stock home/route assets are still read by the existing expansion loader;
# supply the exact upstream primary/secondary/map pages to keep the witness
# focused on genuine provider faults rather than missing fixture resources.
import xgba_expansion_map_pages as stock
for place in ('LAYOUT_LITTLEROOT_TOWN','LAYOUT_ROUTE101'):
    result=stock.build(args.upstream.resolve(),'emerald',place,priv/'stock-pages'/place,
                      primary_png='data/tilesets/primary/general/tiles.png')
    upstream=s.load_manifest(result['private_manifest'])
    for name, desc in upstream.resources.items():
        if any(old['id']==name for old in resources):
            raise AssertionError('Duplicate stock native resource')
        with upstream.data_path.open('rb') as f:
            f.seek(desc.offset); payload=f.read(desc.length)
        assert hashlib.sha256(payload).hexdigest()==desc.sha256
        with (priv/'runtime-sidecar.bin').open('ab') as f:
            offset=f.tell(); f.write(payload)
        resources.append(dict(id=name,offset=offset,length=len(payload),sha256=desc.sha256))
for k,name in [('m','map'),('p','primary'),('s','secondary')]:
 src=next(r for r in resources if r['id']==f'tre.burned.{name}.00')
 resources.append(dict(src,id=f"rhh.{k}.{ident['layout_id']:04x}.00"))
boot='expansion.emerald.bridge'
manifest=priv/'runtime-sidecar.json'
manifest.write_text(json.dumps(dict(format=s.FORMAT,version=s.VERSION,source_identity=dict(id='rhh-emerald-burned-tower',sha256=hashlib.sha256(rom.read_bytes()).hexdigest()),data_file='runtime-sidecar.bin',resources=[dict(id=boot,offset=a.RESOURCE_OFFSET,length=a.RESOURCE_SIZE,sha256=hashlib.sha256(a.PAGE_PAYLOAD).hexdigest())]+resources)))
emulator=args.emulator.resolve()
try:
 for stage in ('positive','cold','negative'):
  save=priv/'runtime-private.sav'
  if stage=='positive':save.write_bytes(b'\xff'*0x20000)
  digest_before = hashlib.sha256(save.read_bytes()).hexdigest() if stage=='cold' else None
  r=launch.launch(rom,manifest,boot,emulator=emulator,frames=1200,probe_address=probe,expansion_dir=priv,expansion_target='emerald',expansion_overworld=True,
           expansion_rocket=addresses,rocket_flash=save if stage!='negative' else None,rocket_continue=stage=='cold',disabled=stage=='negative',extra_resource_ids=tuple(x['id'] for x in resources))
  marker = {"positive": "PASS_XGBA_TRE_NATIVE_SAVE", "cold": "PASS_XGBA_TRE_COLD_CONTINUE",
            "negative": "PASS_XGBA_ROCKET_FLY_FIRST_LEG target=emerald enabled=0"}[stage]
  if marker not in r.stdout:
   raise AssertionError(f"{stage} did not produce the expected native witness")
  if stage == 'cold':
   if "PASS_XGBA_TRE_COLD_REVISIT" not in r.stdout:
    raise AssertionError("No duplicate-refusal evidence on the cold revisit")
   if hashlib.sha256(save.read_bytes()).hexdigest() != digest_before:
    raise AssertionError("Cold revisit unexpectedly rewrote the Flash save")
  print(stage, marker, flush=True)
finally:
 (priv/'runtime-private.sav').unlink(missing_ok=True)
