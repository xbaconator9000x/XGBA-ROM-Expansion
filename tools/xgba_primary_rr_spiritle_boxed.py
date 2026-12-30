"""R162 exact native RR 58-byte Spiritle box deposit/withdrawal review.

The packed native box omits current PP. Preserve the canonical 100-byte
origin record (including PP31) while boxed. The isolated native withdrawal
restores PP35 and normalizes unused fields; only a future actual primary
withdrawal may change canonical PP. This reviewed lane owns one exact card.
"""
from xgba_primary_rr_imported_potion_use import *

GEN75='27d305bc7db834fb353eb7940b3edb21e105addd3e6c5db4a7b8254a1742b3b8'
RR_CARD='c7298ecef867e41d538d2c395bda3c2b5f4b990a6932aea3c506353661fc916d'
RR_BOX='0cdd31bd57acd4398f587dc5c80afd56c60ad63f9e6553a4f4acb931a44fa24d'
DEPOSIT_FLASH='201ff505a474e3c9a669847db2787b9d605a13c193299d7ed956c6cdbc594604'
WITHDRAW_FLASH='2ddfd6edb9e1db93da9fe92936592449205460fb984061f012c63eb538a96ab8'
DEPOSIT_RECEIPTS=('cc7bb8bc520f019e57a433f9afb3355b9b6b34c02437c76a086584f27b87b7cb','451e8a50afa5b0cbadeca9e91ed02e336758947cbb7ab23218bdea8bb71f1bc8','50d1ce4f23fee337044918292c56c07639034f5e559462e328eb4f8884b09b14','f7c2258d2ff8bf54c8d382c6ef71e41c82458718d597a4bd5e7e4b983799e4cf','f755676fad9b05a900e41f6941f708aa3199ef3adc09ca7e169c4e5f95ab6674','659285e870082c6b6323c8526125cd256032a4f76ae8490927c7230ab38e65a8')
WITHDRAW_RECEIPTS=('1288ef31e2c798430c5bd614450c0fbecc857c98cf9665dd9ca4426ea705586b','22b14cc6b3a9156f5bc38fc4879cad21a69cf44fd90e6f8bd4e15b1c3807ffb8','ae5d2613e0e3f98f7e94e85e234e6d136d1c820605ac77d912b7e27cba938246','ccdf0c5bbe32380e7f9ac434df725afc61409338a14b0f9acfd4b9dbd5d0c4ca','4efde6b206981db77f07822fa142d4ea5dc42cf1ab527af91e06d3de35536e54')

# Exact reviewed current Spiritle only; no generalized 58-byte codec and no
# change to the original Rowlet-only encoder.
def encode_reviewed_rr_spiritle_box(card):
    require(len(card)==100 and digest(card)==RR_CARD and uid(card)==SPIRITILE_UID and u16(card,32)==255 and u32(card,36)==168 and card[41]==73 and card[52:56]==bytes((31,30,0,0)) and u16(card,86)==u16(card,88)==19,'unreviewed RR Spiritle party record')
    moves=struct.unpack_from('<4H',card,44);require(moves==(821,39,0,0) and all(m<1024 for m in moves),'unreviewed compact native move IDs')
    bits=sum(m<<(10*i) for i,m in enumerate(moves));packed=card[:28]+card[32:43]+bits.to_bytes(5,'little')+card[56:62]+card[68:76]
    require(len(packed)==58 and digest(packed)==RR_BOX,'exact native 58-byte Spiritle record differs')
    return packed

def _field(o,snap,n):
    sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0];verify_live(o.trainer,RR,n.flash,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0]);o.verify_bag_snapshot(RR,snap)
    require(not plan(n,n,Aliases(sb,pc,storage_size=n.profile.storage_size),snap[:RAM]).changes and rr_live_money(snap)==3000,'actual native RR PC/party/cash aliases differ')

def _partial(r,p,snap):
    try:read(p,r.original,flash(snap))
    except ValueError as e:require('Newer corrupt or incomplete save bank' in str(e),'unexpected partial RR native bank failure')
    else:raise ValueError('partial native RR bank accepted')

