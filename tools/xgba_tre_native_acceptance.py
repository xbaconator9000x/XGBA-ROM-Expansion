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
cli.add_argument("--compound",action="store_true")
cli.add_argument("--compound-double",action="store_true",
    help="run the opt-in native doubles tagged fixture and require simultaneous source art")
cli.add_argument("--player-back",action="store_true")
cli.add_argument("--reshow-scratch-first",action="store_true")
cli.add_argument("--omit-offline-fixture-link-queues",action="store_true")
cli.add_argument("--reshow-cancel-cycles",type=int,choices=range(0,4),default=0)
cli.add_argument("--player-back-fault",action="store_true")
cli.add_argument("--compound-switch-fault",action="store_true",
    help="inject exactly one short *visual* provider read after the first opponent is active")
cli.add_argument("--compound-far",action="store_true",
    help="place only the live opponent Tentacruel front/palette page at 136 MiB + 256")
cli.add_argument("--rocket-pages",type=Path)
cli.add_argument("--rocket-preflight",type=Path)
cli.add_argument("--signoff",choices=("loss","missing"))
cli.add_argument("--blackout-cycles",type=int,choices=range(1,9),default=1,
                 help="Explicitly stress repeated native loss, heal and re-entry in one process")
cli.add_argument("--preserved-flash",type=Path,help="Private valid baseline Flash file for the missing-page test")
cli.add_argument("--keep-flash",type=Path,help="Copy verified Flash to this private path after native cold Continue")
cli.add_argument("--mixed-party-fault",choices=("missing","corrupt"))
cli.add_argument("--mixed-stress-laps",type=int,choices=range(1,17),default=1,metavar="1..16")
args=cli.parse_args()
if args.player_back_fault and (not args.player_back or args.compound_switch_fault):
 cli.error("Player reserve fault requires player back and no opponent fault")
if args.omit_offline_fixture_link_queues and not args.reshow_scratch_first:
 cli.error("Offline queue omission requires the reordered local player-back fixture")
if args.reshow_scratch_first and not args.player_back:
 cli.error("Re-show order requires player backs")
if args.reshow_cancel_cycles and (not args.reshow_scratch_first or args.player_back_fault):
 cli.error("Repeated re-show cancel requires the clean reordered player-back fixture")
if args.player_back and not args.compound_double:
 cli.error("Player back proof requires native doubles")
if args.compound_double and not args.compound:
 cli.error("--compound-double requires --compound")
if args.compound_switch_fault and (not args.compound or args.mixed_stress_laps>1 or args.signoff or args.mixed_party_fault):
 cli.error("Switch art fault is standalone within opt-in compound replay")
if args.compound_far and not args.compound:
 cli.error("Far battle page test requires --compound")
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
ident=json.loads((priv/'emerald-identity.json').read_text())
os.environ.pop("XGBA_NATIVE_COMPOUND_SWITCH_FAULT",None)
os.environ.pop("XGBA_NATIVE_COMPOUND_DOUBLE",None)
if bool(ident.get("double"))!=args.compound_double:
 cli.error("Doubles input and fixture disagree")
os.environ.pop("XGBA_RESHOW_SCRATCH_FIRST",None)
os.environ.pop("XGBA_OMIT_LOCAL_LINK_QUEUES",None)
if bool(ident.get("offline_queues"))!=args.omit_offline_fixture_link_queues:
 cli.error("Offline queue omission fixture identity and replay disagree")
if args.omit_offline_fixture_link_queues: os.environ["XGBA_OMIT_LOCAL_LINK_QUEUES"]="1"
os.environ.pop("XGBA_RESHOW_CANCEL_ROUNDS",None)
if bool(ident.get("reshow_first"))!=args.reshow_scratch_first:
 cli.error("Re-show order fixture identity and replay disagree")
if args.reshow_scratch_first:
 os.environ["XGBA_RESHOW_SCRATCH_FIRST"]="1"
if args.reshow_cancel_cycles:
 os.environ["XGBA_RESHOW_CANCEL_ROUNDS"]=str(args.reshow_cancel_cycles)
if bool(ident.get("player_back"))!=args.player_back:
 cli.error("Player back input and fixture disagree")
os.environ.pop("XGBA_NATIVE_PLAYER_BACK_FAULT",None)
if args.player_back_fault:
 from xgba_compound_battle import stock_gardevoir_back
 stock=priv/"stock-gardevoir-back-private.bin"
 stock.write_bytes(stock_gardevoir_back(rom,(args.upstream/"tools/compresSmol/compresSmol").resolve()))
 os.environ["XGBA_NATIVE_PLAYER_BACK_FAULT"]=str(stock)
if args.player_back:
 os.environ["XGBA_NATIVE_COMPOUND_PLAYER_BACK"]="1"
if args.compound_double:
 os.environ["XGBA_NATIVE_COMPOUND_DOUBLE"]="1"
