"""R157 exact ordinary primary Ghost Grey bag mutation after R156.

The player discarded one reviewed shared Poké Ball using the native bag.
The unsaved live quantity is checked independently of the old Flash; only the
fully saved and cold-verified bank may update the joint bag/PC owner. No
cross-world trip or new Pokémon view is registered here.
"""
from xgba_primary_ghost_boxed_withdrawal import *
from regional_bag import reconcile as reconcile_bag
from xgba_tardis_pair_bag_live import parse_snapshot,from_ram,GG_COMMON_RUNTIME

GEN67 = 'eb6f6e494a61c7ad2e9c26698a51b70e3e1b4c7cc1306915e328c6af8c0fb2ff'
GEN68 = '52526628a0e67462b458c3ce7d5f99ccae9e1e0c1d8b7a39a3f44f2cfad318f9'
TOSSED_FLASH = '24a95ce9d10a6de43863833ab93d61aee6a65d391b1c8bd47f16a684d0d5a55c'
TOSSED_PARTIAL = 'ed67a0133facd1bb8401ca4f8bf8bfa2ca08ba9ddccbf9855f32a45d08343399'
RECEIPTS = (
    '4b47afe6b5295164be3189c946583a8f09b47d12205076b61f4938bdc7066bbc',
    '558367d6cf583a98a52c61289cd3f074aa747fd5d72179164c5dc7d8106f010b',
    '6aaa16dea23ba9c1d08e81de08f6229da673827fbcc805f4ca090eac42f30d21',
    'c7d9aa64bfeb3fb89cb0192378f97c0ec3c175daa2dd46eea842475daad2acf7',
    '326defcbf7c0a1f0020719930f48d8991025f3b39e2191a7f11d0e11b318c4e3',
    '3191f49389858aa13d9807f41cc6fe2876cb0e2dc022868a37478457dd3d1a13',
)
BALLS_NINE = (('item:POKE_BALL', 'single-use', 9),)

class PrimaryGhostBallToss(PrimaryGhostBoxedWithdrawal):
    @classmethod
    def from_previous(cls, old):
        require(type(old)==PrimaryGhostBoxedWithdrawal,'exact R156 primary owner required')
        result=cls.__new__(cls); result.__dict__.update(old.__dict__)
        result.identity=dict(old.identity, primary_ghost_ball_toss_origin=GEN67)
        return result

    def _schema(self):return 'xgba-three-same-player-v26-primary-ghost-ball-toss'

    def ordinary_toss(self,old,before,tossed,partial,saved,stable,cold):
        require(type(old)==PrimaryGhostBoxedWithdrawal and old.path==self.path
                and old.carts==self.carts and old.bindings==self.bindings and old.trainer==self.trainer,
                'exact primary bag-only successor required')
        require(tuple(digest(x) for x in (before,tossed,partial,saved,stable,cold))==RECEIPTS,
                'exact actual native Toss/Save/cold receipts required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require((sha,s.active,s.generation)==(GEN67,GG,67) and flash(before)==flash(tossed)==fl[GG]
                    and digest(fl[GG])==NATIVE_FLASH and flash(saved)==flash(stable)==flash(cold)
                    and digest(flash(saved))==TOSSED_FLASH and digest(flash(partial))==TOSSED_PARTIAL,
                    'stale or mismatched actual primary Ghost bag Flash')
            c=self.carts[GG];p=self.profiles[GG].native;raw=flash(saved);a,b=(read(p,c.original,f) for f in (fl[GG],raw))
            try:read(p,c.original,flash(partial))
            except ValueError as e:require('Newer corrupt or incomplete save bank' in str(e),'unexpected partial native bank error')
            else:raise ValueError('partial native bank unexpectedly accepted')
            adapter=region(GG);local=dict(bag.buckets)[GG]
            require(a.generation==7 and b.generation==8 and a.party==b.party and a.storage==b.storage and a.boxed==b.boxed
                    and struct.unpack_from('<hhBB',raw,b.sections[1])==(15,11,5,4)
                    and struct.unpack_from('<hhBB',a.flash,a.sections[1])==(15,11,5,4)
                    and adapter.capture(c.original,a.flash)==(BALL_REWARD,local)
                    and adapter.capture(c.original,b.flash)==(BALLS_NINE,local)
                    and bag.shared==BALL_REWARD and local==(), 'native Toss changed unrelated bag, party or PC custody')
            for snap,n in ((before,a),(saved,b),(stable,b),(cold,b)):
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                verify_live(self.trainer,GG,n.flash,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
                self.verify_bag_snapshot(GG,snap)
                require(not plan(n,n,Aliases(sb,pc),snap[:RAM]).changes,'actual native bag Save party/PC aliases differ')
            # The field immediately after Toss still has old Flash; authenticate
            # its actual live bag against the later saved native arrays, not as
            # an already-published checkpoint. The exact receipt pin above also
            # covers the full pre-Save Flash and controller-state observation.
            unsaved,witness=self._bag_witness(GG,tossed)
            live=parse_snapshot(witness)
            require(live.mounted_rom==GG_COMMON_RUNTIME and live.flash_sha==digest(unsaved)
                    and from_ram(live,live.sb1,6)==raw[b.sections[1]:b.sections[1]+6],
                    'unsaved bag source pin or position differs')
            # Compare the decrypted live arrays directly with the observed
            # later native Save so no synthetic snapshot header is needed.
            _,_,_,arrays=adapter.slots(c.original,raw)
            key=struct.unpack('<H',from_ram(live,live.sb2+adapter.KEY,2))[0]
            for name,(off,count,_) in adapter.FIELDS.items():
                rows=tuple((i,q^key) for i,q in struct.iter_unpack('<HH',from_ram(live,live.sb1+off,count*4)))
                require(rows==arrays[name],'unsaved native bag differs: '+name)
            verify_live(self.trainer,GG,raw,tossed[:RAM],live.sb2)
            pcalias=struct.unpack_from('<I',tossed,RAM+0x5010)[0]
            require(not plan(b,b,Aliases(live.sb1,pcalias),tossed[:RAM]).changes,'unsaved Toss changed party/PC aliases')
            next_bag=reconcile_bag(bag,adapter.PROFILE,adapter.native(c.original,raw)[2],s.generation)
            require(next_bag.shared==BALLS_NINE and next_bag.buckets==bag.buckets,'native Toss changed regional ownership')
            out=reconcile_native(s,p,self.bindings,c.original,b,s.generation)
            require(out.generation==68 and out.entries==s.entries,'native Toss changed canonical Pokémon')
            return self._write_locked(out,{**fl,GG:raw},next_bag)
