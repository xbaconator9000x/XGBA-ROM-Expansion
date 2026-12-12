#!/usr/bin/env python3
from pathlib import Path
import argparse
import hashlib
import json
import re
import os
import subprocess
ROOT=Path(__file__).resolve().parents[1]
cli=argparse.ArgumentParser(description="Privately verify Burned Tower in native mGBA")
cli.add_argument("--upstream",type=Path,required=True)
cli.add_argument("--private-input",type=Path,required=True)
cli.add_argument("--emulator",type=Path,required=True)
cli.add_argument("--goldenrod",type=Path)
cli.add_argument("--sajadi",type=Path)
cli.add_argument("--route35",type=Path)
cli.add_argument("--bryan",type=Path)
cli.add_argument("--kim",type=Path)
cli.add_argument("--mixed",action="store_true")
cli.add_argument("--rocket-pages",type=Path)
cli.add_argument("--rocket-preflight",type=Path)
cli.add_argument("--campaign-power-cut",type=int,choices=(0,1,12000,35000),help="Interrupt a second native Save after real changed NOR bytes (0: uncut control)")
cli.add_argument("--signoff",choices=("loss","missing"))
cli.add_argument("--blackout-cycles",type=int,choices=range(1,9),default=1,
                 help="Explicitly stress repeated native loss, heal and re-entry in one process")
cli.add_argument("--preserved-flash",type=Path,help="Private valid baseline Flash file for the missing-page test")
cli.add_argument("--keep-flash",type=Path,help="Copy verified Flash to this private path after native cold Continue")
cli.add_argument("--mixed-party-fault",choices=("missing","corrupt"))
cli.add_argument("--mixed-stress-laps",type=int,choices=range(1,17),default=1,metavar="1..16")
cli.add_argument("--campaigns",action="store_true",help="Native hinged Fly menu / campaign state acceptance")
cli.add_argument("--campaign-starter",action="store_true",help="Native Birch full-party/PC starter branch")
cli.add_argument("--campaign-firered-starter",action="store_true",help="Independent Oak gift in the four-campaign starter fixture")
cli.add_argument("--campaign-johto-starter",action="store_true",help="Independent Elm gift in the four-campaign starter fixture")
cli.add_argument("--campaign-hns-rom",type=Path)
cli.add_argument("--campaign-hns-decoder",type=Path)
cli.add_argument("--campaign-map-art",action="store_true",help="Use source-specific rendered campaign maps in the Fly picker")
cli.add_argument("--campaign-rocket-first",action="store_true")
cli.add_argument("--campaign-wild-catch",action="store_true")
cli.add_argument("--campaign-rocket-warehouse",action="store_true")
cli.add_argument("--campaign-tre-rom",type=Path)
cli.add_argument("--whole-rocket-donor",type=Path)
cli.add_argument("--whole-rocket-checkpoint",type=Path)
cli.add_argument("--whole-rocket-check",action="store_true")
cli.add_argument("--whole-rocket-saffron",action="store_true")
cli.add_argument("--campaign-monomyth-pages",type=Path)
cli.add_argument("--campaign-athanto-rom",type=Path)
cli.add_argument("--campaign-unbound-pages",type=Path)
cli.add_argument("--new-donor-check",choices=("monomyth","unbound","all-six"))
args=cli.parse_args()
if bool(args.new_donor_check) != bool(args.campaign_monomyth_pages or args.campaign_unbound_pages):
 cli.error("An explicit donor replay must match private new campaign pages")
os.environ.pop("XGBA_NATIVE_NEW_DONOR",None)
if args.campaign_rocket_warehouse != bool(args.campaign_tre_rom):
 cli.error("Warehouse needs its pinned TRE donor ROM")
if args.campaign_rocket_warehouse and (not args.campaign_rocket_first or args.campaign_wild_catch):
 cli.error("Warehouse needs Rocket-first and is independent of wild capture")
os.environ.pop("XGBA_NATIVE_CAMPAIGN_WAREHOUSE",None)
if args.campaign_wild_catch and not args.campaign_rocket_first:
 cli.error("--campaign-wild-catch needs Rocket-first")
os.environ.pop("XGBA_NATIVE_CAMPAIGN_WILD_CATCH",None)
if args.campaign_rocket_first and (not args.campaign_map_art or args.campaign_power_cut is not None):
 cli.error("--campaign-rocket-first requires map-art and is separate from Flash power cut")
os.environ.pop("XGBA_NATIVE_CAMPAIGN_ROCKET_FIRST",None)
if args.campaign_rocket_first: os.environ["XGBA_NATIVE_CAMPAIGN_ROCKET_FIRST"]="1"
if args.campaign_map_art and not args.campaign_johto_starter:
 cli.error("--campaign-map-art requires --campaign-johto-starter")
if args.campaign_johto_starter and (not args.campaign_firered_starter or not args.campaign_hns_rom or not args.campaign_hns_decoder):
 cli.error("--campaign-johto-starter requires FireRed starter mode and the pinned private H&S donor + decoder")
if not args.campaign_johto_starter and (args.campaign_hns_rom or args.campaign_hns_decoder):
 cli.error("H&S donor inputs are only used by the Johto starter fixture")
if args.campaign_firered_starter and not args.campaign_starter:
 cli.error("--campaign-firered-starter requires --campaign-starter")
if args.campaign_starter and not args.campaigns:
 cli.error("--campaign-starter requires --campaigns")
if args.blackout_cycles>1 and args.signoff!="loss":
 cli.error("--blackout-cycles requires --signoff loss")
