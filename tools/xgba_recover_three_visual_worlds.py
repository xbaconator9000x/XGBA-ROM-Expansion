"""Recover three exact historical native visual worlds independently.

This owner-local helper has no network capability and does not alter the
registry, emulator, saves or the authoritative session. All original
cartridges, the user-approved art and Odyssey UPS must be supplied locally.
Every reviewed intermediate and final identity is checked before publication.
"""
import argparse
import hashlib
import json
from pathlib import Path
from xgba_tardis_stock_fr_installer import build as stock_fr
from xgba_tardis_mixed_fr import build_fr
from xgba_tardis_johto_opening_fr import install as fr_walk
from xgba_tardis_visual_guests import relabel
from xgba_tardis_unbound_return import build as ub_ret, request as ub_req
from xgba_tardis_unbound_direct import build as ub_direct, request as ub_direct_req
from xgba_tardis_ub_johto_avatar import build as ub_avatar
from xgba_tardis_ub_johto_battle_back import build as ub_battle, request as ub_battle_req
from xgba_tardis_ub_story_gate import build as ub_gate
from xgba_tardis_warp_quiet_script import build as quiet
from xgba_tardis_walk_entry import build as walk_entry
from xgba_tardis_ups import decode
from xgba_tardis_odyssey_fixture import build as od_box
from xgba_tardis_odyssey_return import build as od_ret, request as od_req
from xgba_tardis_binary_guest_direct import build as od_direct, request as direct_req
from xgba_tardis_odyssey_johto_avatar import build as od_avatar
from xgba_tardis_odyssey_walk_entry import build as od_walk

INPUTS = {
    'heart-soul': ('cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191', 32 << 20),
    'firered': ('3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac', 16 << 20),
    'unbound': ('7aa25bbf568f7cfcf6ee1cf2e9e6ff637350b3d0705c2375cabb6baa7d9739f7', 32 << 20),
    'odyssey-ups': ('c1f670850b199c49e4b620897b7bfa7c2cfff08a23a9dcf7be2dd022ddc6211f', 22085663),
    'art': ('867036bd7e2564d8e412ab6283a0761f9e9efb3c95233d789f6fbd2be9732612', 489),
}
EXPECTED = {
    'firered-stock-phonebox': '9c1fb82a8dd6fde8e1dbdd38833d851f43d33cc4332c4d7a5ba7c083cf491ad3',
    'firered-mixed': '4f18d158e2183eab71b81410f6526c6f45d72eebcc995c9acb03d9fc1ebfa7e7',
    'firered-johto-walk': '63b0722746ad847c175c241dbb37d10d85c01e29019a655c765e628f11a26b47',
    'firered-present': '707a5e8695e59315f98ffc245e4edb8518e2d8cb96faa47b56db2e2f3dc5429b',
    'unbound-return': 'eb680915c0d6fb3ee886a564769bce0de4835ba473037c3c677d52144096b5e7',
    'unbound-direct': 'b5abdfe1f2ee9c98a4793eca9a8fc54ee9f3905fd3481e6d828e3a3e46a36faa',
    'unbound-johto-avatar': '5c9fe88815b8b7b4c79a199257bfb1d6b53c6dff4f2e9b360b0fe633915834c2',
    'unbound-gate-avatar': '22e917206dd9aeb7761863e07c3942d63ddbe18d34527b60b931edb7da25de42',
    'unbound-gate-battle-avatar': 'b94e03c157ebb1e7848eb60ab04f76bc84c44996d449df4f7a8debcf1e1dea51',
    'unbound-warp': 'ee389583cc5b605dd868aecc98ffb285caa47843c68cb28e96845396fe80a519',
    'unbound-walk': '1cfc98a9e2afc1912ca4786b821176f64fba4bd79e2ffdbb5cae44200a024275',
    'unbound-present': '0c5f0a5d4ba6124dd580fbae0011a944a7d692990c421da5e0679bf1b2f3bea6',
    'odyssey-original': '44c7e3eafab19c39df7c39d54bafb78a1d9caf7c371244b6f5efb12cfd98d0d0',
    'odyssey-fixture': 'd97a1ce63c03e73139636fc1ca6fcaf8e4042e98610c162738205daf3d270083',
    'odyssey-return': '538241efdc1b630252c0ac83c532c10f4bc3375a669c350e0f18fc30145be38f',
    'odyssey-direct': 'cf763fdf82055ff01fa78176fa2574e0eb3c3b919cef39e6d61da73fa096aad4',
    'odyssey-avatar': '0817decd6f7c8d2876643c47443edc453c1d8365f8e0e556ff0252324db0dfca',
    'odyssey-walk': '7e7ac97dec9dd0743ee52c396b2bd2be0fdbd8af15c4370ce2a273925fff65f6',
    'odyssey-present': 'fab09cf4a20670294e9f02ebffc47bc731ce0909b38bd6f0792174d89727368b',
}
def sha(data):
    return hashlib.sha256(data).hexdigest()
