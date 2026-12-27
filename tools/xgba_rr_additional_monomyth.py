"""Append additional reviewed Monomyth species to the shared RR diagnostic.

Caroot's origin pages come from the SAME target-independent full catalogue
used by the existing Pelagecko/Rowlet bindings; no separately copied dex.
Slots 252 and 253 are preserved. A disposable rival species selection tests
slot 254 in the native engine; no normal campaign save or ROM distributed.
"""
import json,struct
from pathlib import Path
from dataclasses import dataclass
from xgba_foreign_rr_battle_diagnostic import (
    MONO_SHA,RR_SHA,RR_STATS,RR_NAMES,RR_MOVE,BASE,materialize,decode_smol,literal_lz,align,
    build_shared,load_shared,ghost_pages,project_flash,launch,enc,check,digest,u16,u32,put16,
)
from xgba_shared_dex_monomyth import extract
from xgba_resource_sidecar import iter_resource_chunks

@dataclass(frozen=True)
class ReviewedBinding:
    slot:int
    native_id:int
    name:str
    stat_type_bytes:tuple
    abilities:tuple
    moves:tuple
    level_five_learnset:tuple
    free_start:int
    free_end:int

CAROOT=ReviewedBinding(254,165,'Caroot',(40,55,35,30,45,50,12,12),
                       ((142,140),(44,12),(167,146)),((22,22),(74,74)),
                       ((22,1),(74,1)),0x1fe0000,0x1fe4000)
# Only reviewed bindings may allocate native slots. Profiles are explicit.
REVIEWED={CAROOT}


def packed(doc):
    return json.dumps(doc,sort_keys=True,separators=(',',':')).encode()

def build_catalog(ghost,mono,directory:Path):
    pages,summary=extract(mono,packed)
    check(summary['species']==402,'full native Monomyth catalogue drift')
    return build_shared({**ghost_pages(ghost),**pages},directory)

