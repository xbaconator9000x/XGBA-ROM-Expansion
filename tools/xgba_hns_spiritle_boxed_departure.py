"""R153 exact ordinary primary H&S boxed checkpoint before cross-world PC travel."""
from xgba_hns_spiritle_pc_cycle import *

R153_DEPOSIT='a2e7c26bda6a12586fb471e9bd9c58a4c9d4f4d974ff3bad83ace6503ea70e6b'
R153_COLD='6bbb7c9e8c8be8772c2e60f8bca1191dadcfe957cdfed5c3f2561c4e2ba990d1'
R153_FLASH='bf25d3379a426e1d0b1945b414c2b896e29ffd8f9c26fb27b47c37d4f084d3d1'

class PrimaryBoxedDepartureOwner(PrimaryHnsSpiritlePcOwner):
    def ordinary_redeposit(self,before,saved,cold):
        """Reuse the exact R152 boxed encoding, never fabricate another card."""
        with self._lock():
            s,fl,sha,bag=self._read_joint()
            require((sha,s.active,s.generation)==(WITHDRAW_OWNER,HNS,63)
                    and digest(before)==WITHDRAW_COLD and flash(before)==fl[HNS]
                    and digest(saved)==R153_DEPOSIT and digest(cold)==R153_COLD
                    and flash(saved)==flash(cold) and digest(flash(saved))==R153_FLASH,
                    'exact gen63 primary ordinary re-deposit required')
            h=self.carts[HNS];p=self.profiles[HNS].native;raw=flash(saved)
            a,b=(read(p,h.original,v) for v in (fl[HNS],raw))
            require(a.generation==20 and b.generation==21
                    and a.party==(*self.deposit_party,self.spiritile.revision(4).view(HNS).parties[0])
                    and b.party==a.party[:2] and b.boxed==((0,self.spiritle_box),*a.boxed)
                    and self.spiritle_box==a.party[2][:80] and a.storage[4:84]==bytes(80)
                    and a.storage[:4]==b.storage[:4] and a.storage[84:]==b.storage[84:]
                    and struct.unpack_from('<hhBB',raw,b.sections[1]+4)==(11,2,2,0)
                    and all(bag_capture(h.original,n.flash)==(BALL_REWARD,LOCAL) for n in (a,b)),
                    'native boxed departure ownership differs')
            for snap,n in ((before,a),(saved,b),(cold,b)):self._field_receipt(snap,n)
            out=reconcile_native(s,p,self.bindings,h.original,b,s.generation)
            want={e.identity:(e.revision,Logical('box',0) if e.identity==SPIRITILE_UID else e.position,e.canonical) for e in s.entries}
            require({e.identity:(e.revision,e.position,e.canonical) for e in out.entries}==want,
                    'canonical re-deposit must not alter stored Pokémon')
            return self._write_locked(out,{**fl,HNS:raw},replace(bag,generation=out.generation))

def require_reviewed_box_target(owner,world):
    """Prevent an unreviewed packed/foreign box path from being mistaken for custody.

    Keep canonical party records in escrow (including current HP/PP) and require
    independently verified native current box and withdrawal encoding before
    admitting a destination. A same-name species or existing Rowlet codec is
    not proof of a compatible Spiritle.
    """
    s,_,_,_=owner.recover_joint()
    require(s.active==HNS and s.generation>=64,'actual primary boxed owner required')
    mon=next(e for e in s.entries if e.identity==SPIRITILE_UID)
    require(mon.position==Logical('box',0) and world in (RR,GG),'reviewed departure requires boxed Spiritle')
    view=owner.spiritile.revision(mon.revision).view(world)
    require(view.boxed is not None,'no reviewed native Spiritle boxed/withdrawal encoding')
    return view