os.environ["XGBA_NATIVE_BLACKOUTS"]=str(args.blackout_cycles)
if args.mixed_party_fault and (not args.mixed or args.signoff or args.keep_flash):
 cli.error("--mixed-party-fault requires --mixed and is independent of sign-off or exported saves")
if args.mixed_stress_laps > 1 and (not args.mixed or args.signoff or args.mixed_party_fault):
 cli.error("--mixed-stress-laps requires a healthy --mixed fixture")
os.environ["XGBA_NATIVE_MIXED_STRESS_EXTRA"] = str(args.mixed_stress_laps - 1)
os.environ.pop("XGBA_NATIVE_MIXED_PARTY_FAULT", None)
if args.mixed_party_fault:
 os.environ["XGBA_NATIVE_MIXED_PARTY_FAULT"]=args.mixed_party_fault
if args.signoff and not args.sajadi:
 cli.error("--signoff requires --sajadi")
three=args.goldenrod is not None
if three != bool(args.rocket_pages) or three != bool(args.rocket_preflight):
 cli.error("Gold and Rocket provider inputs must be selected together")
if args.preserved_flash and (args.signoff != "missing" or not args.preserved_flash.is_file()):
 cli.error("--preserved-flash requires missing-page sign-off and an existing private Flash file")
if args.keep_flash and args.signoff == "missing":
 cli.error("--keep-flash is for successful save/Continue runs only")
priv=args.private_input.resolve()

import xgba_expansion_native_acceptance as a, xgba_resource_sidecar as s, xgba_mgba_run as launch
rom=priv/('three-world-private.gba' if three else 'ported-private.gba')
os.environ.pop("XGBA_NATIVE_CAMPAIGN_WITNESS", None)
os.environ.pop("XGBA_NATIVE_CAMPAIGN_STARTER", None)
os.environ.pop("XGBA_NATIVE_CAMPAIGN_FIRERED_STARTER", None)
os.environ.pop("XGBA_NATIVE_CAMPAIGN_JOHTO_STARTER", None)
os.environ.pop("XGBA_NATIVE_CAMPAIGN_MAP_ART", None)
ident=json.loads((priv/'emerald-identity.json').read_text())
symbol=subprocess.check_output(['arm-none-eabi-nm','-g',rom.with_suffix('.elf')],text=True)
if args.whole_rocket_check != bool(ident.get("whole_rocket_hop")):
 cli.error("Whole Rocket check must match its isolated source build")
if args.whole_rocket_donor and not args.whole_rocket_check:
 cli.error("Whole Rocket donor is only for its explicit native hop check")
if args.whole_rocket_check:
 os.environ["XGBA_NATIVE_WHOLE_ROCKET_HOP"]=next(r.split()[0] for r in symbol.splitlines() if r.endswith(" gXgbaWholeRocketHop"))
 all_symbols=subprocess.check_output(['arm-none-eabi-nm',rom.with_suffix('.elf')],text=True)
 os.environ["XGBA_NATIVE_WHOLE_ROCKET_START_CURSOR"]=next(r.split()[0] for r in all_symbols.splitlines() if r.endswith(" sStartMenuCursorPos"))
 if args.whole_rocket_donor and args.whole_rocket_checkpoint:
  from xgba_whole_rocket_transfer import preflight_target,SAFFRON,WAREHOUSE
  try:
   preflight_target(args.whole_rocket_donor,args.whole_rocket_checkpoint,SAFFRON if args.whole_rocket_saffron else WAREHOUSE)
  except (OSError,ValueError):
   pass  # Real UI refuses unknown, missing or invalid full targets.
  else:
   os.environ["XGBA_NATIVE_WHOLE_ROCKET_READY"]="1"
if bool(args.campaign_athanto_rom) != bool(ident.get("athanto_chart")):
 cli.error("Exact Athanto chart requires the pinned donor, matching the private build")
if args.campaign_athanto_rom and not args.campaign_monomyth_pages:
 cli.error("Athanto chart requires the Monomyth campaign area")
if args.campaign_map_art != bool(ident.get("campaign_map_art")):
 cli.error("Map art acceptance must match the native fixture")
if args.campaign_map_art:
 os.environ["XGBA_NATIVE_CAMPAIGN_MAP_ART"]="1"
if args.campaign_johto_starter != bool(ident.get("campaign_johto_starter")):
 cli.error("Johto starter acceptance must match the private native build")
if args.campaign_johto_starter:
 os.environ["XGBA_NATIVE_CAMPAIGN_JOHTO_STARTER"]="1"
if args.campaign_firered_starter != bool(ident.get("campaign_firered_starter")):
 cli.error("FireRed starter acceptance must match the private native build")
if args.campaign_firered_starter:
 os.environ["XGBA_NATIVE_CAMPAIGN_FIRERED_STARTER"]="1"
if args.new_donor_check:
 labels=ident.get("new_campaign_layouts",{})
 if bool(args.campaign_monomyth_pages) != ("monooutside" in labels) or bool(args.campaign_unbound_pages) != ("shadowbase" in labels):
  cli.error("Private donor pages must match dedicated native build")
 if args.new_donor_check=="all-six":
  if not args.campaign_map_art or not {"monooutside","shadowbase"} <= labels.keys():
   cli.error("The six-page stress test needs map art and both authenticated donor landings")
  if (labels["monooutside"][0],labels["shadowbase"][0]) != (792,793):
   cli.error("Unexpected native donor layout IDs for the six-page path")
  os.environ["XGBA_NATIVE_NEW_DONOR"]="all-six"
 else:
  m=args.new_donor_check=="monomyth"
  chosen="monooutside" if m else "shadowbase"
  if chosen not in labels: cli.error("Missing exact requested donor landing")
  page=4 if m or not args.campaign_monomyth_pages else 5
  os.environ["XGBA_NATIVE_NEW_DONOR"]=",".join(map(str,(page,labels[chosen][0],40 if m else 1,22 if m else 2,8 if m else 9)))
