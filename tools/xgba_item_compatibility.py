"""Source-reviewed canonical item index and private catalogue review.

No ROM/Flash write: the caller must use the relevant authenticated native
adapter, generation and readback. Review hints never authorize a projection.
"""
from collections import defaultdict
from dataclasses import dataclass, asdict
import argparse
import hashlib
import json
from pathlib import Path
import re
from xgba_shared_item_catalogue import (extract, PROFILES, HELD_IDENTITIES, REVIEWED_DESC,
    FR_ID, GG_ID, RR_ID, HNS_ID, EE_ID, UB_ID, OD_ID)
from xgba_tardis_machine_bag import BALLS, BERRIES, MEDICINE, ORDINARY
from xgba_tardis_shared_transition import load_profiles
from xgba_tardis_ghost_bag import PROFILE as GHOST_BAG, REVIEWS as GHOST_REVIEW
from xgba_tardis_rr_bag import PROFILE as RR_BAG, REVIEWS as RR_REVIEW
from xgba_tardis_rr_tm import PROFILE as RR_TM_BAG, ITEM as RR_TM_ITEM
from xgba_shared_species_store import load as load_store
from xgba_resource_sidecar import iter_resource_chunks

SCHEMA='xgba-item-compatibility-v1'
ORIGIN_RECEIPTS=Path(__file__).resolve().parents[1]/'semantic-snapshots/curated/xgba_origin_item_effect_receipts.json'
WORLD={FR_ID:'firered',GG_ID:'ghost-grey',RR_ID:'radical-red',HNS_ID:'johto',
       EE_ID:'hoenn',UB_ID:'borrius',OD_ID:'talrega'}
WORLD_ORIGIN={v:k for k,v in WORLD.items()}
HEX=re.compile(r'^[0-9a-f]{64}$')
LABEL=re.compile(r'^[A-Z][A-Z0-9_]*$')

def require(ok,why):
    if not ok:raise ValueError(why)

def sha(b):return hashlib.sha256(b).hexdigest()
def canonical_bytes(obj):
    return (json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True)+'\n').encode()

def category(semantic):
    kind,name=semantic.split(':',1)
    require(LABEL.fullmatch(name),'invalid reviewed semantic label')
    if kind=='key':return 'key'
    if kind=='hm':return 'hm'
    if kind=='tm':return 'tm'
    if kind=='held':return 'held'
    require(kind=='item','unknown reviewed category')
    for group,values in (('medicine',MEDICINE),('ball',BALLS),('berry',BERRIES),('ordinary',ORDINARY)):
        if name in values:return group
    raise ValueError('unreviewed common item name')

@dataclass(frozen=True)
class Binding:
    origin:str
    donor_sha256:str
    native_slot:int
    world:str
    semantic:str
    category:str
    policy:str
    scope:str
    support:str
    evidence:str
    source_pin:str
    record_sha256:str|None=None
    description_sha256:str|None=None
    hold_effect_native:int|None=None
    hold_parameter_native:int|None=None

    @property
    def ref(self):return f'{self.origin}.item.{self.native_slot:04x}'
    @property
    def key(self):
        # Local keys/HMs remain world-scoped, even when both named Mach Bike.
        if self.scope=='regional':return f'region:{self.world}:{self.semantic}',self.policy
        return self.semantic,self.policy

