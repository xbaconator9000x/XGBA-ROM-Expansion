"""Reconstitute the already reviewed Gen79 registry, using exact native history.

All inputs are local owner-authorized archived receipts and reviewed ROMs. The
caller sets the existing R128–R155 fixture environment and creates a disposable
owner path. Nothing here can modify the authoritative owner file.
"""
import gzip
from pathlib import Path
from test_xgba_primary_ghost_ball_toss import recover_r156
from xgba_primary_hns_crossworld_spiritle_withdrawal import *

GEN79='ce8ac6405a25ad6a9f893f5b4513f2918427f0fcb997db67ea52a56d6bd2e71f'
REGISTRY='b70d553514ec0f496f692641315db01ef8799af145248fa911a431ab766b97b9'

def recover(path,history,owner_path):
    path,history,owner_path=map(Path,(path,history,owner_path))
    require(path.resolve()!=owner_path.resolve() and not path.exists(),'disposable owner path required')
    authority=gzip.decompress(owner_path.read_bytes());require(digest(authority)==GEN79,'not exact Gen79 owner')
    o=PrimaryGhostBallToss.from_previous(recover_r156(path,history/'r156'));path.write_bytes((history/'r157/owner68.json').read_bytes());o.recover_joint()
    get=lambda f:(history/'r158'/f).read_bytes();take=lambda f:(history/'r160'/f).read_bytes()
    n=PrimaryGhostHnsNineBallReturn.from_native(o,get('isolated-cold.bin'),get('isolated-cold2.bin'),get('portal-stable.bin'));path.write_bytes(get('final-owner.json'));n.recover_joint()
    buy=PrimaryHnsPotionPurchase.from_native_purchase(n,take('buy-cold.bin'));path.write_bytes(take('purchase-owner.json'));buy.recover_joint()
    x=PrimaryHnsRrPotionTransfer.from_portal(buy,take('return-stable.bin'));path.write_bytes(take('rr-arrival-owner.json'));x.recover_joint()
    y=PrimaryRrImportedPotionUse.from_use(x,take('live/rr-stable2.bin'));path.write_bytes(take('rr-final-owner.json'));y.recover_joint()
    d=history/'r162';dep=tuple((d/(k+'.bin')).read_bytes() for k in ('start','deposit-live','dep-partial','dep-saved','dep-stable','dep-cold'));wd=tuple((d/(k+'.bin')).read_bytes() for k in ('withdrawal-live','wd-partial','wd-saved','wd-stable','wd-cold'));z=PrimaryRrSpiritleBoxed.from_review(y,dep,wd);path.write_bytes((d/'boxed-owner.json').read_bytes());z.recover_joint()
    v=history/'r163';a=PrimaryRrHnsBoxedSpiritle.from_portal(z,(v/'portal-stable.bin').read_bytes());path.write_bytes(gzip.decompress((v/'owner78.json.gz').read_bytes()));a.recover_joint()
    q=PrimaryHnsCrossworldSpiritleWithdrawal.from_withdrawal(a,(v/'live/stable.bin').read_bytes());path.write_bytes(authority)
    state,_,sha,_=q.recover_joint();require((sha,state.generation,state.active,q.identity['binding_sha'])==(GEN79,79,HNS,REGISTRY),'recovered registry authority differs')
    proof=q.verify_hns_cold((v/'live/hns-final-cold.bin').read_bytes())
    require(gzip.decompress(owner_path.read_bytes())==authority,'source authority was modified')
    return q,proof