if args.campaign_rocket_warehouse != bool(ident.get("campaign_rocket_warehouse")):
 cli.error("Warehouse stage must match the matching private build")
if args.campaign_rocket_warehouse:
 os.environ["XGBA_NATIVE_CAMPAIGN_WAREHOUSE"]=next(r.split()[0] for r in symbol.splitlines() if r.endswith(" gXgbaRocketWarehouseWitness"))
 if ident.get("warehouse_actors"):
  os.environ["XGBA_NATIVE_CAMPAIGN_WAREHOUSE_ACTORS"]=next(r.split()[0] for r in symbol.splitlines() if r.endswith(" gObjectEvents"))
if args.campaign_rocket_first != bool(ident.get("campaign_rocket_first")) or args.campaign_wild_catch != bool(ident.get("campaign_wild_catch")):
 cli.error("Rocket-first and wild catch modes must match private native build")
if args.campaign_wild_catch:
 os.environ["XGBA_NATIVE_CAMPAIGN_WILD_CATCH"]=next(r.split()[0] for r in symbol.splitlines() if r.endswith(" gXgbaCampaignWildWitness"))
 detailed_symbols=subprocess.check_output(["arm-none-eabi-nm",str(rom.with_suffix(".elf"))],text=True).splitlines()
 player_choose=int(next(row.split()[0] for row in detailed_symbols if row.endswith(" PlayerHandleChooseAction")),16)
 ordered=[int(row.split()[0],16) for row in detailed_symbols if row.endswith(" HandleInputChooseAction")]
 handler,= [value for value in ordered if 0<value-player_choose<0x200]
 callbacks=next(row.split()[0] for row in detailed_symbols if row.endswith(" gBattlerControllerFuncs"))
 os.environ["XGBA_NATIVE_CAMPAIGN_WILD_ACTION"]=f"{callbacks},{handler|1:08x}"

if args.campaign_starter != bool(ident.get("campaign_starter")):
 cli.error("Acceptance starter mode must match the private native build")
if args.campaign_starter:
 os.environ["XGBA_NATIVE_CAMPAIGN_STARTER"]=next(r.split()[0] for r in symbol.splitlines() if r.endswith(" gXgbaCampaignStarterWitness"))
if args.campaigns != bool(ident.get("campaigns")) or (args.campaigns and (not three or args.sajadi)):
 cli.error("Campaigns requires the bounded native fixture with Rocket and Goldenrod sidecars, without trainers")
if args.campaigns:
 os.environ["XGBA_NATIVE_CAMPAIGN_WITNESS"]=next(r.split()[0] for r in symbol.splitlines() if r.endswith(" gXgbaCampaignFlyWitness"))
if bool(args.route35)!=bool(ident.get("route35")):
 cli.error("Route 35 requires matching private pages and native fixture")
if bool(args.bryan)!=bool(ident.get("bryan")):
 cli.error("Bryan requires matching private pages and native fixture")
if bool(args.kim)!=bool(ident.get("kim")) or (args.kim and not args.bryan):
 cli.error("Kim requires matching private pages and the same-map fixture")
if args.mixed != bool(ident.get("mixed")) or (args.mixed and not args.kim):
 cli.error("Mixed Kim mode requires the matching native fixture")
if args.mixed:
 from xgba_tre_scene_preflight import SOURCE_HASH
 mix_manifest=json.loads((args.kim/'private-manifest.json').read_text())
 if mix_manifest.get("rocket_source_sha256") != SOURCE_HASH or {r["id"].rsplit(".",2)[-2] for r in mix_manifest["pages"]} != {"text","portrait","party"}:
  cli.error("Expected the three mixed pages, with stock Emerald field art and a verified TRE party")
 os.environ["XGBA_NATIVE_MIXED_KIM"]="1"
if args.kim:
 os.environ["XGBA_NATIVE_KIM"]="1"
if args.bryan:
 os.environ["XGBA_NATIVE_BRYAN"]="1"
if args.route35:
 if not three or ident["route35"]!={"gate":[788,59],"route":[789,60]}:
  cli.error("Native Route 35 fixture layouts changed")
 os.environ["XGBA_NATIVE_ROUTE35"]="1"
probe=int([r.split()[0] for r in symbol.splitlines() if r.endswith(' gXgbaExpansionProof')][0],16)
addresses=a.rocket_fly_addresses(symbol)
if args.mixed_stress_laps > 1:
 def sym(name): return int(next(r.split()[0] for r in symbol.splitlines() if r.endswith(" "+name)),16)
 os.environ["XGBA_NATIVE_STRESS_PARTY_PTR"]=str(sym("gPlayerPartyPtr"))
 os.environ["XGBA_NATIVE_STRESS_COUNT_PTR"]=str(sym("gPlayerPartyCountPtr"))
if three:
 gold_witness=int([r.split()[0] for r in symbol.splitlines() if r.endswith(' gXgbaGoldenrodNpcWitness')][0],16)
 addresses+= (gold_witness,)
