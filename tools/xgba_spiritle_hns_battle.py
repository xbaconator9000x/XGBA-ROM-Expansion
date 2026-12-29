"""R146 actual imported Spiritle Startle battle, HP/PP + walking friendship."""
from xgba_spiritle_return import *
from xgba_shared_pc_rr_ghost import with_friendship_ghost,with_friendship_rr

R145=ACTUAL_FINAL_OWNER
BATTLE_BEFORE='eef038edce4fca5731a2f4a9c1f1cd703a8fbb705a38d8c95dff0d336242c1f3'
BATTLE_AFTER='93ea5e4133355b70fa2c3de982807db94c09f3dad0d660fc0d14f28c65eab488'
BATTLE_FLASH='aa71a6041ebf0b520abcffb768bc8a4941d07c370214f89b1f667ef2481efee0'
BATTLE_SAVE='b5a69e1fc5038079ba8fa128a545890b97932308f8158a90d42fd42536258271'
BATTLE_STABLE='6593f119e6708fc3eb0f0523c36b575a2964b844a45ef9c5458c740a691e2a32'
BATTLE_COLD='01b67a180630323d794eb18eee0fa40e8fcf3d2f02dabce7c020f4c757d5c18e'
HNS_QUILAVA_61='e50a8db3ef00597e7b4f7806b7c4e4483e56bf91be5c3428e1d4113aa2185a51'
HNS_CHIKO_71='b140928dc39cb6f9a335eb3d016f36b642ea37f12014919ce36686f43b27ee49'
GG_CHIKO_71='2078d95d841cd2949f29d3d44f1c0d003963c53c2e06d91f8e70f66bc4cfe8b0'
HNS_SPIRITLE_BATTLE='8ba955f342f36d74765cd10e7ecaa7d7c686289263ed56cca2a3c3436652d339'
GG_SPIRITLE_BATTLE='2d2d0459750b59cb2dfa5a68b591859cf8bcbaa506b1e3a5e404ce0d6c232f15'
QUILAVA_61=1

def native_startle(before,after):
    """Exact actual battle ABI, no assumed move based on displayed text."""
    require(digest(before)==BATTLE_BEFORE and digest(after)==BATTLE_AFTER
            and flash(before)==flash(after) and digest(flash(before))==ACTUAL_FLASH,'actual H&S wild battle receipts required')
    for raw,pp,hp,enemy_pp in ((before,35,15,40),(after,34,9,39)):
        a=raw[0x420:0x420+136];b=raw[0x4a8:0x4a8+136]
        require(u16(a,0)==1525 and struct.unpack_from('<4H',a,12)==(935,39,0,0)
                and u16(a,32)==142 and a[34:36]==bytes((12,8)) and a[37:41]==bytes((pp,30,0,0))
                and u16(a,42)==17 and u16(a,46)==19
                and u16(b,0)==187 and b[34:36]==bytes((13,3)) and u16(b,42)==hp and u16(b,46)==15
                and b[38]==enemy_pp,'native Spiritle Startle move/type/PP/HP/effect differs')
    return dict(species=1525,move=935,ability=142,startle_pp=(35,34),spiritle_hp=(19,17),hoppip_hp=(15,9))

def canonical_spiritle_after(origin,target_before,target_after):
    require((digest(origin),digest(target_before),digest(target_after))==(RIVAL_SPIRITLE,HNS_SPIRITLE_CARD,HNS_SPIRITLE_BATTLE)
            and uid(origin)==uid(target_before)==uid(target_after)==SPIRITILE_UID,
            'exact native Spiritle before/after identity required')
    pid,ot,p=unpack_record(target_before);np,no,q=unpack_record(target_after)
    g=bytearray(p['G']);g[9]=71;a=bytearray(p['A']);a[8]=34
    header=bytearray(target_before[:32]);put16(header,30,2)
    tail=bytearray(target_before[80:]);put16(tail,6,17)
    expect=pack_record(header,{**p,'G':bytes(g),'A':bytes(a)},tail)
    require((pid,ot)==(np,no) and expect==target_after and p['G'][9]==70 and p['A'][8]==35
            and u32(p['G'],4)==168 and p['E']==q['E']==bytes(12)
            and u16(target_before,86)==19 and u16(target_after,86)==17 and u16(target_after,88)==19,
            'target native change beyond friendship, Startle PP and HP')
    op,oo,parts=unpack_record(origin);og=bytearray(parts['G']);og[9]=71;oa=bytearray(parts['A']);oa[8]=34
    t=bytearray(origin[80:]);put16(t,6,17)
    projected=pack_record(origin[:32],{**parts,'G':bytes(og),'A':bytes(oa)},t)
    require((op,oo)==(pid,ot) and digest(projected)==GG_SPIRITLE_BATTLE
            and parts['G'][9]==70 and parts['A'][8]==35 and u32(parts['G'],4)==168
            and parts['E']==bytes(12) and oa[10:12]==b'\x23\x23'
            and uid(projected)==SPIRITILE_UID,'source canonical native origin projection differs')
    return projected

