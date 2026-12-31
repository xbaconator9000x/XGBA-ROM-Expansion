#!/usr/bin/env python3
"""Exact historical Emerald Expansion visual recovery from local authorized inputs.

Never obtains a game ROM or music from the network. A complete local upstream
source tree, its original audio inputs and the user-approved art are prerequisites.
"""
from pathlib import Path
from hashlib import sha1,sha256
import argparse,os,subprocess
from xgba_tardis_emerald_source import apply as tardis
from xgba_tardis_tall_art import apply as tall
from xgba_tardis_direct_source import apply as direct
from xgba_tardis_walk_entry import build as walk
from xgba_tardis_ee_johto_avatar import build as avatar
from xgba_tardis_visual_guests import relabel

PIN='79dd436920845ebc145577649de624f65298c209'
PREPARED='ba239f1349cc4ae662aefa5d4340ac2d6b3a32945b9f988a27ece4559486723c'
WALK='c81006c7c877abcf95b8e52cb6f512bfb6b86fc643117d50f293f353993471d5'
AVATAR='dd9b627a56fc05e48dc7e64026242917f2b6547b88596b1ee46a6f686957e0de'
FINAL='84e1fc89b84c7b079ee7722352e4a517c7e005910c6470b450f71e3389c3f750'
ART32='2c3ea17fbbd75859607cd7395665d52ccbc8797a1a41afb725b18a2d9a9e07f1'
ART48='867036bd7e2564d8e412ab6283a0761f9e9efb3c95233d789f6fbd2be9732612'
HNS='cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191'

def checked(data,pin):
    if sha256(data).hexdigest()!=pin:raise ValueError('Exact local recovery input/output hash differs')
    return data

def verify_source(root):
    # No lazy fetching: every blob is checked in the actual local working tree.
    env=dict(os.environ,GIT_NO_LAZY_FETCH='1')
    def git(*args):return subprocess.check_output(['git','-C',str(root),*args],env=env,text=True)
    if git('rev-parse','HEAD').strip()!=PIN or git('status','--porcelain'):raise ValueError('Pristine pinned local source required')
    exact=normalized=0
    def digest(b):return sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
    for line in git('ls-tree','-r','HEAD').splitlines():
        h,p=line.split('\t');mode,typ,pin=h.split();f=root/p
        if typ!='blob' or not f.is_file():raise ValueError('Missing local source blob: '+p)
        b=f.read_bytes()
        if digest(b)==pin:exact+=1
        elif not p.startswith('sound/') and digest(b.replace(b'\r\n',b'\n'))==pin:normalized+=1
        else:raise ValueError('Source blob differs: '+p)
    if exact+normalized!=30216:raise ValueError('Unexpected source tree count')
    return exact,normalized

def compile_prepared(root,toolchain,host,art32,art48,jobs):
    root=root.resolve();toolchain=toolchain.resolve();host=host.resolve()
    checked(art32.read_bytes(),ART32);checked(art48.read_bytes(),ART48)
    print('Exact source tree',verify_source(root))
    tardis(root,art32);tall(root,art48);direct(root,2)
    gcc=toolchain/'bin/arm-none-eabi-gcc'
    version=subprocess.check_output([str(gcc),'--version'],text=True).splitlines()[0]
    if '14.2.1 20241119' not in version:raise ValueError('Reviewed native compiler required')
    env=dict(os.environ,PATH=str(toolchain/'bin')+os.pathsep+os.environ['PATH'],
             CPATH=str(host/'include')+os.pathsep+str(host/'include/libpng16'),
             LIBRARY_PATH=str(host/'lib/x86_64-linux-gnu'),
             PKG_CONFIG_PATH=str(host/'lib/x86_64-linux-gnu/pkgconfig'))
    args=['make',f'-j{jobs}',f'CPP=arm-none-eabi-cpp -isystem {toolchain}/include/newlib',
          f'LIBPATH=-L {toolchain}/lib/gcc/arm-none-eabi/14.2.1/thumb/nofp -L {toolchain}/lib/arm-none-eabi/newlib/thumb/nofp']
    subprocess.run(args,cwd=root,env=env,check=True)
    return checked((root/'pokeemerald.gba').read_bytes(),PREPARED)

def finish(prepared,hns,tc,out):
    checked(prepared,PREPARED);checked(hns,HNS)
    w=checked(walk(prepared,'emerald',tc),WALK)
    a=checked(avatar(hns,w),AVATAR)
    result=checked(relabel('ee',a),FINAL)
    out.mkdir(exist_ok=False)
    for name,data in (('prepared',prepared),('walk',w),('avatar',a),('present',result)):
        (out/f'ee-{name}.gba').write_bytes(data);print(name,sha256(data).hexdigest())

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prepared',type=Path,help='Already reconstructed exact prepared build')
    p.add_argument('--source',type=Path);p.add_argument('--toolchain',type=Path,required=True)
    p.add_argument('--host',type=Path);p.add_argument('--art32',type=Path);p.add_argument('--art48',type=Path)
    p.add_argument('--hns',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--jobs',type=int,default=6)
    a=p.parse_args()
    if a.prepared:raw=a.prepared.read_bytes()
    else:
        if not all((a.source,a.host,a.art32,a.art48)):p.error('Supply pristine local source, host tools and both authorized art inputs')
        raw=compile_prepared(a.source,a.toolchain,a.host,a.art32,a.art48,a.jobs)
    finish(raw,a.hns.read_bytes(),(a.toolchain/'bin').resolve(),a.out)