if args.sajadi:
 if not three or not ident.get("sajadi"):cli.error("Sajadi expects the native battle-enabled three-world build")
 for name in ('gXgbaImportedTrainerWitness','gHeap'):
  addresses+=(int([r.split()[0] for r in symbol.splitlines() if r.endswith(' '+name)][0],16),)
if args.signoff == "loss":
 player_party=int([r.split()[0] for r in symbol.splitlines() if r.endswith(' gParties')][0],16)
rocket_dir=args.rocket_pages.resolve() if three else priv
resources=json.loads((rocket_dir/'port-pages.json').read_text())['pages']
with (priv/'runtime-sidecar.bin').open('wb') as out:
 out.seek(a.RESOURCE_OFFSET)
 out.write(a.PAGE_PAYLOAD)
 delta=out.tell()
 out.write((rocket_dir/'port-private.bin').read_bytes())
resources=[dict(x,offset=x['offset']+delta) for x in resources]
# Stock home/route assets are still read by the existing expansion loader;
# supply the exact upstream primary/secondary/map pages to keep the witness
# focused on genuine provider faults rather than missing fixture resources.
import xgba_expansion_map_pages as stock
stock_layouts=('LAYOUT_LITTLEROOT_TOWN','LAYOUT_ROUTE101')
if args.signoff=='loss': stock_layouts+=('LAYOUT_PETALBURG_CITY',)
for place in stock_layouts:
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
 resources.append(dict(src,id=f"rhh.{k}.{ident.get('layout_id',ident.get('rocket_layout')):04x}.00"))
if three:
 from xgba_tre_room_port import read_exact_pages
 original=read_exact_pages(args.rocket_preflight.resolve())
 raw_dialogue=b""
 for label in ("text-1.bin","text-2.bin","text-4.bin"):
  b=original[label]
  if not 2<=len(b)<=128 or b[-1]!=0xff or b.count(0xff)!=1:
   raise ValueError("Source dialogue exceeds its verified staging block")
  raw_dialogue+=b.ljust(128,b"\xff")
 with (priv/'runtime-sidecar.bin').open('ab') as out:
  offset=out.tell()
  out.write(raw_dialogue)
 resources.append(dict(id="tre.burned.dialogue.00",offset=offset,length=len(raw_dialogue),
                       sha256=hashlib.sha256(raw_dialogue).hexdigest()))
 gold=args.goldenrod.resolve()
 route=args.route35.resolve() if args.route35 else None
 sources=[(gold,row) for row in json.loads((gold/'private-manifest.json').read_text())['pages']
          if not route or row["id"] in ("hns.goldenrod.npc.00","hns.goldenrod.event.00")]
 if route:
  sources.extend((route,row) for row in json.loads((route/'private-manifest.json').read_text())['pages'])
 for bank,row in sources:
  p=bank/row['file']
  if p.parent != bank or p.name != row['file']:
   raise AssertionError("Unexpected Goldenrod host path")
  data=p.read_bytes()
  if len(data)!=row['length'] or hashlib.sha256(data).hexdigest()!=row['sha256']:
   raise AssertionError("Goldenrod provider input broke its source identity")
  with (priv/'runtime-sidecar.bin').open('ab') as out:
   offset=out.tell()
   out.write(data)
  resources.append(dict(id=row['id'],offset=offset,length=len(data),sha256=row['sha256']))
 maps=[("goldenrod",ident["goldenrod_layout"],"johto_outdoor" if route else "goldenrod")]
 if route: maps.extend((("route35gate",788,"route35gate"),("route35",789,"johto_outdoor")))
 for name,layout,tiles in maps:
  for kind,page,area in (("m","grid",name),("p","primary",tiles),("s","secondary",tiles)):
   original=next(e for e in resources if e["id"]==f"hns.{area}.{page}.00")
   resources.append(dict(original,id=f"rhh.{kind}.{layout:04x}.00"))
for trainer,prefix in ((args.sajadi,"tre.burned.sajadi."),(args.bryan,"hns.route35.bryan."),(args.kim,"hns.route35.kim.")):
 if not trainer: continue
 root=trainer.resolve()
 for row in json.loads((root/'private-manifest.json').read_text())['pages']:
  if args.signoff == "missing" and row["id"] == "tre.burned.sajadi.portrait.00":
   continue
  f=root/row['file']
  if f.parent!=root or not row['id'].startswith(prefix):
   raise ValueError("Unexpected Sajadi resource")
  data=f.read_bytes()
  if len(data)!=row['length'] or hashlib.sha256(data).hexdigest()!=row['sha256']:
   raise ValueError("Invalid Sajadi asset digest")
  if row["id"] == "hns.route35.kim.party.00" and args.mixed_party_fault:
   if args.mixed_party_fault == "missing":
    continue
   # Flip a byte in the assembled sidecar, not the source or declared hash.
   data=bytes((data[0]^1,))+data[1:]
  with (priv/'runtime-sidecar.bin').open('ab') as out:
   offset=out.tell(); out.write(data)
  resources.append(dict(id=row['id'],offset=offset,length=len(data),sha256=row['sha256']))
if args.campaigns:
 from xgba_firered_pallet_pages import append_pages
 append_pages(args.upstream.resolve(),priv/'runtime-sidecar.bin',ident['pallet_layout'],resources,oak=args.campaign_firered_starter)
if args.campaign_johto_starter:
 from xgba_hns_new_bark_pages import append_pages
 append_pages(args.campaign_hns_rom.resolve(),args.campaign_hns_decoder.resolve(),
              priv/'runtime-sidecar.bin',ident['new_bark_layout'],resources)
