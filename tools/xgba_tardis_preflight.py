#!/usr/bin/env python3
"""Seven full-cartridge TARDIS POC intake. No ROMs are written or bundled.

This is a private local preflight and independent native core replay, NOT yet
an in-game TARDIS, shared save converter or patched mGBA distribution.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import xgba_full_campaign_suite as original

# Exact previously observed owner inputs, not guessed by game code. RHH build
# is a verified local source-built cartridge, not retail Emerald.
ROUTES = {
    'heart-soul': ('Home: Johto', 'New Bark Town', (32<<20,'cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191')),
    'firered': ('Past: Kanto', 'Pallet Town', (16<<20,'3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac')),
    'emerald-expansion': ('Past: Hoenn', 'Littleroot Town (after native arrival)', (32<<20,'3ffb4c299ee30996c2e7fac47310e3c01cea3e18c532ce5e193504a0bf4c60fd')),
    'ghost-grey': ('Future: Kanto', 'Native starting town (verify)', (32<<20,'2acb9cfc6e31400a6fe254cb2f0f061e9e997849a647c39a77cd0e897b2e965c')),
    'unbound': ('Dimension: Borrius', 'Shadow Base; later hometown return', (32<<20,'7aa25bbf568f7cfcf6ee1cf2e9e6ff637350b3d0705c2375cabb6baa7d9739f7')),
    'odyssey': ('Dimension: Talrega', 'Native Talrega opening (verify)', (32<<20,'44c7e3eafab19c39df7c39d54bafb78a1d9caf7c371244b6f5efb12cfd98d0d0')),
    'radical-red': ('Dimension: Kanto', 'Pallet Town (verify)', (32<<20,'679d112cdfe699c2793d82c7e7999ac9dfca9e222ad5a85d4f8f1e457cd0283f')),
}


def available(manifest):
    """Accept partial intake while refusing unknown titles, duplicate paths or
    bytes, and unreviewed builds. Never arm gameplay or a travel route here."""
    if not isinstance(manifest,dict) or set(manifest)-set(ROUTES):
        raise ValueError('Manifest contains an unrecognised campaign')
    paths={}
    for key,value in manifest.items():
        if not isinstance(value,str) or not value:
            raise ValueError(f'{key}: expected private local ROM path')
        paths[key]=Path(value).resolve(strict=True)
        if not paths[key].is_file():raise ValueError(f'{key}: not a regular file')
    if len(set(paths.values())) != len(paths):raise ValueError('ROM paths must be distinct')
    report={}
    for key,(label,landing,pin) in ROUTES.items():
        row={'label':label,'landing_proposal':landing,'travel_enabled':False}
        if key not in paths:row['state']='missing-input'
        elif pin is None:row['state']='unreviewed-build-disabled'
        else:
            original.CAMPAIGNS[key]=pin
            row.update(original.verify(key,paths[key]))
            row['state']='pinned-input'
        report[key]=row
    return paths,report


def worker(key,path,core,checkpoint,restore):
    pin=ROUTES[key][2]
    if pin is None:raise ValueError('Unreviewed ROM profile')
    original.CAMPAIGNS[key]=pin
    if key=="odyssey":
        # The actual title waits for a sustained input rather than one-frame taps.
        return original.boot(key,path,core,checkpoint,restore,warmup=900,replay_frames=180,held_input=True)
    return original.boot(key,path,core,checkpoint,restore)


def native_replay(paths,report,core):
    """Boot every reviewed source independently, return to each fresh core
    after the other games run, compare deterministic native LCD trace. No user
    saves loaded; no player-data transport or in-game handoff claimed."""
    keys=[key for key in ROUTES if report[key]['state']=='pinned-input']
    with tempfile.TemporaryDirectory(prefix='xgba-tardis-replay-') as folder:
        def run(key,restore=False):
            cmd=[sys.executable,str(Path(__file__).resolve()),'--worker',key,'--rom',str(paths[key]),'--core',str(core),'--checkpoint',str(Path(folder)/(key+'.state'))]
            if restore:cmd.append('--restore')
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=120,check=True)
            return json.loads(p.stdout)
        for key in keys:report[key].update(run(key))
        for key in keys:
            result=run(key,True)
            if report[key]['lcd_trace_sha256']!=result['lcd_trace_sha256']:
                raise ValueError(f'{key}: fresh native replay diverged')
            if original.verify(key,paths[key])!={k:report[key][k] for k in ('bytes','sha256')}:
                raise ValueError(f'{key}: original ROM changed')
            report[key]['fresh_core_checkpoint_replayed']=True
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest',type=Path)
    p.add_argument('--core',type=Path)
    p.add_argument('--worker',choices=ROUTES,help=argparse.SUPPRESS)
    p.add_argument('--rom',type=Path,help=argparse.SUPPRESS)
    p.add_argument('--checkpoint',type=Path,help=argparse.SUPPRESS)
    p.add_argument('--restore',action='store_true',help=argparse.SUPPRESS)
    p.add_argument('--require-all',action='store_true',help='Refuse incomplete/unreviewed seven-ROM input set')
    a=p.parse_args()
    if a.worker:
        if not (a.rom and a.core and a.checkpoint):p.error('worker needs paths')
        print(json.dumps(worker(a.worker,a.rom,a.core,a.checkpoint,a.restore)));return
    if not a.manifest:p.error('--manifest required')
    paths,report=available(json.loads(a.manifest.read_text()))
    if a.require_all and any(r['state']!='pinned-input' for r in report.values()):
        raise ValueError('Not all seven exact reviewed ROM inputs are present')
    if a.core:report=native_replay(paths,report,a.core.resolve(strict=True))
    print(json.dumps({'format':'xgba-tardis-preflight','version':1,'start':'heart-soul','routes':report},indent=2))

if __name__=='__main__':main()