def reviewed_bindings():
    """Only pre-existing pinned reviews; no name/number matching.
    Distinguish an opt-in native TM checkpoint from the default resident profile.
    """
    p=load_profiles();p.update({'ghost-grey':GHOST_BAG,'radical-red':RR_TM_BAG})
    bindings=[]
    for origin,world in WORLD.items():
        profile=p[world];pin=PROFILES[origin][0]
        for rule in profile.rules:
            cat=category(rule.semantic)
            scoped=rule.local or cat in ('key','hm')
            support='reviewed-regional' if scoped else 'existing-reviewed-adapter'
            evidence='source-profile:'+world
            record=None
            if origin==GG_ID:
                record=GHOST_REVIEW[rule.item_id][1];evidence='R72-native-ball-record'
            elif origin==RR_ID:
                if rule.item_id==RR_TM_ITEM:
                    record='7f1da68e9fc7795f07c1bfc5b898d9a85768293719e331f18e6df78a0f893180'
                    support='opt-in-checkpoint-only';evidence='R75-native-TM35-teaching'
                else:
                    record=RR_REVIEW[rule.item_id][2];evidence='R73-native-item-record'
            elif origin==UB_ID:evidence='native-Unbound-Potion-witness'
            elif origin==OD_ID:evidence='native-Odyssey-machine-witness'
            policy,source_pin=rule.policy,profile.pin
            # R97 original H&S donor actually keeps TM35 after ordinary native
            # teaching, Save and independent cold Continue. Do not extrapolate
            # from this one witnessed machine to other H&S TM slots. The older
            # generated source profile remains historical, not a native proof.
            if origin==HNS_ID and rule.item_id==616 and rule.semantic=='tm:FLAMETHROWER':
                policy='reusable';source_pin=pin
                support='opt-in-checkpoint-only';evidence='R97-native-HNS-TM35-teaching-save-cold'
            bindings.append(Binding(origin,pin,rule.item_id,world,rule.semantic,cat,policy,
                'regional' if scoped else 'shared',support,evidence,source_pin,record_sha256=record))
        for slot,(name,code,param) in HELD_IDENTITIES[origin].items():
            bindings.append(Binding(origin,pin,slot,world,'held:'+name,'held','held','shared-identity',
              'identity-only-no-destination-effect','exact-name-description-effect-review',pin,
              description_sha256=REVIEWED_DESC[origin][slot],hold_effect_native=code,hold_parameter_native=param))
    # Never permit a new ambiguous binding within a given profile.
    refs=set();keys=set()
    for b in bindings:
        require((b.origin,b.native_slot) not in refs,'duplicate reviewed slot')
        require((b.origin,b.key) not in keys,'duplicate reviewed canonical key')
        refs.add((b.origin,b.native_slot));keys.add((b.origin,b.key))
        require(b.donor_sha256==PROFILES[b.origin][0] and 0<b.native_slot<=PROFILES[b.origin][2],'invalid pinned binding')
    return tuple(sorted(bindings,key=lambda b:(b.origin,b.native_slot)))

