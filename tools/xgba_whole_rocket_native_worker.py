"""Input-driven proofs in exact whole campaign ROMs; captures remain private."""
from pathlib import Path
import ctypes as C
import sys
import struct
import numpy as np
from PIL import Image
from xgba_whole_rocket_transfer import TRE_SHA,SAFFRON,digest,flash_bytes,section

core_path,rom_path,save_path,out=(Path(t) for t in sys.argv[1:5])
mode=sys.argv[5]
if mode in ("hns-cold","hns-story-cold","hns-story-play"):
    from xgba_whole_hns_profile import HNS_SHA,hns_slot,starter_witness
    slot=hns_slot(rom_path,flash_bytes(save_path))
    if (slot.group,slot.map,slot.potion_qty)!=((1,0,1) if mode=="hns-story-cold" else (0,0,1)):
        raise ValueError("Expected credited Potion at exact H&S scenario")
    if mode=="hns-story-cold" and starter_witness(rom_path,flash_bytes(save_path))[:2]!=(1,True):
        raise ValueError("Expected native newly acquired starter")
expected = sys.argv[6] if mode in ("return","refuse","johto","nojohto","emerald-cold") else (HNS_SHA if mode in ("hns-cold","hns-story-cold","hns-story-play") else TRE_SHA)
if mode not in ("save","cold","return","refuse","johto","nojohto","emerald-cold","hns-cold","hns-story-cold","hns-story-play") or digest(rom_path.read_bytes())!=expected:
    raise SystemExit("Expected the exact cartridge build for this input-driven proof")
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
    ids=dict(start=3,a=8,b=0,up=4,down=5,left=6,l=10,r=11,right=7)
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
        if mode in ("hns-cold","hns-story-cold","hns-story-play"):
            drive([("start",1),("idle",80),("a",1),("idle",140),
                   ("a",1),("idle",160),("a",1),("idle",170)],out/"hns-native-continue-lcd")
            image(out/"hns-native-new-bark.png")
            if mode=="hns-story-play":
                # Fresh Flash only; no savestate injection or story flag writes.
                def ops(text):
                    return [(key,int(n)) for key,n in (pair.split("=") for pair in text.split())]
                def say(n):return [("a",1),("idle",24)]*n
                steps=ops("left=160 idle=10 up=48 idle=96 idle=180 up=80 idle=181")
                steps+=say(32)+ops("idle=161")+say(45)+ops("idle=161")+say(15)
                steps+=ops("idle=100 right=48 idle=16 up=1 idle=20 a=1 idle=131 "
                           "a=1 idle=40 right=48 idle=16 up=1 idle=20 a=1 idle=221 "
                           "down=16 idle=12 right=32 idle=14 up=1 idle=20 a=1 idle=221 "
                           "a=1 idle=240 a=1 idle=301 b=1 idle=120 left=48 idle=16 up=1 idle=20 a=1 idle=140")
                steps+=say(14)+ops("idle=130 start=1 idle=161 down=1 idle=16 down=1 idle=16 "
                                   "down=1 idle=16 down=1 idle=16 a=1 idle=180 a=1 idle=190 a=1 idle=350 a=1 idle=420")
                drive(steps,out/"hns-original-elm-lcd")
                progressed=C.string_at(g,n)
                party,flag,after=starter_witness(rom_path,progressed)
                if (party,flag,after.group,after.map,after.potion_qty,after.generation)!=(1,True,1,0,1,slot.generation+1):
                    raise ValueError("Native Elm event or native save did not advance")
                (out/"hns-original-elm-resaved.private.sav").write_bytes(progressed)
                image(out/"hns-original-elm-resaved.png")
                print("PASS_XGBA_ORIGINAL_HNS_STORY_PLAY native_inputs_only=1 starter_flag=0x0890 potion=1")
                return
            menu=[("start",1),("idle",60)]
            if mode=="hns-story-cold":menu += [("down",1),("idle",60)]
            drive(menu+[("a",1),("idle",145),("right",1),("idle",100)],out/"hns-native-medicine-lcd")
            image(out/"hns-native-medicine.png")
            if C.string_at(g,n)!=saved:
                changed=[i for i,(x,y) in enumerate(zip(saved,C.string_at(g,n))) if x!=y]
                raise ValueError(f"Cold H&S changed physical Flash at {changed[:16]} ({len(changed)} bytes)")
            if mode=="hns-story-cold":
                drive([("b",1),("idle",145),("b",1),("idle",55),("start",1),("idle",60),
                       ("up",1),("idle",40),("a",1),("idle",140)],out/"hns-native-party-lcd")
                image(out/"hns-native-party.png")
                print("PASS_XGBA_ORIGINAL_HNS_STORY starter_flag=0x0890 potion=1 flash_unchanged=1")
            else:
                print("PASS_XGBA_ORIGINAL_HNS_MEDICINE cold_continue=1 saved_quantity=1 flash_unchanged=1")
            return
        if mode=="emerald-cold": drive([("start",2),("idle",120)])
        drive([("start",2),("idle",85),("a",2),("idle",500 if mode=="emerald-cold" else 145)],out/(mode+"-native-continue-lcd"))
        if mode=="emerald-cold":
            drive([("a",2),("idle",260)],out/"emerald-cold-confirm-lcd")
        image(out/(mode+"-native-warehouse.png"))
        if mode in ("return","refuse","johto","nojohto"):
            addr=0x60fc0
            gba.retro_serialize_size.restype=S
            gba.retro_serialize.argtypes=(V,S)
            gba.retro_serialize.restype=C.c_bool
            gba.retro_unserialize.argtypes=(V,S)
            gba.retro_unserialize.restype=C.c_bool
            def snapshot():
                state=C.create_string_buffer(gba.retro_serialize_size())
                if not gba.retro_serialize(state,len(state)):
                    raise ValueError("Could not read live extension handshake")
                return state
            state=snapshot()
            assert struct.unpack_from("<4I",state,addr)==(0,0,0,0)
            if mode in ("return","johto","nojohto"):
                struct.pack_into("<I",state,addr,0x58475232 if mode in ("johto","nojohto") else 0x58475231)
                struct.pack_into("<I",state,addr+40,2 if mode=="nojohto" else 6)
                assert gba.retro_unserialize(state,len(state))
            drive([("start",2),("idle",50),("a",2),("idle",120),
                   ("a",2),("idle",40),("down",2),("idle",20),("a",2),("idle",160)],
                   out/(mode+"-native-fly-lcd"))
            image(out/(mode+"-native-stock-chart.png"))
            drive([("l",2),("idle",60),("a",2),("idle",60)],out/(mode+"-native-page-lcd"))
            image(out/(mode+"-native-emerald.png"))
            record=struct.unpack_from("<4I",snapshot(),addr)
            states={"return":(0x58475231,0x58524731,1,1),"refuse":(0,0,0,1),
                    "johto":(0x58475232,0x58524732,2,2),"nojohto":(0x58475232,0,0,2)}
            assert record==states[mode],record
            if mode=="refuse":
                drive([("b",2),("idle",60)],out/"refuse-native-restore-lcd")
                image(out/"refuse-native-stock-restored.png")
                assert struct.unpack_from("<4I",snapshot(),addr)==(0,0,0,0)
            if C.string_at(g,n)!=saved:
                raise ValueError("Fly request changed the Rocket Flash before commit")
            print(f"PASS_XGBA_NATIVE_ROCKET_FLY mode={mode} request={int(mode in ('return','johto'))} flash_unchanged=1")
            return
        bag = [("start",2),("idle",55)]
        if mode=="emerald-cold" or saved[section(saved,True)[0]+4:section(saved,True)[0]+6]==SAFFRON:
            bag += [("down",2),("idle",22)]
        drive(bag+[("a",2),("idle",140)],out/(mode+"-native-bag-lcd"))
        image(out/(mode+"-native-bag.png"))
        if mode=="save":
            select_save=[("down",2),("idle",20),("down",2),("idle",25)]
            drive([("b",2),("idle",100),("b",2),("idle",45),("start",2),("idle",65)]
                  +select_save+[("a",2),("idle",170),
                   ("a",2),("idle",240),("a",2),("idle",550)],out/"native-save-lcd")
            image(out/"native-save-complete.png")
            result=C.string_at(g,n)
            if section(result,True)[3]!=1:raise ValueError("Native target save lost the Potion")
            (out/"uncommitted-native-save.private.sav").write_bytes(result)
        elif C.string_at(g,n)!=saved:
            raise ValueError("Cold target Continue/Bag changed physical Flash")
        print(f"PASS_XGBA_NATIVE_COLD_{mode.upper()} exact_build=1 flash_unchanged=1" if mode=="emerald-cold" else f"PASS_XGBA_WHOLE_ROCKET_TARGET_{mode.upper()} original_rom=1")
    finally:
        gba.retro_unload_game()
        gba.retro_deinit()


if __name__=="__main__":main()