if args.compound_switch_fault:
 from xgba_compound_battle import stock_front
 stock=priv/"stock-tentacruel-fallback-private.bin"
 stock.write_bytes(stock_front(rom,(args.upstream/"tools/compresSmol/compresSmol").resolve()))
 os.environ["XGBA_NATIVE_COMPOUND_SWITCH_FAULT"]=str(stock)
symbol=subprocess.check_output(['arm-none-eabi-nm',rom.with_suffix('.elf')],text=True)
if args.omit_offline_fixture_link_queues:
 for field,env in (("gLinkBattleSendBuffer","SEND"),("gLinkBattleRecvBuffer","RECV")):
  os.environ["XGBA_OFFLINE_LINK_"+env]=str(int(next(x.split()[0]
      for x in symbol.splitlines() if x.endswith(" "+field)),16))
if args.player_back:
 entries=[(int(line.split()[0],16),line.split()[-1]) for line in symbol.splitlines() if len(line.split())==3]
 player_handler=next(addr for addr,name in entries if name=="PlayerHandleChooseAction")
 input_handler=min(addr for addr,name in entries if name=="HandleInputChooseAction" and addr>player_handler)
 if input_handler-player_handler>0x200:
  cli.error("Could not locate exact player-controller action handler")
 os.environ["XGBA_NATIVE_PLAYER_BACK_ACTION"]=str(input_handler)
 for field,env in (("gBattlerControllerFuncs","FUNCTIONS"),("gActionSelectionCursor","CURSOR"),
                   ("gCurrentMove","MOVE"),("gAnimScriptActive","ANIM"),("gBattleAnimAttacker","ATTACKER")):
  os.environ["XGBA_NATIVE_PLAYER_BACK_"+env]=str(int(next(x.split()[0]
     for x in symbol.splitlines() if x.endswith(" "+field)),16))
if args.compound_double:
 for field,env in (("gBattleTypeFlags","DOUBLE_FLAGS"),("gBattlersCount","DOUBLE_COUNT")):
  os.environ["XGBA_NATIVE_COMPOUND_"+env]=str(int(next(x.split()[0]
      for x in symbol.splitlines() if x.endswith(" "+field)),16))
if bool(args.route35)!=bool(ident.get("route35")):
 cli.error("Route 35 requires matching private pages and native fixture")
if bool(args.bryan)!=bool(ident.get("bryan")):
 cli.error("Bryan requires matching private pages and native fixture")
if bool(args.kim)!=bool(ident.get("kim")) or (args.kim and not args.bryan):
 cli.error("Kim requires matching private pages and the same-map fixture")
if args.mixed != bool(ident.get("mixed")) or (args.mixed and not args.kim):
 cli.error("Mixed Kim mode requires the matching native fixture")
if bool(ident.get("compound")) != args.compound or (args.compound and not args.mixed):
 cli.error("Compound input and fixture disagree")
if args.mixed:
 from xgba_tre_scene_preflight import SOURCE_HASH
 mix_manifest=json.loads((args.kim/'private-manifest.json').read_text())
 if mix_manifest.get("rocket_source_sha256") != SOURCE_HASH or (not args.compound and {r["id"].rsplit(".",2)[-2] for r in mix_manifest["pages"]} != {"text","portrait","party"}):
  cli.error("Expected the three mixed pages, with stock Emerald field art and a verified TRE party")
 if args.compound:
  from xgba_compound_battle import validate_compound_manifest
  validate_compound_manifest(mix_manifest)
  if bool(mix_manifest["compound"].get("double"))!=args.compound_double:
   cli.error("Doubles assets and fixture disagree")
  if bool(mix_manifest["compound"].get("player_back"))!=args.player_back:
   cli.error("Player back assets and fixture disagree")
  os.environ["XGBA_NATIVE_COMPOUND_KIM"]="1"
  os.environ["XGBA_NATIVE_COMPOUND_WITNESS"]=str(int(next(r.split()[0] for r in symbol.splitlines()
      if r.endswith(" gXgbaCompoundKimWitness")),16))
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
far_page=None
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
  if args.compound_far and row["id"]=="hns.route35.kim.front.01":
   if far_page is not None: raise ValueError("Duplicate compound far page")
   far_page=(row,data)
   continue
  with (priv/'runtime-sidecar.bin').open('ab') as out:
   offset=out.tell(); out.write(data)
  resources.append(dict(id=row['id'],offset=offset,length=len(data),sha256=row['sha256']))
if args.compound_far:
 if far_page is None: raise ValueError("Missing selected compound far page")
 row,data=far_page
 offset=136*1024*1024+256
 with (priv/'runtime-sidecar.bin').open("r+b") as out:
  out.seek(0,os.SEEK_END)
  if out.tell()>offset: raise ValueError("Selected far page intersects existing assets")
  out.seek(offset)
  if out.tell()!=offset or out.write(data)!=len(data):
   raise ValueError("Failed to place selected compound front at exact offset")
 resources.append(dict(id=row["id"],offset=offset,length=len(data),sha256=row["sha256"]))