if args.campaign_map_art:
 from xgba_campaign_map_art import append_pages
 append_pages(args.campaign_hns_rom.resolve(),priv/'runtime-sidecar.bin',resources)
if args.campaign_rocket_warehouse:
 from xgba_tre_warehouse_preflight import pack_world
 from tempfile import TemporaryDirectory
 with TemporaryDirectory(dir=priv) as tmp:
  pack_world(args.campaign_tre_rom.resolve(),args.campaign_hns_decoder.resolve(),Path(tmp),
             priv/'runtime-sidecar.bin',ident['campaign_rocket_warehouse'],resources)
 if ident.get("warehouse_actors"):
  from xgba_tre_warehouse_actors import read
  data,_=read(args.campaign_tre_rom.resolve())
  with (priv/'runtime-sidecar.bin').open('ab') as sidecar:
   pos=sidecar.tell()
   sidecar.write(data)
  resources.append(dict(id="tre.warehouse.actors.00",offset=pos,length=len(data),
                        sha256=hashlib.sha256(data).hexdigest()))

if args.new_donor_check:
 from xgba_new_campaign_pages import append
 for k,path in (("monomyth",args.campaign_monomyth_pages),("unbound",args.campaign_unbound_pages)):
  if path:
   append(k,path.resolve(),priv/'runtime-sidecar.bin',ident["new_campaign_layouts"],resources)
if args.campaign_athanto_rom:
 from xgba_monomyth_athanto_chart import append as append_athanto_chart
 append_athanto_chart(args.campaign_athanto_rom.resolve(),priv/'runtime-sidecar.bin',resources)
boot='expansion.emerald.bridge'
manifest=priv/'runtime-sidecar.json'
manifest.write_text(json.dumps(dict(format=s.FORMAT,version=s.VERSION,source_identity=dict(id='rhh-emerald-burned-tower',sha256=hashlib.sha256(rom.read_bytes()).hexdigest()),data_file='runtime-sidecar.bin',resources=[dict(id=boot,offset=a.RESOURCE_OFFSET,length=a.RESOURCE_SIZE,sha256=hashlib.sha256(a.PAGE_PAYLOAD).hexdigest())]+resources)))
emulator=args.emulator.resolve()
party_saved=None
if args.whole_rocket_check:
 save=priv/'whole-hop-source.private.sav'
 save.write_bytes(b'\xff'*0x20000)
 result=launch.launch(rom,manifest,boot,emulator=emulator,frames=1200,probe_address=probe,
                      expansion_dir=priv,expansion_target='emerald',expansion_overworld=True,
                      expansion_rocket=addresses,rocket_flash=save,extra_resource_ids=tuple(x["id"] for x in resources))
 print(next(l for l in result.stdout.splitlines() if l.startswith("PASS_XGBA_WHOLE_ROCKET_SOURCE")),flush=True)
 raise SystemExit(0)
if args.campaign_rocket_warehouse:
 result=launch.launch(rom,manifest,boot,emulator=emulator,frames=1200,probe_address=probe,
                      expansion_dir=priv,expansion_target='emerald',expansion_overworld=True,
                      expansion_rocket=addresses,extra_resource_ids=tuple(x['id'] for x in resources))
 print(next(line for line in result.stdout.splitlines() if line.startswith("PASS_XGBA_CAMPAIGN_WAREHOUSE")),flush=True)
 raise SystemExit(0)