def read(name, path):
    fingerprint, size = INPUTS[name]
    if path is None or not path.is_file() or path.stat().st_size != size:
        raise ValueError('Wrong or missing exact local input: '+name)
    data = path.read_bytes()
    if sha(data) != fingerprint:
        raise ValueError('Unreviewed original input: '+name)
    return data
def recover(a):
    if a.out.exists():
        raise ValueError('Output must be a new private directory')
    worlds = a.world or ['firered','unbound','odyssey']
    if len(set(worlds)) != len(worlds):
        raise ValueError('Duplicate world')
    hns = read('heart-soul', a.heart_soul)
    read('art', a.art)
    stock = read('firered', a.firered) if {'firered','odyssey'} & set(worlds) else None
    ub = read('unbound', a.unbound) if 'unbound' in worlds else None
    ups = read('odyssey-ups', a.odyssey_ups) if 'odyssey' in worlds else None
    if not all((a.arm_bin / name).is_file() for name in ('arm-none-eabi-as','arm-none-eabi-objcopy','arm-none-eabi-nm')):
        raise ValueError('Reviewed local ARM binutils required')
    report = {'worlds': {}, 'scope':'exact historical visual runtime recovery, no new owner admission'}
    completed = {}
    def check(name,data):
        if sha(data) != EXPECTED[name]:
            raise ValueError('Historical fingerprint mismatch: '+name)
        report['worlds'][name] = {'sha256':sha(data),'size':len(data)}
        if name.endswith('-present') or name.endswith('-walk') or name == 'unbound-gate-battle-avatar':
            completed[name] = data
        return data
    if 'firered' in worlds:
        check('firered-stock-phonebox',stock_fr(stock,a.art))
        mixed = check('firered-mixed',build_fr(stock,hns,a.art,a.arm_bin))
        walk = check('firered-johto-walk',fr_walk(mixed))
        check('firered-present',relabel('fr',walk))
    if 'unbound' in worlds:
        ret = check('unbound-return',ub_ret(ub,a.art,ub_req(a.arm_bin)))
        direct = check('unbound-direct',ub_direct(ret,ub_direct_req(a.arm_bin)))
        avatar = check('unbound-johto-avatar',ub_avatar(hns,direct))
        gate = check('unbound-gate-avatar',ub_gate(avatar))
        check('unbound-gate-battle-avatar',ub_battle(hns,gate,ub_battle_req(a.arm_bin)))
        warp = check('unbound-warp',quiet(gate,a.arm_bin))
        walk = check('unbound-walk',walk_entry(warp,'unbound',a.arm_bin))
        check('unbound-present',relabel('ub',walk))
    if 'odyssey' in worlds:
        original = check('odyssey-original',decode(stock,ups))
        fixture = check('odyssey-fixture',od_box(original,a.art))
        ret = check('odyssey-return',od_ret(fixture,od_req(a.arm_bin)))
        direct = check('odyssey-direct',od_direct(ret,'odyssey',direct_req(a.arm_bin,5)))
        avatar = check('odyssey-avatar',od_avatar(hns,direct))
        walk = check('odyssey-walk',od_walk(avatar,a.arm_bin))
        check('odyssey-present',relabel('od',walk))
    # Entire selected set validated before creating any final output.
    a.out.mkdir(mode=0o700)
    for name,data in completed.items():
        with (a.out/(name+'.gba')).open('xb') as f:
            f.write(data)
    (a.out/'recovery-report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    return report
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--world',action='append',choices=('firered','unbound','odyssey'))
    for k in ('heart-soul','firered','unbound','odyssey-ups','art','arm-bin','out'):
        p.add_argument('--'+k,type=Path,required=k in ('heart-soul','art','arm-bin','out'))
    args=p.parse_args()
    result=recover(args)
    for name,proof in result['worlds'].items():
        print(name,proof['sha256'])
if __name__=='__main__':
    main()
