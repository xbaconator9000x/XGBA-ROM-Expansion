#!/usr/bin/env python3
"""Optional arcade cartridge / same mGBA-core suspension proof, not guest integration.

Runs two complete user-supplied local originals, preserves the paused H&S
native state and Flash in process, and returns to H&S after arcade execution.
This is a test of the host mechanism, not a bedroom-console patch yet.
"""
import argparse,ctypes as C,hashlib,json
from pathlib import Path

HNS='cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191'
GOKU='7d1d76efc87df45d9a8f9eca57769d252bef21a79025555e4882a9c7025a51ca'

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('hns',type=Path);p.add_argument('arcade',type=Path);p.add_argument('core',type=Path);p.add_argument('fixture',type=Path);args=p.parse_args()
    originals=[args.hns.read_bytes(),args.arcade.read_bytes()]
    if [hashlib.sha256(b).hexdigest() for b in originals]!=[HNS,GOKU]:raise ValueError('Unreviewed cartridge pair')
    saved=args.fixture.read_bytes()
    if len(saved)!=131072:raise ValueError('Expected fictional native H&S Flash fixture')
    U,V,S=C.c_uint,C.c_void_p,C.c_size_t;g=C.CDLL(str(args.core.resolve()));keys=set();frames=[];fmt=0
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
    buffers=[C.create_string_buffer(b) for b in originals];paths=[args.hns,args.arcade]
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
        mount(1);arc=drive('idle=900 start=12 idle=30 a=10 idle=60 start=12 idle=90 a=10 idle=120')
        if len(set(arc))<5:raise ValueError('Arcade native display did not progress')
        arcade_flash=flash();arcade_state=state()
        mount(0,before);restore(pause);again=drive(route)
        if oracle!=again or flash()!=before:raise ValueError('Host return altered native Pokémon LCD trace or Flash')
        print(json.dumps(dict(host_same_process=True,cartridge_switches=2,arcade_frames=len(arc),arcade_distinct_lcd=len(set(arc)),arcade_state_bytes=len(arcade_state),arcade_flash_bytes=len(arcade_flash),hns_exact_return=True,hns_flash_unchanged=True,guest_console_hook=False)))
    finally:
        if active is not None:g.retro_unload_game()
        g.retro_deinit()
if __name__=='__main__':main()