def materialize_additional(rr,manifest,decoder,binding,*,resident=None):
    check(binding in REVIEWED,'unreviewed Monomyth binding')
    SLOT=binding.slot;ORIGIN_ID=binding.native_id;CID=f'monomyth.1.2.species.{ORIGIN_ID:04x}'
    ABILITY=dict(binding.abilities);MOVES=dict(binding.moves)
    FREE,END=binding.free_start,binding.free_end
    check(digest(rr)==RR_SHA,'exact Radical Red donor required')
    if resident is None:
        prior=materialize(rr,manifest,decoder);rival_species=253
    else:
        from xgba_tardis_pair_bag_live import RR_HELD_RESIDENT_ROM
        check(digest(resident)==RR_HELD_RESIDENT_ROM,'unreviewed held-resident Monomyth base')
        FREE,END=0x1fec000,0x1ff0000
        check(resident[FREE:END]==b'\xff'*(END-FREE),'resident Caroot tail occupied')
        prior=resident;rival_species=7
    out=bytearray(prior)
    m=load_shared(manifest)
    read=lambda key:b''.join(iter_resource_chunks(m,key,256))
    definition=json.loads(read(CID+'.definition.json'))
    check(definition['origin']['sha256']==MONO_SHA and definition['canonical_id']==CID
          and definition['native_species_id']==ORIGIN_ID,'Caroot exact origin mismatch')
    stats=bytes.fromhex(definition['base_stats_raw'])
    name=bytes.fromhex(definition['name_raw'])
    check(name.startswith(enc(binding.name)) and stats[:8]==bytes(binding.stat_type_bytes),'Caroot native species drift')
    check(prior[RR_STATS+28*SLOT:RR_STATS+28*(SLOT+1)]==bytes(28)
          and prior[RR_NAMES+11*SLOT:RR_NAMES+11*(SLOT+1)]==b'\xac'+b'\xff'*10,
          'additional native species slot occupied')
    # Read from shared origin resource, verify both registry names.
    for origin,dest in ABILITY.items():
        a=json.loads(read(f'monomyth.1.2.ability.{origin:04x}'))
        check(bytes.fromhex(a['name_raw']).split(b'\xff')[0]==rr[0x10e32c0+17*dest:0x10e32c0+17*(dest+1)].split(b'\xff')[0],
              'Caroot native ability mapping mismatch')
    learn=[(r['native_move_id'],r['level']) for r in definition['learnset'] if r['level']<=5]
    check(tuple(learn)==binding.level_five_learnset,'Caroot opening learnset drift')
    for origin,dest in MOVES.items():
        a=json.loads(read(f'monomyth.1.2.move.{origin:04x}'))
        check(bytes.fromhex(a['name_raw']).split(b'\xff')[0]==rr[0x10eeedc+17*dest:0x10eeedc+17*(dest+1)].split(b'\xff')[0]
             and bytes.fromhex(a['record_raw'])[2:6]==rr[RR_MOVE+dest*12+1:RR_MOVE+dest*12+5],
             'Caroot native move mapping mismatch')
    # Slot is an origin-bound alias, not a stock RR species overwrite.
    # Native origin type IDs Grass/Grass are verified equal in destination.
    check(rr[RR_STATS+28:RR_STATS+35][6]==12,'RR Grass type drift')
    native=bytearray(28);native[:20]=stats[:20];native[12:16]=bytes(4)
    native[20:22]=b'\x01\x01';native[22:24]=bytes((ABILITY[stats[20]],ABILITY[stats[21]]))
    native[24:28]=bytes((0,128,ABILITY[stats[22]],0))
    out[RR_STATS+SLOT*28:RR_STATS+(SLOT+1)*28]=native
    out[RR_NAMES+SLOT*11:RR_NAMES+(SLOT+1)*11]=name
    cursor=FREE
    def add(page):
        nonlocal cursor
        start=cursor;end=start+len(page)
        check(end<=END and prior[start:end]==b'\xff'*(end-start),'Caroot private tail occupied')
        out[start:end]=page;cursor=align(end);return BASE+start
    for kind,table in (('front',0x17fa1c4),('back',0x17b6dc4),('normal',0x1811208),('shiny',0x181edc8)):
        sprite=kind in ('front','back')
        key=kind+('.smol' if sprite else '.palette')
        raw=read(CID+'.'+key);meta=definition['graphics'][key]
        check(digest(raw)==meta['sha256'],'Caroot shared image drift')
        page=decode_smol(decoder,raw,meta['bytes'])[:2048] if sprite else raw
        check(len(page)==(2048 if sprite else 32),'Caroot native geometry')
        at=table+8*SLOT;tag=6 if sprite else 4
        check(u16(rr,at+tag)==SLOT+(1381 if kind=='shiny' else 0),'Caroot native picture tag')
        struct.pack_into('<I',out,at,add(literal_lz(page)))
    at=0x180175c+4*SLOT
    check(u32(rr,at)==0x09811205,'Caroot native learnset slot occupied')
    struct.pack_into('<I',out,at,add(b''.join(struct.pack('<HB',MOVES[i],level) for i,level in learn)+b'\0\0\xff'))
    # Actual native first rival now uses Caroot, but old Pelagecko and Rowlet
    # remain resident in their bound native slots.
    check(u16(prior,0x23b7f4)==rival_species,'reviewed diagnostic rival drift')
    put16(out,0x23b7f4,SLOT)
    return bytes(out)

def materialize_caroot(rr,manifest,decoder):
    return materialize_additional(rr,manifest,decoder,CAROOT)

def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('ghost','monomyth','rr','ghostsave','rrsave','decoder','catalog','probe'):
        p.add_argument(name,type=Path)
    p.add_argument('--hns',type=Path,help='exact H&S Gold owner donor (optional)')
    a=p.parse_args()
    m=build_catalog(a.ghost.read_bytes(),a.monomyth.read_bytes(),a.catalog) if not a.catalog.exists() else a.catalog/'manifest.json'
    out=materialize_caroot(a.rr.read_bytes(),m,a.decoder)
    if a.hns:
        from xgba_rr_resident_avatar import avatar
        out=avatar(a.hns.read_bytes(),out,'rr')
    return launch(a.probe,out,project_flash(a.ghostsave.read_bytes(),a.rrsave.read_bytes()))

if __name__=='__main__':raise SystemExit(main())