def verify_native_cycle(o,deposit,withdraw):
    require(type(o)==PrimaryRrImportedPotionUse and tuple(digest(x) for x in deposit)==DEPOSIT_RECEIPTS and tuple(digest(x) for x in withdraw)==WITHDRAW_RECEIPTS,'exact primary predecessor and actual native PC cycle receipts required')
    before,dep_ui,dep_partial,dep_save,dep_stable,dep_cold=deposit;wd_ui,wd_partial,wd_save,wd_stable,wd_cold=withdraw
    s,fl,sha,bag=o.recover_joint();require((sha,s.active,s.generation,bag.shared)==(GEN75,RR,75,ONE_POTION) and flash(before)==flash(dep_ui)==fl[RR] and flash(dep_save)==flash(dep_stable)==flash(dep_cold)==flash(wd_ui) and digest(flash(dep_save))==DEPOSIT_FLASH and flash(wd_save)==flash(wd_stable)==flash(wd_cold) and digest(flash(wd_save))==WITHDRAW_FLASH,'exact native box cycle donor bank mismatch')
    r=o.carts[RR];p=o.profiles[RR].native;a,b,c=(read(p,r.original,raw) for raw in (fl[RR],flash(dep_cold),flash(wd_cold)))
    _partial(r,p,dep_partial);_partial(r,p,wd_partial)
    prior=o.spiritile.revision(6);card=prior.view(RR).parties[0];packed=encode_reviewed_rr_spiritle_box(card);healed=c.party[2]
    require(a.generation==19 and b.generation==20 and c.generation==21 and a.party[2]==card and b.party==a.party[:2] and c.party[:2]==a.party[:2] and a.boxed==c.boxed and b.boxed==((0,packed),*a.boxed) and a.storage[4:62]==bytes(58) and b.storage==a.storage[:4]+packed+a.storage[62:] and c.storage==a.storage,'actual compressed PC custody differs')
    # Native withdrawal legitimately replenishes current PP and normalizes
    # unused move slots/one derived metadata bit. Never infer this restoration
    # merely from a packed card or while the authoritative Pokémon is boxed.
    require(tuple((i,x,y) for i,(x,y) in enumerate(zip(card,healed)) if x!=y)==((52,31,35),(54,0,35),(55,0,35),(79,0,128)) and digest(healed)=='e43d7aae5eb75b54c45c76ce13ea13d60da5728ddd1ccd9d7f871e75eef19daa' and u16(healed,86)==19 and healed[41]==73 and all(rr_money(x)==3000 and region(RR).capture(r.original,x.flash)==(ONE_POTION,dict(bag.buckets)[RR]) for x in (a,b,c)) and all(struct.unpack_from('<hhBB',x.flash,x.sections[1])==(11,2,5,4) for x in (b,c)),'actual native withdrawal normalization differs')
    for snap,n in ((before,a),(dep_save,b),(dep_stable,b),(dep_cold,b),(wd_save,c),(wd_stable,c),(wd_cold,c)):_field(o,snap,n)
    require_boxed_departure(r.original,b.flash,dep_stable[:RAM],dep_cold[:RAM]);require_boxed_departure(r.original,c.flash,wd_stable[:RAM],wd_cold[:RAM])
    # During either native PC UI the count lags until field resume. Require
    # actual live record move and slot contents; never publish from UI alone.
    for snap,n,count in ((dep_ui,b,3),(wd_ui,c,2)):
        pc=struct.unpack_from('<I',snap,RAM+0x5010)[0]-BASE
        require(snap[0x24029]==count and snap[pc:pc+len(n.storage)]==n.storage and snap[0x24284:0x24284+len(n.party)*100]==b''.join(n.party),'native PC UI actual packed custody differs')
    require(dep_ui[0x24284+200:0x24284+300]==bytes(85)+bytes((255,))+bytes(14),'actual deposited party record was retained')
    require(o.recover_joint()[2]==GEN75 and u16(prior.canonical,86)==19 and unpack_record(prior.canonical)[2]['A'][8]==31,'isolated review may not change canonical HP/PP')
    rev=replace(prior,views=tuple(replace(v,boxed=packed) if v.world==RR else v for v in prior.views));binding=replace(o.spiritile,revisions=tuple(rev if x.number==6 else x for x in o.spiritile.revisions))
    return binding

class PrimaryRrSpiritleBoxed(PrimaryRrImportedPotionUse):
    @classmethod
    def from_review(cls,o,deposit,withdraw):
        binding=verify_native_cycle(o,deposit,withdraw)
        n=cls.__new__(cls);n.__dict__.update(o.__dict__);n.identity=dict(o.identity);n.spiritile=binding;n.bindings=(*o.bindings[:-1],binding);verify_binding_ots(n.bindings);n.identity['binding_sha']=binding_pin(n.bindings);n.identity['primary_rr_spiritle_boxed_origin']=GEN75;n.identity['rr_spiritle_native_withdrawal_review']=WITHDRAW_RECEIPTS[-1]
        return n
    def _schema(self):return 'xgba-three-same-player-v31-primary-rr-spiritle-boxed'
    def ordinary_rr_deposit(self,o,deposit,withdraw):
        require(type(o)==PrimaryRrImportedPotionUse and o.path==self.path and o.carts==self.carts and o.trainer==self.trainer and self.spiritile==verify_native_cycle(o,deposit,withdraw),'exact independently reviewed native box custody required')
        with o._lock():
            s,fl,sha,bag=o._read_joint();require((sha,s.active,s.generation)==(GEN75,RR,75),'stale primary boxed owner');raw=flash(deposit[-1]);r=self.carts[RR];p=self.profiles[RR].native;b=read(p,r.original,raw);out=reconcile_native(s,p,self.bindings,r.original,b,s.generation)
            require(out.generation==76 and tuple((e.identity,e.position,e.revision,e.canonical) for e in out.entries)==tuple((e.identity,Logical('box',0) if e.identity==SPIRITILE_UID else e.position,e.revision,e.canonical) for e in s.entries),'actual native deposit changed canonical identity or HP/PP')
            return self._write_locked(out,{**fl,RR:raw},replace(bag,generation=76))
