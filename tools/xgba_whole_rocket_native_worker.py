"""Input-driven proof in the complete pinned original Rocket ROM (private outputs only)."""
from pathlib import Path
import ctypes as C
import sys
import numpy as np
from PIL import Image
from xgba_whole_rocket_transfer import TRE_SHA,digest,flash_bytes,section

core_path,rom_path,save_path,out=(Path(t) for t in sys.argv[1:5])
mode=sys.argv[5]
if mode not in ("save","cold") or digest(rom_path.read_bytes())!=TRE_SHA:
    raise SystemExit("Expected exact complete TRE target")
U,V,S=C.c_uint,C.c_void_p,C.c_size_t
gba=C.CDLL(str(core_path.resolve()))
fmt=0
keys=set()
last=None

@C.CFUNCTYPE(C.c_bool,U,V)
def env(op,p):
    global fmt
    if op==10:
        fmt=C.cast(p,C.POINTER(C.c_int))[0]
        return fmt in (0,1,2)
    if op==3:
        C.cast(p,C.POINTER(C.c_bool))[0]=False
        return True
    return False

@C.CFUNCTYPE(None,V,U,U,S)
def video(p,w,h,pitch):
    global last
    if p and (w,h)==(240,160):
        last=(C.string_at(p,pitch*h),pitch,fmt)

@C.CFUNCTYPE(None)
def poll(): pass

@C.CFUNCTYPE(C.c_int16,U,U,U,U)
def key(port,device,index,button):
    return int(port==0 and device==1 and not index and button in keys)

@C.CFUNCTYPE(None,C.c_int16,C.c_int16)
def audio(l,r): pass

@C.CFUNCTYPE(S,V,S)
def batch(p,n): return n

def image(path):
    b,stride,pix=last
    if pix==1:
        n=np.frombuffer(b,'<u4').reshape(160,stride//4)[:,:240]
        rgb=np.stack(((n>>16)&255,(n>>8)&255,n&255),-1)
    else:
        n=np.frombuffer(b,'<u2').reshape(160,stride//2)[:,:240].astype(np.uint32)
        red,mask=(11,63) if pix==2 else (10,31)
        rgb=np.stack((((n>>red)&31)*255//31,((n>>5)&mask)*255//mask,(n&31)*255//31),-1)
    Image.fromarray(rgb.astype('uint8')).save(path)

def drive(actions, trace=None):
    ids=dict(start=3,a=8,b=0,down=5)
    index=0
    if trace:trace.mkdir()
    for name,frames in actions:
        keys.clear()
        if name!="idle": keys.add(ids[name])
        for _ in range(frames):
            gba.retro_run()
            if trace and index%5==0:image(trace/f"{index//5:04}.png")
            index+=1

class Game(C.Structure):
    _fields_=[("path",C.c_char_p),("data",V),("size",S),("meta",C.c_char_p)]

def main():
    for name,cb in (("environment",env),("video_refresh",video),("input_poll",poll),
                    ("input_state",key),("audio_sample",audio),("audio_sample_batch",batch)):
        getattr(gba,"retro_set_"+name)(cb)
    gba.retro_init()
    raw=C.create_string_buffer(rom_path.read_bytes())
    game=Game(str(rom_path.resolve()).encode(),C.cast(raw,V),rom_path.stat().st_size,None)
    gba.retro_load_game.restype=C.c_bool
    if not gba.retro_load_game(C.byref(game)):raise RuntimeError("Full cartridge did not boot")
    try:
        gba.retro_get_memory_size.restype=S
        gba.retro_get_memory_data.restype=V
        n,g=gba.retro_get_memory_size(0),gba.retro_get_memory_data(0)
        saved=flash_bytes(save_path)
        if not g or n!=len(saved):raise ValueError("Target native Flash size mismatch")
        C.memmove(g,saved,n)
        drive([("idle",1000)])
        drive([("start",2),("idle",85),("a",2),("idle",145)],out/(mode+"-native-continue-lcd"))
        image(out/(mode+"-native-warehouse.png"))
        drive([("start",2),("idle",55),("a",2),("idle",140)],out/(mode+"-native-bag-lcd"))
        image(out/(mode+"-native-bag.png"))
        if mode=="save":
            drive([("b",2),("idle",100),("b",2),("idle",45),("start",2),("idle",65),
                   ("down",2),("idle",20),("down",2),("idle",25),("a",2),("idle",170),
                   ("a",2),("idle",240),("a",2),("idle",550)],out/"native-save-lcd")
            image(out/"native-save-complete.png")
            result=C.string_at(g,n)
            if section(result,True)[3]!=1:raise ValueError("Native target save lost the Potion")
            (out/"uncommitted-native-save.private.sav").write_bytes(result)
        elif C.string_at(g,n)!=saved:
            raise ValueError("Cold target Continue/Bag changed physical Flash")
        print(f"PASS_XGBA_WHOLE_ROCKET_TARGET_{mode.upper()} original_rom=1")
    finally:
        gba.retro_unload_game()
        gba.retro_deinit()


if __name__=="__main__":main()