class HnsSpiritleBattleOwner(HnsSpiritleReturnOwner):
    def __init__(self,*args,spiritile,gg_chiko_after,spiritle_after,hns_mounted,hns_manifest,party_after):
        super().__init__(*args,spiritile=spiritile,gg_chiko_after=gg_chiko_after,spiritle_after=spiritle_after,
                         hns_mounted=hns_mounted,hns_manifest=hns_manifest)
        require(len(party_after)==3 and tuple(digest(x) for x in party_after)==(HNS_QUILAVA_61,HNS_CHIKO_71,HNS_SPIRITLE_BATTLE),'exact native post-wild party required')
        q,c,z=party_after
        by={b.identity:b for b in self.bindings};quilava=by[QUILAVA]
        prev=quilava.revision(FRIEND_REV);next_=quilava.revision(QUILAVA_61)
        require(quilava.rank(FRIEND_REV)==60 and quilava.rank(QUILAVA_61)==61
                and with_friendship_ghost(prev.view(HNS).parties[0],61)==q
                and next_.canonical==with_friendship_rr(prev.canonical,61)
                and next_.view(GG).parties[0]==with_friendship_ghost(prev.view(GG).parties[0],61),
                'existing canonical Quilava friendship rank differs')
        quilava=replace(quilava,revisions=tuple(replace(v,views=(*v.views,View(HNS,(q,),None))) if v.number==QUILAVA_61 else v for v in quilava.revisions))
        chiko=self.starter.revision(4)
        gg_c=with_friendship_ghost(chiko.view(GG).parties[0],71)
        require(with_friendship_ghost(chiko.canonical,71)==c and digest(gg_c)==GG_CHIKO_71,'Chikorita walking friendship differs')
        self.starter=replace(self.starter,revisions=(*self.starter.revisions,Revision(5,c,(View(HNS,(c,),None),View(GG,(gg_c,),None)))))
        canonical=canonical_spiritle_after(self.spiritile.revision(1).canonical,self.hns_spiritle,z)
        self.spiritile=replace(self.spiritile,revisions=(*self.spiritile.revisions,Revision(2,canonical,
            (View(GG,(canonical,),None),View(HNS,(z,),None)))))
        self.bindings=(quilava,*self.bindings[1:-2],self.starter,self.spiritile)
        verify_binding_ots(self.bindings);self.identity['binding_sha']=binding_pin(self.bindings)
        self.identity['native_hns_spiritle_battle_origin']=R145
        self.battle_party=tuple(party_after)
    def _schema(self):return 'xgba-three-same-player-v17-native-hns-spiritle-battle'
    def register_hns_wild_battle(self,old,before,battle_before,battle_after,saved,stable,cold):
        require(type(old)==HnsSpiritleReturnOwner and old.path==self.path and old.carts==self.carts
                and old.trainer==self.trainer and self.starter.revisions[:-1]==old.starter.revisions
                and self.spiritile.revisions[:-1]==old.spiritile.revisions
                and self.bindings[1:-2]==old.bindings[1:-2]
                and all(x==y for x,y in zip(self.bindings[0].revisions,old.bindings[0].revisions) if x.number!=QUILAVA_61),
                'exact prior native travel owner required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require(sha==R145 and s.active==HNS and s.generation==51 and bag.shared==BALL_REWARD
                    and digest(before)==ACTUAL_COLD and flash(before)==fl[HNS]
                    and digest(saved)==BATTLE_SAVE and digest(stable)==BATTLE_STABLE and digest(cold)==BATTLE_COLD
                    and flash(saved)==flash(stable)==flash(cold) and digest(flash(saved))==BATTLE_FLASH,
                    'exact actual H&S ordinary wild battle Save/cold required')
            native_startle(battle_before,battle_after)
            c=self.carts[HNS];p=self.profiles[HNS].native;r=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[HNS],r))
            require(b.party==self.battle_party and b.storage==a.storage and b.generation==a.generation+1
                    and struct.unpack_from('<hhBB',r,b.sections[1]+4)==(65,21,0,11)
                    and all(bag_capture(c.original,n.flash)==(BALL_REWARD,LOCAL) for n in (a,b))
                    and all(same_owner(self.trainer,x) for x in b.party)
                    and not same_owner(self.trainer,b.boxed[0][1]),'actual native wild Save altered unrelated custody')
            for snap,n in ((before,a),(saved,b),(stable,b),(cold,b)):
                sb1,sb2,pc,_=self.scoped_hns_aliases(n.flash,snap)
                verify_live(self.trainer,HNS,n.flash,snap[:RAM],sb2)
                require(not plan(n,n,hns_aliases(sb1,pc),snap[:RAM]).changes,'actual native wild aliases differ')
            out=reconcile_native(s,p,self.bindings,c.original,b,s.generation)
            wanted={QUILAVA:QUILAVA_61,STARTER_UID:5,SPIRITILE_UID:2}
            require(tuple((x.identity,x.revision,x.position) for x in out.entries)==tuple(
                (x.identity,wanted.get(x.identity,x.revision),x.position) for x in s.entries),'canonical PP/HP and friendship progress differs')
            return self._write_locked(out,{**fl,HNS:r},replace(bag,generation=out.generation))