if args.new_donor_check:
 observe=os.getenv('XGBA_TEST_EXISTING_COLD_FLASH')
 save=priv/('runtime-cold-observation.sav' if observe else 'runtime-private.sav')
 if not observe:
  save.write_bytes(b'\xff'*0x20000)
 kwargs=dict(emulator=emulator,frames=1200,probe_address=probe,expansion_dir=priv,
             expansion_target='emerald',expansion_overworld=True,expansion_rocket=addresses,
             rocket_flash=save,extra_resource_ids=tuple(x["id"] for x in resources))
 if observe:
  source=Path(observe).resolve(strict=True)
  physical=source.read_bytes()
  if len(physical) not in (0x20000,0x20010):
   raise ValueError("Cold native witness requires an exact Flash file")
  flash=physical[:0x20000]
  if flash==b'\xff'*0x20000 or source==save.resolve():
   raise ValueError("Use a committed source Flash and a fresh output directory")
  with save.open('xb') as output:
   output.write(flash)
  if os.environ.get('XGBA_TEST_COLD_LOAD_PHASE')=='missing':
   kwargs['extra_resource_ids']=tuple(k for k in kwargs['extra_resource_ids'] if not
       (k.startswith('new.monooutside.') or k.startswith('rhh.m.0318.') or k.startswith('rhh.p.0318.') or k.startswith('rhh.s.0318.')))
  cold=launch.launch(rom,manifest,boot,rocket_continue=True,**kwargs)
  print(cold.stdout); print(cold.stderr)
  assert save.read_bytes()[:0x20000]==flash and source.read_bytes()==physical
  print('SAME_PHYSICAL_FLASH_SHA256',hashlib.sha256(flash).hexdigest(),flush=True)
  raise SystemExit(0)
 live=launch.launch(rom,manifest,boot,**kwargs)
 if os.getenv('XGBA_TEST_MAKE_REWARD_FLASH'):
  print(live.stdout)
  assert 'PASS_XGBA_CAMPAIGN_NEW_DONOR_LIVE layout=792 visit=103' in live.stdout
  assert save.read_bytes()[:0x20000]!=b'\xff'*0x20000
  raise SystemExit(0)
 if os.getenv('XGBA_TEST_LOCAL_SHORT_READ'):
  print(live.stdout); print(live.stderr)
  if os.getenv('XGBA_TEST_SAVE_REFUSAL'):
   before=save.read_bytes()[:0x20000]
   assert before!=b'\xff'*0x20000
   copy=priv/'runtime-fault-cold-copy.sav'
   copy.write_bytes(before)
   cold=launch.launch(rom,manifest,boot,rocket_continue=True,**dict(kwargs,rocket_flash=copy))
   print(cold.stdout)
   keep=r"layout=(\d+) visit=(\w+) party=(\w+) reward=(\d+)"
   assert re.search(r"PASS_XGBA_LOCAL_SHORT_SAVE "+keep,live.stdout).groups()==re.search(r"PASS_XGBA_LOCAL_SHORT_COLD "+keep,cold.stdout).groups()
   assert copy.read_bytes()[:0x20000]==before
   print('cold_nor_unchanged= True')
  else:
   print('flash_nor_unchanged=',save.read_bytes()[:0x20000]==b'\xff'*0x20000)
  raise SystemExit(0)
 first=next(l for l in live.stdout.splitlines() if l.startswith("PASS_XGBA_CAMPAIGN_NEW_DONOR_LIVE"))
 print(first,flush=True)
 physical=save.read_bytes()
 if len(physical) not in (0x20000,0x20010):
  raise AssertionError(f"Unexpected native save size {len(physical)}")
 # mGBA may append its 16-byte RTC metadata. Continue on a public-ABI-sized
 # copy of the exact NOR bytes; preserve the original emulator file as evidence.
 verify_save=priv/'runtime-cold-copy.sav'
 verify_save.write_bytes(physical[:0x20000])
 delta=hashlib.sha256(physical[:0x20000]).hexdigest()
 cold=launch.launch(rom,manifest,boot,rocket_continue=True,**dict(kwargs,rocket_flash=verify_save))
 second=next(l for l in cold.stdout.splitlines() if l.startswith("PASS_XGBA_CAMPAIGN_NEW_DONOR_COLD"))
 assert re.search("party=([0-9a-f]+)",first)[1]==re.search("party=([0-9a-f]+)",second)[1]
 assert hashlib.sha256(verify_save.read_bytes()[:0x20000]).hexdigest()==delta
 print(second,"flash_unchanged=1",flush=True)
 raise SystemExit(0)
if args.campaign_power_cut is not None:
 if not args.campaign_map_art: cli.error("--campaign-power-cut requires the full map-art fixture")
 save=priv/'runtime-private.sav'
 save.write_bytes(b'\xff'*0x20000)
 params=dict(emulator=emulator,frames=1200,probe_address=probe,expansion_dir=priv,expansion_target='emerald',
             expansion_overworld=True,expansion_rocket=addresses,rocket_flash=save,
             extra_resource_ids=tuple(x['id'] for x in resources))
 try:
  os.environ["XGBA_CAMPAIGN_FLASH_BASELINE"]="1"
  baseline=launch.launch(rom,manifest,boot,**params)
 finally:
  os.environ.pop("XGBA_CAMPAIGN_FLASH_BASELINE",None)
 first=next(line for line in baseline.stdout.splitlines() if line.startswith("PASS_XGBA_CAMPAIGN_FLASH_BASELINE"))
 try:
  os.environ["XGBA_CAMPAIGN_FLASH_CUT"]=str(args.campaign_power_cut)
  cut=launch.launch(rom,manifest,boot,rocket_continue=True,**params)
 finally:
  os.environ.pop("XGBA_CAMPAIGN_FLASH_CUT",None)
 key="PASS_XGBA_CAMPAIGN_FLASH_CUT" if args.campaign_power_cut else "PASS_XGBA_CAMPAIGN_ROUNDTRIP"
 print(next(line for line in cut.stdout.splitlines() if line.startswith(key)),flush=True)
 digest=hashlib.sha256(save.read_bytes()).hexdigest()
 try:
  os.environ["XGBA_CAMPAIGN_FLASH_RECOVER"]="1"
  recovered=launch.launch(rom,manifest,boot,rocket_continue=True,**params)
 finally:
  os.environ.pop("XGBA_CAMPAIGN_FLASH_RECOVER",None)
 roll=next(line for line in recovered.stdout.splitlines() if line.startswith("PASS_XGBA_CAMPAIGN_FLASH_RECOVER"))
 if hashlib.sha256(save.read_bytes()).hexdigest()!=digest: raise AssertionError("Recovery modified the interrupted Flash image")
 expect="old" if args.campaign_power_cut else "new"
 if f"snapshot={expect}" not in roll: raise AssertionError(f"Expected native Flash slot: {expect}")
 if re.search(r"party=([0-9a-f]{8})",first)[1]!=re.search(r"party=([0-9a-f]{8})",roll)[1]:
  raise AssertionError("Cold recovery changed the original six-member party")
 print(roll,"flash_unchanged=1",flush=True)
 raise SystemExit(0)
