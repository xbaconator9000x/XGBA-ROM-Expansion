#!/usr/bin/env python3
"""Native A/D-pad acceptance: pinned source-built H&S TARDIS, unarmed stock core.

Inputs: local ROM built from the reviewed generator, mGBA libretro, private
fictional H&S native Flash checkpoint outside the player's home. No original
files modified, no preseeded savestate; private captures are optional.
"""
import argparse, ctypes as C, hashlib, json, struct
from pathlib import Path

ROM_SHA='225c82e8b23776920347d774d8a696cb95bbb1723df9f5aeb490892a97409e40'
USER_ART_ROM_SHA='2943c31b8ae129bf757a1ceb416bc8f661ed0740bcee0327f8c7afa0c7210fd5'
EWRAM=0x21000  # pinned core serialization layout, verify the actual map pointer
MAP_EVENTS=0x091a4154
OBJ_EVENTS=0x17f4
ROUTE_VAR=0x1782
RESULT_VAR=0x176a

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('rom',type=Path);p.add_argument('core',type=Path);p.add_argument('fixture',type=Path);p.add_argument('--captures',type=Path);a=p.parse_args()
    rom=a.rom.read_bytes();saved=a.fixture.read_bytes()
    if hashlib.sha256(rom).hexdigest() not in (ROM_SHA,USER_ART_ROM_SHA) or len(saved)!=131072:raise ValueError('Expected exact reviewed local build and native 128 KiB test Flash')
    if a.captures:a.captures.mkdir(parents=True,exist_ok=False)
    # Link-time check: the H&S graphics table contains the exact custom pointer,
    # not an entry accidentally compiled only for a different game configuration.
    if struct.unpack_from('<I',rom,0x850ca58-0x8000000+548*4)[0]!=0x850416c:raise ValueError('Phonebox graphics not linked for H&S')
    g=C.CDLL(str(a.core.resolve())); U,V,S=C.c_uint,C.c_void_p,C.c_size_t;keys=set();fmt=0;last=None
    @C.CFUNCTYPE(C.c_bool,U,V)
    def env(op,ptr):
        nonlocal fmt
        if op==10:fmt=C.cast(ptr,C.POINTER(C.c_int))[0];return fmt in (0,1,2)
        if op==3:C.cast(ptr,C.POINTER(C.c_bool))[0]=False;return True
        return False
    @C.CFUNCTYPE(None,V,U,U,S)
    def video(ptr,w,h,pitch):
        nonlocal last
        if ptr and (w,h)==(240,160):last=(C.string_at(ptr,pitch*h),pitch,fmt)
    @C.CFUNCTYPE(None)
    def poll():pass
    @C.CFUNCTYPE(C.c_int16,U,U,U,U)
    def key(port,device,index,button):return int(port==0 and device==1 and not index and button in keys)
    @C.CFUNCTYPE(None,C.c_int16,C.c_int16)
    def audio(l,r):pass
    @C.CFUNCTYPE(S,V,S)
    def batch(ptr,n):return n
    for n,cb in [('environment',env),('video_refresh',video),('input_poll',poll),('input_state',key),('audio_sample',audio),('audio_sample_batch',batch)]:getattr(g,'retro_set_'+n)(cb)
    ids=dict(start=3,a=8,b=0,up=4,down=5,right=7)
    def act(text):
        for pair in text.split():
            k,n=pair.split('=');keys.clear()
            if k!='idle':keys.add(ids[k])
            for _ in range(int(n)):g.retro_run()
        keys.clear()
    def state():
        b=C.create_string_buffer(g.retro_serialize_size());assert g.retro_serialize(b,len(b));return b.raw
    def restore(raw):
        assert g.retro_unserialize(C.create_string_buffer(raw),len(raw));act('idle=1')
    def shot(name):
        if not a.captures:return
        from PIL import Image
        import numpy as np
        b,stride,pix=last
        if pix==1:
            v=np.frombuffer(b,'<u4').reshape(160,stride//4)[:,:240];rgb=np.stack(((v>>16)&255,(v>>8)&255,v&255),-1)
        else:
            v=np.frombuffer(b,'<u2').reshape(160,stride//2)[:,:240].astype(np.uint32);red,mask=(11,63) if pix==2 else (10,31);rgb=np.stack((((v>>red)&31)*255//31,((v>>5)&mask)*255//mask,(v&31)*255//31),-1)
        Image.fromarray(rgb.astype('uint8')).save(a.captures/(name+'.png'))
    class Game(C.Structure):_fields_=[('path',C.c_char_p),('data',V),('size',S),('meta',C.c_char_p)]
    g.retro_init();raw=C.create_string_buffer(rom);game=Game(str(a.rom.resolve()).encode(),C.cast(raw,V),len(rom),None);g.retro_load_game.restype=C.c_bool
    if not g.retro_load_game(C.byref(game)):raise ValueError('Core refused ROM')
    try:
        g.retro_get_memory_size.restype=S;g.retro_get_memory_data.restype=V;g.retro_serialize_size.restype=S;g.retro_serialize.restype=g.retro_unserialize.restype=C.c_bool
        addr,n=g.retro_get_memory_data(0),g.retro_get_memory_size(0)
        if not addr or n!=len(saved):raise ValueError('Core Flash geometry changed')
        C.memmove(addr,saved,n)
        act('idle=1500 start=8 idle=90 a=8 idle=180')
        # The original checkpoint pre-dates the new object template. Walk into and
        # out of the house to let the native map loader refresh it, no memory edits.
        act('up=12 idle=100 down=14 idle=180');st=state()
        if struct.unpack_from('<I',st,EWRAM+0x1d10)[0]!=MAP_EVENTS:raise ValueError('Expected actual New Bark map')
        objects=[st[EWRAM+OBJ_EVENTS+i*36:EWRAM+OBJ_EVENTS+(i+1)*36] for i in range(16)]
        assert any(r[0]&1 and r[8]==10 and struct.unpack_from('<H',r,4)[0]==548 and struct.unpack_from('<hh',r,16)==(30,20) for r in objects), 'Native phonebox object missing'
        shot('new-bark');act('idle=100 down=17 idle=24 right=47 idle=30 up=1 idle=12 a=8 idle=100');shot('intro')
        act('a=8 idle=100 a=8 idle=100 a=8 idle=100');menu=state();shot('menu')
        for i in range(6):
            restore(menu)
            for _ in range(i):act('down=2 idle=12')
            act('a=8 idle=100 a=8 idle=100');st=state();shot('refuse-'+str(i+1))
            route,result=struct.unpack_from('<H',st,EWRAM+ROUTE_VAR)[0],struct.unpack_from('<H',st,EWRAM+RESULT_VAR)[0]
            if (route,result)!=(i+1,0):raise ValueError(f'Selection {i+1} did not take safe unarmed route')
            if C.string_at(addr,n)!=saved:raise ValueError('Unarmed selection mutated Flash')
        restore(menu);act('b=8 idle=90');shot('cancel')
        if C.string_at(addr,n)!=saved:raise ValueError('Cancel mutated Flash')
        print(json.dumps(dict(native_house_exit=True,phonebox_object=True,six_choices_refused_safely=True,cancel=True,flash_unchanged=True,cartridge_transfer=False)))
    finally:g.retro_unload_game();g.retro_deinit()

if __name__=='__main__':main()