class Index:
    def __init__(self):
        self.bindings=reviewed_bindings()
        self.refs={(x.origin,x.native_slot):x for x in self.bindings}
        self.keys={(x.origin,x.key):x for x in self.bindings}

    def match(self,source_origin,slot,destination_origin,*,allow_opt_in=False):
        """Reference decision, not an install/write permission or native effect.
        No equal-ID fallback. Unsupported holdings never change identity.
        """
        require(source_origin in PROFILES and destination_origin in PROFILES,'unknown exact donor profile')
        require(type(slot) is int and 0<slot<=PROFILES[source_origin][2],'invalid native slot')
        b=self.refs.get((source_origin,slot))
        if b is None:
            return dict(status='origin-custody',reason='unreviewed-item',identity=f'{source_origin}.item.{slot:04x}',destination_slot=slot if destination_origin==source_origin else None)
        if source_origin==destination_origin:
            return dict(status='origin-custody',reason='exact-origin',identity=b.key,destination_slot=slot)
        if b.scope=='regional':
            return dict(status='regional',reason='regional-key-or-machine',identity=b.key,destination_slot=None)
        if b.scope=='shared-identity':
            return dict(status='escrow',reason='held-destination-effect-unverified',identity=b.key,destination_slot=None)
        if b.support=='opt-in-checkpoint-only' and not allow_opt_in:
            return dict(status='escrow',reason='source-opt-in-checkpoint-required',identity=b.key,destination_slot=None)
        dest=self.keys.get((destination_origin,b.key))
        if dest is None:
            others=[x for x in self.bindings if x.origin==destination_origin and x.semantic==b.semantic]
            why='policy-or-regional-conflict' if others else 'unsupported-destination'
            return dict(status='escrow',reason=why,identity=b.key,destination_slot=None)
        if dest.support=='opt-in-checkpoint-only' and not allow_opt_in:
            return dict(status='escrow',reason='destination-opt-in-checkpoint-required',identity=b.key,destination_slot=None)
        return dict(status='reviewed-reference',reason='same-semantic-and-policy',identity=b.key,destination_slot=dest.native_slot)

    def coverage(self):
        """All directed cross-origin decisions on reviewed rows, source facts only."""
        counts=defaultdict(int);routes={}
        for source in sorted(PROFILES):
            for destination in sorted(PROFILES):
                if source==destination:continue
                route=defaultdict(int)
                for row in self.bindings:
                    if row.origin!=source:continue
                    r=self.match(source,row.native_slot,destination)
                    route[r['status']+':'+r['reason']]+=1
                routes[source+' -> '+destination]=dict(sorted(route.items()))
                for k,v in route.items():counts[k]+=v
        return {'all_directed_decisions':sum(counts.values()),'status_counts':dict(sorted(counts.items())),
                'routes':routes}

    def doc(self):
        rows=[{**asdict(x),'ref':x.ref,'canonical_key':list(x.key)} for x in self.bindings]
        summaries={}
        for origin in sorted(PROFILES):
            subset=[x for x in self.bindings if x.origin==origin]
            summaries[origin]={'world':WORLD[origin],'donor_sha256':PROFILES[origin][0],
                'reviewed_shared':sum(x.scope=='shared' for x in subset),
                'regional':sum(x.scope=='regional' for x in subset),
                'held_identity_only':sum(x.scope=='shared-identity' for x in subset),
                'opt_in_checkpoint_only':sum(x.support=='opt-in-checkpoint-only' for x in subset)}
        return {'schema':SCHEMA,'native_save_written':False,'review_authorizes_new_runtime':False,
            'origins':summaries,'bindings':rows,'coverage':self.coverage(),
            'origin_effect_receipts':json.loads(ORIGIN_RECEIPTS.read_bytes())['rows']}

def raw(d,k):
    value=d.get(k)
    require(isinstance(value,str) and len(value)%2==0 and re.fullmatch(r'[0-9a-f]*',value),'malformed native '+k)
    return bytes.fromhex(value)

def name_key(value):
    """Narrow native glyph decode; preserve separators to avoid fuzzy aliases.
    Unsupported glyphs fail closed. A hint never turns into an approved alias.
    """
    pairs={0:' ',0xab:'!',0xac:'?',0xad:'.',0xae:'-',0xb4:"'",0xba:'/'} # literal native space and punctuation
    out=[]
    for i,b in enumerate(value):
        if b==255:
            require(i==len(value)-1,'trailing native name')
            break
        if 0xbb<=b<=0xd4:out.append(chr(65+b-0xbb))
        elif 0xd5<=b<=0xee:out.append(chr(65+b-0xd5))
        elif 0xa1<=b<=0xaa:out.append(chr(48+b-0xa1))
        elif b in pairs:out.append(pairs[b])
        else:return None
    else:return None
    result=''.join(out).strip()
    return result or None

