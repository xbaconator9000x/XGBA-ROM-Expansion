"""Fresh uninterrupted native Unbound intro + Save at the Shadow Base TARDIS."""
import argparse,ctypes as C,struct,hashlib
from pathlib import Path
from PIL import Image
from xgba_tardis_shared_native import CORE
ROM="eb680915c0d6fb3ee886a564769bce0de4835ba473037c3c677d52144096b5e7"
def digest(b):return hashlib.sha256(b).hexdigest()
def run(rom,core,out):
    data=rom.read_bytes()
    if digest(data)!=ROM or digest(core.read_bytes())!=CORE:raise ValueError("Wrong reviewed private ROM/core")
    out.mkdir(exist_ok=False);g=C.CDLL(str(core.resolve()));U,V,S=C.c_uint,C.c_void_p,C.c_size_t
    keys=set();fmt=0;last=None
    @C.CFUNCTYPE(C.c_bool,U,V)
    def env(op,p):
        nonlocal fmt
        if op==10:fmt=C.cast(p,C.POINTER(C.c_int))[0];return fmt in (0,1,2)
        if op==3:C.cast(p,C.POINTER(C.c_bool))[0]=False;return True
        return False
    @C.CFUNCTYPE(None,V,U,U,S)
    def video(p,w,h,pitch):
        nonlocal last
        if p and (w,h)==(240,160):last=C.string_at(p,pitch*h),pitch,fmt
    @C.CFUNCTYPE(None)
    def poll():pass
    @C.CFUNCTYPE(C.c_int16,U,U,U,U)
    def key(port,device,index,button):return int(port==0 and button in keys)
    @C.CFUNCTYPE(None,C.c_int16,C.c_int16)
    def audio(l,r):pass
    @C.CFUNCTYPE(S,V,S)
    def batch(p,n):return n
    for n,cb in [("environment",env),("video_refresh",video),("input_poll",poll),("input_state",key),("audio_sample",audio),("audio_sample_batch",batch)]:getattr(g,"retro_set_"+n)(cb)
    g.retro_init();g.retro_load_game.restype=C.c_bool;g.retro_get_memory_size.restype=S;g.retro_get_memory_data.restype=V
    class Game(C.Structure):_fields_=[("path",C.c_char_p),("data",V),("size",S),("meta",V)]
    buf=C.create_string_buffer(data);game=Game(str(rom.resolve()).encode(),C.cast(buf,V),len(data),None)
    if not g.retro_load_game(C.byref(game)):raise ValueError("Native core refused ROM")
    def drive(seq):
        ids=dict(start=3,a=8,b=0,up=4,down=5,left=6,right=7)
        for pair in seq.split():
            k,n=pair.split("=");keys.clear()
            if k!="idle":keys.add(ids[k])
            for _ in range(int(n)):g.retro_run()
        keys.clear()
    def snap(name):
        b,pitch,fmt=last;pixels=bytearray()
        for y in range(160):
            for x in range(240):
                if fmt==1:
                    z=struct.unpack_from("<I",b,y*pitch+x*4)[0];pixels.extend(((z>>16)&255,(z>>8)&255,z&255))
                else:
                    z=struct.unpack_from("<H",b,y*pitch+x*2)[0];shift,mask=(11,63) if fmt==2 else (10,31);pixels.extend((((z>>shift)&31)*255//31,((z>>5)&mask)*255//mask,(z&31)*255//31))
        Image.frombytes("RGB",(240,160),bytes(pixels)).save(out/(name+".png"))
    try:
        drive("idle=1000 start=1 idle=90 a=1 idle=180")
        for _ in range(696):drive("a=1 idle=24")
        snap("fresh-arrival")
        drive("down=32 idle=20 right=32 idle=20 up=32 idle=20");snap("fresh-front")
        drive("start=1 idle=120 down=1 idle=20 a=1 idle=120");snap("save-confirm")
        drive("a=1 idle=120 a=1 idle=600");snap("saved")
        addr,n=g.retro_get_memory_data(0),g.retro_get_memory_size(0)
        if not addr or n!=131072:raise ValueError("Native Flash geometry")
        flash=C.string_at(addr,n)
        # Verify the valid native first save sector position (Shadow Base 4:10)
        # before accepting the input-driven witness.
        sections=[]
        for i in range(32):
            p=i*4096;sid,cs,sig,gen=struct.unpack_from("<HHII",flash,p+0xff4)
            if sig==0x01121999 and sid==1:sections.append((gen,struct.unpack_from("<hhbb",flash,p)))
        if not sections or max(sections)!=(1,(3,4,4,10)):raise ValueError("Native intro Save position did not match the selected door")
        with (out/"fresh-native.sav").open("xb") as f:f.write(flash)
        print("PASS_NATIVE_UNBOUND_FRESH_INTRO",digest(flash))
    finally:g.retro_unload_game();g.retro_deinit()
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("rom","core","out"):p.add_argument(k,type=Path)
    a=p.parse_args();run(a.rom,a.core,a.out)