boot='expansion.emerald.bridge'
manifest=priv/'runtime-sidecar.json'
manifest.write_text(json.dumps(dict(format=s.FORMAT,version=s.VERSION,source_identity=dict(id='rhh-emerald-burned-tower',sha256=hashlib.sha256(rom.read_bytes()).hexdigest()),data_file='runtime-sidecar.bin',resources=[dict(id=boot,offset=a.RESOURCE_OFFSET,length=a.RESOURCE_SIZE,sha256=hashlib.sha256(a.PAGE_PAYLOAD).hexdigest())]+resources)))
emulator=args.emulator.resolve()
party_saved=None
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
  if args.bryan and not args.compound_double and stage in ("positive","cold"):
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
  if args.player_back and stage=="positive":
   line=next((l for l in r.stdout.splitlines() if l.startswith("PASS_XGBA_PLAYER_BACK_SWITCH ")),None)
   if not line or f"short={int(args.player_back_fault)}" not in line:
    raise AssertionError("Missing full player back switch provenance/animation witness")
   print(line,flush=True)
   holes=[l for l in r.stdout.splitlines() if l.startswith("XGBA_PLAYER_EFFECT_HEAP ")]
   if not holes: raise AssertionError("No measured Moonblast free-block distribution")
   if args.omit_offline_fixture_link_queues:
    queues=[line for line in r.stdout.splitlines() if line.startswith("PASS_XGBA_EXACT_OFFLINE_NO_LINK_QUEUES ")]
    if len(queues)!=1: raise AssertionError("Missing live offline queue-omission witness")
    print(queues[0],flush=True)
   if args.reshow_cancel_cycles:
    cancel_pass=[l for l in r.stdout.splitlines() if l.startswith("PASS_XGBA_RESHOW_CANCEL ")]
    cancel_rounds=[l for l in r.stdout.splitlines() if l.startswith("XGBA_RESHOW_CANCEL iteration=")]
    if len(cancel_pass)!=1 or len(cancel_rounds)!=args.reshow_cancel_cycles or f"repeats={args.reshow_cancel_cycles} " not in cancel_pass[0]:
     raise AssertionError("Missing repeated native open/cancel witnesses")
    for l in cancel_rounds+cancel_pass: print(l,flush=True)
   for l in r.stdout.splitlines():
    if l in holes or l.startswith("XGBA_PLAYER_FIRST_HEAP_LOW "): print(l,flush=True)
  if args.compound and stage=="positive":
   line=next((line for line in r.stdout.splitlines() if line.startswith("PASS_XGBA_COMPOUND_BATTLE ")),None)
   if not line: raise AssertionError("No authenticated compound battle witness")
   print(line,flush=True)
   seek=next((l for l in r.stdout.splitlines() if l.startswith("PASS_XGBA_COMPOUND_FRONT_SEEK ")),None)
   if args.compound_switch_fault:
    seek=next((l for l in r.stdout.splitlines() if l.startswith("PASS_XGBA_COMPOUND_SWITCH_FALLBACK ")),None)
   if not seek or (args.compound_far and "offset=142606592 " not in seek):
    raise AssertionError("Missing exact live compound front absolute seek witness")
   print(seek,flush=True)
   if args.compound_double:
    pressure=next((l for l in r.stdout.splitlines() if l.startswith("PASS_XGBA_COMPOUND_DOUBLE ")),None)
    if not pressure: raise AssertionError("Missing simultaneous native opponent OBJ proof")
    print(pressure,flush=True)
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
  if args.sajadi and not args.compound_double and stage in ('positive','cold'):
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
   if args.compound_switch_fault:
    after=hashlib.sha256(save.read_bytes()).hexdigest()
    if m[1]!=party_saved or not party_saved or after!=digest_before:
     raise AssertionError("Switch fault cold Continue changed party or committed Flash")
   if "PASS_XGBA_TRE_COLD_REVISIT" not in r.stdout:
    raise AssertionError("No duplicate-refusal evidence on the cold revisit")
   if hashlib.sha256(save.read_bytes()).hexdigest() != digest_before:
    raise AssertionError("Cold revisit unexpectedly rewrote the Flash save")
   if args.keep_flash: args.keep_flash.write_bytes(save.read_bytes())
   if args.compound_switch_fault:
    print(f"PASS_XGBA_COMPOUND_FAULT_COLD party={party_saved} flags={1 if args.compound_double else 3} flash_unchanged=1 flash_sha256={digest_before}",flush=True)
  print(stage, marker, flush=True)
finally:
 (priv/'runtime-private.sav').unlink(missing_ok=True)
