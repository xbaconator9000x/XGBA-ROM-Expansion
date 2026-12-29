"""R147 exact primary native name repair + two immune Startles and real injury."""
from xgba_spiritle_hns_battle import *
from xgba_hns_sidecar_move_name import materialize_name_repair,NAME_MOUNT
R146='62a3c1f50824f58ac61e3d8b777ee3bc928b5303fee195c0c370582a369906ad'
NAME_FLASH='a5919a0a39c3fca0c8115dbe4de045e58ba85bef8da4d797ed1372a5c21fe837'
NAME_SAVE='945cbed259e6d98626b2041fd4bbc5c138bc3d028c1b0e7f1ac7f2f758e9bfb5'
NAME_STABLE='edac8713f3f41ea9b68e683bbd892393432139405831d9b9bcc515b8740697a0'
NAME_COLD='90ef55e38b3604777a0a93fbfb946e224bf9439ae3a9b29b26a4673993858bf8'
NAME_BATTLE=('f10f3da5d336e97ee08d3387c415818ce7f0907904052662133f426c75cb8083',
 '12e39dc0b6047d8957dc77955b37734ae1a15dc8e20e80687caddecd3dcedb76',
 'dfb7bb0dcec896e87163083d2fbeb53ee5ab7f6d135f7ab3a5298998e77be411')
HNS_SPIRITLE_NAME='472a85469c9cce2c9cbee99efc403ac598eac3f7618f45b0d078fb660aeaa0aa'

def native_name_battle(before,immunity,end):
    require(tuple(digest(x) for x in (before,immunity,end))==NAME_BATTLE
            and all(digest(flash(x))==BATTLE_FLASH for x in (before,immunity,end)),'exact repaired battle receipts required')
    for raw,pp,hp in ((before,34,17),(immunity,32,17),(end,32,14)):
        a=raw[0x420:0x4a8];b=raw[0x4a8:0x530]
        require(u16(a,0)==1525 and struct.unpack_from('<4H',a,12)==(935,39,0,0)
                and u16(a,32)==142 and a[34:36]==bytes((12,8)) and a[37:41]==bytes((pp,30,0,0))
                and u16(a,42)==hp and u16(a,46)==19 and u16(b,0)==161
                and u16(b,42)==u16(b,46)==15,'native immunity/HP/PP differs')

def name_battle_card(record,*,hns=False):
    pid,ot,parts=unpack_record(record)
    require(parts['A'][8]==34 and u16(record,86)==17 and u16(record,88)==19,'previous Spiritle state differs')
    moves=bytearray(parts['A']);moves[8]=32
    tail=bytearray(record[80:]);put16(tail,6,14)
    header=bytearray(record[:32])
    if hns:
        require(u16(header,30)==2,'previous native H&S header differs')
        put16(header,30,5) # observed native header counter; not canonical origin metadata
    return pack_record(header,{**parts,'A':bytes(moves)},tail)

class HnsSpiritleNameOwner(HnsSpiritleBattleOwner):
    def __init__(self,*args,name_party,**kwargs):
        super().__init__(*args,**kwargs)
        repaired=materialize_name_repair(self.carts[HNS].selector)
        require(digest(repaired)==NAME_MOUNT,'exact repaired mount required')
        self.carts[HNS]=Cart(HNS,self.base_hns.original,repaired)
        self.profiles[HNS]=replace(self.profiles[HNS],cart_sha=NAME_MOUNT)
        self.identity['carts'][HNS]=[digest(self.base_hns.original),NAME_MOUNT]
        p=self.spiritile.revision(2)
        h=name_battle_card(p.view(HNS).parties[0],hns=True);g=name_battle_card(p.canonical)
        require(tuple(name_party)==(*self.battle_party[:2],h) and digest(h)==HNS_SPIRITLE_NAME
                and uid(h)==uid(g)==SPIRITILE_UID,'exact native name battle party required')
        self.spiritile=replace(self.spiritile,revisions=(*self.spiritile.revisions,Revision(3,g,(View(GG,(g,),None),View(HNS,(h,),None)))))
        self.bindings=(*self.bindings[:-1],self.spiritile);verify_binding_ots(self.bindings)
        self.identity['binding_sha']=binding_pin(self.bindings)
        self.identity['native_hns_move_name_repair_origin']=R146
        self.name_party=tuple(name_party)
    def _schema(self):return 'xgba-three-same-player-v18-native-hns-startle-name'
    def scoped_hns_aliases(self,raw,snapshot,**kwargs):
        require(digest(self.carts[HNS].selector)==NAME_MOUNT and digest(self.base_hns.selector)==HNS_PREPARED,'exact repaired H&S field ABI scope required')
        return live_aliases(self.base_hns.original,self.base_hns.selector,raw,snapshot,**kwargs)
    def register_name_battle(self,old,before,battle_before,immunity,battle_end,saved,stable,cold):
        require(type(old)==HnsSpiritleBattleOwner and old.path==self.path and old.trainer==self.trainer
                and all(old.carts[w]==self.carts[w] for w in (GG,RR))
                and self.carts[HNS].selector==materialize_name_repair(old.carts[HNS].selector)
                and old.bindings[:-1]==self.bindings[:-1]
                and old.spiritile.revisions==self.spiritile.revisions[:-1],'exact prior R146 owner required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require(sha==R146 and s.active==HNS and s.generation==52 and bag.shared==BALL_REWARD
                    and digest(before)==BATTLE_COLD and flash(before)==fl[HNS]
                    and digest(saved)==NAME_SAVE and digest(stable)==NAME_STABLE and digest(cold)==NAME_COLD
                    and flash(saved)==flash(stable)==flash(cold) and digest(flash(saved))==NAME_FLASH,
                    'exact native repaired ordinary Save/cold required')
            native_name_battle(battle_before,immunity,battle_end)
            c=self.carts[HNS];p=self.profiles[HNS].native;raw=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[HNS],raw))
            require(b.party==self.name_party and b.storage==a.storage and b.generation==a.generation+1
                    and struct.unpack_from('<hhBB',raw,b.sections[1]+4)==(63,21,0,11)
                    and all(bag_capture(c.original,n.flash)==(BALL_REWARD,LOCAL) for n in (a,b))
                    and all(same_owner(self.trainer,x) for x in b.party)
                    and not same_owner(self.trainer,b.boxed[0][1]),'native repaired custody changed')
            for snap,n in ((before,a),(saved,b),(stable,b),(cold,b)):
                sb1,sb2,pc,_=self.scoped_hns_aliases(n.flash,snap)
                verify_live(self.trainer,HNS,n.flash,snap[:RAM],sb2)
                require(not plan(n,n,hns_aliases(sb1,pc),snap[:RAM]).changes,'native repaired aliases differ')
            out=reconcile_native(s,p,self.bindings,c.original,b,s.generation)
            require(tuple((x.identity,x.revision,x.position) for x in out.entries)==tuple(
                (x.identity,3 if x.identity==SPIRITILE_UID else x.revision,x.position) for x in s.entries),
                'repaired canonical revision differs')
            return self._write_locked(out,{**fl,HNS:raw},replace(bag,generation=out.generation))
