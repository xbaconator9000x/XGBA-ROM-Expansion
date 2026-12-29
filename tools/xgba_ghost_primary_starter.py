"""R142 actual primary Ghost native starter admission, no destination guess."""
from xgba_common_ghost_species_mount import *
from xgba_chikorita_rr_review import _label
from xgba_shared_dex_extract import GG as GHOST_ORIGIN,learnset
from xgba_shared_pc_ledger import Binding,Revision,Owned,Position,View
from xgba_paged_pc import entry,Logical

R141='ce95f929025afd1190e33535ae1f07f20b748b0f321288ebaa30a220b0d438f9'
BEFORE='a3ca7e44802d0498e8b0a29613b823a09037616d20dec838371e53b8545956aa'
SPIRITILE_FLASH='99f889dbb9b18420f9d7c2fa91c98d80c02b347ff579a86bbeac09f6bec61891'
SPIRITILE_SAVE='729a763b1ae316482c4f88f2f261778d1dbcd721dac5b85ff57ac855bf1bdfa0'
SPIRITILE_STABLE='a005689cb683387965e0cb4ab08df9295bba62ea677ab427d2f7cd2ffe6c7021'
SPIRITILE_COLD='67dfd5025ba99223b09dff4bc097dda605b103ea42d45a2740fd5623d7ec7b99'
SPIRITILE_UID='aff59bcdaeb583ce'
SPIRITILE_CARD='e37dead8372c3f87ccde2719ae78b3f8edbdd08d7f4dcfde2ed9e335b0238e8f'
SPIRITILE_CANON='ghost-grey.1.0.5.species.0007'
DIAGNOSTIC_UID='08a42800aeb583ce'

def origin_spiritile(rom,card,trainer):
    """Review the actual native Ghost slot, not stock species7/Squirtle."""
    require(digest(rom)==GHOST_ORIGIN.sha and digest(card)==SPIRITILE_CARD
            and uid(card)==SPIRITILE_UID and same_owner(trainer,card)
            and SPIRITILE_UID!=DIAGNOSTIC_UID,'exact new primary Spiritile identity required')
    pid,ot,p=unpack_record(card);g,a,m=p['G'],p['A'],p['M']
    require(_label(rom[0x245ee0+7*11:0x245ee0+8*11])=='spiritle'
            and rom[0x254784+7*28:0x254784+8*28]==bytes.fromhex('2c30412b32400b072d420000000000007f1446030102437200010000')
            and _label(rom[0x950000+114*13:0x950000+115*13])=='overcoat'
            and _label(rom[0x901800+33*13:0x901800+34*13])=='startle'
            and _label(rom[0x901800+39*13:0x901800+40*13])=='tail whip'
            and rom[0x900000+33*12:0x900000+34*12]==bytes.fromhex('0028075f2300000033000000')
            and rom[0x900000+39*12:0x900000+40*12]==bytes.fromhex('130000641e00080016000200'),
            'source native Spiritile semantics drift')
    levels,_=learnset(rom,7,GHOST_ORIGIN)
    require(tuple((x['level'],x['native_move_id']) for x in levels if x['level']<=5)==((1,33),(4,39))
            and u16(g,0)==7 and u16(g,2)==0 and u32(g,4)==135 and g[8:]==bytes((0,70,0,0))
            and bytes(a)==struct.pack('<4H4B',33,39,0,0,35,30,0,0) and p['E']==bytes(12)
            and m[:4]==bytes.fromhex('00580522') and u32(m,4)>>30==2 and m[8:]==bytes(4)
            and pid%25==5 and card[84]==5 and not u32(card,80)
            and struct.unpack_from('<7H',card,86)==(19,19,8,12,9,10,11),
            'native level5 current moves, ability, nature, stats or origin differ')
    return Binding(SPIRITILE_UID,GG,SPIRITILE_CANON,(Revision(0,card,(View(GG,(card,),None),)),))

class PrimaryGhostStarterOwner(CommonGhostOwner):
    def __init__(self,*args,spiritile):
        super().__init__(*args)
        self.spiritile=origin_spiritile(self.carts[GG].original,spiritile,self.trainer)
        require(all(b.identity not in (SPIRITILE_UID,DIAGNOSTIC_UID) for b in self.bindings),'new identity already owned')
        self.bindings=(*self.bindings,self.spiritile);verify_binding_ots(self.bindings)
        self.identity['binding_sha']=binding_pin(self.bindings)
        self.identity['primary_ghost_starter_origin']=R141
    def _schema(self):return 'xgba-three-same-player-v14-primary-ghost-starter'
    def register_primary_starter(self,old,before,saved,stable,cold):
        require(type(old)==CommonGhostOwner and old.path==self.path and old.carts==self.carts
                and old.trainer==self.trainer and self.bindings[:-1]==old.bindings,'exact original R141 owner required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require(sha==R141 and s.active==GG and s.generation==45 and not bag.shared
                    and digest(before)==BEFORE and flash(before)==fl[GG]
                    and digest(saved)==SPIRITILE_SAVE and digest(stable)==SPIRITILE_STABLE
                    and digest(cold)==SPIRITILE_COLD and flash(saved)==flash(stable)==flash(cold)
                    and digest(flash(saved))==SPIRITILE_FLASH,'exact primary native starter Save/cold required')
            old.verify_bag_snapshot(GG,before)
            c=self.carts[GG];p=self.profiles[GG].native;r=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[GG],r))
            require(len(a.party)==2 and b.party==(*a.party,self.spiritile.revision(0).canonical)
                    and b.storage==a.storage and b.generation==a.generation+1
                    and struct.unpack_from('<hhBB',r,b.sections[1])==(9,5,4,3)
                    and region(GG).capture(c.original,a.flash)==region(GG).capture(c.original,r)==((),dict(bag.buckets)[GG])
                    and all(same_owner(self.trainer,x) for x in b.party)
                    and not same_owner(self.trainer,b.boxed[0][1]),'native starter acquisition changed unrelated custody')
            for snap,n in ((before,a),(saved,b),(stable,b),(cold,b)):
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                verify_live(self.trainer,GG,n.flash,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
                self.verify_bag_snapshot(GG,snap)
                require(not plan(n,n,Aliases(sb,pc),snap[:RAM]).changes,'native starter live aliases differ')
            observed=observe(b,self.bindings,s.cache(GG).observed)
            require(tuple(x for x in observed if x.identity!=SPIRITILE_UID)==s.cache(GG).observed
                    and Owned(SPIRITILE_UID,0,Position('party',2)) in observed
                    and all(x.identity!=DIAGNOSTIC_UID for x in observed),'native primary identity placement differs')
            entries=(*s.entries,entry(self.spiritile,0,Logical('party',2)))
            out=make(GG,s.generation+1,s.boxes,entries,self.bindings,tuple(
                replace(x,native_generation=b.generation,flash_sha=digest(r),epoch=s.generation+1,observed=observed)
                if x.world==GG else x for x in s.caches))
            return self._write_locked(out,{**fl,GG:r},replace(bag,generation=out.generation))