def validate_definition(d,index):
    require(isinstance(d,dict) and isinstance(d.get('origin'),dict),'malformed item definition')
    origin=d['origin'].get('id');slot=d.get('native_slot')
    require(origin in PROFILES and d['origin'].get('sha256')==PROFILES[origin][0],'unrecognized exact donor hash')
    require(type(slot) is int and 0<slot<=PROFILES[origin][2] and d.get('canonical_id')==f'{origin}.item.{slot:04x}','native slot identity drift')
    record=raw(d,'native_record_raw');desc=raw(d,'description_raw');name=raw(d,'name_raw')
    require(len(record)==(48 if origin==EE_ID else 44),'native record width drift')
    require(name and name[-1]==255 and desc and desc[-1]==255,'native string terminator drift')
    for k in ('hold_effect_native','hold_parameter_native','pocket_native','importance_native'):
        require(type(d.get(k)) is int and 0<=d[k]<=255,'invalid native '+k)
    # Check that reported raw fields agree with stored native bytes, not just metadata.
    modern=origin in (HNS_ID,EE_ID)
    observed=(record[28],record[29],record[30]>>3,record[30]&3) if modern else (record[18],record[19],record[26],record[24])
    require(observed==tuple(d[k] for k in ('hold_effect_native','hold_parameter_native','pocket_native','importance_native')),'native record field drift')
    b=index.refs.get((origin,slot))
    if b and b.record_sha256:require(sha(record)==b.record_sha256,'reviewed native record hash drift')
    if b and b.description_sha256:
        require(sha(desc)==b.description_sha256 and observed[:2]==(b.hold_effect_native,b.hold_parameter_native),'reviewed held effect drift')
    existing=d.get('existing_bag_rule')
    if existing:
        require(b is not None and existing.get('source_pin')==b.source_pin and existing.get('semantic')==b.semantic and existing.get('policy')==b.policy and existing.get('regional_local')==(b.scope=='regional'),'existing reviewed bag rule drift')
    # The original registry owns keys. Unknown modern pocket numbers are not
    # blindly equated to stock (modern uses a different enum and extra pockets).
    if b:cat=b.category
    elif not modern:cat={1:'ordinary',2:'key',3:'ball',4:'machine-unknown',5:'berry'}.get(observed[2],'unknown-pocket')
    else:cat='native-pocket-unreviewed'
    local=cat in ('key','hm','machine-unknown','unknown-pocket','native-pocket-unreviewed') or bool(observed[3])
    return {'origin':origin,'native_slot':slot,'ref':d['canonical_id'],'name':name_key(name),
        'category':cat,'regional_or_unreviewed':local,'description_sha256':sha(desc),
        'record_sha256':sha(record),'native_hold_effect':observed[0],'native_hold_parameter':observed[1],
        'review':b}

def identity_receipt(definition,index=None):
    """Persistent source effect and acquisition identity, independent of destination.
    A native caller may retain this receipt in its canonical inventory even
    when the target cannot execute the effect. It is not a byte writer.
    """
    index=index if index is not None else Index()
    row=validate_definition(definition,index);binding=row['review']
    if binding:
        key=list(binding.key)
        policy=binding.policy
    else:
        key=[row['ref'],'unknown']
        policy='unknown'
    return {'identity':key,'acquired_policy':policy,'source_origin':row['origin'],
            'source_donor_sha256':PROFILES[row['origin']][0],'source_native_slot':row['native_slot'],
            'native_record_sha256':row['record_sha256'],'native_description_sha256':row['description_sha256'],
            'hold_effect_native':row['native_hold_effect'],'hold_parameter_native':row['native_hold_parameter'],
            'effect_support':'native-origin-only' if row['native_hold_effect'] else 'not-held-effect',
            'native_save_written':False}

def candidate(a,b,index):
    """Explain why candidate identities agree/disagree; never an alias grant."""
    if a['origin']==b['origin']:return None
    if a['name']!=b['name'] or not a['name']:
        if a['native_slot']==b['native_slot']:
            return 'same-slot-different-name-rejected'
        return None
    left,right=a['review'],b['review']
    if a['regional_or_unreviewed'] or b['regional_or_unreviewed']:
        return 'regional-or-unknown-pocket-no-equivalence'
    if left and right:
        result=index.match(left.origin,left.native_slot,right.origin)
        return result['status']+':'+result['reason']
    if a['category']!=b['category']:return 'category-conflict-no-equivalence'
    if a['native_hold_effect'] or b['native_hold_effect']:
        if (a['native_hold_effect'],a['native_hold_parameter'])!=(b['native_hold_effect'],b['native_hold_parameter']):
            return 'held-effect-parameter-conflict-review-only'
        return 'same-held-code-not-proof-of-effective-behaviour'
    if a['description_sha256']!=b['description_sha256']:return 'same-name-different-description-review-only'
    return 'same-name-category-description-review-handler-required'