try:
 for stage in (('fault',) if args.mixed_party_fault else ('missing',) if args.signoff=="missing" else ('positive','cold','negative')):
  if args.signoff:
   os.environ["XGBA_SAJADI_SIGNOFF"]=args.signoff if stage in ("positive","missing") else "headless"
  stage_addresses=addresses+((player_party,) if args.signoff=="loss" and stage=="positive" else ())
  save=priv/'runtime-private.sav'
  if stage in ('positive','missing','fault'):
   initial=args.preserved_flash.read_bytes() if args.preserved_flash else b'\xff'*0x20000
   if len(initial)!=0x20000: raise AssertionError("Private Flash input must be exactly 128 KiB")
   save.write_bytes(initial)
  digest_before = hashlib.sha256(save.read_bytes()).hexdigest() if stage in ('cold','missing','fault') else None
  r=launch.launch(rom,manifest,boot,emulator=emulator,frames=1200,probe_address=probe,expansion_dir=priv,expansion_target='emerald',expansion_overworld=True,
           expansion_rocket=stage_addresses,rocket_flash=save if stage!='negative' else None,rocket_continue=stage=='cold' or bool(args.preserved_flash),disabled=stage=='negative',extra_resource_ids=tuple(x['id'] for x in resources))
  if args.campaigns:
   key = {"positive": "PASS_XGBA_CAMPAIGN_ROUNDTRIP", "cold": "PASS_XGBA_CAMPAIGN_COLD", "negative": "PASS_XGBA_CAMPAIGN_DISABLED"}[stage]
   line=next((line for line in r.stdout.splitlines() if line.startswith(key)),None)
   if not line: raise AssertionError(f"Missing campaign witness: {stage}")
   print(line,flush=True)
   if args.campaign_starter and stage in ("positive","cold"):
    starter_key={"positive":"PASS_XGBA_CAMPAIGN_STARTER_NATURAL","cold":"PASS_XGBA_CAMPAIGN_STARTER_COLD"}[stage]
    starter_line=next((line for line in r.stdout.splitlines() if line.startswith(starter_key)),None)
    if not starter_line: raise AssertionError(f"Missing native starter witness: {stage}")
    print(starter_line,flush=True)
   if args.campaign_firered_starter and stage in ("positive","cold"):
    oak_key={"positive":"PASS_XGBA_CAMPAIGN_FIRERED_NATURAL","cold":"PASS_XGBA_CAMPAIGN_FIRERED_COLD"}[stage]
    oak_line=next((line for line in r.stdout.splitlines() if line.startswith(oak_key)),None)
    if not oak_line: raise AssertionError(f"Missing native Oak starter witness: {stage}")
    print(oak_line,flush=True)
   if args.campaign_johto_starter and stage in ("positive","cold"):
    elm_key={"positive":"PASS_XGBA_CAMPAIGN_JOHTO_NATURAL","cold":"PASS_XGBA_CAMPAIGN_JOHTO_COLD"}[stage]
    elm_line=next((line for line in r.stdout.splitlines() if line.startswith(elm_key)),None)
    if not elm_line: raise AssertionError(f"Missing native Elm starter witness: {stage}")
    print(elm_line,flush=True)
   if args.campaign_wild_catch and stage in ("positive","cold"):
    key="PASS_XGBA_CAMPAIGN_WILD" if stage=="positive" else "PASS_XGBA_CAMPAIGN_WILD_COLD"
    wild_line=next(line for line in r.stdout.splitlines() if line.startswith(key+" "))
    specimen=re.search(r"species=(\d+) pid=([0-9a-f]{8})",wild_line).groups()
    if stage=="positive": wild_saved=specimen
    elif specimen!=wild_saved: raise AssertionError("Cold Continue changed the exact wild specimen")
    print(wild_line,flush=True)
   if args.campaign_rocket_first and stage=="positive":
    print(next(line for line in r.stdout.splitlines() if line.startswith("PASS_XGBA_CAMPAIGN_ROCKET_FIRST")),flush=True)
   if stage=="positive":
    party_saved=re.search(r"party=([0-9a-f]{8})",line)[1]
    if args.campaign_map_art:
     from PIL import Image
     from itertools import combinations
     art_key="PASS_XGBA_CAMPAIGN_MAP_ART"
     art_line=next((line for line in r.stdout.splitlines() if line.startswith(art_key)),None)
     if not art_line: raise AssertionError("Missing native campaign map-art witness")
     charts={}
     for page in ("rocket","hoenn","johto","firered"):
      # Audit visible world geometry and frame only; ignore page/destination labels below Y=128.
      capture="rocket-revisit" if args.campaign_rocket_first and page=="rocket" else page
      with Image.open(priv/f"rhh-emerald-external-campaign-fly-{capture}.png") as lcd:
       if lcd.size!=(240,160): raise AssertionError("Only actual native LCD frame dimensions qualify")
       charts[page]=list(lcd.convert("RGB").crop((0,0,240,128)).getdata())
     for left,right in combinations(charts,2):
      delta=sum(a!=b for a,b in zip(charts[left],charts[right]))
      if delta < 200: raise AssertionError(f"Fly charts do not visibly distinguish {left} and {right}: {delta}")
     print(art_line,flush=True)
   if stage=="cold":
    if re.search(r"party=([0-9a-f]{8})",line)[1]!=party_saved:
     raise AssertionError("Cold Continue changed the native campaign party")
    if hashlib.sha256(save.read_bytes()).hexdigest()!=digest_before:
     raise AssertionError("Cold Continue rewrote Flash unexpectedly")
   continue
  if stage == "fault":
   witness=next((line for line in r.stdout.splitlines() if line.startswith("PASS_XGBA_MIXED_PARTY_FAULT ")),None)
   if not witness or hashlib.sha256(save.read_bytes()).hexdigest()!=digest_before:
    raise AssertionError("Mixed party fault did not refuse the route and preserve Flash")
   print(witness,"flash_unchanged=1",flush=True)
   continue
  if stage == "missing":
   key="PASS_XGBA_SAJADI_MISSING_PORTRAIT"
   if key not in r.stdout or hashlib.sha256(save.read_bytes()).hexdigest()!=digest_before:
    raise AssertionError("Missing portrait did not preserve Flash bytes and refuse in game")
   print(next(line for line in r.stdout.splitlines() if line.startswith(key)), "flash_unchanged=1",flush=True)
   continue
  if stage=="positive" and args.signoff=="loss":
   lines=[line for line in r.stdout.splitlines() if line.startswith("PASS_XGBA_SAJADI_BLACKOUT")]
   for cycle in range(1,args.blackout_cycles+1):
    for mark in ("PASS_XGBA_SAJADI_BLACKOUT","PASS_XGBA_SAJADI_BLACKOUT_REENTRY"):
     if sum(line.startswith(f"{mark} cycle={cycle} ") for line in lines)!=1:
      raise AssertionError(f"Missing separate native {mark} witness for cycle {cycle}")
   for line in lines: print(line,flush=True)
   heap=next((line for line in r.stdout.splitlines() if line.startswith("PASS_XGBA_SAJADI_RETURN_HEAP")),None)
   if not heap: raise AssertionError("Missing passive final return heap measurement")
   print(heap,flush=True)
  marker = {"positive": "PASS_XGBA_TRE_NATIVE_SAVE", "cold": "PASS_XGBA_TRE_COLD_CONTINUE",
            "negative": "PASS_XGBA_ROCKET_FLY_FIRST_LEG target=emerald enabled=0"}[stage]
  if marker not in r.stdout:
   raise AssertionError(f"{stage} did not produce the expected native witness")
  if args.bryan and stage in ("positive","cold"):
   key="PASS_XGBA_NATIVE_BRYAN" if stage=="positive" else "PASS_XGBA_NATIVE_BRYAN_COLD"
   line=next((line for line in r.stdout.splitlines() if line.startswith(key+" ")),None)
   if not line: raise AssertionError("Missing Bryan's distinct native battle witness")
   print(line,flush=True)
  if args.kim and stage in ("positive","cold"):
   key="PASS_XGBA_NATIVE_KIM" if stage=="positive" else "PASS_XGBA_NATIVE_KIM_COLD"
   line=next((line for line in r.stdout.splitlines() if line.startswith(key+" ")),None)
   if not line: raise AssertionError("Missing Kim's distinct native battle witness")
   print(line,flush=True)
  if args.mixed_stress_laps > 1 and stage=="positive":
   key=f"PASS_XGBA_MIXED_ROUTE_STRESS laps={args.mixed_stress_laps} "
   line=next((line for line in r.stdout.splitlines() if line.startswith(key)),None)
   if not line: raise AssertionError("Missing repeated native crossings witness")
   print(line,flush=True)
  if args.mixed and stage=="positive":
   key="PASS_XGBA_MIXED_TRAINER"
   line=next((line for line in r.stdout.splitlines() if line.startswith(key+" ")),None)
   if not line: raise AssertionError("Missing native mixed-art and move proof")
   print(line,flush=True)
  if args.route35 and stage=="positive":
   key="PASS_XGBA_NATIVE_ROUTE35"
   line=next((line for line in r.stdout.splitlines() if line.startswith(key)),None)
   if not line: raise AssertionError("Missing actual Route 35 crossings")
   print(line,flush=True)
  if three and stage == 'positive' and 'PASS_XGBA_THREE_WORLD_ROUTE' not in r.stdout:
   raise AssertionError("No three-world Fly and original Goldenrod dialogue witness")
  if args.sajadi and stage in ('positive','cold'):
   key='PASS_XGBA_SAJADI_BATTLE' if stage=='positive' else 'PASS_XGBA_SAJADI_COLD_DEFEAT'
   witness=next((line for line in r.stdout.splitlines() if line.startswith(key)),None)
   if not witness:raise AssertionError(f"{stage} missing Sajadi battle witness")
   print(witness,flush=True)
   if stage=="cold":
    visit=next((line for line in r.stdout.splitlines() if line.startswith("PASS_XGBA_SAJADI_COLD_REVISIT")),None)
    if not visit: raise AssertionError("Cold save did not prove an actual interaction with defeated trainer")
    print(visit,flush=True)
  if three and stage in ('positive','cold'):
   label='SAVED' if stage=='positive' else 'COLD'
   m=re.search(r'^XGBA_THREE_WORLD_PARTY_'+label+r' ([0-9a-f]{8})$',r.stdout,re.M)
   if not m or m[1]=='00000000':
    raise AssertionError("Missing real party witness")
   if stage=='positive':
    party_saved=m[1]
   elif m[1]!=party_saved:
    raise AssertionError("Party bytes differ after fresh native Continue")
  if stage == 'cold':
   if "PASS_XGBA_TRE_COLD_REVISIT" not in r.stdout:
    raise AssertionError("No duplicate-refusal evidence on the cold revisit")
   if hashlib.sha256(save.read_bytes()).hexdigest() != digest_before:
    raise AssertionError("Cold revisit unexpectedly rewrote the Flash save")
   if args.keep_flash: args.keep_flash.write_bytes(save.read_bytes())
  print(stage, marker, flush=True)
finally:
 (priv/'runtime-private.sav').unlink(missing_ok=True)
