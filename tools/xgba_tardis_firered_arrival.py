#!/usr/bin/env python3
"""Native FireRed arrival and isolated same-process H&S return proof.
Local reviewed originals only. Does not implement guest travel or migration.
"""
import argparse,ctypes as C,hashlib,json
from pathlib import Path

HNS='cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191'
FR='3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac'
CORE='1ebfd9fe60ead75a5f949b617775a38febffd0cc13ac4f0eef14ab9cc1b6602f'
FIXTURE='ed9c651aa19139495d3f629177f7f1077df2541bb539354f8cf8db59c23fdc83'
PALLET_STATIC_LCD='3d9ce52953cc6a78f2a0ad57fff24426c3fec23b0921efecfd658e0890c46a6b'

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('hns',type=Path);p.add_argument('firered',type=Path);p.add_argument('core',type=Path);p.add_argument('fixture',type=Path);p.add_argument('--destination-fixture',type=Path,help='Optional newly produced local fictional FireRed Flash, never overwrite');args=p.parse_args()
    originals=[args.hns.read_bytes(),args.firered.read_bytes()]
    if [hashlib.sha256(b).hexdigest() for b in originals]!=[HNS,FR]:raise ValueError('Unreviewed cartridge pair')
    saved=args.fixture.read_bytes()
    if len(saved)!=131072 or hashlib.sha256(saved).hexdigest()!=FIXTURE:raise ValueError('Expected exact fictional native H&S Flash fixture')
    if hashlib.sha256(args.core.read_bytes()).hexdigest()!=CORE:raise ValueError('Unreviewed local mGBA build; reverify input timings and LCD oracle first')
    U,V,S=C.c_uint,C.c_void_p,C.c_size_t;g=C.CDLL(str(args.core.resolve()));keys=set();frames=[];landing_frames=[];fmt=0
    @C.CFUNCTYPE(C.c_bool,U,V)
    def env(op,p):
        nonlocal fmt
        if op==10:fmt=C.cast(p,C.POINTER(C.c_int))[0];return fmt in (0,1,2)
        if op==3:C.cast(p,C.POINTER(C.c_bool))[0]=False;return True
        return False
    @C.CFUNCTYPE(None,V,U,U,S)
    def video(p,w,h,pitch):
        if p and (w,h)==(240,160):
            b=C.string_at(p,pitch*h);row=240*(4 if fmt==1 else 2);frames.append(hashlib.sha256(b''.join(b[y*pitch:y*pitch+row] for y in range(h))).hexdigest())
            # The flowers animate; compare only the static house, player and path.
            landing_frames.append(hashlib.sha256(b''.join(b[y*pitch:y*pitch+row] for y in range(108))).hexdigest())
    @C.CFUNCTYPE(None)
    def poll():pass
    @C.CFUNCTYPE(C.c_int16,U,U,U,U)
    def key(port,device,index,button):return int(port==0 and device==1 and not index and button in keys)
    @C.CFUNCTYPE(None,C.c_int16,C.c_int16)
    def audio(l,r):pass
    @C.CFUNCTYPE(S,V,S)
    def batch(p,n):return n
    for n,cb in [('environment',env),('video_refresh',video),('input_poll',poll),('input_state',key),('audio_sample',audio),('audio_sample_batch',batch)]:getattr(g,'retro_set_'+n)(cb)
    g.retro_init();g.retro_load_game.restype=C.c_bool;g.retro_get_memory_size.restype=S;g.retro_get_memory_data.restype=V;g.retro_serialize_size.restype=S;g.retro_serialize.restype=g.retro_unserialize.restype=C.c_bool
    class Game(C.Structure):_fields_=[('path',C.c_char_p),('data',V),('size',S),('meta',V)]
    buffers=[C.create_string_buffer(b) for b in originals];paths=[args.hns,args.firered]
    active=None
    def mount(i,flash=None):
        nonlocal active
        if active is not None:g.retro_unload_game()
        game=Game(str(paths[i].resolve()).encode(),C.cast(buffers[i],V),len(originals[i]),None)
        if not g.retro_load_game(C.byref(game)):raise ValueError('Core refused local cartridge')
        active=i
        if flash is not None:
            ptr,n=g.retro_get_memory_data(0),g.retro_get_memory_size(0)
            if not ptr or n!=len(flash):raise ValueError('Unexpected Flash size')
            C.memmove(ptr,flash,n)
    def flash():
        ptr,n=g.retro_get_memory_data(0),g.retro_get_memory_size(0)
        return C.string_at(ptr,n) if ptr and n else b''
    def state():
        b=C.create_string_buffer(g.retro_serialize_size());assert g.retro_serialize(b,len(b));return b.raw
    def restore(b):
        if not g.retro_unserialize(C.create_string_buffer(b),len(b)):raise ValueError('Native checkpoint restore refused')
    ids={'start':3,'a':8,'b':0,'up':4,'down':5,'left':6,'right':7}
    def drive(text):
        start=len(frames)
        for pair in text.split():
            name,n=pair.split('=');keys.clear()
            if name!='idle':keys.add(ids[name])
            for _ in range(int(n)):g.retro_run()
        keys.clear();return frames[start:]
    try:
        mount(0,saved);drive('idle=1500 start=8 idle=90 a=8 idle=180')
        pause=state();before=flash();assert before==saved
        route='idle=20 down=17 idle=24 right=24 idle=30';oracle=drive(route)
        assert len(set(oracle))>1
        restore(pause);assert flash()==before
        mount(1)
        if len(flash())!=131072 or len(set(flash()))!=1:raise ValueError('FireRed did not start with blank Flash')
        drive('idle=1000 start=1 idle=100 a=1 idle=150 idle=1 start=8 idle=60 a=8 idle=80')
        def hand(n):
            drive(' '.join(['a=1 idle=24']*n))
        hand(20);drive('idle=1 idle=180');hand(25);drive('idle=1');hand(55)
        drive('idle=1');hand(8)
        drive('idle=1 start=8 idle=20 a=8 idle=90 a=1 idle=90');hand(14)
        drive('idle=1');hand(12)
        drive('idle=1 start=8 idle=20 a=8 idle=160 a=1 idle=160');hand(8)
        drive('idle=180 idle=1 a=1 idle=240 idle=1');hand(5)
        drive('idle=360 idle=1 right=48 idle=12 up=60 idle=100 idle=1 right=16 idle=16 up=32 idle=100 idle=1 up=20 idle=120 idle=1 left=16 idle=120 idle=1 down=64 idle=16 idle=1 down=16 idle=16 left=96 idle=16 down=32 idle=120 idle=1 idle=120')
        landing=landing_frames[-1]; native_landing=frames[-1]
        if landing!=PALLET_STATIC_LCD:raise ValueError('Native FireRed Pallet landing did not match the reviewed scene')
        drive('start=1 idle=20 idle=1 down=1 idle=12 down=1 idle=12 a=1 idle=90 idle=1 idle=60 a=1 idle=1500')
        saved_fr=flash()
        if len(saved_fr)!=131072 or len(set(saved_fr))<10:raise ValueError('FireRed native save missing')
        if landing!=landing_frames[-1]:raise ValueError('FireRed failed to return to original outdoors screen after save')
        mount(1,saved_fr)
        drive('idle=1000 start=1 idle=100 a=1 idle=150 start=8 idle=60 a=8 idle=80 idle=180 a=1 idle=300 b=1 idle=400')
        cold=landing_frames[-1]
        if flash()!=saved_fr or cold!=landing:raise ValueError('FireRed cold Continue did not restore native outdoors screen or Flash')
        mount(0,before);restore(pause);again=drive(route)
        if oracle!=again or flash()!=before:raise ValueError('Host return altered native H&S LCD trace or Flash')
        if [hashlib.sha256(path.read_bytes()).hexdigest() for path in paths]!=[HNS,FR] or args.fixture.read_bytes()!=saved:raise ValueError('Local source input changed')
        if args.destination_fixture:
            with args.destination_fixture.open('xb') as f:f.write(saved_fr)
        print(json.dumps(dict(host_same_process=True,cartridge_switches=3,firered_new_game=True,firered_native_save_bytes=len(saved_fr),firered_landing_static_lcd=landing,firered_cold_static_lcd=cold,firered_landing_full_lcd=native_landing,firered_flash_unchanged=True,hns_exact_return=True,hns_flash_unchanged=True,guest_transfer=False,player_migration=False)))
    finally:
        if active is not None:g.retro_unload_game()
        g.retro_deinit()
if __name__=='__main__':main()