def analyze(definitions):
    """Private sidecar analysis with no ROM text/graphics carried into output.
    Suggestions reference exact native slots and evidence hashes only.
    """
    index=Index();by_name=defaultdict(list);by_slot=defaultdict(list);seen=set();counts=defaultdict(int);reviewed=set()
    for definition in definitions:
        r=validate_definition(definition,index)
        require(r['ref'] not in seen,'duplicate private item definition')
        seen.add(r['ref']);counts[r['origin']]+=1
        if r['review']:reviewed.add(r['ref'])
        if r['name']:by_name[r['name']].append(r)
        by_slot[r['native_slot']].append(r)
    candidates={}
    for group in (*by_name.values(),*by_slot.values()):
        for i,a in enumerate(group):
            for b in group[i+1:]:
                reason=candidate(a,b,index)
                if reason is None:continue
                ordered=sorted((a,b),key=lambda x:x['ref'])
                refs=tuple(x['ref'] for x in ordered)
                candidates[refs]={'left':refs[0],'right':refs[1],'reason':reason,
                    'left_record_sha256':ordered[0]['record_sha256'],'right_record_sha256':ordered[1]['record_sha256'],
                    'explicit_runtime_change':False}
    summary=defaultdict(int)
    for c in candidates.values():summary[c['reason']]+=1
    return {'schema':'xgba-item-private-review-v1','native_save_written':False,
        'native_runtime_enabled':False,'counts':dict(sorted(counts.items())),
        'existing_reviewed_definitions_seen':len(reviewed),'suggestion_counts':dict(sorted(summary.items())),
        'candidates':[candidates[k] for k in sorted(candidates)]}

def private_definitions(path):
    store=load_store(path)
    for ref in sorted(store.resources):
        if '.item.' in ref and ref.endswith('.definition.json'):
            b=b''.join(iter_resource_chunks(store,ref,4096))
            d=json.loads(b)
            require(ref==d.get('canonical_id','')+'.definition.json','sidecar definition resource drift')
            yield d

def donor_definitions(inputs):
    """Use existing exact extractor privately; never emit original assets/text."""
    seen=set()
    for origin,path in inputs:
        require(origin in PROFILES and origin not in seen,'duplicate or unknown donor')
        seen.add(origin)
        pages,_=extract(Path(path).read_bytes(),origin,canonical_bytes)
        for ref in sorted(pages):
            if ref.endswith('.definition.json'):
                d=json.loads(pages[ref])
                require(ref==d.get('canonical_id','')+'.definition.json','donor definition resource drift')
                yield d

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--donor',action='append',nargs=2,metavar=('ORIGIN','PATH'),help='Private owner-provided exact donor; repeat for multiple')
    p.add_argument('--catalogue',type=Path,help='Optional private exact shared sidecar manifest.json')
    p.add_argument('--match',nargs=3,metavar=('SOURCE_ORIGIN','NATIVE_SLOT','DESTINATION_ORIGIN'))
    p.add_argument('--allow-opt-in',action='store_true',help='Reference opt-in checkpoint only; not resident enablement')
    p.add_argument('--output',type=Path,help='New file only; never overwrite')
    a=p.parse_args()
    if sum(bool(x) for x in (a.catalogue,a.match,a.donor))>1:p.error('choose one operation')
    if a.catalogue:doc=analyze(private_definitions(a.catalogue))
    elif a.donor:doc=analyze(donor_definitions(a.donor))
    elif a.match:doc=Index().match(a.match[0],int(a.match[1],0),a.match[2],allow_opt_in=a.allow_opt_in)
    else:doc=Index().doc()
    b=canonical_bytes(doc)
    if a.output:
        import os
        with os.fdopen(os.open(a.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as f:f.write(b)
    else:print(b.decode(),end='')

if __name__=='__main__':main()
